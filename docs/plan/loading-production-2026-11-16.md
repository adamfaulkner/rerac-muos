# Loading optimization production installation — 2026-11-16

User requested a production console build and installation after the
[local acceptance](loading-optimizations-2026-11-15.md). No repeated game-data
verification. Preserve saves/settings, existing GL cache and shared runtime.

## Prepared delivery

- ARM production build uses the established Cortex-A53 target, vertex-data
  textures, thin LTO and existing PGO profile. Build evidence:
  `work/handheld/20261116T023402Z-build-c5f164174315/`.
- `shader_cache::configure` now independently supplies both cache defaults for
  interactive ARM Linux play only when SD2 is mounted writable and saves are
  enabled. Explicit overrides win. Lookup cache:
  `/mnt/sdcard/rerac/cache/overlay-queries-v1`. Driver cache stays at
  `/mnt/sdcard/rerac/cache/gl-programs-v1`.
- CPU-only preparation completed levels0–18, producing342 `.ovq` files totaling
  152,348 logical bytes under `work/loading-production-20261116/overlay-cache`.
  Five existing fleet-glass missing-label warnings were logged; all levels
  completed. These cache missing lookups exactly as the live matcher would.
- The initial connection sees selected release1bd16, backupsbd74 and37e7,
  two retained runtime/helper releases, foreground muxfrontend and about19.56GiB
  free SD2. Data was not scanned. The current action is Connectivity (`connect`),
  so the first guarded retirement attempt correctly made no changes. User was
  asked to return to the main menu while the build runs.

Planned retention: new game +1bd16 +bd74; retire37e7 using its existing receipt.
Use delta deployment from the selected1bd16 host candidate, one compact cache
upload, one isolated native frontend smoke, then guarded promotion preserving
settings. No full planet benchmark matrix or runtime-image copy is needed.

Task evidence and exact host entrypoints are under
`work/loading-production-20261116/`: `publish_cache.py`, `smoke.py`, `install.py`.
The cache upload completed:342 files /152,348 logical bytes,
**11,304,960 allocated bytes (10.78125MiB)** including directory space on SD2.
FAT cluster allocation dominates these small per-overlay-pair files. Receipt:
`work/loading-production-20261116/cache-publish-receipt.json`. Warm reuse does
not rewrite them. Existing shader cache was untouched.

ARM build passed in414.87s. Frozen executable86,533,520 bytes, SHA256
`8bbefbc9cd66b1426fd7033d8ecf5deadcea05e9631465aa2bbe1af8a612ead0`.
Existing PGO warning counts remained broadly stable; no profile regeneration.

muOS was returned normally from Wi-Fi→Settings→main menu using two press/release
pulses of the explicit muOS B-button mapping (`code/button/b=305`, BTN_EAST),
without selecting the highlighted Disconnect action. The earlier user prompt
was superseded by this normal navigation. Guarded retirement of37e7 passed:
`work/handheld/20261116T024349Z-guarded-retention-0fdee2aebeda/cleanup-receipt.json`.

Delta deployment passed:10,938,512-byte transport; release
`e1e5fb8b42a0c8ec5b736fc0500b4214e4e66f77fdfeb07afbc56b6494103c32`.
Receipt `work/handheld/20261116T024407Z-deploy-0a517338879d/deployment.json`.
No runtime image or dataset was copied. Retained game versions are now newe1e5,
selected1bd16 and backupbd74; required runtime/helper releases remain separate.

## Native acceptance and installed result

The single native frontend smoke passed on Mali-G31 GLES3.2. Root reviewed the
640×480 main menu with New Game/Load Game/Options. Application, worker and
controller exit0; no timeout/forced stop; runtime/memory cleanup true. The run
reported34 GL cache hits/0stores and39 overlay-query hits, with no cache errors.
Overlay logging does not count every miss/store, so do not infer zero writes
from absent log lines alone. Its total CPU loader was5.812s. The10s menu sample
was34.17FPS/60.04ticks per second; this is startup acceptance, not a gameplay
performance or whole-game guarantee. Saves/settings were disabled for the test.
Evidence: `work/loading-production-20261116/shader-cache-loading-production-20261116-level00-menu/`.

Guarded promotion passed. **Ports → ReRAC now selects releasee1e5fb8b** and
executable8bbefbc9... recorded above. Existing launcher, runtime controller,
performance settings, brightness and memory card are preserved. Final settings
and brightness text match the pre-install snapshot; final state is main muOS
menu (`muxfrontend`, `act_go=launcher`). No additional game is left running.
Receipt: `work/loading-production-20261116/install-receipt.json`;
final snapshot: `device-after.json` in the same directory.

Cleanup completed for the owned smoke directory and deployment staging directory.
Final staging receipt:
`work/handheld/20261116T024723Z-guarded-retention-108f363ad258/cleanup-receipt.json`.
SD2 retains exactly three game releases: selectede1e5 plus backups1bd16/bd74;
the two required runtime/helper releases are unchanged. Final SD2 available:
20,997,013,504bytes (about19.56GiB). Lookup cache remains342 files,
152,348 logical bytes /11,304,960 allocated bytes (10.78125MiB). Existing driver
cache is preserved separately. No game-data verification or automatic commit
was performed. Installation is complete; no further tests pending.
