"""Freeze the actual wgpu/RenderAsset integer-word test as an ARM hardware probe."""

import json
import os
from pathlib import Path
import re
import shutil
import hashlib
import subprocess

from build import TARGET, copy_licenses, freeze_source, validate_candidate
from common import REPO, run_logged, sha256, write_json
from cpu import validate_lab
from elf import audit
from runner import a53_command, target_environment
from device_run import stop_group


PROBE = "vertex-data-words"
TEST = "vertex_data::gpu_tests::integer_vertex_words_and_dynamic_updates_are_exact"
ARGUMENTS = ["--ignored", "--exact", TEST, "--nocapture", "--test-threads=1"]
MARKER = "integer vertex readback: 8192 exact words across rows, float/matrix decoding, length/bounds and same-allocation update passed twice; requested storage limit 0"
KIND = "handheld-gpu-probe-candidate"


def validate(stage, profile):
    info = validate_candidate(stage, profile, kinds=(KIND,))
    if info.get("probe") != PROBE or info.get("arguments") != ARGUMENTS or info.get("features") != ["rc-engine/vertex-data-textures"] or "vertex-data-probe.aarch64" not in info["files"]:
        raise ValueError("Not the exact integer-word GPU probe contract")
    return info


def build(run, profile):
    validate_lab(profile)
    if not re.fullmatch(r"(?:sha256:)?[0-9a-f]{64}", os.environ.get("RERAC_HANDHELD_IMAGE_ID", "")):
        return ["Probe provenance needs the actual RERAC_HANDHELD_IMAGE_ID"]
    freeze_source(run)
    argv = [os.environ.get("CARGO", "cargo"), "test", "--release", "--locked", "--target", TARGET, "-p", "rc-engine", "--bin", "rerac", "--features", "vertex-data-textures", "--no-run", "--message-format=json", "--config", "profile.release.debug=1"]
    write_json(run / "build-command.json", {"argv": argv, "scope": "Cross-build only the static test harness containing the exact GPU word probe; no dev/dynamic linking or GPU execution"})
    if run_logged(argv, run / "build.log", timeout=3600):
        return ["ARM GPU probe cross-build failed"]
    binary = None
    for line in (run / "build.log").read_text(errors="replace").splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if item.get("reason") != "compiler-artifact":
            continue
        if item["target"]["name"] == "bevy_dylib":
            return ["GPU probe accidentally links development Bevy"]
        if item["target"]["name"] == "rerac" and item["profile"]["test"] and item.get("executable"):
            if "dev" in item["features"] or "vertex-data-textures" not in item["features"]:
                return ["GPU probe artifact has the wrong feature graph"]
            binary = Path(item["executable"])
    if binary is None:
        return ["Cross-build produced no GPU test executable"]
    stage = run / "candidate"
    stage.mkdir()
    product = stage / "vertex-data-probe.aarch64"
    shutil.copy2(binary, product)
    (run / "symbols").mkdir()
    symbols = run / "symbols/vertex-data-probe.aarch64.debug"
    if run_logged(["aarch64-linux-gnu-objcopy", "--only-keep-debug", str(product), str(symbols)], run / "symbols.log", timeout=60) or run_logged(["aarch64-linux-gnu-strip", "--strip-debug", str(product)], run / "strip.log", timeout=60):
        return ["Cannot split GPU probe debug symbols"]
    copy_licenses(stage)
    files = {str(path.relative_to(stage)): {"size": path.stat().st_size, "sha256": sha256(path)} for path in sorted(stage.rglob("*")) if path.is_file()}
    write_json(stage / "build-info.json", {"schema": 1, "kind": KIND, "probe": PROBE, "target": TARGET, "cpu": "cortex-a53", "features": ["rc-engine/vertex-data-textures"], "arguments": ARGUMENTS, "profile_id": profile["id"], "profile_sha256": sha256(run / "profile.json"), "source_sha256": sha256(run / "source.json"), "files": files, "symbols": {"path": str(symbols), "sha256": sha256(symbols)}, "scope": "Exact libtest GPU probe; not a game executable or a presentation/package acceptance"})
    runtime = json.loads((REPO / profile["pins"]["runtime_rootfs"]["path"]).read_text())
    return audit(product, runtime, run / "elf-closure")


