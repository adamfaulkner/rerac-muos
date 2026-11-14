# Upstream merge, 2026-11-14

## Scope and rollback

User requested checking upstream, committing/tagging the current work, merging
updates and running local regression tests without touching the handheld.
No console access, deployment, or game-data provenance verification is permitted
for this task. Preserve the installed game and real saves/settings.

Remote: `https://github.com/re-rac/rerac.git`, branch `main`.
Previous common ancestor: `8b2c9a9`. Fetched upstream tip: `ae1e343`.
191 upstream commits, releases through `v0.3.9-alpha`; workspace version0.3.9.
Updates include weapons/targeting, moving platforms, scenes/movies, audio,
controller mappings, display/HUD, wind and initial R&C2 support.

Pre-merge checkpoint: `72a4ab9` on `feat/gles32-support`.
Annotated rollback tag: **`pre-upstream-merge-2026-11-14`**.
The checkpoint includes the graphics experiments and notes, plus the previously
committed handheld performance/lifecycle work. No remote push was requested.
For comparison or rollback preparation, create a separate branch/worktree at
that tag; do not hard-reset over later user work.

## Integration decisions

- Keep vendored GLES patches, handheld workspace tool and all local runtime
  policies; add upstream `rc-game2` and preserve upstream version/dependencies.
- Preserve frame-debt recovery and audio adaptation; incorporate upstream's
  unpaced-display detection in both ordinary and recovery timing paths.
- Combine upstream multi-controller sampling/SDL mappings with queued button
  edges. Aggregate each pad separately so releasing one controller cannot
  release another controller's held button. New focused regression covers this.
- Preserve deferred world retirement, scene actor slot release and safe menu
  return while incorporating upstream scene handover/fade fixes.
- Preserve cached moby records and sparse upload ranges while updating class
  texture scroll independently of a moby's cached placement/look key.
- Preserve cached item records/lighting and incorporate upstream gold weapon
  lighting, worn pose layers, scene hosts and Hologuise transforms. Keep small
  cumulative extras animation updates per game tick; mark final publication
  pending each fixed step so scene handovers with held counters still publish.
- Adapt upstream animation fixtures and new R&C2 collision users to the local
  shared `Arc` storage representation.
- Prop LOD records now contain eight words (decision plus wind shear). Update
  CPU selection, batch visibility, compact fixed-LOD packing, shader indexing
  and tests together. Nonfixed wind bypasses the whole-record camera cache;
  wind-only changes do not change the visible-index revision.
- Fixed baked props deliberately retain frozen decorative wind, preserving the
  existing 16KiB uniform/no-vertex-texture-fetch performance path. Morphing
  baked and ordinary instanced props support upstream wind about instance origin.
- Preserve upstream world-alpha coverage for screen tint, with local Original
  texture specialization. This adds alpha blending even for RGB-opaque world
  draws and an always-running tint pass: earlier physical FPS measurements do
  not qualify the merged renderer. Native performance remains unmeasured.

## Local validation

Evidence directory: `work/upstream-merge-20261114/`.
All builds/tests use the existing `rerac-dev` container. Automated runs set
`RC_SETTINGS_FILE=0 RC_SAVE_DIR=0 RC_CACHE=0`, with existing `/game-data` fixtures.
No full-suite command or repeated dataset verification. Root resolves code,
Luna executes builds/tests, Astra provides read-only semantic advice.

Initial compile attempts identified seven animation/collision/actor fixture
integration errors, corrected without changing expected test results.
`cargo xtask test-quick --vertex-data-textures`: **1,296 passed, 0 failed,
14 ignored**. Log: `test-quick-vertex-data-textures-attempt3.log`.
Known warnings: deprecated `Atomic::fetch_update`, unused `VendorRt::layout`.

Affected integrations: **433 passed, 6 failed, 38 ignored**. All six failures
reproduce at checkpoint72a4ab9 with identical assertions (targeted baseline run,
not a repeat of the full test selection). No expected values were changed.

| Binary | Passed | Failed | Ignored |
|---|---:|---:|---:|
| classes | 222 | 6 | 23 |
| hero | 55 | 0 | 6 |
| weapons | 80 | 0 | 4 |
| world | 38 | 0 | 1 |
| ui (including audio/save/menu checks) | 37 | 0 | 2 |
| movies | 1 | 0 | 2 |

Existing failures: `cheap_classes_a::{lamps_rilgar_pulse_and_register_one_glow_per_group,
empty_update_classes_are_updated_not_parked,bobbing_blocks_kalebo_bob_in_step}`;
`cheap_classes_b::{asteroids_idle_then_split_on_a_hit,small_units_on_their_levels}`;
`enemy_units::weapons_knock_back_and_kill_a_biter`.
Evidence: `test-job-hero-weapons-classes-world-ui-movies.log`, `baseline-six.log`,
`test-job-remaining-hero-weapons-world-ui-movies.log`. The baseline name filters
also matched one passing `creatures_w3` test (7 executed; 6 failures).

Focused equipment-animation tests after the final semantic fix: **11/11 passed**
(`moby-attach-focused.log`), including multi-tick/held-counter pulse assertions.
Dev renderer build passed in1m57s; frozen candidate executable SHA256:
`33f6e82b7c3ed1ce1cb39c8dfacd4dd33e7c7ee41dc9ae57c2a53a2575aff89e`.

Six local GLES3.2 captures passed (exit0,640×480,no fatal shader/device/readback
errors). Root inspected every capture: characters and environment are visible,
with no conspicuous corruption. These are visual smoke tests, not pixel-equality
comparisons against the checkpoint (upstream intentionally changes graphics).

| Scene / prop path | Evidence under `renders/` |
|---|---|
| Veldin / fixed | `veldin-fixed-frame-20261114T224051Z` |
| Novalis / fixed | `novalis-fixed-frame-20261114T224102Z` |
| Gaspar / fixed | `gaspar-fixed-frame-20261114T224115Z` |
| Pokitaru / fixed | `pokitaru-fixed-frame-20261114T224129Z` |
| Gaspar / morphing baked | `gaspar-morph-frame-20261114T224143Z` |
| Gaspar / instanced | `gaspar-instanced-frame-20261114T224157Z` |

Commands and environments are recorded per run; the host-only wrapper is
`render_regressions.py`, reusing the established private GLES display helper.
Full Novalis→Metropolis ship transition **passed**, exit0. Log confirms takeoff,
DoSpaceTransition(3), old-world retirement, level01→03 swap and landing ending
in mode0. Frame4800 is640×480 and root reviewed resumed destination gameplay.
Evidence: `transition-01-to-03/{command.json,result.json,run.log,frame-4800.png}`.
No fatal renderer, shader or stale-entity failure. The established EGL context
probe0x3009 messages preceded successful GLES3.2 selection. Audio mixing ran,
but the container has no output device; this does not establish audible quality.

All planned local checks are complete. No new failing regression was found in
this coverage; the six known baseline failures remain unresolved. The clean
baseline worktree was removed after the comparison; its logs and tag remain.
No console access or installation occurred. The merge is ready for future
handheld performance qualification only when separately authorized.
Local images/runtime checks establish sampled correctness, not handheld FPS,
full-game playability or R&C2 runtime acceptance.
