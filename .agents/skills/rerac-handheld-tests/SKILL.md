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

Run the matching command inside the configured builder. `CANDIDATE` is the path printed by an ARM build or a production workflow. Both builds must include the fixed Ports suite.

```sh
podman exec -e RC_HANDHELD_PASSWORD rerac-handheld-device python3 -B tools/handheld/workflow.py render CANDIDATE
podman exec -e RC_HANDHELD_PASSWORD rerac-handheld-device python3 -B tools/handheld/workflow.py traverse CANDIDATE LEVEL
podman exec -e RC_HANDHELD_PASSWORD rerac-handheld-device python3 -B tools/handheld/workflow.py glitches CANDIDATE
```

If setup is missing, use the [release skill's device setup](../rerac-handheld-release/SKILL.md#device-setup) once. Leave the handheld at the idle muOS menu and preserve its existing saves and settings.

## Coverage and reports

`render` and `glitches` default to all 19 levels. `--levels 1 7 11` selects a shorter sweep. `traverse` visits sampled collision regions of one planet, using normal game ticks and input between warps. Its report records the anchors and measured movement. Use the contact sheet to check playable-area coverage because collision samples can include out-of-bounds areas. `glitches` picks up to four spatially separated views per level, samples consecutive frames and flags localized flicker, full-frame flashes, dark frames and slow scenes for review.

Use default `light` for performance comparisons. It collects raw frame intervals, simulation ticks and independent EGL present windows. `--instrumentation full` adds costly CPU and GLES diagnostics. `--instrumentation production` uses aggregate counters with detailed timing off for `render` and `traverse`. Readbacks run outside timing windows. Run `render` once per candidate with the same options. Compare matching lightweight runs with `python3 -B tools/handheld/workflow.py compare BEFORE/suite.json AFTER/suite.json`.

Open `suite-visuals.png` and `suite.json` in the printed run directory. For visual flags, `suite-flashes.png` holds up to 16 before/suspect/after triplets indexed by `triplet_tiles`. Review the flagged frames and `client.log`.
