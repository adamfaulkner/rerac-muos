"""Cross-build an explicit engine feature graph and freeze a new ARM candidate."""

import json
import hashlib
import io
import os
from pathlib import Path
import shutil
import re
import tomllib
import tarfile

from common import ANDROMEDA_PORT_CAPABILITY, REPO, run_logged, sha256, write_json
from cpu import validate_lab
from elf import audit
from runner import a53_command, target_environment


TARGET = "aarch64-unknown-linux-gnu"
WATER_DISABLE_CAPABILITY = "water-disable-safe-v1"
PLANET_POLICY_CAPABILITY = "planet-policy-masks-v1"


def pgo_build_environment(environment, requested_profile=None):
    """Apply an explicitly requested ARM PGO mode and describe it in provenance."""
    env = dict(environment)
    generate = env.get("RERAC_HANDHELD_PGO_GENERATE", "0")
    use = env.get("RERAC_HANDHELD_PGO_USE")
    if requested_profile is not None:
        requested = str(requested_profile)
        if generate == "1" or (use and Path(use).resolve() != Path(requested).resolve()):
            raise ValueError("Explicit PGO profile conflicts with the environment")
        use = requested
        env["RERAC_HANDHELD_PGO_USE"] = requested
    if generate not in ("0", "1") or (generate == "1" and use):
        raise ValueError("Choose at most one explicit PGO generation or profile-use mode")
    mode = {"mode": "off"}
    flags_key = "CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_RUSTFLAGS"
    flags = env.get(flags_key, "")
    if generate == "1" or use:
        # Cargo gives these variables precedence over target rustflags. A
        # successful build could otherwise silently ignore the PGO option.
        if any(name in env for name in ("CARGO_ENCODED_RUSTFLAGS", "RUSTFLAGS")):
            raise ValueError("Global Rust flags shadow the target PGO flags")
        if re.search(r"(?:^|\s)-C\s*profile-(?:use|generate)(?:=|\s|$)", flags):
            raise ValueError("Use the explicit PGO mode instead of manual profile flags")
    if generate == "1":
        # Runtime training sets LLVM_PROFILE_FILE to an owned scratch path.
        flags += " -Cprofile-generate=/dev/shm/rerac-pgo"
        mode = {"mode": "generate", "default_profile_directory": "/dev/shm/rerac-pgo"}
    elif use:
        path = Path(use).resolve(strict=True)
        if not path.is_file() or not path.is_relative_to(REPO.resolve()) or any(c.isspace() for c in str(path)):
            raise ValueError("PGO profile must be a workspace file without whitespace in its path")
        flags += f" -Cprofile-use={path} -Cllvm-args=-pgo-warn-missing-function"
        mode = {"mode": "use", "profile": str(path)}
    if generate == "1" or use:
        env[flags_key] = flags.strip()
    return env, mode


def copy_licenses(stage):
    licenses = stage / "licenses"
    licenses.mkdir()
    shutil.copy2(REPO / "LICENSE", licenses / "ReRAC.ISC")
    for name, separator in [("naga", "."), ("wgpu-hal", "."), ("bevy-render", "-")]:
        for license_name in ["LICENSE" + separator + "APACHE", "LICENSE" + separator + "MIT"]:
            shutil.copy2(REPO / "vendor" / name / license_name, licenses / f"{name}.{license_name}")
    shutil.copy2(REPO / "vendor/README.md", licenses / "vendor-provenance.md")
    shutil.copy2(REPO / "vendor/gles.patch", licenses / "gles.patch")
    shutil.copy2(REPO / "vendor/bevy-render.patch", licenses / "bevy-render.patch")


def freeze_source(run):
    source = json.loads((run / "source.json").read_text())
    archive_path = run / "source.tar.gz"
    with archive_path.open("xb") as output, tarfile.open(fileobj=output, mode="w:gz") as archive:
        for name, expected in sorted(source["source_sha256"].items()):
            path = REPO / name
            if path.is_symlink() or not path.resolve().is_relative_to(REPO):
                raise ValueError(f"Unsafe source snapshot path: {name}")
            contents = path.read_bytes()
            if hashlib.sha256(contents).hexdigest() != expected:
                raise ValueError(f"Source changed while freezing build inputs: {name}")
            entry = tarfile.TarInfo(name)
            entry.size = len(contents)
            entry.mode = path.stat().st_mode & 0o777
            archive.addfile(entry, io.BytesIO(contents))
    write_json(run / "source-archive.json", {"path": str(archive_path), "sha256": sha256(archive_path), "files": len(source["source_sha256"]), "source_manifest_sha256": sha256(run / "source.json")})


