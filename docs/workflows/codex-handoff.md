# Current Linux/Codex handoff

**Planet sweep, 2026-11-03 UTC:** All 19 level IDs were sampled on the physical handheld using the same exploratory reduced-detail, audio/water-off, shrub-omission configuration. Umbris had the slowest final ~15 seconds at 19.37 FPS, including a 2.038-second stall; its preceding five-second windows were 22.4/22.3/22.4 FPS. Pokitaru was slowest sustained at 20.95 FPS and 41.90 actual ticks/s, followed by Kalebo III at 22.13 FPS. These are short starting-area samples, not a whole-game guarantee. Six intro-heavy scenes received longer gameplay follow-ups; their gameplay-only tick rate was unavailable. See [the complete sweep](../plan/planet-performance-sweep-2026-11-02.md) for all results, settings, limitations and paths. Do not recheck game data.

**Kerwan >30 FPS experiment, 2026-11-02 16:27 UTC:** The physical RG40XX H
met the current scene FPS/tick objective with the explicit shrub-omission
option: `20261102T162434Z-device-game-7ee3a37d71c0` measured **32.459 FPS**,
late present windows **32.3/32.3/32.6**, and **59.919 actual game ticks/s**
over 15.004 seconds. Peak worker cgroup was 509,784,064/629,145,600 B, failcnt
zero, with clean unforced exit and lifecycle cleanup. The capture is
`device/frame.png` under that run: small shrub/flower clusters are absent,
while large trees and overhead greenery remain. The option hides all shrub
meshes and billboards; other areas may lose different decorative objects.

This is a **15-second audio-off exploratory result for the tested scene**,
not proof of an all-level 30 FPS floor or 60 FPS. Internal resolution was
256×192, detail Reduced, direct present on, AA/shadows/water/moby metal off,
one thread; no CPU diagnostics. The current runtime accepts the explicit
benchmark-only environment option `RERAC_HANDHELD_OMIT_SHRUBS=1`; it is not
enabled by default or exposed in an in-game menu. To reproduce, use that
option with `RERAC_HANDHELD_DIRECT_PRESENT=1`,
`RERAC_HANDHELD_DISABLE_MOBY_METAL=1` and the remaining arguments recorded in
the run's `request.json`, reusing the existing provenance without a data check.
Active game c012bee4… is `20261102T160209Z-build-47977808befa/candidate`;
active runtime 27495996… is
`20261102T162322Z-build-bridge-runtime-9a7c6c0f9365/candidate`. Game backups
are 7d2b7faa… and 30371…; runtime backups are 10f5f9a8… and 7ea6f757….
Runtime publication transferred 5,973 B, staged 15,656 B in tmpfs, and
reused the game release and runtime image without copying. Continue to keep
ReRAC reads/writes on SD2 and preserve user data. The previous game and runtime
deployment staging files were removed with exact-path journal
`work/handheld/20261102T1623-sd2-retention/staging-cleanup.jsonl`.

**Next physical comparison, 2026-11-02 16:23 UTC:** Small non-billboard shrub
distance cap was slower locally (316.30 vs 323.75 FPS) and was dropped. A
frozen-binary `--omit shrubs` upper-bound screen measured 340.23 vs 317.16 FPS
and removed small flowers/side foliage while large trees stayed visible
(`20261102T155323Z-vertex-data-render-957037db7d14`, frame
`20261102T155414Z-vertex-data-render-12640ddaa0f1`). A typed exploratory-only
runtime option `RERAC_HANDHELD_OMIT_SHRUBS=1` is now implemented and passed
three focused harness tests and independent review; default still draws shrubs.
Build only the small client runtime and run one physical comparison with the
existing c012bee4… game; do not rebuild/copy the game or recheck its data.
Active runtime 10f5f9a8… has backups 7ea6f757… and cf609287…; remove the
oldest cf609 before publishing another runtime, retaining 10f5. Game releases
are c012, 7d2b, and 30371. The next test is a visual tradeoff experiment, not
an all-level quality decision.

**Latest Kerwan benchmark, 2026-11-02 16:13 UTC:** Exact yaw-only rotation
candidate `20261102T161012Z-device-game-9e7666194bc2` measured 30.0317 FPS,
late windows rounded 30.0/30.0/30.1, and 58.399 actual ticks/s. The strict
>30-each-window target remains unmet. Lifecycle/logs were clean, peak memory
530,784,256/629,145,600 B, no failures. Active game release c012bee4… is
`20261102T160209Z-build-47977808befa/candidate`; 7d2b7faa… and earlier-best
30371… are backups. Runtime remains 10f5f9a8…, reused with 0-byte image copy.
Delta transferred 4,782,366 B through 4,882,471 B of cleaned tmpfs staging.
Game-data provenance was reused without rechecking. Need more FPS margin;
consider selective small distant shrub reduction after local screening.

**Next physical candidate, 2026-11-02 16:03 UTC:** Exact yaw-only PS2 rotation
fast path passed 100,000 random raw-yaw differential comparisons, edge cases,
and independent review. Native `20261102T155841Z-vertex-data-render-d4383d52945a`
measured 323.75 vs 317.16 FPS; matrix update fell 0.1932→0.1735 ms/tick,
and the fast path handled ~152–156 cache misses/tick. Physical profile
`20261102T145035Z-device-game-f7687ac1ab13` measured 0.94 ms/tick in matrix
work, so the target is active; physical effect remains unmeasured. Active SD2
game is 7d2b7faa… (`20261102T153832Z-build-42f744e2ae53/candidate`), backups
1688d0c7… and prior-best 30371…. Remove 1688 before publishing, preserving
7d2b as delta base and 30371 as best backup. Runtime remains 10f5f9a8…. Reuse
game-data provenance without rechecking. A frozen native `--omit shrubs` upper
bound reached 340.23 vs 317.16 FPS but visibly removed foreground flowers;
do not ship total omission without a deliberate quality decision.

**Latest Kerwan benchmark, 2026-11-02 15:49 UTC:** Combined target-list,
conservative scheduler and static-key candidate
`20261102T154712Z-device-game-f982bf58aa19` measured 29.783 FPS, late
29.9/29.7/29.8 and 59.233 actual ticks/s; strict >30 remains unmet. Frame
was coherent and teardown clean; peak cgroup 524,734,464/629,145,600 B,
failcnt zero. Native active-gameplay frame matched the prior reference exactly.
SD2 active game release 7d2b7faa… (`20261102T153832Z-build-42f744e2ae53/candidate`),
backups 1688d0c7… and prior-best 30371…. Runtime 10f5f9a8… and its image
were reused; delta 8,166,477 B transferred, 8,244,282 B staged in tmpfs and
cleaned. Dataset provenance was reused without rechecking. Continue pursuing
larger measured gains; the latest result is within normal run-to-run variation.

**Next physical candidate, 2026-11-02 15:37 UTC:** Batches exact target-list
preparation, conservative far-x scheduler rejection and direct matching of
unchanged static render keys. Focused tests and independent reviews passed.
Native sample `20261102T153326Z-vertex-data-render-e8b1e36a49f1` measured
317.16 vs 314.53 FPS and last-five static-publication samples averaged
0.0136 ms/60 frames at 11.6 calls vs 0.0152 ms at 11.4 calls, roughly 10%
less per update. Device `20261102T145035Z-device-game-f7687ac1ab13` measured
static publication at 1.42 CPU ms/frame; the combined physical effect is
unmeasured. The active game is 1688d0c7… (next delta base); 24b4a075… and
30371… are backups. Remove 24b4 before publishing a candidate, preserving
30371 as prior best. Runtime remains 10f5f9a8…. No game data rechecks.

**Current local work, 2026-11-02 15:24 UTC:** The hero target-list change
preserves target ordering, duplicates and record behavior, and reduced native
hero preparation by about 0.004 ms/tick (`20261102T150538Z-vertex-data-render-dfdbc53ff9e2`
versus `20261102T143016Z-vertex-data-render-79b280cd8bd8`). The scheduler's
conservative x-distance rejection passed edge/random differential, cached
visibility/unlimited-distance and projected-list tests. Native diagnostic
`20261102T151122Z-vertex-data-render-61f583bb794c` found 92 broad rejects per
tick out of 555 misses; per-tick builder timings improved only slightly, with
no meaningful total FPS difference. Neither is physically measured. A local
same-binary full framebuffer-cache trial `20261102T151900Z-vertex-data-render-74a870512321`
measured 309.08 vs 313.65 FPS for its frozen control; no new device write was
made, the temporary runner switch was removed, and its lack of reuse counts is
inconclusive because the native log filter suppressed them. Do not promote on
this evidence. The fresh physical profile `20261102T145035Z-device-game-f7687ac1ab13`
identifies scheduler 9.38 ms/frame (inclusive), static publication 1.42, moby
visibility 1.27 and render submission 16.16 thread-CPU ms/frame (overlapping
the main thread); game data was not rechecked.

**Current investigation, 2026-11-02 14:50 UTC:** Native diagnostic
`20261102T144647Z-vertex-data-render-daa301c0568b` found only 21 line and 14
sphere moby triangles/tick after culling, all repeated, with 0.027–0.029
ms/tick face-loop time including diagnostic hashing. Another triangle cache is
not justified; the temporary counters were removed. A same-executable physical
CPU profile on the already-deployed 1688 release is in progress to locate
current bottlenecks. It is diagnostic, not an FPS acceptance run, and reuses
the existing release, runtime and dataset provenance without rechecking.

**Latest Kerwan benchmark, 2026-11-02 14:46 UTC:** The collision-transform
cache `20261102T144335Z-device-game-b41f01382c85` measured 30.020 FPS, late
30.1/29.9/30.1, and 57.177 actual ticks/s. One late window still missed strict
>30; the tick rate passed but has limited margin. Runtime lifecycle was clean,
peak cgroup 530,522,112/629,145,600 B with zero failures. The physical gain is
not clearly separable from normal variation. SD2 has active 1688d0c7… (build
`20261102T143540Z-build-88298ab9030c/candidate`), 24b4a075… and prior-best
30371…; retain 1688 as the next delta base, retain 30371, and remove 24b4
before publishing another game release. Runtime remains 10f5f9a8…. Data
provenance was reused without rechecking. Continue optimization.

**Next experiment, 2026-11-02 14:34 UTC:** The exact bounded collision
transform cache passed two focused cache tests, two synthetic mesh collision
tests, and independent review. Matched native Reduced-detail samples measured
311.707 FPS / 59.995 Hz (`20261102T142927Z-vertex-data-render-5b56818050df`)
versus 313.647 FPS / 59.996 Hz (`20261102T143016Z-vertex-data-render-79b280cd8bd8`).
Tick-stage means also fell about 0.03–0.05 ms/tick in moby and camera updates.
Native renders ~5 frames/tick, whereas the handheld runs ~2 ticks/frame; the
small native FPS gain therefore understates the per-device-frame weight of tick
work. This is an inference, not an ARM measurement. The cache targets consumers
measured on device; promote one physical run without another capture. SD2 game
releases are 38ba (the neutral smoke trial), 24b4 (next delta base), and 30371
(prior best). Remove 38ba during the ARM build. Runtime remains 10f5f9a8;
reuse dataset provenance without rechecking.

