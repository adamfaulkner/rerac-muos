"""Fresh native hero reference and strict cross-architecture digest comparison."""

import json
import os
from pathlib import Path

from common import run_logged, sha256, write_json


def native_reference(run, root):
    digest = run / "hero-digest.txt"
    env = dict(os.environ, RC_EXTRACTED=str(root), RC_DATA_DIR=str(root), RC_SETTINGS_FILE="0", RC_SAVE_DIR="0", RC_CACHE="0", RC_AUDIO="0", RC_HERO_DIGEST=str(digest), RC_HERO_DIGEST_NO_IDLE="1")
    argv = [os.environ.get("CARGO", "cargo"), "xtask", "test-job", "--test", "hero", "--filter", "hero_novalis::novalis_hero_digest", "--exact", "--nocapture"]
    write_json(run / "reference-command.json", {"argv": argv, "audio": 0, "no_idle": 1, "scope": "Three deterministic hero scenarios, 2800 ticks; not movement correctness against PCSX2"})
    status = run_logged(argv, run / "native-hero.log", timeout=600, env=env)
    if status or not digest.is_file() or len(digest.read_text().splitlines()) != 2800:
        return [f"Native hero reference failed ({status})"]
    write_json(run / "hero-reference.json", {"schema": 1, "kind": "native-hero-reference", "lines": 2800, "audio": 0, "no_idle": 1, "artifacts": {name: sha256(run / name) for name in ["hero-digest.txt", "source.json", "profile.json", "fixtures.json", "native-hero.log"]}})
    return []


def portable_sources(source):
    prefixes = tuple(f"crates/{name}/" for name in ["rc-formats", "rc-game", "rc-data", "rc-video"])
    return {key: value for key, value in source["source_sha256"].items() if key.startswith(prefixes) or key in ("Cargo.toml", "Cargo.lock")}


def compare_reference(reference_path, arm_run, run):
    reference_path, arm_run = Path(reference_path), Path(arm_run)
    reference = json.loads(reference_path.read_text())
    native = reference_path.parent
    if reference.get("kind") != "native-hero-reference" or reference.get("lines") != 2800 or reference.get("audio") != 0 or reference.get("no_idle") != 1:
        return ["Not a matching native NO_IDLE/audio-off hero reference"]
    for name, expected in reference["artifacts"].items():
        if Path(name).name != name or sha256(native / name) != expected:
            return [f"Changed/unsafe reference artifact: {name}"]
    native_sources = portable_sources(json.loads((native / "source.json").read_text()))
    arm_sources = portable_sources(json.loads((arm_run / "source.json").read_text()))
    if not native_sources or native_sources != arm_sources:
        return ["Native and ARM portable sources/manifests differ"]
    hero = next((path for path in arm_run.glob("*-hero-result.json")), None)
    if hero is None:
        return ["ARM run has no completed hero result"]
    result = json.loads(hero.read_text())
    if result.get("exit_code") != 0 or result.get("passed") != 1:
        return ["ARM hero scenario did not pass"]
    scratch = next((path for path in arm_run.glob("scratch-*-hero") if path.is_dir()), None)
    if scratch is None or not (scratch / "hero-digest.txt").is_file():
        return ["ARM hero digest is missing"]
    actual_path = scratch / "hero-digest.txt"
    expected_lines = (native / "hero-digest.txt").read_text().splitlines()
    actual_lines = actual_path.read_text().splitlines()
    differences = [{"line": index + 1, "native": a, "arm": b} for index, (a, b) in enumerate(zip(expected_lines, actual_lines)) if a != b]
    errors = []
    if len(actual_lines) != 2800 or differences:
        errors.append(f"Cross-architecture hero digest mismatch: {len(differences)} differing lines; {len(actual_lines)} ARM lines")
    write_json(run / "comparison.json", {"reference_sha256": sha256(reference_path), "native_digest_sha256": sha256(native / "hero-digest.txt"), "arm_digest_sha256": sha256(actual_path), "lines": len(actual_lines), "differing_lines": len(differences), "first_differences": differences[:10], "errors": errors})
    return errors