def build(run, profile, vertex_data_textures=False, thin_lto=False, pgo_profile=None, native_math=False):
    validate_lab(profile)
    # Resolve the explicitly requested mode before source freezing, metadata,
    # and compilation, so a missing or conflicting profile fails immediately.
    env, pgo = pgo_build_environment(os.environ, pgo_profile)
    if not re.fullmatch(r"(?:sha256:)?[0-9a-f]{64}", os.environ.get("RERAC_HANDHELD_IMAGE_ID", "")):
        return ["Build provenance needs RERAC_HANDHELD_IMAGE_ID from the actual Podman image inspect result"]
    freeze_source(run)
    cargo = os.environ.get("CARGO", "cargo")
    features = ["rc-engine/vertex-data-textures"] if vertex_data_textures else []
    if native_math:
        features.append("rc-engine/native-math")
    feature_args = ["--features", ",".join(features)] if features else []
    commands = {
        "metadata.log": [cargo, "metadata", "--locked", "--format-version=1", "--filter-platform", TARGET, *feature_args],
        "features.log": [cargo, "tree", "--locked", "--target", TARGET, "-p", "rc-engine", "-e", "features", *feature_args],
    }
    for name, argv in commands.items():
        if run_logged(argv, run / name, timeout=180):
            return [f"Engine dependency inventory failed: {name}"]
    # Inspect selected package features as well as the build's artifact graph.
    records = [json.loads(line) for line in (run / "metadata.log").read_text().splitlines() if line.startswith('{"packages":')]
    if len(records) != 1:
        return ["Cargo metadata did not report one dependency graph"]
    metadata = records[0]
    selected = next(node for node in metadata["resolve"]["nodes"] if node["id"].startswith("path+file:") and "rc-engine#" in node["id"])
    if "dev" in selected["features"]:
        return ["Engine metadata accidentally enables dev/dynamic linking"]
    if ("vertex-data-textures" in selected["features"]) != vertex_data_textures:
        return ["Engine metadata differs from the requested vertex-data renderer"]
    if ("native-math" in selected["features"]) != native_math:
        return ["Engine metadata differs from the requested float backend"]
    argv = [cargo, "build", "--release", "--locked", "--target", TARGET, "-p", "rc-engine", "--bin", "rerac", "--message-format=json", "--config", "profile.release.debug=1", *feature_args]
    optimization = {"lto": "default", "codegen_units": "default"}
    if thin_lto:
        argv.extend(["--config", 'profile.release.lto="thin"', "--config", "profile.release.codegen-units=1", "--config", "profile.release.opt-level=3"])
        env.update(CARGO_PROFILE_RELEASE_LTO="thin", CARGO_PROFILE_RELEASE_CODEGEN_UNITS="1", CARGO_PROFILE_RELEASE_OPT_LEVEL="3")
        optimization = {"lto": "thin", "codegen_units": 1, "opt_level": 3}
    variables = ["CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER", "CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_RUSTFLAGS", "CC_aarch64_unknown_linux_gnu", "CXX_aarch64_unknown_linux_gnu", "AR_aarch64_unknown_linux_gnu", "CFLAGS_aarch64_unknown_linux_gnu", "CXXFLAGS_aarch64_unknown_linux_gnu", "PKG_CONFIG_aarch64_unknown_linux_gnu", "PKG_CONFIG_SYSROOT_DIR_aarch64_unknown_linux_gnu"]
    variables += ["CARGO_PROFILE_RELEASE_LTO", "CARGO_PROFILE_RELEASE_CODEGEN_UNITS", "CARGO_PROFILE_RELEASE_OPT_LEVEL", "RERAC_BUILD_GLES_CALL_PROFILE"]
    optimization["pgo"] = pgo
    write_json(run / "build-command.json", {"argv": argv, "environment": {key: env.get(key) for key in variables}, "features": features, "optimization": optimization, "configuration": "Default engine graph plus explicitly requested features; no dev; release with separate line-table symbols"})
    if run_logged(argv, run / "build.log", timeout=7200, env=env):
        return ["ARM engine cross-build failed; inspect build.log"]
    binary = None
    for line in (run / "build.log").read_text(errors="replace").splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if record.get("reason") != "compiler-artifact":
            continue
        if record["target"]["name"] == "bevy_dylib" or (record["target"]["name"] == "rc-engine" and "dev" in record["features"]):
            return ["Build graph contains development dynamic linking"]
        if record["target"]["name"] == "rerac" and record.get("executable"):
            if "dev" in record["features"]:
                return ["Runtime artifact enables dev"]
            if ("vertex-data-textures" in record["features"]) != vertex_data_textures:
                return ["Runtime artifact differs from the requested vertex-data renderer"]
            if ("native-math" in record["features"]) != native_math:
                return ["Runtime artifact differs from the requested float backend"]
            binary = Path(record["executable"])
    if binary is None:
        return ["Build produced no rerac executable"]
    stage = run / "candidate"
    stage.mkdir()
    product = stage / "rerac.aarch64"
    shutil.copy2(binary, product)
    (run / "symbols").mkdir()
    symbols = run / "symbols/rerac.aarch64.debug"
    if run_logged(["aarch64-linux-gnu-objcopy", "--only-keep-debug", str(product), str(symbols)], run / "symbols.log", timeout=60):
        return ["Cannot preserve engine symbols"]
    # Keep full symbols in the host-only debug artifact above. Ordinary local
    # symbol/name tables are not loaded by the runtime and cost ~49 MB per image.
    if run_logged(["aarch64-linux-gnu-strip", "--strip-unneeded", str(product)], run / "strip.log", timeout=60):
        return ["Cannot split engine symbols"]
    shutil.copytree(REPO / "crates/rc-engine/assets", stage / "assets")
    copy_licenses(stage)
    ports = stage / "ports"
    ports.mkdir()
    for name in ("rerac_port.py", "README.md"):
        shutil.copy2(REPO / "packaging/portmaster" / name, ports / name)
    version = tomllib.loads((REPO / "Cargo.toml").read_text())["workspace"]["package"]["version"]
    files = {}
    for path in sorted(stage.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink in candidate: {path}")
        if path.is_file():
            files[str(path.relative_to(stage))] = {"sha256": sha256(path), "size": path.stat().st_size}
    from suite_report import FIXED_SUITE_CAPABILITY
    capabilities = ["global-egl-loader-v1", "normal-clock-performance-v1", FIXED_SUITE_CAPABILITY,
                    "fixed-ports-play-v1", ANDROMEDA_PORT_CAPABILITY, WATER_DISABLE_CAPABILITY]
    if vertex_data_textures:
        capabilities.append(PLANET_POLICY_CAPABILITY)
        capabilities.append('dense-dynamic-palette-v1')
        capabilities.append('dense-dynamic-palette-auto-v1')
        capabilities.append('dense-dynamic-palette-variable-v1')
        capabilities.append('dense-dynamic-palette-variable-auto-v1')
        capabilities.append('nebula-prop-simplify-v1')
    write_json(stage / "build-info.json", {"schema": 1, "kind": "handheld-engine-candidate", "target": TARGET, "cpu": "cortex-a53", "version": version, "features": features, "optimization": optimization, "capabilities": capabilities, "profile_id": profile["id"], "profile_sha256": sha256(run / "profile.json"), "source_sha256": sha256(run / "source.json"), "files": files, "symbols": {"path": str(symbols), "sha256": sha256(symbols)}, "status": "Build candidate only; ABI, graphics and complete package license closure require their own gates"})
    runtime = json.loads((REPO / profile["pins"]["runtime_rootfs"]["path"]).read_text())
    return audit(product, runtime, run / "elf-closure")


def validate_candidate(stage, profile, kinds=("handheld-engine-candidate",)):
    stage = Path(stage).resolve()
    info = json.loads((stage / "build-info.json").read_text())
    if info.get("kind") not in kinds or info.get("target") != TARGET or info.get("profile_id") != profile["id"]:
        raise ValueError("Not a matching handheld candidate kind/target/profile")
    paths = list(stage.rglob("*"))
    if any(path.is_symlink() for path in paths):
        raise ValueError("Candidate contains a symlink")
    actual = {str(path.relative_to(stage)) for path in paths if path.is_file() and path != stage / "build-info.json"}
    if actual != set(info["files"]):
        raise ValueError("Candidate file set differs from manifest")
    for name, record in info["files"].items():
        path = stage / name
        if Path(name).is_absolute() or ".." in Path(name).parts or path.is_symlink() or not path.resolve().is_relative_to(stage):
            raise ValueError(f"Unsafe candidate path: {name}")
        if sha256(path) != record["sha256"] or path.stat().st_size != record["size"]:
            raise ValueError(f"Candidate file changed: {name}")
    return info


def check_ports_preset(run, binary, manifest_sha256, *, texture_renderer):
    approved = {
        'RC_SETTINGS_FILE': '0', 'RC_SETTINGS_PAGE': '0', 'RC_WINDOW_SIZE': '640x480',
        'RC_ASPECT': '4:3', 'RC_FULLSCREEN': '1', 'RC_GFX_ANTI_ALIASING': 'off',
        'RC_GFX_DETAIL': 'far', 'RC_GFX_TEXTURES': 'smooth', 'RC_GFX_HUD': 'original',
        'RC_SHADOWS': '0', 'RC_AUDIO': '1', 'RC_HANDHELD_BRIGHTNESS': '2',
    }
    errors, results = [], {}
    for name, card in [('sd1', '/mnt/mmc/ports/rerac/memcard'), ('sd2', '/mnt/sdcard/rerac/port/memcard')]:
        scratch = run / ('scratch-ports-' + name)
        fixture = scratch / 'data'
        fixture.mkdir(parents=True)
        (fixture / 'toc.bin').write_text('Synthetic Ports startup fixture')
        write_json(fixture / 'extract-info.json', {'data_format': 1})
        env = target_environment()
        env.update(RC_SAVE_DIR=card, RC_SETTINGS_FILE='/tmp/settings.toml', RC_SETTINGS_PAGE='1',
                   RC_GFX_ANTI_ALIASING='original', RC_GFX_DETAIL='maximum', RC_AUDIO='0')
        log = run / ('ports-' + name + '.log')
        status = run_logged(a53_command(binary, scratch, ['--data-dir', '/tmp/data']), log, timeout=45, env=env)
        output = log.read_text()
        lines = [line.removeprefix('Ports play preset: ') for line in output.splitlines()
                 if line.startswith('Ports play preset: ')]
        actual = dict(part.split('=', 1) for part in lines[0].split(', ')) if len(lines) == 1 else {}
        passed = (status == 1 and 'Error: reading /tmp/data/levels/' in output
                  and all(actual.get(key) == value for key, value in approved.items())
                  and (not texture_renderer or 'compiled Ports profile' in output))
        results[name] = {'passed': passed, 'save_dir': card, 'log_sha256': sha256(log)}
        if not passed:
            errors.append(f'ARM {name.upper()} Ports startup did not enforce the approved preset')
    write_json(run / 'ports-preset.json', {'candidate_manifest_sha256': manifest_sha256, 'results': results})
    return errors


def abi(run, profile, stage, *, strip_unneeded=False):
    validate_lab(profile)
    info = validate_candidate(stage, profile)
    binary = Path(stage).resolve() / "rerac.aarch64"
    if strip_unneeded:
        original = binary
        original_sha = sha256(original)
        binary = run / 'rerac.stripped.aarch64'
        shutil.copy2(original, binary)
        if run_logged(['aarch64-linux-gnu-strip', '--strip-unneeded', str(binary)], run / 'strip.log', timeout=60):
            return ['Stripped-copy ABI preparation failed']
        if sha256(original) != original_sha:
            return ['Frozen ABI input changed']
        write_json(run / 'strip-comparison.json', {'source': str(original), 'original_sha256': original_sha,
                   'original_bytes': original.stat().st_size, 'stripped_sha256': sha256(binary),
                   'stripped_bytes': binary.stat().st_size,
                   'scope': 'Startup/ABI of an analysis copy; no new game build or deployment candidate'})
    runtime = json.loads((REPO / profile["pins"]["runtime_rootfs"]["path"]).read_text())
    errors = audit(binary, runtime, run / "elf-closure")
    if errors:
        return errors
    cases = [("version", ["--version-json"], 0, None), ("usage", ["--data-dir"], 2, "needs a folder"), ("missing", ["--data-dir", "/tmp/missing"], 3, "does not exist"), ("format", ["--data-dir", "/tmp/wrong-format"], 4, "data format 999")]
    results = []
    for name, arguments, expected, message in cases:
        scratch = run / ("scratch-" + name)
        scratch.mkdir()
        if name == "format":
            wrong = scratch / "wrong-format"
            wrong.mkdir()
            (wrong / "toc.bin").write_bytes(b"synthetic ABI fixture")
            write_json(wrong / "extract-info.json", {"data_format": 999})
        log = run / (name + ".log")
        argv = a53_command(binary, scratch, arguments)
        status = run_logged(argv, log, timeout=90, env=target_environment())
        text = log.read_text(errors="replace")
        passed = status == expected and (message is None or message in text)
        if name == "version":
            try:
                passed = passed and json.loads(text) == {"name": "rerac", "version": info["version"], "game": "rac1", "data_format": 1}
            except ValueError:
                passed = False
        results.append({"name": name, "argv": argv, "exit_code": status, "expected": expected, "passed": passed, "log_sha256": sha256(log)})
        if not passed:
            errors.append(f"ARM engine ABI case failed: {name}")
    manifest_sha256 = sha256(Path(stage) / 'build-info.json')
    if ANDROMEDA_PORT_CAPABILITY in info.get('capabilities', []):
        errors.extend(check_ports_preset(run, binary, manifest_sha256,
                                       texture_renderer='rc-engine/vertex-data-textures' in info['features']))
    write_json(run / "abi-results.json", {"candidate_manifest_sha256": manifest_sha256, "results": results, "errors": errors, "scope": "Target loader and actual engine startup/version/data error contracts; no renderer initialization"})
    return errors