**Latest experiment, 2026-11-02 14:26 UTC:** Reduced distant smoke physically
measured 29.897 FPS, late 29.9/29.9/29.9, and 58.263 actual ticks/s at
`20261102T142313Z-device-game-fa0c2a9aa109`; the fidelity tradeoff was dropped.
Native diagnostics `20261102T140056Z-vertex-data-render-4bc08cfb8180` found
8 repeated collision mesh transforms / 1,114 vertices per tick, around
0.093–0.096 ms/tick on native including query-specific work that cannot be
cached. The next source trials a bounded thread-local cache of exact transforms;
focused tests, review, and local performance are in progress. Active SD2 game
release is 38ba5314…, with 24b4a075… and 30371… as backups; before publishing
another candidate remove neutral 38ba, preserving 24b4 as the delta base and
30371 as prior best. Runtime 10f5f9a8… remains. Data has not been rechecked.

**Next experiment, 2026-11-02 14:15 UTC:** Reduced/Minimal detail omits a
stable half of type22 normal-blend smoke beyond camera-space depth 64, after
original culling and `FLAG_DRAWN` updates; game simulation and full-detail
modes remain unchanged. The focused test and independent review passed. Native
Reduced-detail gameplay frame `20261102T141115Z-vertex-data-render-b3ccb41bcbc4`
differs from `20261102T140727Z-vertex-data-render-5febd38023c1` in 89/307,200
pixels and looks coherent; matched sample `20261102T141331Z-vertex-data-render-e4c46c55968a`
measured 313.394 versus 311.530 FPS, with roughly 100–125 fewer normal sprites
per frame. Physical performance is unmeasured. Temporary native counters were
removed after recording their evidence. Before publishing, remove backup 92f01,
retaining 24b4a075 as delta base and 30371 as prior best. Runtime remains
10f5f9a8; data provenance must be reused without rechecking.

**Latest Kerwan benchmark, 2026-11-02 13:59 UTC:** Particle A-draw omission
candidate `20261102T135629Z-device-game-cfdc0cba87b7` measured 29.996 FPS,
late windows 29.9/30.0/30.0, and 58.660 actual ticks/s; strict >30 remains
unmet. Device run and lifecycle were clean, peak worker memory 532,295,680 B
of 629,145,600 B, no allocation failures. Active game release is 24b4a075…;
92f01… and prior best 30371… are the two backups. Delta deployment staged
8,383,274 B in tmpfs and reconstructed the game release on SD2; runtime image
10f5f9a8… was reused without copying. The data provenance was reused without
rechecking. Further work is needed; identify measured costs locally before new
SD2 writes. The handheld is at 192.0.2.6.

**Current experiment, 2026-11-02 13:44 UTC:** Physical scheduler and particle
shader candidate `20261102T133941Z-device-game-d04db252cb0c` measured 29.948
FPS, late windows 30.0/30.0/30.0, and 59.762 actual ticks/s. Strict >30 in
all windows remains unmet. The next source hides a particle depth draw only
when its actual sprite buffer and shader parameters match the guarded group
and every sprite is rejected; its color draw remains. Local active-gameplay
capture `20261102T134434Z-vertex-data-render-ebc7b496c6cd` matched the prior
gameplay image pixel-for-pixel with active particles. The matched native run
`20261102T134651Z-vertex-data-render-584f7c0241ad` measured 321.161 FPS versus
313.365, skipping the normal A draw in every one of the last six 60-frame
windows; physical performance remains unmeasured. SD2 game releases are active
92f01 and prior best backup 30371. The
neutral e408 backup was removed with an exact-path journal under
`20261102T1345-sd2-retention`, leaving room for the next publication. Runtime
remains 10f5f9a8. The handheld IP is 192.0.2.6. No game data was rechecked.

**Current experiment, 2026-11-02 13:31 UTC:** Same-executable thread
comparisons of game `e408a3e3…` measured 29.967 FPS / 58.003 actual Hz
(1 thread), 29.993 / 59.054 (2), and 29.890 / 58.449 (3); no late window
series exceeded 30. Baseline remains LOD0, 1 thread, 29.966 FPS / 59.600 Hz.
The next source batches exact early-axis PS2 scheduler rejection with a
particle shader A-pass rejection limited to alpha ≤126 when AREF ≥128; color
pass and game state are unchanged. Both focused tests and independent review
passed. Deterministic gameplay frame 1200 with active particles
`20261102T132740Z-vertex-data-render-5da5c23dd716` matched reference
`20261102T132335Z-vertex-data-render-8e1f09a992ca` pixel-for-pixel. In native
timed `20261102T133033Z-vertex-data-render-a4c9fca2bbed`, the shader rejected
about 394–484 normal and 40 additive quads per frame from the depth pass;
native FPS was 313.365 versus 309.779 for the earlier candidate. No data was
rechecked. The physical effect is unmeasured. SD2 currently has 30371, f193,
and e408 game releases; remove oldest f193 before the next publication, retaining
e408 as the delta base and 30371 as the prior best.

**Current experiment, 2026-11-02 13:04 UTC:** Physical world-marker/hidden-slot
batch `20261102T124208Z-device-game-4a94bfb09649` was neutral at 29.954 FPS,
late 30.0/29.8/30.1, actual 57.645 Hz; baseline remains 29.966 FPS /
59.600 Hz. The world marker was dropped to avoid a future mesh-alias invariant;
the local hidden-slot skip remains. Exact row-merge diagnostics found no
matching rows and only 11–12 possible 1.5x unions per 60 native frames, so the
upload-batching experiment was dropped without another SD2 game write.
The next source retains particle-sort scratch storage and uses the same total
ordering with an unstable sort. Its ordering test and independent review passed;
native capture `20261102T130117Z-vertex-data-render-3f41346fe395` was pixel
identical, while timed `20261102T130304Z-vertex-data-render-692daf9ad27a`
measured 319.859 versus 309.779 FPS with 404–482 normal and 48 additive
sprites/frame. Physical effect is unmeasured. SD2 still has 30371, f193 and
neutral e58a game releases; remove e58a before the next publication.

**Latest Kerwan/Metropolis (level 03), 2026-11-02 12:34 UTC:** The combined
display-pass and empty-index candidate
`20261102T122322Z-device-game-6aa3ecc344fe` measured **29.966 FPS**, late
29.9/30.1/30.0 FPS, and **59.600 actual ticks/s**. All late windows >30 remain
unmet. Same-binary terrain LOD1 `20261102T122559Z-device-game-320e34c0bf9e`
was slower at 29.864 FPS / 58.529 Hz, so retain LOD0. The active game release
is `30371f56…`; f193 and 8db are backups. Runtime is `10f5f9a8…`.

The next source narrows the world-visibility scan to every marked GS pass of
compacted world meshes and avoids redundant work for dynamic slots that remain
hidden. The shared-mesh visibility test and independent review passed; native
capture `20261102T123223Z-vertex-data-render-cbe092ff46fa` was pixel-identical
to the prior reference. Matched native performance
`20261102T123412Z-vertex-data-render-29bee0eaf707` measured 316.150 versus
309.779 FPS for the immediately preceding candidate; physical effect is not
yet measured. Game data was not rechecked.

**Latest experiment, 2026-11-02 12:16 UTC:** Actor LOD dirty-range candidate
`20261102T120417Z-device-game-d60f9f306e55` measured 29.818 FPS, late
29.7/29.7/30.0, actual 57.307 Hz: no useful FPS gain over the 29.824 FPS
baseline. Its source change was dropped and its b3a9 device release removed;
f193 and 8db game releases remain on SD2. The next source combines display
effect pass fusion and a safe empty-world-index fast path; independent review
and the focused selection test passed. Native Kerwan capture
`20261102T121346Z-vertex-data-render-ec63f346efe3` matched the prior capture
pixel-for-pixel; `20261102T121534Z-vertex-data-render-50875de6ffe1` measured
309.779 versus 306.097 FPS with active particles and no GPU validation errors.
Physical effect is unmeasured. Runtime candidate remains
`20261102T114328Z-build-bridge-runtime-2d440aa0cdda/candidate` (10f5f9a8…).

**Current optimization, 2026-11-02 11:56 UTC:** Targeted current-build
diagnostic `20261102T114823Z-device-game-d269f5ff552c` identified 1.287 ms
CPU/frame in actor occlusion and 1.407 ms in static publication under
instrumentation. Its 25.139 FPS is diagnostic only, not a normal benchmark.
The next source retains exact actor LOD records and publishes only changed
ranges, while preserving visibility, animation, lighting and the zero-instance
case. Its focused byte-equivalence test passed, as did native capture
`20261102T115422Z-vertex-data-render-50fe5f94c1ba` (pixel-identical to the
previous capture). Native sample `20261102T115614Z-vertex-data-render-d65be699dedd`
measured 307.857 versus 306.097 FPS; 60 upload hints matched with zero fallbacks
in its final window. This source has not yet been measured on the handheld.

**Kerwan/Metropolis (level 03), 2026-11-02 11:46 UTC:** The same-executable
fixed-terrain-LOD1 comparison `20261102T114403Z-device-game-0d449a61ddce`
measured 29.831 FPS, late 29.7/30.0/29.8 FPS and 59.330 actual ticks/s.
That is effectively unchanged from the 29.824 FPS LOD0 baseline, so retain
more detailed LOD0. All 252 visible terrain fragments used LOD1 with no
fallback; the physical frame was coherent, memory peak 540,426,240 bytes,
failcnt 0 and lifecycle clean. Only the runtime was republished, as candidate
`20261102T114328Z-build-bridge-runtime-2d440aa0cdda/candidate`, device release
`10f5f9a8…`; 5,947 bytes were transferred and 360,014 bytes reconstructed on
SD2. Game release `f193d309…` and the runtime image were reused. Current SD2
games are f193, 8db and b749; runtimes are 10f5, 7ea6 and cf609. Remove the
oldest game or runtime before adding another of that type.

**Latest Kerwan/Metropolis (level 03), 2026-11-02 11:38 UTC:** Physical run
`20261102T113606Z-device-game-dd83c6d97798` measured **29.824 FPS**, with
29.8/29.8/29.8 late presents and **59.048 actual ticks/s**. Tick speed is in
range; the >30 FPS goal remains open. Peak cgroup was 528,957,440 bytes of
629,145,600, failcnt 0; application, loop, cgroup and foreground teardown were
clean. Compared with the Reduced-detail 29.607 FPS baseline, this candidate
batches liquid-grid geometry retention, four-tick texture cadence and exact
weighted palette blending. Candidate `20261102T112926Z-build-365aa6e31ba6/candidate`
is SD2 release `f193d309…`; runtime remains `7ea6f757…`. Its delta staged
9,459,705 bytes in tmpfs and cleaned them; the runtime image was reused without
copying or rechecking game data. Three game releases are on SD2: f193, 8db and
b749. Remove the oldest b749 before publishing another game candidate.

