"""Entry point for HH-01. Tests are invoked only by cargo xtask test-handheld."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import shlex
import shutil
import subprocess
import sys
import unittest
import traceback

from common import PROFILE, REPO, new_run, require_container, run_logged, sha256, source_state, write_json
from contract import check_baseline, check_inventory, check_pins, load_profile
from tree import check_runtime_match, index_tree, verify_tree
from image import extract, partitions
from runtime import assemble_runtime
import cpu
import portable
import compare
import device as hardware_device
import build
import render
import deploy
import probe
import surface
import scope
import bridge
import vm
import seatd
import egl
import presentation
import native_software


def ssh_argv(host, known_hosts, command="timeout 90 python3 -B -", *, bulk=False):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.:-]{0,252}", host):
        raise ValueError("Use a hostname or IP address without SSH options, user or shell syntax")
    # TOFU on the first connection; subsequent connections require the enrolled key.
    strict = "yes" if known_hosts.exists() and known_hosts.stat().st_size else "accept-new"
    return [
        "sshpass", "-e", "ssh", "-F", "/dev/null", "-T", "-p", "22",
        *(["-C", "-o", "IPQoS=none"] if bulk else []),
        "-o", "PreferredAuthentications=password", "-o", "PubkeyAuthentication=no",
        "-o", "NumberOfPasswordPrompts=1", "-o", "ConnectTimeout=6", "-o", "ConnectionAttempts=3",
        # SD-card I/O and Wi-Fi share a small target: tolerate a brief link
        # stall while each workload retains its separate bounded deadline.
        "-o", "ServerAliveInterval=10", "-o", "ServerAliveCountMax=6",
        "-o", "StrictHostKeyChecking=" + strict, "-o", "UserKnownHostsFile=" + str(known_hosts),
        "-o", "GlobalKnownHostsFile=/dev/null", "-o", "UpdateHostKeys=no",
        "-o", "ControlMaster=no", "-o", "ControlPath=none", "-o", "LogLevel=VERBOSE",
        "root@" + host, command,
    ]


def inventory(args, profile, run):
    host = os.environ.get("RC_HANDHELD_HOST", "192.0.2.11")
    key_dir = REPO / "work/handheld/access"
    key_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    known_hosts = key_dir / (hashlib.sha256(host.encode()).hexdigest()[:24] + ".known_hosts")
    env = dict(os.environ)
    env["SSHPASS"] = env.pop("RC_HANDHELD_PASSWORD", "root")
    # Never log the password, the full environment or authentication output to stdout.
    with (Path(__file__).parent / "collect.py").open("rb") as source, (run / "ssh.log").open("xb") as log, (run / "inventory.json").open("xb") as output:
        process = subprocess.Popen(ssh_argv(host, known_hosts), stdin=source, stdout=output, stderr=log, env=env, start_new_session=True)
        try:
            status = process.wait(timeout=105)
        except BaseException:
            import signal
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            raise
    if status != 0:
        raise ValueError(f"SSH inventory exited {status}; inspect {run / 'ssh.log'}")
    if (run / "inventory.json").stat().st_size > 16 * 1024 * 1024:
        raise ValueError("Unexpectedly large device inventory")
    data = json.loads((run / "inventory.json").read_text())
    errors = check_inventory(profile, data)
    write_json(run / "inventory-check.json", {"errors": errors, "sha256": sha256(run / "inventory.json"), "known_hosts_sha256": sha256(known_hosts)})
    return errors


def fixtures(args, run):
    root = args.data_dir or os.environ.get("RC_EXTRACTED", "/game-data")
    if args.fixture_reference:
        reference = args.fixture_reference.resolve(strict=True)
        if (not reference.is_relative_to(REPO / 'work/handheld') or reference.is_symlink()
                or not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-(vertex-data-render|storage-render)-[a-f0-9]{12}', reference.name)
                or json.loads((reference / 'result.json').read_text()).get('passed') is not True):
            raise ValueError('Fixture provenance reuse requires a passing owned native render run')
        receipt = reference / 'fixtures.json'
        if receipt.is_symlink() or not receipt.is_file():
            raise ValueError('Missing prior full fixture inventory')
        previous = json.loads(receipt.read_text())
        kind = previous.get('kind')
        original = reference.name if kind == 'fixture-inventory' else previous.get('full_verification_run')
        if (kind not in ('fixture-inventory', 'fixture-metadata-reuse', 'fixture-provenance-reuse')
                or previous.get('errors') != [] or previous.get('levels') != list(range(19))
                or not isinstance(previous.get('files'), list)
                or not re.fullmatch(r'[a-f0-9]{64}', str(previous.get('table_sha256')))
                or not isinstance(original, str)):
            raise ValueError('Prior fixture provenance receipt is malformed or incomplete')
        result = {'schema': 1, 'kind': 'fixture-provenance-reuse', 'table_sha256': previous.get('table_sha256'),
                  'files': previous.get('files', []), 'levels': previous.get('levels'), 'errors': [],
                  'all_bytes_verified': False, 'data_rechecked': False, 'full_verification_run': original}
    else:
        result = {'schema': 1, 'kind': 'fixture-unchecked', 'levels': None, 'errors': [],
                  'all_bytes_verified': False, 'data_rechecked': False}
    write_json(run / "fixtures.json", result)
    errors = result["errors"][:]
    if result["levels"] is not None and result["levels"] != list(range(19)):
        errors.append(f"Required 19 levels, found {result['levels']}")
    return errors, Path(root).resolve()


def fetch_runtime(args, profile, run):
    pin = profile["pins"]["device_inventory"]
    inventory_path = REPO / pin["path"]
    if sha256(inventory_path) != pin["sha256"]:
        return ["Device inventory pin changed"]
    inventory = json.loads(inventory_path.read_text())
    host = os.environ.get("RC_HANDHELD_HOST", "192.0.2.11")
    known_hosts = REPO / "work/handheld/access" / (hashlib.sha256(host.encode()).hexdigest()[:24] + ".known_hosts")
    if not known_hosts.is_file() or known_hosts.stat().st_size == 0:
        return ["Enroll and verify the device key with inventory before fetching inputs"]
    names = {"version", "control.txt", "mod_muOS.txt", "libgl_muOS.txt", "weston_pkg_0.2.squashfs"}
    records = [record for record in inventory["files"] if record["path"].startswith("/mnt/mmc/MUOS/PortMaster/") and Path(record["path"]).name in names]
    if {Path(record["path"]).name for record in records} != names:
        return ["Pinned PortMaster input set is incomplete"]
    env = dict(os.environ)
    env["SSHPASS"] = env.pop("RC_HANDHELD_PASSWORD", "root")
    folder = run / "inputs"
    folder.mkdir()
    fetched = []
    for number, record in enumerate(records):
        output = folder / Path(record["path"]).name
        offset = 0
        if args.resume_from:
            previous = args.resume_from.resolve()
            if not previous.is_relative_to(REPO / "work/handheld"):
                raise ValueError("Resume source must be an existing handheld evidence run")
            partial = previous / "inputs" / output.name
            if partial.is_file() and not partial.is_symlink():
                offset = partial.stat().st_size
                if offset > record["size"]:
                    raise ValueError("Resume input is larger than its pinned size")
                shutil.copy2(partial, output)
                write_json(run / f"{number:02}-resume.json", {"source": str(partial), "sha256": sha256(partial), "bytes": offset})
        if offset == record["size"] and output.is_file() and sha256(output) == record["sha256"]:
            fetched.append({"device_path": record["path"], "local_path": str(output), "sha256": record["sha256"], "size": record["size"]})
            continue
        transfer = f"import shutil,sys; source=open({record['path']!r}, 'rb'); source.seek({offset}); shutil.copyfileobj(source,sys.stdout.buffer)"
        command = ssh_argv(host, known_hosts, "timeout 1200 python3 -B -c " + shlex.quote(transfer))
        with output.open("ab" if offset else "xb") as stdout, (run / f"{number:02}-ssh.log").open("xb") as stderr:
            child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
            try:
                status = child.wait(timeout=1215)
            except BaseException:
                from device_run import stop_group
                stop_group(child)
                raise
        if status or output.stat().st_size != record["size"] or sha256(output) != record["sha256"]:
            return [f"Runtime fetch failed or bytes changed: {record['path']}"]
        fetched.append({"device_path": record["path"], "local_path": str(output), "sha256": record["sha256"], "size": record["size"]})
    write_json(run / "fetched-inputs.json", {"schema": 1, "files": fetched, "inventory_sha256": pin["sha256"], "scope": "Read installed runtime inputs in place; no device writes"})
    return []


def baseline(args, run):
    errors, root = fixtures(args, run)
    if errors:
        return errors
    env = dict(os.environ, RC_EXTRACTED=str(root), RC_DATA_DIR=str(root), RC_SETTINGS_FILE="0", RC_SAVE_DIR="0", RC_CACHE="0", RC_AUDIO="0")
    argv = [os.environ.get("CARGO", "cargo"), "xtask", "test-job", "formats", "data", "video", "world", "ui"]
    write_json(run / "baseline-command.json", {
        "argv": argv,
        "environment": {key: env[key] for key in ["RC_EXTRACTED", "RC_DATA_DIR", "RC_SETTINGS_FILE", "RC_SAVE_DIR", "RC_CACHE", "RC_AUDIO"]},
        "scope": "Native fixture/portable behavior only; no renderer/device acceptance",
    })
    status = run_logged(argv, run / "native-tests.log", timeout=1800, env=env)
    errors = [] if status == 0 else [f"Native fixture baseline exited {status}"]
    # Both supported runners print counts; a zero exit without them is insufficient.
    text = (run / "native-tests.log").read_text(errors="replace")
    counts = [int(value) for value in re.findall(r"(\d+) passed", text)]
    if not counts or sum(counts) == 0:
        errors.append("Native runner reported no passing tests")
    write_json(run / "native-baseline.json", {
        "schema": 1, "kind": "native-baseline", "exit_code": status, "passed_counts": counts, "errors": errors,
        "artifacts": {name: sha256(run / name) for name in ["source.json", "profile.json", "fixtures.json", "native-tests.log"]},
    })
    return errors


def vertex_data_native(run):
    argv = [os.environ.get("CARGO", "cargo"), "test", "--workspace", "--locked", "--features", "rc-engine/dev,rc-engine/vertex-data-textures", "--bin", "rerac", "vertex_data::tests::", "--", "--test-threads=2", "--nocapture"]
    env = dict(os.environ, RC_SETTINGS_FILE="0", RC_SAVE_DIR="0", RC_CACHE="0", RC_AUDIO="0")
    write_json(run / "command.json", {"argv": argv, "scope": "Native raw packing/bounds and actual Naga GLES writer; no hardware, materials or presentation acceptance"})
    status = run_logged(argv, run / "vertex-data-tests.log", timeout=1800, env=env)
    text = (run / "vertex-data-tests.log").read_text(errors="replace")
    counts = re.search(r"test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored", text)
    expected = ["handheld_release_diagnostics_have_real_system_names", "oversized_data_fails_before_allocation",
                "raw_bits_survive_header_padding_and_row_boundaries", "integer_texture_reader_compiles_for_real_gles_320",
                "upload_pool_reuses_allocations_and_bounds_total_capacity",
                "actor_normal_uniform_preserves_source_bytes_and_render_only_usage",
                "sparse_row_spans_match_previous_exact_boundaries_and_fallbacks",
                "sparse_texture_rows_reconstruct_full_uploads_and_reject_unsafe_bases",
                "hinted_palette_snapshots_handle_skips_overlaps_and_replacement",
                "retired_palette_repairs_all_intervening_changes_and_keeps_clones_independent"]
    passed = (status == 0 and counts is not None and tuple(map(int, counts.groups())) == (len(expected), 0, 0)
              and all(f"test vertex_data::tests::{name} ... ok" in text for name in expected))
    write_json(run / "counts.json", {"exit_code": status, "counts": list(map(int, counts.groups())) if counts else None, "log_sha256": sha256(run / "vertex-data-tests.log")})
    if not passed:
        return ["Native integer vertex-data tests failed; inspect vertex-data-tests.log"]
    pipeline_argv = ["determinism::pipeline_tests::" if item == "vertex_data::tests::" else item for item in argv]
    write_json(run / "pipeline-command.json", {"argv": pipeline_argv, "scope": "Capture must exempt only the capability-disabled null sparse-updater placeholder"})
    status = run_logged(pipeline_argv, run / "pipeline-tests.log", timeout=180, env=env)
    text = (run / "pipeline-tests.log").read_text(errors="replace")
    expected = ["capture_exempts_only_the_disabled_null_sparse_updater", "platform_input_is_observed_before_filter_and_gameplay_samples_after_it"]
    return [] if status == 0 and "test result: ok. 2 passed; 0 failed; 0 ignored" in text and all(f"test determinism::pipeline_tests::{name} ... ok" in text for name in expected) else ["Native pipeline/input-order tests failed; inspect pipeline-tests.log"]


def prop_lod_native(run):
    root = os.environ.get('RC_EXTRACTED')
    if not root or not Path(root).is_dir():
        return ['Prop LOD fixture checks require RC_EXTRACTED pointing to the extracted game data']
    env = dict(os.environ, RC_SETTINGS_FILE='0', RC_SAVE_DIR='0', RC_CACHE='0', RC_AUDIO='0')
    base = [os.environ.get('CARGO', 'cargo'), 'test', '--workspace', '--locked', '--features',
            'rc-engine/dev,rc-engine/vertex-data-textures', '--bin', 'rerac']
    groups = [
        ('profile', 'handheld_profile::tests::', [
            'candidate_profile_is_complete_and_has_only_renderer_switches',
            'malformed_profiles_fail_before_app_initialization']),
        ('props', 'tie_render::baked::tests::', [
            'coarse_prop_lod_preserves_nonempty_fallbacks_and_never_increases_triangles',
            'coarse_prop_lod_reduces_real_veldin_geometry_without_empty_classes']),
        ('poses', 'moby_anim::tests::', [
            'parallel_pose_batches_preserve_serial_bytes_with_live_inputs_and_overlaps',
            'pose_serialization_preserves_every_float_word',
            'handheld_pose_cache_matches_uncached_frames_with_live_modifiers_snapshots_and_eviction',
            'rigid_mesh_pose_skip_restores_live_bones_without_hiding_or_freezing_animation']),
        ('sparse-palette', 'vertex_data::tests::sparse_texture_rows_', ['reconstruct_full_uploads_and_reject_unsafe_bases']),
        ('lod-key', 'world_lod_cache::tests::', ['exact_lod_cache_invalidates_every_input_and_resource_binding']),
        ('tie-cache', 'tie_lod::tests::cached_', ['tie_updates_match_fresh_buffers_visibility_and_rebinding']),
        ('terrain-cache', 'tfrag_lod::tests::cached_', ['terrain_updates_match_fresh_modes_and_light_tail']),
        ('graphics', 'graphics::tests::', ['presets_round_trip', 'keys_parse_back']),
        ('hud-cache', 'hud_render::retained::tests::', [
            'camera_reuse_reacts_to_same_frame_assets_targets_and_pipeline_readiness']),
        ('clock', 'performance::tests::', [
            'frame_percentiles_retain_stalls_and_handle_short_windows',
            'handheld_main_clock_preserves_fixed_ticks',
            'handheld_continuous_window_updates_preserve_clock_and_cover_both_focus_states']),
        ('index-storage', 'world_indices::tests::', [
            'selection_preserves_exact_stream_and_reuses_unchanged_storage',
            'cached_selection_invalidates_all_view_and_lod_inputs']),
    ]
    for label, prefix, expected in groups:
        argv = [*base, prefix, '--', '--test-threads=2', '--nocapture']
        write_json(run / (label + '-command.json'), {'argv': argv, 'fixture_root': root,
                   'scope': 'CPU profile parsing and real Veldin prop geometry; no GPU or fidelity/performance acceptance'})
        log = run / (label + '-tests.log')
        status = run_logged(argv, log, timeout=1800, env=env)
        text = log.read_text(errors='replace')
        counts = re.search(r'test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored', text)
        passed = (status == 0 and counts is not None and tuple(map(int, counts.groups())) == (len(expected), 0, 0)
                  and all(f'test {prefix}{name} ... ok' in text for name in expected)
                  and (label != 'props' or 'coarse prop fixture:' in text)
                  and (label != 'poses' or 'rigid pose fixture:' in text))
        write_json(run / (label + '-counts.json'), {'exit_code': status, 'passed': passed,
                   'counts': list(map(int, counts.groups())) if counts else None, 'log_sha256': sha256(log)})
        if not passed:
            return ['Prop LOD native checks failed; inspect ' + log.name]
    return []


def vertex_data_gpu(run):
    argv = [os.environ.get("CARGO", "cargo"), "test", "--workspace", "--locked", "--features", "rc-engine/dev,rc-engine/vertex-data-textures", "--bin", "rerac", "vertex_data::gpu_tests::", "--", "--ignored", "--test-threads=1", "--nocapture"]
    env = dict(os.environ, RC_SETTINGS_FILE="0", RC_SAVE_DIR="0", RC_CACHE="0", RC_AUDIO="0", MESA_GL_VERSION_OVERRIDE="3.2")
    env.pop("MESA_GLES_VERSION_OVERRIDE", None)
    env.setdefault("WGPU_GLES_SKIP_TRANSFER_RESETS", "1")
    if env["WGPU_GLES_SKIP_TRANSFER_RESETS"] not in {"0", "1"}:
        raise ValueError("Transfer-reset probe expects an explicit 0 or 1")
    write_json(run / "command.json", {"argv": argv, "diagnostic_environment": {key: env.get(key) for key in ["WGPU_GLES_FRAMEBUFFER_CACHE", "WGPU_GLES_SKIP_EMPTY", "WGPU_GLES_FRAMEBUFFER_REUSE", "WGPU_GLES_COMMAND_TIMINGS", "WGPU_GLES_SKIP_TRANSFER_RESETS"]}, "scope": "Actual native GLES integer vertex readback and bounded slab bookkeeping overflow/free/readback; no scene/presentation/Mali acceptance"})
    status = run_logged(argv, run / "gpu-tests.log", timeout=1800, env=env)
    text = (run / "gpu-tests.log").read_text(errors="replace")
    markers = ["OpenGL ES 3.2",
               "slab node capacity: overflow spill, three patterned GPU readbacks and full free passed",
               "actor normal uniform: all 256 packed pairs, both lanes and maximal-index zero bounds passed",
               "transfer reset boundary: dirty scissor, intervening uploads and mixed draw/readback preserve exact pixels",
               "retained HUD GPU: exact RGBA16Float preserve/update/clear across skipped renders and pipeline retry passed"]
    transfer_marker = 'GLES transfer-only command buffer: skipped graphics reset; draw and mixed buffers still reset'
    if env['WGPU_GLES_SKIP_TRANSFER_RESETS'] == '1':
        markers.append(transfer_marker)
    elif transfer_marker in text:
        return ['Disabled transfer-reset probe unexpectedly skipped graphics state']
    return [] if status == 0 and all(marker in text for marker in markers) else ["Native integer vertex/slab readback failed; inspect gpu-tests.log"]


def select_harness_tests(suite, filters):
    """Select the union of repeatable name filters, keeping discovery order."""
    if not filters:
        return suite
    if any(not value for value in filters):
        raise ValueError('Harness filters must not be empty')

    def selected(group):
        for test in group:
            if isinstance(test, unittest.TestSuite):
                yield from selected(test)
            elif any(value in test.id() for value in filters):
                yield test

    return unittest.TestSuite(selected(suite))


def main(argv=None, *, result_runs=None):
    def interrupted(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupted)
    command = sys.argv[1:] if argv is None else argv
    if command[:1] == ['suite-native']:
        from native_suite import main as run_native_suite
        return run_native_suite(command[1:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lane", choices='inventory fetch-runtime target fixtures baseline harness index image runtime cpu-probe cpu native-compare compare device-gles device-platform device-status device-inventory device-recover device-session device-app device-memory device-audio-route device-data device-data-stage device-game build abi vertex-data-native prop-lod-native vertex-data-gpu vertex-data-render storage-render render-compare deploy deploy-stage delta-verify build-probe probe-abi device-vertex-data surface-native build-surface surface-abi bridge-scope bridge-abi bridge-start vm-prepare bridge-vm build-seatd egl-native egl-fault build-egl egl-abi build-bridge-runtime device-egl device-surface verify-runtime native-software-prepare suite-native'.split())
    parser.add_argument('--harness-filter', action='append', help='harness only: run tests whose names contain any supplied filter; repeatable')
    parser.add_argument('--runtime-candidate', type=Path, help='bridge-vm/device-egl/device-surface/device-game: frozen shared runtime from build-bridge-runtime; cannot combine with --seatd-candidate')
    parser.add_argument('--data-reference', type=Path, help='device-game: successful complete device-data publication run')
    parser.add_argument('--vm-inputs', type=Path, help='Preserved vm-prepare run for bridge-vm')
    parser.add_argument('--seatd-candidate', type=Path, help='Private upstream daemon from build-seatd; bridge-vm/build-bridge-runtime')
    parser.add_argument('--runtime-image', action='store_true', help='bridge-vm: exercise the kernel squashfs mount and owned loop cleanup')
    parser.add_argument('--foreground', action='store_true', help='bridge-vm: exercise the pinned muOS module and foreground ownership/recovery on guest OS fixtures')
    parser.add_argument('--crusty-loader', action='store_true', help='bridge-vm: verify actual ARM Crusty EGL interposition and SDL/Mali symbol loading without initializing a GPU')
    parser.add_argument('--vfat', action='store_true', help='bridge-vm: use a new disposable FAT virtual SD2 disk for ordinary runtime files and evidence')
    parser.add_argument('--memory-scope', action='store_true', help='bridge-vm: exercise real cgroup-v1 allocation, OOM and controller-death cleanup in both namespace routes')
    parser.add_argument('--staged-archive-run', help='deploy/device-data: decode a complete archive from its exact owned staging run; verify manifest, size and stream hash before publication')
    parser.add_argument('--software-candidate', type=Path, help='bridge-vm: exact EGL/surface/vertex-word probe or game candidate with a separate pinned SDK Mesa/LLVM overlay; never device or production graphics')
    parser.add_argument('--software-diagnostic-memory-mib', type=int, choices=[2048], help='Game software lane only: larger-memory graphics diagnostic; ineligible for the 1 GiB feasibility gate')
    parser.add_argument('--software-malloc-arena-max', type=int, choices=[2], help='Game software lane only: explicitly diagnose glibc arena retention with two arenas; RAM/content contract unchanged')
    parser.add_argument("--profile", type=Path, default=PROFILE)
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--kind", choices=["runtime-rootfs", "development-sysroot"])
    parser.add_argument("--origin")
    parser.add_argument("--version")
    parser.add_argument("--image", type=Path)
    parser.add_argument("--partition", type=int)
    parser.add_argument("--inventory", type=Path)
    parser.add_argument("--base-index", type=Path)
    parser.add_argument("--only-bin", choices=["rc_formats", "rc_game", "rc_data", "rc_video", "formats", "data", "movies", "ui", "world", "hero"])
    parser.add_argument("--reference", type=Path)
    parser.add_argument('--recovery-action', choices=['quit-ack', 'reboot'], help='device-recover only: guarded absent-menu recovery; requires a device-status reference')
    parser.add_argument("--arm-run", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--resume-from", type=Path)
    parser.add_argument('--delta-from', type=Path, help='deploy/deploy-stage: transfer changed files or zstd patches against this exact frozen base candidate')
    parser.add_argument('--strip-unneeded', action='store_true', help='abi only: verify startup of a stripped analysis copy while preserving the frozen candidate')
    parser.add_argument("--level", type=int, choices=range(19), default=1)
    parser.add_argument('--performance-seconds', type=int, choices=range(10, 1801), help='device-game: normal-clock timed benchmark after pipeline readiness and warmup')
    parser.add_argument('--cpu-diagnostics', action='store_true', help='Game performance only: record CPU systems/stages and detailed GL commands; instrumented timings are diagnostic')
    parser.add_argument('--whole-system-timings', action='store_true', help='Native timed render only: opt in to expensive whole-system trace for coverage checks')
    parser.add_argument('--repeat', type=int, choices=range(1, 11), default=1, help='Performance only: sequential repeats of an explicit frozen candidate, with variability summary')
    parser.add_argument('--exploratory-session', help='device-session/device-game: reuse prior dataset provenance without rechecking game data')
    parser.add_argument('--fixture-reference', type=Path, help='Native render: reuse prior fixture provenance without rechecking game data')
    parser.add_argument('--disable-moby-metal', action='store_true', help='Native render diagnostic: omit moby shine pass')
    parser.add_argument('--disable-water', action='store_true', help='Game performance diagnostic: omit water and associated field effects')
    parser.add_argument('--render-height', type=int, choices=[480,416,360,300,240,192,160], default=480, help='Native capture or performance: internal height; display remains 640x480')
    parser.add_argument('--disable-aa', action='store_true', help='Native capture or performance: disable original antialiasing copies')
    parser.add_argument('--disable-shadows', action='store_true', help='Native capture or performance: omit moby shadows, an explicit visual tradeoff')
    parser.add_argument('--threads', type=int, choices=range(5), default=0, help='Native capture or performance: task-pool count, zero keeps Bevy default')
    parser.add_argument("--vertex-data-textures", action="store_true", help="Build the optional zero-vertex-SSBO renderer (build lane only)")
    parser.add_argument("--thin-lto", action="store_true", help="Build lane only: explicit Thin LTO and one code-generation unit; recorded in candidate provenance")
    parser.add_argument("--native-math", action="store_true", help="Build lane only: use experimental native floating-point arithmetic")
    parser.add_argument("--pgo-profile", type=Path, help="Build lane only: require and use this explicit PGO profile")
    parser.add_argument("--hud-demo", action="store_true", help="Native HUD-only visual QA: draw the deterministic demo with live game logic disabled")
    parser.add_argument('--hud-text-demo', action='store_true', help='Native --hud-demo only: fixed regular-font text for resolution/readability checks')
    parser.add_argument("--capture-frame", type=int, choices=range(1, 3001), default=180, help="Native visual QA: requested deterministic frame")
    parser.add_argument("--gfx-detail", choices=["original", "far", "farther", "maximum", "reduced", "minimal"], help="Native visual QA only: explicit drawing-detail override, recorded in the capture environment")
    parser.add_argument("--transfer-resets", choices=["reset", "skip"], help="Native GLES QA only: explicitly control resets before transfer-only command buffers")
    parser.add_argument("--window-updates", choices=["default", "continuous"], help="Native QA only: compare default and continuous focus-independent updates")
    parser.add_argument("--world-lods", choices=["fresh", "cached"], help="Native QA only: compare exact fresh and cached CPU world LOD decisions")
    parser.add_argument("--baked-terrain-lod", type=int, choices=[0, 1], help="Native QA only: override the baked terrain fixed strip-list detail")
    parser.add_argument("--palette-updates", choices=["full", "sparse"], help="Native QA only: compare full and exact sparse bone-palette texture updates")
    parser.add_argument("--pose-executor", choices=["serial", "parallel"], help="Native QA only: explicitly compare serial and scoped-worker pose math; use a late capture to exercise active actors")
    parser.add_argument("--no-sway", action="store_true", help="Native render diagnosis only: disable wind sway; never ordinary acceptance")
    parser.add_argument("--keep-storage", action="store_true", help="Native render diagnosis only: retain actual adapter storage limits to isolate Bevy mesh-path changes")
    parser.add_argument("--omit", choices=["shrubs", "ties", "billboards"], help="Native render diagnosis only: omit this material family")
    parser.add_argument("--legacy-alpha", action="store_true", help="Native diagnosis only: existing RC_GS_ALPHA=0 mapping, without depth-writing alpha-mask bins")
    parser.add_argument("--stable-mask", action=argparse.BooleanOptionalAction, default=None, help="Order alpha-mask bins by scene entity (default); --no-stable-mask restores resource-ID order for diagnosis")
    parser.add_argument("--trace-mask", action="store_true", help="Native diagnosis: record frame-180 alpha-mask bins and instance order")
    parser.add_argument('--sync-pipelines', action='store_true', help='Native render diagnosis: request synchronous compilation; ordinary validation stays asynchronous')
    parser.add_argument('--profile-allocations', action='store_true', help='Native render diagnosis: launch this owned candidate under heaptrack and retain peak-allocation stacks')
    parser.add_argument('--default-slab-nodes', action='store_true', help='Native render diagnosis: restore upstream slab bookkeeping capacity to compare GPU buffer allocation')
    parser.add_argument("--software", action="store_true", help="Native graphics lanes: require the actual llvmpipe software GLES adapter")
    parser.add_argument('--software-runtime', type=Path, help='Native game --software control: frozen version-matched Mesa prefix from native-software-prepare')
    parser.add_argument("--x11", action="store_true", help="surface-native: explicitly exercise winit X11 under an owned Xwayland server")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--diagnostic-readonly", action="store_true")
    modes.add_argument("--vertex-textures", action="store_true")
    args = parser.parse_args(argv)
    if args.harness_filter and args.lane != 'harness':
        parser.error('--harness-filter is available only for harness')
    if args.strip_unneeded and args.lane != 'abi':
        parser.error('--strip-unneeded is only for abi')
    if args.hud_text_demo and (not args.hud_demo or args.performance_seconds is not None or args.lane not in ('vertex-data-render', 'storage-render')):
        parser.error('--hud-text-demo requires a native deterministic --hud-demo capture')
    if args.repeat > 1 and (args.performance_seconds is None or args.candidate is None or args.lane not in ('device-game', 'vertex-data-render', 'storage-render')):
        parser.error('--repeat requires a frozen candidate and game performance mode')
    if args.recovery_action and (args.lane != 'device-recover' or not args.reference):
        parser.error('--recovery-action requires device-recover and --reference STATUS_RUN')
    if args.delta_from and args.lane not in ('deploy', 'deploy-stage', 'delta-verify'):
        parser.error('--delta-from is only for deploy, deploy-stage or delta-verify')
    if args.lane == 'delta-verify' and not args.delta_from:
        parser.error('delta-verify requires --delta-from')
    if args.exploratory_session and (args.lane not in ('device-game', 'device-session') or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,63}', args.exploratory_session)):
        parser.error('--exploratory-session needs a bounded session name and device-session or device-game')
    if args.fixture_reference and args.lane not in ('vertex-data-render', 'storage-render'):
        parser.error('--fixture-reference is only for native render lanes')
    if args.disable_moby_metal and args.lane not in ('vertex-data-render', 'storage-render'):
        parser.error('Metal diagnostic is only for native render lanes')
    if args.disable_water and (args.lane not in ('vertex-data-render', 'storage-render', 'device-game')
                               or args.lane == 'device-game' and args.performance_seconds is None):
        parser.error('--disable-water requires native render or physical game performance mode')
    if args.lane in ('vertex-data-render', 'storage-render') and not args.fixture_reference:
        parser.error('Native render requires --fixture-reference; repeat full fixture hashing is disabled')
    if args.performance_seconds is not None and args.lane not in ('device-game', 'vertex-data-render', 'storage-render'):
        parser.error('--performance-seconds is only for game device/native render lanes')
    if args.cpu_diagnostics and (args.performance_seconds is None or args.lane not in ('vertex-data-render', 'storage-render', 'device-game')):
        parser.error('--cpu-diagnostics requires game performance mode')
    if args.whole_system_timings and (args.performance_seconds is None or args.lane not in ('vertex-data-render', 'storage-render')):
        parser.error('--whole-system-timings requires timed native render')
    if args.performance_seconds is not None and args.lane in ('vertex-data-render', 'storage-render') and (args.hud_demo or args.capture_frame != 180 or args.profile_allocations):
        parser.error('Native performance cannot combine deterministic captures or allocation instrumentation')
    quality = {'height':args.render_height, 'aa':'off' if args.disable_aa else 'original', 'shadows':not args.disable_shadows, 'threads':args.threads}
    quality_override = args.render_height != 480 or args.disable_aa or args.disable_shadows or args.threads != 0
    if args.performance_seconds is None and quality_override and args.lane not in ('vertex-data-render', 'storage-render'):
        parser.error('Quality/thread overrides require a native capture or --performance-seconds')
    if args.data_reference and args.lane not in ('device-game', 'device-session'):
        parser.error('--data-reference is only for device-game/device-session')
    if args.staged_archive_run and args.lane not in ('device-data', 'deploy'):
        parser.error('--staged-archive-run is only for device-data or deploy')
    if args.foreground and args.lane != 'bridge-vm':
        parser.error('--foreground is only for bridge-vm')
    if args.crusty_loader and args.lane != 'bridge-vm':
        parser.error('--crusty-loader is only for bridge-vm')
    if args.vfat and args.lane != 'bridge-vm':
        parser.error('--vfat is only for bridge-vm')
    if args.memory_scope and (args.lane != 'bridge-vm' or args.runtime_candidate or args.software_candidate):
        parser.error('--memory-scope requires the current-source bridge-vm lane, without frozen runtime/software candidates')
    if args.software_candidate and (args.lane != 'bridge-vm' or args.runtime_candidate or args.runtime_image or args.foreground or args.crusty_loader):
        parser.error('--software-candidate is only for bridge-vm, without production runtime/foreground/Crusty cases')
    if args.software_candidate and not args.seatd_candidate:
        parser.error('--software-candidate requires the verified private --seatd-candidate')
    if args.software_diagnostic_memory_mib and (args.lane != 'bridge-vm' or not args.software_candidate):
        parser.error('--software-diagnostic-memory-mib requires a bridge-vm software game candidate')
    if args.software_malloc_arena_max and (args.lane != 'bridge-vm' or not args.software_candidate):
        parser.error('--software-malloc-arena-max requires a bridge-vm software game candidate')
    if args.runtime_image and args.lane != 'bridge-vm':
        parser.error('--runtime-image is only for bridge-vm')
    if args.seatd_candidate and args.lane not in ('bridge-vm', 'build-bridge-runtime'):
        parser.error('--seatd-candidate is only for bridge-vm/build-bridge-runtime')
    if args.runtime_candidate and (args.lane not in ('bridge-vm', 'device-egl', 'device-surface', 'device-game') or args.seatd_candidate):
        parser.error('--runtime-candidate is only for bridge-vm/device-egl/device-surface/device-game, without --seatd-candidate')
    if args.vm_inputs and args.lane != 'bridge-vm':
        parser.error('--vm-inputs is only for bridge-vm')
    if args.software and args.lane not in ('surface-native', 'egl-native', 'egl-fault', 'vertex-data-render', 'storage-render'):
        parser.error('--software is only for native graphics lanes')
    if args.software_runtime and (not args.software or args.lane not in ('vertex-data-render', 'storage-render')):
        parser.error('--software-runtime requires a native game --software control')
    if (args.sync_pipelines or args.profile_allocations or args.default_slab_nodes) and args.lane not in ('vertex-data-render', 'storage-render'):
        parser.error('Compilation/allocation diagnosis is only for native render lanes')
    if args.x11 and args.lane != 'surface-native':
        parser.error('--x11 is only for surface-native')
    if (args.diagnostic_readonly or args.vertex_textures) and args.lane != "device-gles":
        parser.error("GLES probe modes are only for device-gles")
    if args.vertex_data_textures and args.lane != "build":
        parser.error("--vertex-data-textures is only for build")
    if args.thin_lto and args.lane != "build":
        parser.error("--thin-lto is only for build")
    if args.native_math and args.lane != "build":
        parser.error("--native-math is only for build")
    if args.pgo_profile and args.lane != "build":
        parser.error("--pgo-profile is only for build")
    if (args.window_updates or args.world_lods or args.baked_terrain_lod is not None or args.palette_updates or args.pose_executor or args.transfer_resets or args.gfx_detail or args.hud_demo or args.capture_frame != 180 or args.no_sway or args.keep_storage or args.omit or args.legacy_alpha or args.stable_mask is not None or args.trace_mask) and args.lane not in ("vertex-data-render", "storage-render"):
        parser.error("--no-sway/--keep-storage/--omit are only for native renderer diagnosis")
    if args.lane not in ("inventory", "fetch-runtime"):
        require_container()
    if args.repeat > 1:
        import benchmark_series
        series = new_run('benchmark-series')
        write_json(series / 'source.json', source_state())
        write_json(series / 'profile.json', load_profile(args.profile))
        print('handheld benchmark-series: ' + str(series), flush=True)
        return benchmark_series.execute(series, sys.argv[1:] if argv is None else argv, args.repeat,
                                        lambda arguments, outputs: main(arguments, result_runs=outputs))
    run = new_run(args.lane)
    if result_runs is not None:
        result_runs.append(run)
    print(f"handheld {args.lane}: {run}", flush=True)
    errors = []
    try:
        profile = load_profile(args.profile)
        write_json(run / "source.json", source_state())
        write_json(run / "profile.json", profile)
        write_json(run / "request.json", {"argv": sys.argv[1:] if argv is None else argv})
        if args.lane == "inventory":
            errors = inventory(args, profile, run)
        elif args.lane == "fetch-runtime":
            errors = fetch_runtime(args, profile, run)
        elif args.lane == "target":
            errors = check_pins(profile, REPO)
            if not errors:
                pin = profile["pins"]["device_inventory"]
                device = json.loads((REPO / pin["path"]).read_text())
                errors = check_inventory(profile, device)
                for name in ["runtime_rootfs", "development_sysroot"]:
                    index = json.loads((REPO / profile["pins"][name]["path"]).read_text())
                    errors.extend(verify_tree(index))
                    if name == "runtime_rootfs" and not errors:
                        errors.extend(check_runtime_match(index, device))
                baseline_pin = profile["pins"]["native_baseline"]
                baseline_path = REPO / baseline_pin["path"]
                reference = json.loads(baseline_path.read_text())
                errors.extend(check_baseline(reference, baseline_path.parent))
        elif args.lane == "fixtures":
            errors, _ = fixtures(args, run)
        elif args.lane == 'device-status':
            errors = hardware_device.status(run, profile, ssh_argv)
        elif args.lane == 'device-inventory':
            if not args.reference:
                raise ValueError('device-inventory requires --reference FINISHED_GAME_RUN')
            import storage_inventory
            errors = storage_inventory.collect(run, profile, args.reference, ssh_argv)
        elif args.lane == 'device-session':
            if not args.data_reference or not args.exploratory_session or not args.reference:
                raise ValueError('device-session requires --data-reference, --exploratory-session and --reference VERIFIED_GAME_RUN')
            import game_device
            errors = game_device.session(run, profile, args.data_reference, args.exploratory_session, ssh_argv,
                                         seed_reference=args.reference)
        elif args.lane == 'device-recover':
            if not args.recovery_action or not args.reference:
                raise ValueError('device-recover requires --reference STATUS_RUN and --recovery-action')
            errors = hardware_device.recover_menu(run, profile, args.reference, ssh_argv, action=args.recovery_action)
        elif args.lane == 'device-app':
            import muos_app
            errors = muos_app.device(run, profile, ssh_argv)
        elif args.lane == 'device-memory':
            if not args.reference:
                raise ValueError('device-memory requires --reference PASSING_MEMORY_ARM_VM_RUN')
            import memory_device
            errors = memory_device.device(run, profile, args.reference, ssh_argv)
        elif args.lane in ('device-data', 'device-data-stage'):
            import fixture_device
            errors = fixture_device.deploy(run, profile, args.data_dir or Path('/game-data'), ssh_argv, resume_from=args.resume_from, stage_only=args.lane == 'device-data-stage', staged_archive_run=args.staged_archive_run)
        elif args.lane == "baseline":
            errors = baseline(args, run)
        elif args.lane == "vertex-data-native":
            errors = vertex_data_native(run)
        elif args.lane == "prop-lod-native":
            errors = prop_lod_native(run)
        elif args.lane == "vertex-data-gpu":
            errors = vertex_data_gpu(run)
        elif args.lane == "surface-native":
            errors = surface.native(run, software=args.software, x11=args.x11)
        elif args.lane in ('egl-native', 'egl-fault'):
            errors = egl.native(run, software=args.software, fault=args.lane == 'egl-fault')
        elif args.lane == 'build-egl':
            errors = egl.build(run, profile)
        elif args.lane == 'egl-abi':
            if not args.candidate:
                raise ValueError('egl-abi requires --candidate DIR from build-egl')
            errors = egl.abi(run, profile, args.candidate)
        elif args.lane == 'device-egl':
            if not args.candidate or not args.runtime_candidate:
                raise ValueError('device-egl requires --candidate EGL_DIR and --runtime-candidate RUNTIME_DIR')
            errors = presentation.device_egl(run, profile, args.candidate, args.runtime_candidate, ssh_argv)
        elif args.lane == 'device-surface':
            if not args.candidate or not args.runtime_candidate:
                raise ValueError('device-surface requires --candidate SURFACE_DIR and --runtime-candidate RUNTIME_DIR')
            errors = presentation.device_surface(run, profile, args.candidate, args.runtime_candidate, ssh_argv)
        elif args.lane == 'device-game':
            if not all([args.candidate, args.runtime_candidate, args.reference, args.data_reference]):
                raise ValueError('device-game requires --candidate ENGINE_DIR --runtime-candidate RUNTIME_DIR --reference PASSING_RUNTIME_VM_RUN --data-reference PUBLISHED_DATA_RUN')
            if not args.exploratory_session:
                raise ValueError('device-game requires --exploratory-session; repeat full dataset hashing is disabled')
            import game_device
            performance = None if args.performance_seconds is None else {'seconds':args.performance_seconds,'height':args.render_height,'aa':'off' if args.disable_aa else 'original','shadows':not args.disable_shadows,'threads':args.threads}
            if performance is not None and args.cpu_diagnostics:
                performance['cpu_diagnostics'] = True
            if performance is not None and args.disable_water:
                performance['disable_water'] = True
            errors = game_device.device(run, profile, args.candidate, args.runtime_candidate, args.reference, args.data_reference, ssh_argv, level=args.level, performance=performance, exploratory_session=args.exploratory_session)
        elif args.lane == 'device-audio-route':
            import audio_route
            errors = audio_route.device(run, profile, ssh_argv)
        elif args.lane == "bridge-scope":
            errors = scope.lab(run)
        elif args.lane == "bridge-abi":
            if args.root is None:
                raise ValueError('bridge-abi requires --root FETCH_RUNTIME_RUN')
            errors = bridge.abi(run, profile, args.root)
        elif args.lane == "bridge-start":
            if args.root is None:
                raise ValueError('bridge-start requires --root FETCH_RUNTIME_RUN')
            errors = bridge.start(run, profile, args.root)
        elif args.lane == 'vm-prepare':
            errors = vm.prepare(run, profile, args.reference)
        elif args.lane == 'bridge-vm':
            if not args.root or not args.vm_inputs:
                raise ValueError('bridge-vm requires --root FETCH_RUNTIME_RUN and --vm-inputs VM_PREPARE_RUN')
            errors = vm.bridge(run, profile, args.root, args.vm_inputs, args.seatd_candidate, args.runtime_image, args.foreground, args.crusty_loader, args.vfat, args.runtime_candidate, args.software_candidate, args.level, args.data_dir or Path('/game-data'), args.software_diagnostic_memory_mib, software_malloc_arena_max=args.software_malloc_arena_max, memory_scope=args.memory_scope)
        elif args.lane == 'build-seatd':
            errors = seatd.build(run, profile)
        elif args.lane == 'build-bridge-runtime':
            if not args.seatd_candidate:
                raise ValueError('build-bridge-runtime requires --seatd-candidate DIR')
            errors = presentation.build(run, profile, args.seatd_candidate)
        elif args.lane == 'verify-runtime':
            if not args.reference:
                raise ValueError('verify-runtime requires --reference FROZEN_ARM_VM_RUN')
            errors = presentation.verify_runtime(run, profile, args.reference)
        elif args.lane == "build-surface":
            errors = surface.build(run, profile)
        elif args.lane == "surface-abi":
            if not args.candidate:
                raise ValueError("surface-abi requires --candidate DIR from build-surface")
            errors = surface.abi(run, profile, args.candidate)
        elif args.lane in ("vertex-data-render", "storage-render"):
            errors, root = fixtures(args, run)
            if not errors:
                errors = render.native(run, root, args.level,
                    vertex_data_textures=args.lane == "vertex-data-render",
                    no_sway=args.no_sway, keep_storage=args.keep_storage, omit=args.omit,
                    candidate=args.candidate, legacy_alpha=args.legacy_alpha,
                    stable_mask=args.stable_mask is not False, trace_mask=args.trace_mask,
                    sync_pipelines=args.sync_pipelines, profile_allocations=args.profile_allocations,
                    default_slab_nodes=args.default_slab_nodes, software=args.software,
                    software_runtime=args.software_runtime, hud_demo=args.hud_demo,
                    hud_text_demo=args.hud_text_demo,
                    capture_frame=args.capture_frame, gfx_detail=args.gfx_detail,
                    transfer_resets=args.transfer_resets, pose_executor=args.pose_executor, palette_updates=args.palette_updates, world_lods=args.world_lods, window_updates=args.window_updates, baked_terrain_lod=args.baked_terrain_lod,
                    performance=None if args.performance_seconds is None else {'seconds':args.performance_seconds, **quality}, cpu_diagnostics=args.cpu_diagnostics, whole_system_timings=args.whole_system_timings,
                    quality=quality if args.performance_seconds is None and quality_override else None,
                    disable_moby_metal=args.disable_moby_metal, disable_water=args.disable_water)
        elif args.lane == "render-compare":
            if not args.reference or not args.candidate:
                raise ValueError("render-compare requires --reference STORAGE_RUN and --candidate TEXTURE_RUN")
            errors = render.compare(run, args.reference, args.candidate)
        elif args.lane == "cpu-probe":
            errors = cpu.probe(run, profile)
        elif args.lane == 'native-software-prepare':
            errors = native_software.prepare(run, profile)
        elif args.lane == "cpu":
            errors, _ = fixtures(args, run)
            if not errors:
                errors = portable.run_tests(run, profile, args.only_bin)
        elif args.lane == "device-gles":
            errors = hardware_device.gles(run, profile, ssh_argv, args.diagnostic_readonly, args.vertex_textures)
        elif args.lane == "device-platform":
            errors = hardware_device.platform(run, profile, ssh_argv)
        elif args.lane == "build":
            errors = build.build(run, profile, args.vertex_data_textures, args.thin_lto, args.pgo_profile,
                                 native_math=args.native_math)
        elif args.lane == "build-probe":
            errors = probe.build(run, profile)
        elif args.lane == "probe-abi":
            if not args.candidate:
                raise ValueError("probe-abi requires --candidate DIR")
            errors = probe.abi(run, profile, args.candidate)
        elif args.lane == "device-vertex-data":
            if not args.candidate:
                raise ValueError("device-vertex-data requires --candidate DIR from build-probe")
            errors = probe.device(run, profile, args.candidate, ssh_argv)
        elif args.lane == "abi":
            if not args.candidate:
                raise ValueError("abi requires --candidate DIR")
            errors = build.abi(run, profile, args.candidate, strip_unneeded=args.strip_unneeded)
        elif args.lane in ("deploy", "deploy-stage", 'delta-verify'):
            if not args.candidate:
                raise ValueError("deploy requires --candidate DIR")
            errors = deploy.candidate(run, profile, args.candidate, ssh_argv, stage_only=args.lane == 'deploy-stage', resume_from=args.resume_from, staged_archive_run=args.staged_archive_run, delta_from=args.delta_from, verify_only=args.lane == 'delta-verify')
        elif args.lane == "native-compare":
            errors, root = fixtures(args, run)
            if not errors:
                errors = compare.native_reference(run, root)
        elif args.lane == "compare":
            if not args.reference or not args.arm_run:
                raise ValueError("compare requires --reference and --arm-run")
            errors = compare.compare_reference(args.reference, args.arm_run, run)
        elif args.lane == "index":
            if not all([args.root, args.kind, args.origin, args.version]):
                raise ValueError("index requires --root, --kind, --origin and --version")
            index = index_tree(args.root, args.kind, args.origin, args.version)
            write_json(run / "tree-index.json", index)
            if args.inventory:
                device = json.loads(args.inventory.read_text())
                errors = check_inventory(profile, device) + check_runtime_match(index, device)
                write_json(run / "runtime-comparison.json", {"errors": errors, "inventory_sha256": sha256(args.inventory)})
        elif args.lane == "image":
            if args.image is None:
                raise ValueError("image requires --image; optionally --partition NUMBER to extract")
            result = {"schema": 1, "image": str(args.image), "sha256": sha256(args.image), "partitions": partitions(args.image)}
            write_json(run / "image.json", result)
            if args.partition is not None:
                write_json(run / "extraction.json", extract(args.image, args.partition, run))
        elif args.lane == "runtime":
            if not args.base_index or not args.inventory:
                raise ValueError("runtime requires --base-index and --inventory")
            device = json.loads(args.inventory.read_text())
            errors = check_inventory(profile, device)
            if not errors:
                assemble_runtime(json.loads(args.base_index.read_text()), device, run)
                write_json(run / "runtime-inputs.json", {"base_index_sha256": sha256(args.base_index), "inventory_sha256": sha256(args.inventory)})
        else:
            suite = unittest.defaultTestLoader.discover(str(REPO / "tools/handheld/tests"))
            suite = select_harness_tests(suite, args.harness_filter)
            with (run / "harness.log").open("x") as log:
                result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
            if not result.wasSuccessful() or result.testsRun == 0:
                errors.append(f"Harness: {result.testsRun} tests, {len(result.failures)} failures, {len(result.errors)} errors")
            write_json(run / "harness-counts.json", {"tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors)})
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        errors.append(str(error))
    except KeyboardInterrupt:
        errors.append("Interrupted; active run-owned child process group was stopped")
    except Exception as error:
        with (run / "traceback.log").open("x") as log:
            traceback.print_exc(file=log)
        errors.append(f"{type(error).__name__}: {error}; inspect traceback.log")
    write_json(run / "result.json", {"schema": 1, "lane": args.lane, "passed": not errors, "errors": errors})
    for error in errors:
        print("error: " + error, file=sys.stderr)
    print(f"{'FAIL' if errors else 'PASS'}: {run / 'result.json'}")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