def abi(run, profile, stage):
    validate_lab(profile)
    validate(stage, profile)
    binary = Path(stage).resolve() / "vertex-data-probe.aarch64"
    runtime = json.loads((REPO / profile["pins"]["runtime_rootfs"]["path"]).read_text())
    errors = audit(binary, runtime, run / "elf-closure")
    if errors:
        return errors
    scratch = run / "scratch"
    argv = a53_command(binary, scratch, ["--list", "--exact", TEST])
    status = run_logged(argv, run / "list.log", timeout=90, env=target_environment())
    text = (run / "list.log").read_text(errors="replace")
    write_json(run / "probe-abi.json", {"argv": argv, "exit_code": status, "log_sha256": sha256(run / "list.log"), "scope": "A53 target loader and exact probe discovery only; no GPU initialized"})
    return [] if status == 0 and TEST + ": test" in text and "1 test, 0 benchmarks" in text else ["ARM GPU probe startup/discovery failed"]


def device(run, profile, stage, ssh_argv):
    import deploy

    validate(stage, profile)
    host = os.environ.get("RC_HANDHELD_HOST", "192.0.2.11")
    known_hosts = REPO / "work/handheld/access" / (hashlib.sha256(host.encode()).hexdigest()[:24] + ".known_hosts")
    if not known_hosts.is_file() or known_hosts.stat().st_size == 0:
        return ["Enroll and verify the device key with inventory before hardware execution"]
    env = dict(os.environ)
    env["SSHPASS"] = env.pop("RC_HANDHELD_PASSWORD", "root")
    # Fail a disconnected device before compressing/uploading a large ELF.
    if run_logged(ssh_argv(host, known_hosts, "timeout 15 true"), run / "connection.log", timeout=25, env=env):
        return ["Device SSH preflight failed; no upload/execution attempted; inspect connection.log"]
    abi_run = run / "abi"
    abi_run.mkdir()
    errors = abi(abi_run, profile, stage)
    if errors:
        return errors
    upload = run / "upload"
    upload.mkdir()
    stem, nonce = run.name.rsplit("-", 1)
    errors = deploy.candidate(upload, profile, stage, ssh_argv, run_id=stem + "-upload-" + nonce)
    if errors:
        return errors
    deployed = json.loads((upload / "deployment.json").read_text())
    pin = profile["pins"]["device_inventory"]
    if sha256(REPO / pin["path"]) != pin["sha256"]:
        return ["Device inventory pin changed"]
    inventory = json.loads((REPO / pin["path"]).read_text())
    request = {"run_id": run.name, "identity": profile["identity"], "runtime_files": inventory["files"], "host_evidence": str(run), "files": deployed["files"], "release_id": deployed["release_id"]}
    write_json(run / "device-request.json", {**request, "host": host, "known_hosts_sha256": sha256(known_hosts), "scope": "One exact offscreen libtest GPU probe; no window or input"})
    folder = Path(__file__).parent
    script = "import json\nhelpers={'__name__':'device_helpers'}\ncollector={'__name__':'device_collector'}\nreleases={'__name__':'device_releases'}\n"
    for namespace, name in [("helpers", "device_run.py"), ("collector", "collect.py"), ("releases", "deploy_run.py")]:
        script += f"exec(compile({(folder / name).read_text()!r}, {name!r}, 'exec'), {namespace})\n"
    script += (folder / "probe_run.py").read_text()
    script += f"\nprint(json.dumps(execute(json.loads({json.dumps(request)!r}),collector['collect'],helpers,releases),sort_keys=True))\n"
    path = run / "device-script.py"
    with path.open("x") as output:
        output.write(script)
    with path.open("rb") as stdin, (run / "ssh.log").open("xb") as stderr, (run / "device-result.json").open("xb") as stdout:
        child = subprocess.Popen(ssh_argv(host, known_hosts, "timeout 180 python3 -B -"), stdin=stdin, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
        try:
            status = child.wait(timeout=195)
        except BaseException:
            stop_group(child)
            raise
    if status:
        return [f"Device GPU probe transport failed ({status}); inspect its declared SD2 run and SSH log"]
    result = json.loads((run / "device-result.json").read_text())
    for name in ["probe.stdout", "probe.stderr"]:
        with (run / name).open("x") as output:
            output.write(result.get(name, ""))
    return [] if result.get("passed") is True else ["Device wgpu integer-word probe failed; inspect returned logs and device-result.json"]