**Kerwan/Metropolis (level 03), 2026-11-02 11:23 UTC:** Same-executable
Minimal-detail run `20261102T112105Z-device-game-6899b5605fce` measured
29.556 FPS, late 29.4/29.5/29.7 and 58.712 actual ticks/s, essentially no
gain over Reduced detail. Keep Reduced. Only the small launch runtime changed:
`20261102T111849Z-build-bridge-runtime-7f56a4f6064e/candidate`, SD2 release
`7ea6f757…`; transport 5,918 bytes, reconstructed 359,885 bytes. Game release
`8db60fab…` was reused without a large write. Game candidates on SD2 are 8db
and b749, with obsolete eba removed under `20261102T1104-sd2-retention/`.

The next source batches exact liquid-grid geometry retention with an optional
four-tick liquid texture cadence and exact weighted-palette calculations.
Six targeted sea tests passed, including visibility boundaries and reload
identity; native Kerwan capture `20261102T112612Z-vertex-data-render-72d60465aa4d`
matched the prior frame exactly. Matched native performance
`20261102T112807Z-vertex-data-render-002a9154456c` was 306.097 versus 311.121
FPS, inconclusive for ARM; no physical result for this source yet.

**Latest Kerwan/Metropolis (level 03), 2026-11-02 11:02 UTC:** Physical run
`20261102T110033Z-device-game-aebcbd0cc826` measured 29.607 FPS, late present
windows 29.5/29.8/29.5 FPS, and 58.749 actual game ticks/s. The tick target is
met; >30 FPS remains open. Peak worker cgroup was 539,639,808 bytes of
629,145,600, failcnt 0; controller, loop and foreground teardown passed.
Candidate `20261102T105254Z-build-daf18f913614/candidate` is device release
`8db60fab…`. The 8,704,899-byte delta was staged in tmpfs and cleaned; the
runtime image was reused without copying or rescanning the game data. SD2 has
three game candidates; delete the oldest (`eba602f9…`) before publishing the
next. Host source includes the exact particle-angle and shrub-sway caches.

**Latest Kerwan/Metropolis (level 03), 2026-11-02:** Physical run
`20261102T104502Z-device-game-2d927363d842` measured 29.603 FPS, late present
windows 29.5/29.5/29.8 FPS, and 57.808 actual game ticks/s. The tick target is
met but >30 FPS remains open. Peak worker cgroup was 543,981,568 bytes of
629,145,600, failcnt 0, with clean controller, foreground and loop teardown.
The latest game candidate is `20261102T103813Z-build-6a258552b094/candidate`,
device release `b7491480…`; runtime candidate is
`20261102T102356Z-build-bridge-runtime-030cf0ec7c09/candidate`.
Deployment staged 7,062,601 bytes in tmpfs and cleaned them; the existing
runtime image moved without copying. The run reused dataset provenance without
rechecking game data and omitted repeated system inventories. SD2 retains this
game candidate and one prior backup; the oldest backup was removed under
`work/handheld/20261102T1048-sd2-retention/`. Current device address is 192.0.2.6.
The next source caches the 256 possible particle angles and shrub-sway values
using the original expressions. Focused exhaustive tests passed; native Kerwan
capture `20261102T104919Z-vertex-data-render-a098e0104947` was pixel-identical
to the prior capture. Matched native performance
`20261102T105146Z-vertex-data-render-d6d0e7e14e83` measured 311.121 versus
302.060 FPS (+3.0%); the physical effect is not yet measured.

**Scene correction, 2026-11-02:** Level 01 is Novalis; Kerwan/Metropolis is
level 03. Earlier entries below that call level 01 Kerwan are mislabeled.
The actual level-03 physical baseline `20261102T060419Z-device-game-ae6618679eb7`
measured 21.933 FPS, 22.0/22.0/21.9 late present windows and 43.865 actual
game ticks/s. The recent 30.114/30.798 FPS runs are Novalis, not Kerwan.
The user-requested Kerwan >30 FPS and 57–63 Hz target remains open.

Best actual Kerwan 192p physical run `20261102T095239Z-device-game-916f5087d59d`
measured **29.40 FPS**, 29.1/29.5/29.6 late windows and **57.544 actual
ticks/s**. The tick gate is met; every late FPS window remains below 30. Peak
cgroup was 513.83 MiB against a 600 MiB limit, failcnt 0. Candidate
`20261102T094447Z-build-325c0b0d5386/candidate` includes the typed target-list
group pruning, folded caster ordering and air-traffic allocation reduction.
Deployment `20261102T095209Z-deploy-0afae1a5a156` staged 9,493,650 bytes in
tmpfs and cleaned it; output and the reused runtime remain on SD2.

Earlier actual Kerwan 192p physical run `20261102T092913Z-device-game-142578f7d2b2`
measured **29.02 FPS**, 29.0/29.1/29.0 late windows and **56.982 actual
ticks/s**. Peak cgroup was 517.28 MiB against a 600 MiB limit, failcnt 0.
Candidate `20261102T092218Z-build-afe7ee7ad50b/candidate` reuses safely retired
palette snapshots by repairing chunks changed since each buffer's publication;
539 buffers were reused over nine measurement windows, with no hint fallbacks.
Native capture `20261102T091930Z-vertex-data-render-03649e7f855c` matched its
reference pixel-for-pixel. Deployment `20261102T092844Z-deploy-3b7b6bc5c25b`
staged 8,734,961 bytes in tmpfs and cleaned it; output and the existing runtime
remain on SD2. The >30 FPS and 57–63 actual ticks/s gates remain open.

Earlier actual Kerwan 192p physical run `20261102T091019Z-device-game-b8f8c86d5d38`
measured **28.50 FPS**, 28.4/28.4/28.6 late windows and **56.925 actual
ticks/s**, with CPU/GL timing diagnostics disabled. Peak cgroup was 516.04 MiB
against a 600 MiB limit and failcnt 0. Game candidate
`20261102T090338Z-build-f0b656cd26be/candidate` is release `44644c3c…` on SD2.
The deployment `20261102T090953Z-deploy-57640ca7a79b` staged 5,602,757 delta
bytes in tmpfs and cleaned them, retaining the 90.74 MB reconstructed release
on SD2 and reusing the existing runtime image without copying it. It includes
guarded world-index publication and per-view projection constants. The >30 FPS
and 57–63 actual ticks/s gates remain open.

Earlier actual Kerwan 192p physical run `20261102T083957Z-device-game-aba8d945227b`
measured **28.40 FPS**, 28.3/28.3/28.6 late windows and **56.127 actual
ticks/s**, using the same candidate as the run below with detailed CPU and GL
diagnostics disabled. Independent present and game-counter measurements remain
enabled. It reused the deployed game and runtime without new device writes.
Diagnostic run `20261102T085013Z-device-game-3dec560329ad` fixed missing
PostUpdate timings: inclusive CPU/frame was 1.56 ms publishing static objects,
1.24 ms object occlusion, 1.07 ms gameplay upload, 1.00 ms palette upload and
0.48 ms world-index compaction. Its instrumented FPS is not comparable.

Earlier actual Kerwan 192p physical run `20261102T083047Z-device-game-79066e1f9368`
measured **27.51 FPS**, 27.4/27.5/27.6 late windows and **55.015 actual
ticks/s**; engine fixed-schedule ticks were 60.01 Hz and are not the gameplay
counter. It used direct presentation, no moby metal, and the producer dirty
ranges for animation, actor records and particle buffers. Its sparse hints
matched on 240 updates per 60 frames with zero fallbacks; the frame capture is
coherent. Candidate `20261102T082358Z-build-97a1a4ac2f11/candidate`, runtime
`20261102T080434Z-build-bridge-runtime-fdf63970ea52/candidate`. SD2 delta
transport was 9,463,447 bytes; the resulting device release is 90,734,624
bytes. The existing runtime image was reused with zero bytes copied.

Previous actual Kerwan run `20261102T075815Z-device-game-18d23e2f8a4f`
measured **27.117 FPS**, 27.1/26.9/27.3 late windows and **54.233 actual
ticks/s**, using `RERAC_HANDHELD_DIRECT_PRESENT=1` and
`RERAC_HANDHELD_DISABLE_MOBY_METAL=1`. The direct present path retains matching
native HUD/text pixels; disabling metal removes reflective highlights. Runtime
candidate `20261102T080434Z-build-bridge-runtime-fdf63970ea52/candidate` and
game candidate `20261102T074322Z-build-c08c43ad278f/candidate` support this run.
The shared device runtime image was reused without copying. Diagnostic-only
run `20261102T080540Z-device-game-8611d2427e45` found 2.832 ms CPU/frame in
vertex-data changed-row scanning; its FPS is not comparable to normal runs.
New guarded producer dirty ranges for palettes and actor records gave matching
native capture `20261102T081540Z-vertex-data-render-7d54fb23f1b3` and native
295.728 versus 287.378 FPS in the same screen; the subsequent handheld result
above also includes particle-buffer hints.
The following paragraphs retain earlier evidence in chronological context.

Earlier actual Kerwan 192p physical run `20261102T072609Z-device-game-d37c35df03bb`
measured **26.448 FPS**, 26.4/26.3/26.6 late windows and **52.697 actual
ticks/s**. Retained HUD reuse and the wrench target-list reduction produced a
meaningful gain. Same-binary 160p `20261102T073047Z-device-game-174baed8a771`
measured 26.453 FPS / 52.839 Hz, effectively unchanged; keep 192p.
The next candidate contains an opt-in single-pass presentation experiment.
Native 4:3 HUD/text capture `20261102T073705Z-vertex-data-render-05fab98d0f90`
was pixel-identical to the prior path; native FPS 287.378 vs 281.448, with
physical effect unmeasured. The explicit exploratory option is
`RERAC_HANDHELD_DIRECT_PRESENT=1` and requires the client-only runtime candidate
`20261102T074229Z-build-bridge-runtime-72b1d582bb4d/candidate`.

Latest actual Kerwan physical run `20261102T070157Z-device-game-d3473def2d42`
measured **24.450 FPS**, 24.4/24.5/24.6 late windows, **48.900 actual ticks/s**
and 521.83 MiB peak cgroup. Long vertical ground probes now reuse their bounded
cache and offscreen object records are deferred until visible. Next source
avoids the wrench's unused target-list build and narrows retained HUD image
invalidation; retained cameras remain active during visibility before the
Last-stage render decision. Focused tests passed. Native level-03 HUD captures
`20261102T071154Z-vertex-data-render-19c0983d3bf7` and
`20261102T071508Z-vertex-data-render-7e5cdd0561d6` were pixel-identical.
Native performance `20261102T071657Z-vertex-data-render-0f9ef5156188` measured
281.448 FPS vs 271.850, with 120/120 retained HUD views reused in steady state.
These changes remain unmeasured on the handheld.

