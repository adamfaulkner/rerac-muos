---
name: rerac-handheld-tests
description: Run the ReRAC H700 multi-planet render sweep, immortal traversal or graphical glitch sweep in one console process. Compare lightweight reports for regressions.
---

Run the matching command inside the configured builder. `CANDIDATE` is the path printed by an ARM build or a production workflow. Build both baseline and variant with the suite included. Archived binaries from before the suite cannot run it.

```sh
podman exec -e RC_HANDHELD_PASSWORD rerac-handheld-device python3 -B tools/handheld/workflow.py render CANDIDATE
podman exec -e RC_HANDHELD_PASSWORD rerac-handheld-device python3 -B tools/handheld/workflow.py traverse CANDIDATE LEVEL
podman exec -e RC_HANDHELD_PASSWORD rerac-handheld-device python3 -B tools/handheld/workflow.py glitches CANDIDATE
```

`render` and `glitches` default to all 19 levels. `--levels 1 7 11` selects a shorter sweep. `traverse` visits the sampled collision regions of one planet, using normal game ticks and input between warps. Its report records the anchors and measured movement. `glitches` picks up to four spatially separated views per level, samples consecutive frames and flags localized flicker, full-frame flashes, dark frames and slow scenes for review.

Use default `light` for performance comparisons. It collects raw frame intervals, simulation ticks and independent EGL present windows. `--instrumentation full` adds costly CPU and GLES diagnostics. `--instrumentation production` uses aggregate counters with detailed timing off. Readbacks run outside timing windows. Run `render` once per candidate with the same options. The contact sheet and `suite.json` are under each printed run directory. Use `glitches` for visual review. Its `suite-flashes.png` holds up to 16 before/suspect/after triplets indexed by `triplet_tiles`. Flags are heuristic. Review the frames and the complete client log. Compare matching lightweight runs with `python3 -B tools/handheld/workflow.py compare BEFORE/suite.json AFTER/suite.json`.

If setup is missing, use the [release skill's device setup](../rerac-handheld-release/SKILL.md#device-setup) once. Leave the handheld at the idle muOS menu and preserve its existing saves and settings.
