# Physical handheld planet performance sweep — 2026-11-02

Game commit `8fd71ae` was committed before this sweep. All 19 level IDs were sampled on the RG40XX H, including both Veldin entries and the three space locations. No game-data recheck or binary rebuild/copy was performed.

**Umbris had the slowest measured gameplay interval**, 19.37 FPS over the final ~15 seconds, including a 2.038-second frame interval. Its preceding completed five-second present windows were 22.4/22.3/22.4 FPS. **Pokitaru had the slowest sustained rate**, 20.95 FPS with windows 20.7/21.0/21.2 and 41.90 actual game ticks/s. Kalebo III followed at 22.13 FPS. The cause of the Umbris stall is not established.

These are short samples of starting areas, not a guarantee for entire levels or encounters. Use Pokitaru to investigate the sustained 30 FPS floor; the Umbris hitch is a separate observed problem. No conclusion about 60 FPS or full-game playability follows.

## Configuration and method

All runs used the same exploratory settings: internal 256×192, Reduced detail, direct present enabled, one thread, anti-aliasing, shadows, water, audio, and moby metal disabled, and `RERAC_HANDHELD_OMIT_SHRUBS=1`. The shrub setting hides all shrub meshes and billboards and is not a default or in-game option. Visual compromises and audio-off affect how representative these numbers are.

Most entries are the full 15-second benchmark average. Six intros mixed cinematics with gameplay, so longer follow-ups were run until control returned; for those entries, FPS is computed from the final approximately 15 seconds of recorded frame intervals and the tick rate is omitted because the recorded tick rate includes the intro. Completed present windows are the last three reported five-second windows; for Umbris those windows finish before the final 2.038-second stall. FPS and ticks are distinct: a scene below 60 ticks/s can run the simulation slowly.

| Rank | Level | Scene | FPS | Actual game ticks/s | Last three present windows (FPS) |
|---:|---:|---|---:|---:|---|
| 1 | 07 | Umbris | 19.37 | — | 22.4/22.3/22.4 |
| 2 | 11 | Pokitaru | 20.95 | 41.9 | 20.7/21.0/21.2 |
| 3 | 16 | Kalebo III | 22.13 | 44.3 | 22.2/22.2/22.1 |
| 4 | 18 | Veldin finale | 22.94 | 45.9 | 22.3/23.4/23.2 |
| 5 | 12 | Hoven | 24.11 | — | 24.3/24.3/24.0 |
| 6 | 13 | Oltanis Orbit / Gemlik Base | 25.25 | — | 25.0/25.3/25.4 |
| 7 | 04 | Eudora | 27.19 | 53.1 | 31.9/25.6/25.6 |
| 8 | 09 | Gaspar | 27.73 | 54.7 | 27.2/26.9/29.4 |
| 9 | 05 | Rilgar | 27.87 | 55.7 | 27.9/28.0/27.8 |
| 10 | 15 | Quartu | 30.47 | 57.2 | 30.5/30.4/30.5 |
| 11 | 06 | Nebula G34 / Blarg Station | 30.75 | 59.0 | 30.7/30.8/30.7 |
| 12 | 02 | Aridia | 31.82 | 59.8 | 31.9/31.4/32.0 |
| 13 | 08 | Batalia | 32.10 | — | 32.4/32.0/31.8 |
| 14 | 03 | Kerwan | 32.46 | 59.9 | 32.3/32.3/32.6 |
| 15 | 10 | Orxon | 34.35 | 60.0 | 34.9/34.3/34.0 |
| 16 | 17 | Veldin Orbit / Drek’s Fleet | 36.21 | 59.9 | 36.0/36.1/36.5 |
| 17 | 01 | Novalis | 37.30 | 60.0 | 36.3/37.2/38.0 |
| 18 | 14 | Oltanis | 38.04 | — | 38.0/37.9/38.2 |
| 19 | 00 | Veldin opening | 42.77 | — | 43.0/42.8/42.6 |

A dash for ticks means gameplay-only ticks were not recorded; it does not mean zero. Present windows and the approximately 15-second frame-interval average do not necessarily end at the same instant.

## Future sweep timing

To avoid rerunning intro-heavy samples, use longer initial captures for Veldin opening (30 seconds), Umbris (60), Batalia (60), Hoven (30), Gemlik Base (30), and Oltanis (45), then select the gameplay interval after control returns. Reuse existing exact-match results and raw frame intervals when applicable; do not repeat device measurements merely to validate stored results.

## Evidence

Results and per-run paths are in `work/handheld/20261103T0157-planet-sweep/runs.json` and `followups.json`; each run has `performance-result.json`, `request.json`, `device/client.log`, and `device/frame.png` on the development host. Original Kerwan baseline: `20261102T162434Z-device-game-7ee3a37d71c0`. Pokitaru: `20261103T021929Z-device-game-9542af2ed528`. Umbris gameplay follow-up: `20261103T024138Z-device-game-9962397ecdcf`.

The current SD2 game release is `c012bee4cdd4d226d1022387f79fa8affab6500042bb25eb88a89dc7c80e9124` and runtime release is `274959964a7144f16b4232fe070bd4ae28a4459380f031f622e135159a9b31fd`. Preserve the existing image for reuse, keep at most two older release backups, and do not reverify game data.

After host retrieval, 23 completed sweep-run directories were removed from SD2; the final Oltanis run retains the reusable runtime image. The exact-path cleanup journal is `work/handheld/20261103T0157-planet-sweep/sd2-run-cleanup.jsonl`.