Latest actual Kerwan physical run `20261102T064129Z-device-game-4b95b9a5ab5b`
measured **24.227 FPS**, late windows **24.1/24.3/24.3 FPS**, **48.455 actual
ticks/s** and 522.74 MiB peak worker cgroup. It includes the indexed class
dispatch and shared exact flyer rotation cache. The next source adds bounded
long-vertical collision caching and deferred offscreen GPU-record publication;
focused tests passed. Level-03 native captures `20261102T064952Z-vertex-data-render-eed19b5c41ec`
and `20261102T065018Z-vertex-data-render-7834932ccbdb` were byte-identical.
Native run `20261102T065233Z-vertex-data-render-a0c1891be3e2` measured 276.518
FPS versus 266.845 baseline; no physical result exists for these latest changes.

Latest Kerwan candidate `20261102T062237Z-device-game-6e151982a663` measured
22.157 FPS, 22.2/22.1/22.2 late windows, 44.315 actual ticks/s and 522.21 MiB
peak worker cgroup; its reusable runtime image copied zero bytes. It includes
the packed fixed-prop bank and exact help/traffic changes. The next source adds
an indexed class-update lookup and shared flyer rotation cache: focused tests
passed, and native level-03 comparison `20261102T062941Z-vertex-data-render-1a202f3771ed`
versus `20261102T063021Z-vertex-data-render-49d46e60a9ec` reduced dispatch
from 1.350 to 0.514 ms/tick and raised native FPS 253.587 to 266.845. Physical
effect is still unmeasured. Keep level names and IDs together in test tickets.

SD2 cleanup removed 115 obsolete releases and 20 duplicate runtime images,
preserving the two previous game candidates, the current candidate, required
runtimes, shared dataset and user content. Both latest runs moved the existing
runtime image without copying it. Current device IP is 192.0.2.6, pinned to
the previously known handheld SSH key. No repeated dataset hash is authorized.

Updated 2026-11-02 05:08 UTC. Read [AGENTS.md](../../AGENTS.md) first. The complete commands
and renderer design are in [render-backends.md](render-backends.md); test policy
is in [testing.md](testing.md). This note records current changes, evidence and
limits without requiring the ignored local reports.

## Environment and recent changes

The workspace can open at parent `ratchet/`: `rerac/` is this game repository,
and `rerac-launcher/` is separate. All builds/dependencies run in rootless Podman
dev containers. Installed versions/native saves remain outside this checkout.

From the host checkout root, normal play is:

```sh
MESA_GL_VERSION_OVERRIDE=3.2 .devcontainer/play.sh gl
```

This uses controller-aware `rerac-play`, a release build, persistent host
`work/play/memcard` and the host timezone. Development uses `rerac-dev` and
explicit test isolation; do not use the play card for QA. The backend guide
contains setup, fixture-enabled checks and private-display commands.

| Local commit | Implemented behavior |
|---|---|
| `d4c3e6e` | Native GLES 3.2, PS2 screen-affine varyings, compatible GL resources/menu composition, real MSAA, EGL presentation and upload/render-schedule optimizations |
| `bab9795` | Opaque presentation of boot framebuffer pictures; separate controller play-container helper |
| `37350e1` | Persistent play memory card, exec-time overrides for older containers, host timezone forwarding |

The renderer uses Bevy 0.19.1 / wgpu 29.0.4. Exact Naga/wgpu-hal 29.0.4 sources,
licenses, checksums and reconstructible patch are in
[vendor/README.md](../../vendor/README.md). Reassess those fixes when upgrading.

**Resumed loop, 2 November:** the device is reachable at `192.0.2.6`. Follow
the SD2 retention and low-write policy in `kerwan-optimization-loop.md`:
active candidate plus at most two older backup candidates, one needed runtime
image, shared dataset and user content preserved. Historical inventories below
do not describe the current device.

The retained small-FX path now uses explicit mesh-local vertex IDs, so shared
mesh slabs cannot shift uniform-bank indexing. The focused feature test passed.
Matched deterministic GLES captures of the prior frozen candidate and current
source, `20261102T050536Z-vertex-data-render-a9d589f5ad85` and
`20261102T050611Z-vertex-data-render-c48532abb51a`, passed with four retained FX
meshes active; five of 307,200 pixels differed by at most one channel step.
The prior timed native screen `20261021T052933Z-vertex-data-render-bd620b6ce4e5`
showed mesh changes falling from 3.9 to 3.0 per native frame; no handheld
result exists for this FX change. A safe owned-runtime image rename is now
implemented in `tools/handheld/src/presentation_run.py` and passed three focused
synthetic harness cases in `20261102T050512Z-harness-4694e61c56c5`. It still
needs its first physical use. The new `harness --harness-filter` option selects
focused synthetic tests; no dataset rehash was performed.

**Current Kerwan physical result (21 October, 05:23 UTC):**
`20261021T051836Z-device-game-6554e89e97e8` ran at **29.85 presented FPS**
and **56.973 actual Game::counter ticks/s**. Final five-second windows were
**29.1/30.0/30.3 FPS**; both the all-late-windows >30 FPS requirement and the
57..63 Hz tick band remain open. This candidate combines the lean filtered moby
run-list builder with a 16-KiB uniform bank of each fixed baked prop's LOD/fog
word, replacing a per-vertex texture read. The focused tie-LOD test and native
GLES screen `20261021T050719Z-vertex-data-render-d1a450afb1d5` passed; its
capture was exactly pixel-identical to the prior screen. ARM build
`20261021T051012Z-build-b88fb40e8500`, pinned-image ABI
`20261021T051715Z-abi-f9c446dcccec`, delta deployment
`20261021T051751Z-deploy-00eef58ebd4f`, and device lifecycle passed. The
transfer was 9,970,152 bytes. Peak cgroup use was 553,828,352/629,145,600 B;
SD2 remained mounted read-write with 2,747,465,728 B free after cleanup. Data
reuse was metadata-only, with no full rehash. Late main state/fixed and
spawn/post averaged 13.405/11.215 ms per frame; render prepare-assets and
submit averaged 4.520/18.985 ms on the overlapping render thread. The
run-list builders consumed 0.786 ms/tick full and 0.391 ms/tick filtered.
The exact-output uniform change yielded only a small physical FPS gain.

**Prior Kerwan result (21 October, 04:46 UTC):** the preceding
physical 192p candidate, `20261021T044344Z-device-game-6a9d6a9d362d`, ran at
**29.652 presented FPS and 57.971 actual game ticks/s**. Final five-second
present windows were **28.6/30.0/30.1 FPS**, so the user's requirement of
>30 FPS across late windows is still open. The candidate disabled unused Bevy
pointer picking and iterated only visible, palette-reading mobys during pose
evaluation. Three focused animation tests and the metadata-only native GLES
screen `20261021T043445Z-vertex-data-render-a8ee5598262c` passed; its
capture was pixel-identical to the prior control. ARM build
`20261021T043705Z-build-2de0fc3c8881`, ABI
`20261021T044303Z-abi-b8b837b9a694` and delta deploy
`20261021T044319Z-deploy-ddbfb81f7f88` passed. Physical image/logs, memory
(552,513,536/629,145,600 B cgroup), SD2 mount, native-menu and owned-run
cleanup passed. Data reuse was metadata-only, with no full rehash. Late
main state/fixed and spawn/post averaged 14.979/10.527 ms per frame;
render prepare-assets/resources/bind/submit averaged
4.717/1.793/1.170/18.254 ms on the render thread. These stages overlap.
Static moby publication was 1.50–1.58 ms/frame, palette upload
0.82–0.91 ms/frame. The preceding cold-polling candidate
`20261021T042327Z-device-game-93f5b0ab2cdd` ran at 29.419 FPS /58.705 Hz
with final 28.3/29.7/30.1 windows, but raised physical static publication
to 1.66–1.74 ms/frame; that polling change was reverted before the latest
build. The engine's `HeroWorld` wrapper was then found to omit delegation of
`projected_run_list`; its default rebuilt the full list twice per tick. A
focused test and local screen found that lazy per-group relevance scanning
regressed builder time, so it was removed. The lean filtered builder and
corrected delegation passed focused tests and native GLES screen
`20261021T045855Z-vertex-data-render-1d80abfebcff`, with an exact prior
capture and no errors. Native builder time fell from 0.059–0.062 to
0.053–0.054 ms/tick; this is directional and too small alone to close the
physical late-window gap. It was subsequently combined with the prop uniform
bank and tested physically in the current result above.

The September [orchestration handbook](../plan/orchestration.md) is historical,
including its model names, macOS paths, no-commit claim and fixed build rules.
This work used GPT 6.1 Sol xhigh for planning/coding and GPT 6 Luna for independent
verification at the user's request. Current session/user instructions govern
future model roles, delegation and commits; inspect Git state rather than
assuming the older uncommitted snapshot.

## RG40XX H / muOS port

Updated 2026-10-20 18:43 UTC. **The >30 FPS physical feasibility milestone
passes**, including a strict 45-second run and the same-candidate 90-second
confirmation. Goal controller marked this feasibility objective complete at
06:11 UTC after the final evidence check. **60 FPS remains the optimization target.** The user accepts graphical
tradeoffs and prioritizes memory/performance before remaining controls/audio/
packaging. The [performance report](../plan/rg40xxh-performance-2026-10-20.md)
owns exact results and reproduction; use the [iteration workflow](handheld-iteration.md)
and [process review](../plan/development-process-review-2026-10-19.md).
For the current Kerwan >30 FPS objective, the user's agent roles and
no-repeat-full-verification rule are in the
[Kerwan operating model](kerwan-optimization-loop.md). Follow that file before
running another device benchmark.

**Latest Kerwan control, 23:05 UTC:** borrowed pre-hero scene and lazy indexed
carrier lookups passed focused tests, a pixel-identical native screen, and one
physical run `20261020T230534Z-device-game-4490d7814ba1`. The device measured
**26.382 FPS / 52.764 actual game Hz**, with final successful-present windows
25.4/26.5/27.2 FPS. Hero scene/carrier preparation fell from 0.592/0.538 to
0.000/0.001 ms per tick; main state/fixed fell from 20.176 to 17.321 ms per
frame. Render submit remained 19.326 ms, so the >30 FPS / 57..63 Hz goal is
still open. The run had a coherent image and clean memory/menu/lifecycle,
using metadata-only dataset reuse. ARM build
`20261020T225739Z-build-2fe00afd6a45`, ABI
`20261020T230445Z-abi-ea9a6b369874`, and 8,993,974-byte delta deploy
`20261020T230503Z-deploy-d876e14ccbda` passed. SD2 had 214,171,648 bytes
free after this run; preserve all user data and reclaim only exact duplicate
completed runtime images when space is needed.

