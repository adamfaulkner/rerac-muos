---
name: rerac-handheld-tests
description: Run the ReRAC multi-planet render sweep, immortal traversal or graphical glitch sweep locally on GLES or on the H700 console. Compare lightweight reports for regressions.
---

## Local GPU

Run from the game checkout with the [development container](../../../docs/workflows/render-backends.md) running. Each command builds or reuses the native binary and runs every requested scene in one process on a private GPU-backed display.

```sh
podman exec rerac-dev cargo xtask test-handheld suite-native render
podman exec rerac-dev cargo xtask test-handheld suite-native traverse 1
podman exec rerac-dev cargo xtask test-handheld suite-native glitches
```

Level 1 is Novalis. Use `--seconds 2` for a quick coverage run, or `--release --seconds 12` for local performance comparisons with complete EGL sampling windows. Both runners use the same [compiled Ports preset](../../../crates/rc-engine/src/ports_play.rs) as interactive handheld play. The local runner uses native math by default, matching the Port release. Use `--exact-math` for PS2 arithmetic diagnostics. The local runner uses the read-only data mount. Evidence is available under `work/handheld/` in the host checkout.

## H700 console

Before queuing each on-device test run, compact memory once while the handheld is idle at the muOS menu. Run this preflight after staging when the runner exposes that step, and before warm-up or timing. Apply it equally to the control and candidate. When measuring compaction itself, record which run received it.

Use the enrolled `Device.workflow_device` helper in `tools/handheld/workflow.py` under the existing workflow lock. Save its JSON as `compaction.json` with the host run evidence. The payload records free-block and CMA state before and after the one-shot kernel request. If the kernel has no compaction control, record that in the receipt and continue.

```python
device.workflow_device(r'''
idle()

def memory_state():
    return {
        'buddyinfo': Path('/proc/buddyinfo').read_text(),
        'cma_free': next((line for line in Path('/proc/meminfo').read_text().splitlines()
                          if line.startswith('CmaFree:')), None),
    }

control = Path('/proc/sys/vm/compact_memory')
before = memory_state()
supported = control.exists()
if supported:
    control.write_text('1\n')
print(json.dumps({'compaction_applied': supported, 'before': before, 'after': memory_state()}))
''', run / 'compaction.json', timeout=45)
```

Run the matching command inside the configured builder. `CANDIDATE` is the path printed by an ARM build or a production workflow. Both builds must include the fixed Ports suite.

```sh
podman exec -e RC_HANDHELD_PASSWORD rerac-handheld-device python3 -B tools/handheld/workflow.py render CANDIDATE
podman exec -e RC_HANDHELD_PASSWORD rerac-handheld-device python3 -B tools/handheld/workflow.py traverse CANDIDATE LEVEL
podman exec -e RC_HANDHELD_PASSWORD rerac-handheld-device python3 -B tools/handheld/workflow.py glitches CANDIDATE
```

If setup is missing, use the [release skill's device setup](../rerac-handheld-release/SKILL.md#device-setup) once. Leave the handheld at the idle muOS menu and preserve its existing saves and settings.

## Coverage and reports

`render` and `glitches` default to all 19 levels. `--levels 1 7 11` selects a shorter sweep. `traverse` visits sampled collision regions of one planet, using normal game ticks and input between warps. Its report records the anchors and measured movement. Use the contact sheet to check playable-area coverage because collision samples can include out-of-bounds areas. `glitches` picks up to four spatially separated views per level, samples consecutive frames and flags localized flicker, full-frame flashes, dark frames and slow scenes for review.

Use default `light` for performance comparisons. It collects raw frame intervals, actual gameplay ticks and independent EGL present windows. `--instrumentation full` adds costly CPU and GLES diagnostics. `--instrumentation production` uses aggregate counters with detailed timing off for `render` and `traverse`. Readbacks run outside timing windows. Compare matching lightweight runs with `python3 -B tools/handheld/workflow.py compare BEFORE/suite.json AFTER/suite.json`.

Open `suite-visuals.png` and `suite.json` in the printed run directory. For visual flags, `suite-flashes.png` holds up to 16 before/suspect/after triplets indexed by `triplet_tiles`. Review the flagged frames and `client.log`.

## Performance experiments

Use the newest committed production build for the target branch. Record its source commit, executable SHA-256 and runtime identity. Reuse a matching production receipt or build from the clean committed source with the production recipe. Start candidates from that source and use the same compiler profile, runtime, fixed Ports preset and normal clocks for both arms. An experimental build or runtime overlay is a separate comparison. Keep the installed Ports entry and saves intact.

Pick a gameplay route where the change can help. Start with one back-to-back control and candidate on the same route. Review the target percentile and actual game ticks from `Game::counter`. Keep p5, p25 and mean FPS in the report so changes in overall performance and slow frames are visible. For a conditional optimization, log enough to tell whether it ran. A route that never uses the changed path is ineligible.

For a promising result, reverse the run order and try a second suitable route or planet. If the unchanged control moves by as much as the measured gain, record the result as inconclusive or repeat a close pair. Inspect comparable captures for candidates that change rendering. Keep detailed traces, full sweeps and display latency measurements for cases where they answer a specific question, such as a presentation change.