The optional 160p resolution (213×160 on the 640×480 display) passed focused
display tests, a coherent native GLES screen
`20261020T231202Z-vertex-data-render-e20292073211`, and physical run
`20261020T232836Z-device-game-596ef4a8a3e8`. It measured **26.396 FPS /
52.793 actual game Hz**, effectively unchanged from the same-source 192p
control above (+0.015 FPS / +0.029 Hz), with final present windows
25.2/26.7/27.2 FPS. The image is coherent but softer; main state/fixed and
spawn/post were 17.550/11.453 ms, render prepare/resources/bind/submit
4.633/2.323/1.299/18.926 ms. Lowering resolution alone is not a useful
Kerwan performance lever. Build `20261020T231533Z-build-58f2e58e1a5f`, ABI
`20261020T232237Z-abi-d78b176eb7d8`, game delta deploy
`20261020T232250Z-deploy-e57126f498cb`, refreshed runtime client
`20261020T232423Z-build-bridge-runtime-f14d267bb57e`, scoped client delta,
and runtime-only deploy `20261020T232552Z-deploy-26d682a882e3` passed.
The physical run has clean image, logs, memory, loop/foreground and native-menu
lifecycle; SD2 had 279,183,360 bytes free afterward. Dataset reuse was
metadata-only. Before that run, cleanup
`20261020T232736Z-runtime-copy-cleanup-cbbbb438ec28` reclaimed four exact
finished runtime-image copies (221,593,600 bytes), preserving all releases,
metadata, captures, dataset and saves. The next effort targets shared CPU work
in simulation/PostUpdate; retain 192p as the performance/quality control.
The workflow reviewer stays strictly on iteration process, separate from code
optimization ideas.

**Latest Kerwan 192p candidate, 23:49 UTC:** an upload-pool admission change
retained large returned buffers and eliminated the prior one allocation per
frame. The physical run `20261020T234946Z-device-game-1ed9e932f3eb` passed
at **26.611 FPS / 53.221 actual game Hz**, only +0.229 FPS / +0.458 Hz over
the 192p control. The final present windows were 25.5/26.8/27.5 FPS.
Late upload-pool counters were 540 reuses, zero allocations or evictions, and
655,360 retained bytes over 60 frames. Late main state/fixed and post were
17.751/10.583 ms; render prepare-assets and submit were 4.468/18.956 ms.
The new moby-loop split found 0.112 ms/tick in animation advance, **3.024 in
class dispatch**, 0.336 in matrix rebuild, and 0.061 in grid update. Exact
world-line repeats accounted for 0.427 ms/tick of the 0.440-ms world walk;
any result cache needs explicit lifetime/mutation safety. The next code effort
should target dispatch/collision and renderer CPU work, not matrix/grid or
another resolution cut. Build `20261020T234120Z-build-0afe3a794209`, ABI
`20261020T234825Z-abi-db50e48bf0b6`, and game delta deploy
`20261020T234846Z-deploy-86c82cfac6b6` passed. Runtime release was reused.
Focused feature-matched tests passed. Image, logs, memory and menu/loop
lifecycle were clean; data reuse was metadata-only. SD2 had 121,241,600 bytes
free afterward, below the next run's 122,507,264-byte run-image-plus-reserve
guard. Before another physical run, use the existing guarded exact-duplicate
runtime-image cleanup on one or more completed owned runs; preserve releases,
dataset and user files. The ARM build requires the actual inspected existing
`rerac-handheld-device` Podman image ID passed as
`RERAC_HANDHELD_IMAGE_ID`; the first build invocation stopped at provenance
preflight because the older container did not carry that variable.

**Latest Kerwan 192p device result, 00:07 UTC October 21:** lazy per-tick
decoy-class target indexing passed its feature-matched focused test, ARM build
`20261020T235922Z-build-774b93e59327`, ABI
`20261021T000627Z-abi-49d7dfcc73bb`, 9,227,320-byte game delta
`20261021T000639Z-deploy-54139500a8b2`, and physical run
`20261021T000734Z-device-game-2d1d72698140`. The 15-second level-1 sample
measured **26.518 FPS / 52.970 actual Game::counter Hz**; the last three
successful-present windows were 25.4/26.8/27.4 FPS. Compared with the
same-settings 23:49 control, moby dispatch fell from 3.024 to 2.831 ms/tick,
but frame rate changed by -0.092 FPS; other CPU stages rose within run noise.
Late main fixed/post were 17.772/10.803 ms per frame, render
prepare-assets/submit 4.419/18.817 ms. The image was coherent; cgroup peak
552,751,104 B of 629,145,600 B, with clean app/menu/loop lifecycle. SD2 had
182,845,440 B free after the run. Dataset check remained metadata-only.
The next frozen candidate is a fixed baked terrain LOD1 experiment, selectable
through the renderer profile; validate its native image before ARM promotion.
Native LOD1 screen `20261021T001220Z-vertex-data-render-f43f7d667a59`
passed at 192p with all 150 visible terrain fragments on LOD1 and zero
fragments requiring LOD0 fallback. The same-binary LOD0 control
`20261021T001656Z-vertex-data-render-f25eb449a387` used the explicit
`--baked-terrain-lod 0` runner option and showed 150 LOD0 fragments. Both
images were coherent without obvious gaps; 96,081 of 307,200 pixels differed,
confined to the lower scene, with mean absolute RGB deltas under two levels.
The first attempted environment override was cleared by the native runner and
produced an identical LOD1 image; it is not a control. The explicit option
records and applies the override after environment isolation.

The LOD1 ARM candidate `20261021T001812Z-build-b84a3b69cd2e` passed target
ABI and an 8,113,953-byte delta deploy. Its first device request stopped before
launch because the ABI receipt omitted the inspected build image ID; a second
ABI receipt with the same ID enabled reuse without rebuilding or redeploying.
The successful physical run `20261021T002728Z-device-game-f27ea418f1d8`
measured **26.750 FPS / 53.499 actual Game::counter Hz** over 15 seconds, with
late present windows 25.5/27.1/27.6 FPS. All 150 visible terrain fragments
used LOD1, reducing the level's terrain triangles from 61,919 to 18,113, but
the end-to-end change from the LOD0 control was only +0.232 FPS / +0.529 Hz.
Its image and lifecycle were clean; cgroup peak was 550,219,776 B, and SD2
had 245,530,624 B free after the run. Data reuse remained metadata-only.

A same-executable asset-profile A/B turned off sparse palette and actor
updates. Build `20261021T003055Z-build-cde9fa572128` had the exact same
`rerac.aarch64` SHA as LOD1 and deployed with just 3,343 bytes transferred.
The matched physical run `20261021T003200Z-device-game-a462539a9e3e`
measured **25.308 FPS / 50.617 actual Hz**, with late windows 24.4/25.6 FPS.
Texture-upload calls fell from 15.46 to 9.42 per present, but upload CPU time
rose from 2.483 to 4.707 ms/present. The image/lifecycle were clean; peak
554,082,304 B with no cgroup failures. SD2 free fell to 94,896,128 B, below
the next run's 122,507,264-byte guard. The source profile now restores sparse
updates and LOD0; the device's latest lab release still contains the losing
sparse-off experiment until a new frozen release is published. The next
candidate adds opt-in Render whole-system and vertex-asset preparation clocks
to attribute the remaining ~8.2 ms/frame in PrepareAssets, Resources and
BindGroups. That diagnostic run's FPS will have instrumentation overhead and
must not be treated as a performance win/loss against uninstrumented controls.

The first opt-in timing build `20261021T003705Z-build-7692b4374f0f` passed
focused testing, target ABI, a 7,170,835-byte delta deploy and physical run
`20261021T004353Z-device-game-25565678c310`. Its 23.570 FPS / 47.140 actual
Hz is instrumented and **not comparable** with the normal controls. Late
Render markers remained PrepareAssets 4.490, Resources 2.344, BindGroups
1.339 ms/frame. Within PrepareAssets, vertex-data preparation cost 2.944
ms/frame, including 1.567 ms comparing changed rows across three sparse
assets, 0.359 ms packing and 0.889 ms submitting texture writes. The upload
pool had 596 reuses and zero late allocations; peak cgroup was 547,897,344 B.
Lifecycle was clean, SD2 free 157,384,704 B, and data reuse metadata-only.
The second physical diagnostic `20261021T005550Z-device-game-9f7eada79d5c`
again reported 13 Render systems, despite moving the wrapper to a last main
plugin. Its instrumented 23.550 FPS / 47.100 actual Hz is not comparable to a
normal run; PrepareAssets/Resources/BindGroups were 4.609/2.340/1.331
ms/frame. Vertex-data preparation cost 2.980 ms/frame, including 1.632 ms
in changed-row comparisons, 0.346 ms packing, and 0.876 ms texture writes.
Image, memory (549,367,808 B peak), and lifecycle were clean; SD2 free was
218,628,096 B, with metadata-only data reuse. The missing system names were
caused by `view_bindings::install` initializing Render early while replacing
unused Bevy lighting systems. Bevy moved most systems into its executable;
`graph().systems.iter()` at the late hook saw only later additions.

The corrected diagnostic wraps the initial Render graph immediately before
that compatibility cleanup, then later additions in the render sub-app's last
plugin finish. Native coverage screen
`20261021T011003Z-vertex-data-render-b1b0b0f01d16` passed with metadata-only
fixtures and actual Mesa GLES 3.2: 257 initial and 14 later Render systems,
including `prepare_assets<GpuVertexData>` at 0.090 ms/frame on native. The
first native attempt `20261021T010326Z-vertex-data-render-60606bffc06b` had
only 14 and was rejected before ARM promotion. The native harness now has an
explicit `--whole-system-timings` option and coverage gate. Next run one
physical diagnostic to rank expensive Render systems, then disable whole-system
timing for performance candidates. Native FPS is directional only.

Physical full-Render trace `20261021T012200Z-device-game-927bbc2a158a`
passed on Mali-G31 after ARM build `20261021T011316Z-build-58c8a615f590`,
ABI `20261021T011916Z-abi-3d8d0c07b305`, and 8,771,214-byte delta deploy
`20261021T011926Z-deploy-7eb82e13c6fc`. Its **instrumented** 23.413 FPS /
46.825 actual game Hz are not a normal-clock optimization comparison. In the
last 60-frame window, `render_system` cost 18.292 ms/frame wall, vertex-data
asset preparation 2.957, applying extracted commands 2.109, mesh allocation
0.816, and CPU light-cluster preparation 0.630. Broad stages were extract
commands 2.153, PrepareAssets 4.685, Resources 3.619, BindGroups 1.899,
render submit 18.369 ms/frame. The full trace covered 257 initial and 13 later
Render systems. Image and menu/loop/memory lifecycle passed; cgroup peak was
550,305,792 B, SD2 free 279,052,288 B. The first attempt stopped before
launch at the SD2 space guard; cleanup
`20261021T012131Z-runtime-copy-cleanup-e6c4662bad61` reclaimed only four
verified duplicate runtime images (221,593,600 B) with a retrieved journal.
No data rehash occurred.

The next normal-profile candidate keeps sparse uploads, replaces the costly
16-byte row-boundary scans with exact 256-byte block comparisons, and skips
Bevy CPU light-cluster preparation on ReRAC's no-Bevy-light GL views. The
`whole_system_timings` profile flag is now false. Qualify exact sparse span
parity and a coherent native scene, then build one ARM candidate and compare
against the same-settings `20261021T000734Z-device-game-2d1d72698140` control
(26.518 FPS / 52.970 game Hz). Only the physical normal-profile run can
establish an FPS improvement; the 0.630-ms cluster and 1.632-ms changed-row
figures are instrumented ceilings, not promised gains.

That normal candidate passed focused sparse-span parity tests and native GLES
screen `20261021T012851Z-vertex-data-render-020db26f0a02`. Its physical run
`20261021T013753Z-device-game-48752bf9f45e` measured **27.146 FPS / 54.159
actual Game::counter Hz**, final present windows 25.8/27.3/28.0 FPS, versus
26.518/52.970 for the same-settings control. The image, memory and lifecycle
passed; peak was 562,778,112/629,145,600 B, with metadata-only data reuse.
Late render resources fell to 1.746 ms/frame; PrepareAssets was 4.782,
render submit 17.667 and gameplay tick 14.894. Build
`20261021T013114Z-build-7555132e11c0`, ABI
`20261021T013704Z-abi-f695a54496cd`, and 8,258,511-byte delta deploy
`20261021T013719Z-deploy-8cbbc5616181` passed. A guarded cleanup
`20261021T014320Z-runtime-copy-cleanup-098a5b4969dd` then reclaimed four
exact duplicate finished runtime images (221,593,600 B), with retrieved
receipts; SD2 free rose to 341,606,400 B. All releases, data, saves, logs and
captures were preserved.

The filtered hero/item run-list and no-screen vendor-copy candidate passed
focused tests, native GLES screen
`20261021T014424Z-vertex-data-render-4e49f4f8ff26`, ARM build
`20261021T014717Z-build-935dd14abc26`, ABI
`20261021T015425Z-abi-63df6be83d73`, and 6,990,461-byte delta deploy
`20261021T015442Z-deploy-69fa80c67a42`. Its normal 192p physical run
`20261021T015541Z-device-game-f70715eca24a` was effectively flat at
**27.204 FPS / 54.208 actual Game::counter Hz**, final windows
25.9/27.4/28.1. Image, memory, lifecycle and metadata-only dataset reuse
passed; SD2 had 183,959,552 B free. Late render prepare-assets/resources/
bind/submit were 4.896/1.771/1.113/18.047 ms/frame. The next candidate
reused identical ground probes, read class-6 particle owner pvars directly,
and opted particle sprite buffers into sparse GPU updates while removing their
intermediate 98,320-byte clone. It records normal/additive sprite occupancy
every 60 frames. Focused creature/type-6/sky-star tests and metadata-only
native GLES screen `20261021T020203Z-vertex-data-render-39b305817bc5`
passed. ARM build `20261021T020511Z-build-03b233f04974`, ABI
`20261021T021214Z-abi-b7cc321d5689` and 8,027,909-byte delta deploy
`20261021T021230Z-deploy-1e25d047729e` passed. The normal 192p physical
run `20261021T021332Z-device-game-5e19ded6eb28` improved to **28.034 FPS /
55.802 actual game Hz**, final windows 26.7/28.2/28.9, versus the prior
27.204/54.208. It passed image, memory, menu/lifecycle and metadata-only
dataset checks. The additive particle group averaged 401.2 sprites and peaked
at 555; the normal group was empty, while each group still owns a 2048-quad
mesh. Sparse uploads wrote 6,419,840 B versus 58,982,400 B of full payload
over 60 frames. Late render prepare-assets/resources/bind/submit were
4.633/1.641/1.122/18.983 ms/frame; moby dispatch 3.259 ms/tick. The
guarded cleanup `20261021T020514Z-runtime-copy-cleanup-ec74d0bbb627`
removed three exact finished-run duplicate runtime images (166,195,200 B)
with retrieved receipts; SD2 ended at 191,266,816 B free. Next: use measured
particle occupancy to trim unused quad processing and pursue the remaining
roughly 2.34-ms/frame gap. The >30 FPS / 57..63 Hz goal remains open.

The particle-mesh/half-density candidate passed all eight type-6 particle
tests, both profile tests, and metadata-only native GLES 3.2 screen
`20261021T022619Z-vertex-data-render-65323f63a706`. ARM build
`20261021T022930Z-build-4e4832f4e264`, ABI
`20261021T023636Z-abi-7e517160a131` and 8,953,915-byte delta deploy
`20261021T023652Z-deploy-3c4fe471a381` passed. Physical level-1 run
`20261021T024056Z-device-game-86aa16601e21` measured **28.767 FPS /57.068
actual Game::counter Hz** with final present windows 27.8/29.0/29.4 FPS.
The tick band now passes; final windows and overall FPS remain below 30.
Image, memory (561,238,016/629,145,600 B), menu/cleanup and metadata-only
data checks passed. Early additive occupancy peaked at 1062, growing its mesh
to 1536 quads; late mean/max were 222/299, but the level-lifetime high-water
policy kept 1536. Late normal occupancy was zero on a 384-quad mesh. Sparse
particle writes were 5,816,736 B versus 58,982,400 B full over 60 frames;
late render prepare/resources/bind/submit were 4.737/1.781/1.153/17.641 ms
per frame. The capture retains recognizable terrain and models. The current
source candidate shrinks each mesh after a complete 60-frame quiet window and
skips expensive class-27 math for dropped sprites while advancing exactly
eight RNG steps per skipped sprite. All eight focused type-6 tests pass; the
metadata-only native GLES 3.2 screen
`20261021T024903Z-vertex-data-render-16b57a8b93fb` passes with a coherent
640×480 frame and no client errors. ARM build
`20261021T025158Z-build-c71011762670`, ABI
`20261021T025907Z-abi-43f61538c225`, and 4,302,521-byte delta deploy
`20261021T025922Z-deploy-e6df075324bd` all passed. The exact 192p physical
run `20261021T025957Z-device-game-7850e62e8ccd` improved only slightly to
**28.895 FPS / 56.991 actual game Hz**, with final present windows
27.7/29.1/29.6. It passed image (Mali-G31 GLES 3.2 coherent 640×480),
menu/lifecycle, metadata-only dataset reuse and memory
(562,647,040/629,145,600 B). SD2 free was 3,606,085,632 B. The late additive
group mean/max 214/291 used a 384-quad mesh; a blocking profile counted two
particle draws and 4,608 elements. Late render prepare/resources/bind/submit
were 4.931/1.765/1.176/17.867 ms/frame. Sparse updates still made 606 row
spans per 60 frames. The particle mesh shrink works but gains only 0.128 FPS
overall versus the previous 28.767/57.068 candidate. The >30 FPS goal and
57..63 Hz band remain open.

A bounded adjacent-row texture upload coalescer passed focused reconstruction
and native GLES screen tests, then failed its native measurement gate:
`20261021T031121Z-vertex-data-render-c7586383fadb` recorded 9,493 changed
row spans and exactly 9,493 texture writes over 75 diagnostic windows. No
driver calls were removed under the bounded byte policy. The experiment was
reverted before ARM promotion; the last physical candidate remains the source
baseline. The rejected five-second native request exited at argument parsing;
one actual ten-second native measurement ran. Next investigate a higher-impact
render cost without repeating this no-benefit coalescing path.

A metric-only native screen found 43 nonempty baked-prop cells and 26
size-safe, consecutive, neighboring edges. Exact visibility over three
60-frame windows identified six co-visible fixed pairs
(`20261021T031713Z-vertex-data-render-feebe7d60f87`). The six-pair
implementation passed its focused test and coherent native GLES screen
`20261021T032111Z-vertex-data-render-1fb0d5195539`: only 51 capture pixels
differed from the unpaired scene, by at most five channel levels. ARM build
`20261021T032338Z-build-1bee84f12935`, ABI
`20261021T032940Z-abi-e9a707642b02`, and 9,101,739-byte delta deployment
`20261021T033001Z-deploy-40e196a6a895` passed. Physical run
`20261021T033045Z-device-game-b3ac8c7cf717` drew 37 rather than 43 baked
meshes but measured **28.818 FPS / 57.437 actual game Hz**, with final
successful-present windows **27.6/29.1/29.5**. This is indistinguishable from
the unpaired 28.895 FPS and 27.7/29.1/29.6 windows. Late render
prepare/resources/bind/submit were 4.681/1.637/1.070/17.160 ms/frame; main
state/fixed and spawn/post were 16.041/10.540. Image, log, cgroup
(560,971,776/629,145,600 B), loop/menu cleanup, and metadata-only dataset
reuse passed. SD2 free was 3,446,308,864 B. The pairing code and its test
were restored to active source for the next combined candidate because render
stage time fell by about 1.2 ms while the paired-only main stage remained the
bottleneck; do not repeat pairing as a standalone experiment.

The combined six-pair and immutable static-line cache candidate passed focused
tests, native GLES, ARM build `20261021T034515Z-build-642e36c41e04`, ABI
`20261021T035217Z-abi-71d557c5d125`, and 9,515,709-byte delta deployment
`20261021T035232Z-deploy-afb84ec13677`. Physical run
`20261021T035340Z-device-game-0e3d9e0abfd1` measured **29.153 FPS / 58.107
actual game Hz**, final windows **28.0/29.5/29.8**: still below the >30 FPS
goal. The final cache window had 2,889 hits, 1,143 misses and 63 evictions;
static line-world walk cost was 0.027 ms/tick. Late main state/fixed and
spawn/post were 15.897/10.266 ms; render prepare/resources/bind/submit were
5.193/1.760/1.135/16.822 ms. Image, log, cgroup
(559,251,456/629,145,600 B), loop/menu cleanup and metadata-only data reuse
passed. The next source candidate moves game-backed attachment publication
after the fixed loop and removes the two unused Bevy light-visibility systems.
Its native GLES screen `20261021T035852Z-vertex-data-render-af84bfddbc58`
passed; physical performance remains unmeasured. A device-only 160p resolution
probe against the combined deployed binary
(`20261021T040212Z-device-game-ac8c0f753924`) measured 29.215 FPS and
58.097 actual game Hz, final 28.1/29.5/29.8 windows. This is indistinguishable
from 192p; do not repeat resolution reduction as a performance route for this
scene. A diagnostic-only split of static moby publication is in active source
and passed native GLES screen `20261021T040630Z-vertex-data-render-1da9e20c223e`.
Its last three publication windows had 18 watched and 912 driven mobys per
publication, with only 55–58 changed. Native per-publication cost split:
watched promotion ~0.001 ms, render key/publication ~0.095–0.101 ms,
animation drive ~0.050–0.052 ms. These native times are directional only;
the physical total was ~1.45–1.48 ms/frame. Keep the next optimization focused
on unchanged driven render keys, and preserve timely changes to moving objects.

SD2 had 86,867,968 B free after the latest run and no more eligible duplicate
transport archives. Guarded cleanup
`20261021T025008Z-data-stage-cleanup-80ef5ba93eaf` removed only the
3,674,438,545-byte *published duplicate fixture transfer archive* from its
owned SD2 stage, after checking its original completed checksum receipt,
manifest, host backup, published dataset, mounted SD2 and idle menu. Its four
receipts were retrieved/hash-verified; SD2 free is now 3,761,176,576 B. The
published dataset, stage metadata, all releases, user files and the original
host archive remain. This cleanup reused the existing complete data proof and
did not rehash the fixture archive or dataset.

**Kerwan changes the scope of that milestone:** a second strict 45-second
physical trace at level 1, same ARM engine/runtime and 192p settings, measured
17.744 FPS and 35.487 actual game ticks/s. Veldin's >30 FPS result is a
single-level feasibility pass, not a cross-level performance floor. The full
comparison and evidence are in the performance report. Prioritize Kerwan's
renderer/scene cost and memory before claiming broader 30 FPS playability.

**Previous Kerwan control, 21:28 UTC:** the physical candidate
`20261020T212352Z-device-game-19cfeab6b942` completed at **24.049 FPS and
48.098 actual `Game::counter` Hz**, with late 5-second present windows
24.3/24.7 FPS. This is only +0.161 FPS/+0.322 Hz over the prior completed run
`20261020T205748Z-device-game-29808ad58300` (23.888/47.776). The current
candidate added sparse placed-actor uploads and an exact-key rotation-row
cache: 10,601 nonzero-angle cache hits of 16,320 calls in the last 120 ticks;
the aggregate sparse vertex-data counter wrote 5.35 MB versus 51.12 MB full
payload per 60 frames. The last main state/fixed and PostUpdate costs were
21.729 and 11.569 ms/frame (the prior costs were 22.779 and 10.617), so the
main-stage total barely changed. Render prepare_assets/render_submit were
4.813/18.552 ms, versus 4.727/19.054 prior. Build
`20261020T211520Z-build-17b3fa398979`, ABI
`20261020T212232Z-abi-8bcd138cf2df`, and 8,882,235-byte delta deployment
`20261020T212245Z-deploy-ad2f4f4ad383` passed. The physical run's own
result and game-scope pass, with clean memory/loop/foreground/menu lifecycle,
Mali-G31 capture and metadata-only dataset reuse.
The previous run's successful remote evidence required host-only recovery from
a duplicate timing-file write; its original host `result.json` remains failed.
The target remains **>30 FPS and 57..63 actual game Hz** in Kerwan. The owner
is prioritizing a larger main-thread optimization. The
[operating model](kerwan-optimization-loop.md) keeps the workflow agent strictly
on build/deploy/benchmark process, separate from the shipped-code ideas agent.
One local Kerwan screen with Minimal geometry detail
`20261020T213121Z-vertex-data-render-e7e856592621` passed visually but ran
278.984 FPS versus 280.983 at Reduced, with no useful main/render-stage gain;
do not spend a physical run on that setting alone. The next code candidate
borrowed the live collision scene for the camera instead of projecting the
full table again after hero write-back. Focused rc-game tests and a matched
native scene passed. Its physical run
`20261020T214855Z-device-game-d5e6f585d41b` passed at **24.959 FPS and
49.918 actual game Hz**, versus 24.049/48.098 for the prior control. Camera
preparation fell from 0.865 to 0.280 ms/tick; main state/fixed fell from
21.729 to 20.305 ms/frame. Late successful present windows were
23.9/25.3/25.7 FPS. A diagnostic-only same-executable whole-system run
`20261020T215356Z-device-game-fdae3aea853d` attributed PostUpdate chiefly to
palette upload 1.660, gameplay static publication 1.476, moby occlusion 1.058,
and several smaller upload/particle systems; its instrumented FPS is not a
speed comparison. Same-executable parallel-main parameter runs with two and
four configured threads measured 23.811/47.621 and 24.089/48.179, both below
the serial control. Do not retry those scheduler parameters without new reason.
All these runs used metadata-only dataset reuse and passed memory, cleanup and
native-menu checks. The hero-preparation diagnostic and two safe data-walk
changes passed focused tests and a matched native scene, then physical run
`20261020T222429Z-device-game-1ba6646e2209` at **25.052 FPS and 50.103
actual game Hz**. Late hero preparation was 1.519 ms/tick: scene projection
0.578, carriers 0.533, remaining setup 0.398, pre-scene 0.010. This is only
a 0.093-FPS improvement over the prior control; late successful present
windows ended at 24.1/25.2 FPS. Build
`20261020T221603Z-build-9af5be081934/candidate`, ABI
`20261020T222308Z-abi-5c90f97cd401`, and 6,555,625-byte delta deployment
`20261020T222321Z-deploy-d2686164bba8` all passed. The captured scene,
memory, lifecycle and native-menu return were clean. The compact baked-prop
shader/vertex path, enabled by `fixed_baked_props=true` in schema 21, passed
focused tests and a matched native Kerwan screen
`20261020T223214Z-vertex-data-render-1ad8360fe084`. Its physical run
`20261020T224331Z-device-game-bd11cfe82645` passed at **25.131 FPS and 50.262
actual game Hz** with late successful present windows 24.1/25.4/25.9 FPS.
The change was only +0.079 FPS/+0.159 Hz over the prior physical control;
main state/fixed and PostUpdate remained 20.176/11.423 ms per frame, with
hero scene/carrier projections 0.592/0.538 ms per tick. Build
`20261020T223546Z-build-3b483122f67e`, ABI
`20261020T224138Z-abi-9a05abd28824`, and 7,468,172-byte delta deploy
`20261020T224149Z-deploy-93da40a1d515` passed. Captured scene, memory,
lifecycle and native-menu return were clean, with metadata-only dataset reuse.
The next candidate targets the two hero preparation walks. The >30 FPS and
actual 57..63 Hz Kerwan objective remains open.

### Current device and access

- SSH root/root at 192.0.2.11 works. The user restored access on October 20.
  Latest verified boot `99e94825-1813-45d5-a069-b86f862371ac`; actual official muOS
  launcher script hashes still match. Screensaver remains 0.
- Latest integrated inventory/menu proof is in
  `20261020T224331Z-device-game-bd11cfe82645`: real SD2
  `/dev/mmcblk1p1` vfat/rw, native menu stable, same boot, no owned processes
  or loops. Earlier guarded cleanup
  `20261020T213200Z-runtime-copy-cleanup-865148bb7a04` then reclaimed four
  exact finished runtime image copies (221,593,600 bytes), leaving
  **323,387,392 SD2 bytes free** at that point. Later exact-copy cleanups
  `20261020T215249Z-runtime-copy-cleanup-115a2ee3c796` and
  `20261020T215855Z-runtime-copy-cleanup-7b0fcfdc7dd9` reclaimed four more
  finished images each (221,593,600 bytes per batch). The latest threads=4
  run had **246,317,056 SD2 bytes free** before its own duplicate is reclaimed.
  The newest guarded cleanup
  `20261020T222822Z-runtime-copy-cleanup-f9eb5f964432` removed four more
  completed exact duplicate images (221,593,600 bytes), leaving **310,575,104
  SD2 bytes free** after the earlier physical run. The latest guarded cleanup
  `20261020T224619Z-runtime-copy-cleanup-2953cfe4ee6d` removed four exact
  finished runtime copies (221,593,600 bytes) after the compact-prop run,
  leaving **373,850,112 SD2 bytes free**.
  All cleanups preserved run metadata/captures, releases, dataset and saves. The prior
  `20261020T204930Z-runtime-copy-cleanup-e076e97a15be` reclaimed another four
  exact copies while the ARM build ran.
- **Use SD2 `/mnt/sdcard` for device task reads/writes**, with files confined to
  `/mnt/sdcard/rerac/`. No SD1/internal fallback. Preserve user data, saves,
  shared releases/dataset and incident evidence. Installed firmware reads and
  documented native OS IPC remain the existing exceptions.
- Today's MTP session failed with stale object handles; unmount/reopen failed
  to open USB001,018. Working SSH published small deltas. Do not spend an FPS
  experiment window repairing USB unless bulk transfer requires it.
- Host key file `work/handheld/access/ba753efa2015157bd094d405.known_hosts`, SHA
  `c753aa1ef1ffbfda40607c1f7ead044f87c1d998fa072da0bfb1fe527626c4a0`.
  Use sandbox escalation for Podman/LAN access when needed; it works.

### Performance proof and limits

| Strict physical run | Mean FPS | Actual game Hz | Last successful presents, FPS |
|---|---:|---:|---|
| `20261020T054522Z-device-game-cef0e6054103`, 45 s | 30.789563 | 58.202494 | 30.7 / 30.4 / 30.4 |
| `20261020T055546Z-device-game-d644633a8599`, 90 s | 30.467341 | 57.735778 | 30.3 / 30.5 / 30.3 |

Both fixed clocks are 60.002 Hz. Same immutable engine/runtime/dataset/settings;
only duration and owned run paths differ. Actual Veldin, 256×192 scaled640×480,
Reduced0.5/coarse props, AA/shadows/audio off, threads1, normal clocks. Full
2,938-file /4,209,359,527-byte verification in each; no exploratory session.
All measured stalls retained. Raw p99 intervals46.035/48.405ms; this is not a
locked30FPS floor. Actual clock is near the lower 57..63Hz accepted bound.

Both images visually reviewed (Ratchet/ship/robot/world/sky; visibly pixelated),
full503/731-line client logs audited (four established optional-feature/XSETTINGS
warnings, no client errors), server fatal audits empty. Every client/application/
worker exit0/unforced; runtime, memory group, namespace, loop and foreground
cleanup pass. Sampled HWM561.340/561.063MiB; minimum MemAvailable352.395/351.469MiB;
max temperatures71.180/74.015C; worker cgroup peaks432.152/433.512MiB, memory and
memsw failcnt0. This does not establish whole-stack PSS/GPU650MiB, all levels,
audio, broad controls, packaging, long thermal soak or60FPS acceptance.

Original returned artifact tables contain48files but predate remote result.json.
New reusable `device-inventory` retrieves complete final tables/metadata and
both release hashes, then independently checks delayed stable native menu.
Strict45 final inventory `20261020T060526Z-device-inventory-63e95a6b65e3` has
48remainingfiles after exact runtime reclamation. Strict90 pre-cleanup inventory
`20261020T060617Z-device-inventory-10d5b60695a2` has49files; final060804 has48files/
936,151B after reclamation. Complete game/runtime releases have41files/90,516,720B
and13files/362,184B including metadata. All requested content hashes agree.
`access/review-192p-acceptance-20261020.py` reproduces the raw-evidence audit;
`access/192p-acceptance-20261020.json` and each `review-summary.json` record it.

Exploratory scout `20261020T053912Z-device-game-23b355f21d02` measured30.768778FPS,
actual57.694235Hz, late30.3/31.1/30.7 and clean lifecycle/menu. Its cached-input
mode remains target_met=false; it is not substituted for either strict pass.

Previous240p `20261019T045946Z-device-game-84be64778605`:30.120162FPS,
actual57.908011Hz, late29.9/30.0/30.2 FAIL. Previous480p
`20261019T050643Z-device-game-9cc03604c91e`:16.604196FPS, actual33.030808Hz,
late16.8/16.9/16.9 and delayed native-menu FAIL. Preserve the incident's run and
runtime image. Manual recovery does not repair that automatic-lifecycle failure.
The current192p and older240p candidates differ, so do not attribute their small
FPS difference solely to resolution.

### Immutable inputs and process improvements

All engine/runtime candidate IDs below have prefix `work/handheld/`.

| Input | Frozen candidate / proof |
|---|---|
| Current ARM control | `20261019T064236Z-build-8732ef8babfc/candidate`; ABI `20261019T065029Z-abi-a4a6b4778cee` |
| Current runtime | `20261019T064221Z-build-bridge-runtime-05ce9d09af69/candidate`; ARM/FAT `20261019T064251Z-bridge-vm-c68d2caf46fd`; independent verifier `20261019T065123Z-verify-runtime-047a0c8d5c21` |
| Dataset | `20261017T213033Z-device-data-ecc284e49a7d`; ID `2bb9b98383b7ccc84127e5891731463839828945e57772ff156618f8f61c05f0` |
| Current native reference | `20261019T063755Z-vertex-data-render-255ea750bc4c/candidate` |
| Prior deployed ARM | `20261019T045056Z-build-f7f828111e78/candidate`; release `c6bc82a1bc066b4331e2474a65f9489e8bba05238e7aee51ebdac36331b1b6e8` |
| Delta trial base ARM | `20261019T042313Z-build-76e50bbe29d8/candidate`; release `c011170902f190cd5561499e9af89ab51eb84d9cbb8a7db39ab30d285a72bf22` |

Current executable90,262,336B, SHA
`1dbb47383253f4f0dfa9c2bc0dea518e1d1219cc9b6393649e37b1f56fab34e3`.
Engine release `c64a91535847cafec7cae9c13484e0caf43db78a002b27d89c48c9ce907d5555`;
runtime release `c2e64307dafecf01b0a98dd552f2591b2d3ebd6beb1be4e9dd13bbe07e6a9d3c`.
SDK image `f2aedb2030ac03e82d9d5a8d870e361bf39e08db0fec18116df03cf6c7def82d`.
ThinLTO/codegen1/opt3 build took436.842s; no universal build-speed claim.

Renderer: framebuffer cache OFF; continuous updates, sparse palettes, world LOD
cache, CPU staging, empty-buffer skip, framebuffer-state reuse, actor arrays,
billboard cull, single-thread main/GL ON. Parallel poses, whole-system/CPU
instrumentation and transfer-reset skip OFF. Use frozen cfg, not current working
sources, as the settings authority.

- Real ARM decoder `20261020T052744Z-delta-verify-c48415cdf3dc` passes:9,268,074B
  reconstruct/hash-verify139,930,257B in1.084s; base verify0.549s/receive71.037s.
  No publication. Large SSH exec source now compressed/bounded while stdin
  remains the archive stream; owned SD2 argv remains visible.
- Actual engine publication `20261020T053637Z-deploy-f959ecb06c9e` used4,092,911B
  delta /4,216,465B wire /90,509,080B output,38reuse/1copy/1patch, reconstruct1.297s.
  Runtime `20261020T053748Z-deploy-b515be9e9ec7` transferred5,863B. Empty failed
  MTP stage053429 retains metadata only. Immutable bases preserved.
- Historical cold/warm exploratory sessions053011/053328 took183.693s/0.984s.
  The former two-hour expiry is removed. Current exploratory sessions reuse the
  prior verified run's receipts without rechecking dataset contents or file
  metadata. Keep prior receipts as provenance, not evidence of a new check.
- Separate symbols/strip-unneeded keeps runtime sections unchanged; target ABI
  passed. Do not claim RAM gains from symbol stripping. Dynamic linking was
  investigated; optimized delta publication is the selected initial approach.
- Native192p scene and regular-font text samples reviewed. Three native240p/192p
  samples each gave means334.505/337.898FPS, CV0.526%/1.094%, overlapping samples;
  no useful gain or Mali prediction. Frozen late1200 image matches old reference.
  Comparison `work/process-audit/20261019T063700Z-resolution-comparison.png`.
- Stable `test-quick/job/full --vertex-data-textures` feature selection avoids
  graph churn;14xtask checks and xtaskClippy pass. Warm five-case check0.79s.
  Latest harness `20261020T060225Z-harness-0b19d212c675`:225passed. Strict combined
  engine/game Clippy still reports unchanged baseline chunks/type-complexity
  lints in saves.rs/view_bindings.rs/world_indices.rs; see ARM lint-summary.json.
- User-requested GPT-6 Luna xhigh audit complete at
  `work/process-audit/20261019T053144Z/`. The tracked review preserves conclusions.
  Actual build/test/dependency work remains container-only.

### Exact cleanup and next action

Today's completed/retrieved/SHA-verified cleanup runs:
`20261020T052355Z-archive-cleanup-a9937e6e55ca` (published39,962,861B stage),
`052355Z-runtime-copy-cleanup-09528194f878` (old successful045946),
`054455Z-runtime-copy-cleanup-b72434ab95bf` (exploratory scout),
`055407Z-runtime-copy-cleanup-61ca6bfa4408` (strict45), and
`060639Z-runtime-copy-cleanup-5bb8b901cc38` (strict90). Prefix20261020T on short IDs.
Each runtime copy55,398,400B. Four receipts per cleanup retrieved/hash-verified;
exact paths/journals retained. Host backup remains
`20261017T061421Z-fetch-runtime-adeec2ca0a1f/inputs/weston_pkg_0.2.squashfs`, SHA
`0bccaeebc11296bb1fe4278c9677cb82965c5a04bcd63745fa09d78228bc1a93`.
Only duplicate transport/runtime files were removed; shared releases, all logs,
captures, metadata, dataset and user content stay. Final060804 inventory/status
above is authoritative after the final cleanup.

Current Kerwan experiment: use the latest physical stage timings and the focused
native whole-system result to pick one high-payoff code change, screen it locally,
then run one matched physical sample on a frozen candidate. Do not repeat a
passing benchmark solely for confirmation or rehash the unchanged dataset.
Do not infer A53/Mali performance from native Radeon or VM/software GLES rates.
Remaining controls/audio/packaging and whole-stack memory acceptance stay open.

The [archived handheld timeline](codex-handoff-history-2026-10-19.md) preserves
older evidence. Keep this handoff concise and replace current state instead of
prepending another chronological snapshot.

## Verified reference

Initial hardware: Fedora 43, Radeon 760M (Phoenix), Mesa 25.3.6, actual ES 3.2
confirmed in the game adapter log. Functional coverage included all 19 levels,
Vulkan controls, 2×/4×/8× MSAA, live AA changes, water, effects, shadows, cable,
menus and primary-window presentation. The optimized release repeated 19 GLES
levels plus 12 focused GLES cases and five Vulkan controls. This was not a full
playthrough or a guarantee for every ES device.

Performance reference: standard release, level 1, 960×720 / 4:3, Original AA,
shadows on, audio off, `RC_NOVSYNC=1`, normal wall-clock time and 45-second
`RC_SCREENSHOT_DELAY` runs on private 1280×960, 60 Hz Weston. Unset
`RC_SCREENSHOT_FRAME` and diagnostic quality/staging overrides; serialize runs
without competing builds/GPU workloads and record exact binary/assets/settings.
Discard only the documented first five-second warmup window. Three independent
GLES runs had medians 107.2–107.4 FPS and minimum 105.9; independent successful
HAL present rates agreed. These are update/present-call rates, not physical
scanouts or asynchronous GPU-completion timing. Preserve resolution, effects,
gameplay and timing when comparing candidates.

| Immutable local artifact under `work/build/` | Hash prefix | Evidence |
|---|---|---|
| `gles32-release/` | `8688461a` | Repeated release performance and 36 rendering checks |
| `gles32-release-bootfix/` | `70a10565` | Subsequent boot-opacity fix, default boot and persistent-card UI |

Keep each binary with its matching assets, licenses and `build-info.json`;
freeze new candidates in new folders. These ignored snapshots may not exist in
another checkout. Performance measurements belong to the first artifact.

The boot fix showed matching readable no-card prompts on GLES/Vulkan and a full
publisher-movie→title flow. A separate UI card test saved slot 0, then a new
process loaded it into Veldin with zero card errors; the 59,912-byte file passed
all 21 section CRCs. This used a validation card, not the user's card. Host/local
timezone context was checked separately after the initial UTC-dated test save.
Controller discovery/Bevy connection was verified; physical buttons were not
asserted. Detailed reproducible scope is in the backend guide.

## Limits and baseline issues

- Use exactly `WGPU_BACKEND=gl` for display-aware initialization. Mixed automatic
  selection retains Bevy's original path. `Gl` can mean desktop GL: verify the
  actual version. Mesa's desktop cap above exercises ES fallback; never fake ES
  capability with `MESA_GLES_VERSION_OVERRIDE`. Native ES 3.2 also needs eight
  storage buffers per stage; this does not provide WebGL 2 support.
- Host play currently uses X11/Xwayland; unattended validation uses private
  Wayland. Locked/occluded host sessions can throttle EGL. Capture only the game
  frame/window and do not unlock or capture the host desktop for tests.
- Exit 0 alone missed earlier readback failures. Check full logs, valid PNG
  dimensions and image content. Expected failed desktop-context probes before
  successful ES startup and a specifically established optional frontbin warning
  do not justify blanket suppression of graphics errors.
- One exploratory desktop-GL movie-transition capture failed with EGL
  `BadDisplay` during shutdown; it was preserved as a failure, not allowlisted.
  The later complete ES boot passed. Establish baseline/reproducibility before
  attributing future teardown failures to a new change.
- Fixture tests can return early without data. The performance pass recorded
  1,034 passed / four ignored with fixtures; GPU upload/readback and two later
  boot checks ran separately. This does not cover every optional fixture/branch.
- The repository-guard baseline is 7/8: existing respawn-probe references in
  `gameplay.rs` and `input_map.rs` trip the personal-path guard. Preserve the
  matcher and report that separately. Known Clippy warnings are not broadly
  suppressed. See [repository checks](../../tools/repo-checks/README.md).

Current switches: [dev-switches.md](dev-switches.md). Ignored `work/` reports
supplement these tracked instructions; they must not be the sole future handoff.
