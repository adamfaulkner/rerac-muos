# Kerwan performance operating model

Established by the user on 2026-10-20. This file governs the current Kerwan
performance effort alongside `AGENTS.md`, `handheld.md` and
`handheld-iteration.md`.

## Objective and ownership

- On 2026-11-02 the specified 15-second Kerwan scene passed the FPS/tick
  objective with explicit exploratory shrub omission: 32.459 FPS, late windows
  32.3/32.3/32.6, and 59.919 actual ticks/s. See the current handoff for the
  visual tradeoff, exact run and limitations; this is not an all-level or
  audio-enabled result. The optional foliage switch is not a default setting.
- Achieve **>30 FPS** in Kerwan/Metropolis (level 03) on the
  physical RG40XX H, with actual `Game::counter` speed in the established
  **57..63 Hz** acceptance band and final successful present windows >30 FPS.
- Historical entries below that call level 01 Kerwan are mislabeled: level 01
  is Novalis. Use level 03 for Kerwan and do not compare the two as one scene.
- Name the planet and numeric level together in every benchmark ticket and
  result summary. Check that pair against local level metadata before launch
  and the existing loaded-level log afterward; do not add a separate run or
  dataset verification.
- GPT-6-Sol xhigh is the implementation and improvement-loop owner. It writes
  all production code, decides experiments, reviews evidence, and communicates
  results. Only this owner changes code.
- A GPT-6-Astra xhigh ideas agent proposes high-level optimization ideas and
  investigation priorities. It does not implement changes. The owner provides
  fresh profiling and test evidence and consults it regularly.
- A GPT-6-Luna xhigh test agent compiles and runs only specifically assigned
  builds/tests/benchmarks, then retrieves and summarizes the results. It does
  not edit production code. The owner coordinates exclusive Cargo/GPU/device
  access and gives each test an explicit candidate, command and evidence goal.
- Every 30 minutes of active work, the owner consults a separate GPT-6-Astra
  xhigh workflow agent. The owner supplies a time-use summary for the previous
  30 minutes. This agent works **only on the development workflow**: elapsed
  build/deploy/launch/collection time, duplicate transfers and storage, redundant
  validation, test selection, handoff latency, and benchmark turnaround. It does
  not suggest game, renderer, graphics, simulation, or other shipped-code
  optimizations; those belong to the separate ideas agent and the owner. It
  proposes concrete process changes ranked by measured time saved. A Luna xhigh
  timeline agent may prepare its input if useful.

### Workflow-agent boundary and review format

The workflow agent receives **elapsed-time and process evidence**, not a request
to diagnose the frame-rate profile. Its question is: “How can we get from one
code idea to a trustworthy benchmark result sooner?” Examples within scope are
avoiding a repeated 55-MB transfer, reusing an unchanged build or ABI receipt,
removing redundant validation, narrowing a test ticket, overlapping independent
preparation with a build, and reducing handoff or device-availability delays.
Suggestions to rewrite rendering, collision, memory allocation, scene loading,
or any other game/runtime path are **out of scope even if they might improve
FPS**. Send those to the separate optimization-ideas agent; the workflow agent
must not include them in its recommendations. Improvements to local build,
deployment, benchmark, or evidence tooling are in scope when their purpose is
shorter iteration time; only the owner implements any change.

Each 30-minute consultation asks for at most three process changes. For each,
report the measured delay it addresses, the proposed workflow change, expected
wall-clock saving per iteration (or “unmeasured”), and any correctness condition
needed to preserve benchmark comparability. If the interval has no material
workflow waste, say so and recommend no change. The owner keeps production
profiling results and code-optimization decisions in the separate ideas lane.

## Fast iteration rule

**SD2 retention and write-wear policy, requested 2026-11-01:** At the start
of a resumed loop, inventory `/mnt/sdcard/rerac/` on the handheld and clean up
obsolete ReRAC-owned test releases, run copies and staging files. Keep the
candidate under test and at most two older backup candidate versions on SD2.
Preserve the shared game dataset, the runtime required to launch those
candidates, user saves and installed content. Retain exact removal paths and
cleanup status on the host. Check that SD2 itself is mounted before any device
write or cleanup; never fall back to SD1 or internal storage. Apply this limit
throughout subsequent iterations, not only when space runs low. Older notes
below that defer cleanup until space is needed, or preserve every shared
test release indefinitely, are historical and superseded by this policy.

Minimize SD2 writes as well as network bytes: reuse an unchanged runtime image
and unchanged assets when their loop ownership and cleanup can be maintained;
prefer local screening and existing-candidate parameter comparisons. A delta
transfer that reconstructs a complete executable still writes that full file
to SD2, so track it as a full device write. Do not copy a fresh 55-MB runtime
image per benchmark merely for convenience. Use exact owned-path cleanup and
avoid touching user data or ambiguous files.

**Do not reverify the game dataset during this optimization loop**, on either
the handheld or the local native renderer. Reuse prior provenance without a
file scan, metadata comparison, receipt rehash or data hash. The October 20
Kerwan benchmark accidentally spent 181.669 seconds repeating full device
verification; two later native diagnostic runs also repeated the local 4.2-GB
fixture hash. Preserve the prior verification
receipts as provenance, and retain per-run device/lifecycle, present and game
speed checks.

Use frozen candidates and local native GLES tests to screen changes before
copying a new ARM candidate. Keep device reads/writes on SD2 under
`/mnt/sdcard/rerac/`, preserve user files/saves and the shared dataset, and
remove obsolete owned artifacts within the retention policy above. The runner
now moves a cleanly detached prior run's 55,398,400-byte runtime image into the
next run under an exclusive lock, so it need not rewrite the image. The
controller still checks and leases it under the new run's owned path. Focused
host tests passed; physical qualification is pending device access. Keep one
suitable clean runtime image when pruning old runs.
For the current toolchain, build and target ABI run in `rerac-handheld-device`;
delta preparation and device publication run in `rerac-dev`, which has `zstd`.
For a client-only bridge runtime change, the known-good packaging invocation is:

```sh
podman exec -e RERAC_HANDHELD_IMAGE_ID=f2aedb2030ac03e82d9d5a8d870e361bf39e08db0fec18116df03cf6c7def82d \
  rerac-handheld-device cargo xtask test-handheld build-bridge-runtime \
  --seatd-candidate work/handheld/20261017T102530Z-build-seatd-01b12aa74dd9/candidate
```

Pass the same inspected `RERAC_HANDHELD_IMAGE_ID` to both build and ABI. A
passing ABI receipt without that image ID cannot be reused by the device lane;
its fallback in `rerac-dev` fails because `/runtime` is absent there.
Pass the frozen candidate path between those containers; never retry a failed
deployment by rebuilding it.
For physical parameter comparisons, derive the invocation from the last passing
`request.json` and change only the intended knob. The device lane reuses the
frozen ABI only while its ABI-sensitive `tools/handheld/src/main.py` and related
tool sources match the passing receipt. A temporary native-only CLI edit once
invalidated that reuse; its fallback ABI check ran in `rerac-dev`, which lacks
`/runtime`, and failed before game launch. Remove an unneeded temporary edit or
run a genuinely required new ABI check in `rerac-handheld-device`; keep the
frozen game/runtime release and do not rebuild for a runner mistake.
Keep Veldin and Kerwan measurements separate; native FPS is directional only.

When related edits are independent and their focused correctness checks can
still identify failures, batch them behind one native capture/performance
screen before the ARM build. A separately screened edit took about 3–4 minutes
in the 2 November loop; retain separate screens when an earlier result decides
whether the next edit is worth making.
Derive comparison tickets from the reference request, including the effective
metal, level, height, thread and diagnostics settings. For tooling changes,
name the relevant success and failure cases before dispatching one focused
test batch.

Select the frozen control, scene, quality and counter mode before implementing
an experiment. Match instrumentation in timed comparisons; diagnostic counters
can explain the work but must not bias the speed control. Reuse an existing
matching binary when available, without rescanning game data.
Include the relevant device-profile reference and cost per game tick in the
ticket when optimizing simulation: native runs can render several frames per
tick while the handheld executes multiple ticks per frame. Keep diagnostic FPS
separate from normal acceptance results.
For diagnostic tickets, state the exact counters and log filters required so
the planned run emits usable evidence. Make a later visual capture conditional
on the performance decision; if that decision rejects the candidate, omit the
capture unless it answers a separate remaining correctness question.

Promote a visual tradeoff to the ARM/device lane when its existing evidence
shows a speed gain beyond ordinary sample variation or eliminates substantial
work tied to a measured handheld bottleneck. A 0.6% native FPS gain from
thinning distant smoke preceded a roughly seven-minute ARM build and a 90 MB
SD2 release write, but the physical result was neutral; avoid that cost for an
equally weak standalone signal. This can miss a device-specific gain, so the
owner may still promote an experiment when concrete hardware evidence justifies
it. Do not add routine verification or extra confirmation runs.

Use the native lane's `--whole-system-timings` option for that diagnostic;
setting the environment variable alone is overridden by the test harness.
For a release-speed comparison, omit `--cpu-diagnostics` when the frozen
profile has both CPU and detailed GL diagnostics disabled. Keep the separate
present and actual-game-counter measurements.

On the 2 November candidate, delta upload transported 9.46 MB but staged
9.52 MB of delta members and reconstructed a 90.73 MB release on SD2. A host
block comparison of three ARM executables found that recycling an old file
would save only 8 KiB at 4 KiB granularity. A future streamed decoder could
avoid the staging write. Bounded RAM staging now avoids that write when its
tmpfs, memory and swap checks pass: actual deploy
`20261102T090953Z-deploy-57640ca7a79b` staged 5,602,757 bytes in tmpfs and
cleaned it successfully; output remains on SD2. Compressed read-only releases
may save more but need their own launch, memory, performance, and failure-recovery qualification.
Continue using already-deployed candidates for controlled option comparisons.

The 20:34 UTC workflow review measured a 408.63-second Cargo ARM build,
4.95-second ABI gate, 27.53-second delta deploy, and 167-second physical
benchmark lane. Reusing a frozen candidate for a purposeful parameter comparison
avoids about 7.5 minutes upstream. The runtime image copy costs about 2–4
seconds and 55,398,400 SD2 bytes per run; batch exact duplicate cleanup when
space is needed, and defer a shared-image cache until its ownership handoff is
worth the lifecycle qualification. The device launch/readiness/warmup/sample/
teardown phase was stable near 106 seconds, while unallocated request/result
time varied from 5.36 to 31.82 seconds. Add timing boundaries to the harness
on a planned run to identify that gap before changing timeouts or lifecycle
checks. These are workflow priorities, separate from shipped-code optimization.

The 21:04 UTC workflow review found the next physical run's host transport gap
was only 4.838 seconds, with 1.635 seconds of post-launch evidence collection.
The largest avoidable process risk was an untested host collection change: the
remote benchmark had finished, but a duplicate timing-file write failed the
host runner. A host-only recovery correctly evaluated the completed evidence
without relaunching. For future harness changes, exercise the exact modified
dispatch or report-writing path locally through a focused xtask harness case
before the next expensive run. Use game-crate tests for game changes, and focused
harness tests for harness-only changes; neither requires a new device benchmark
by itself. When an ABI-sensitive harness source changes, make the invalidated
reuse receipt explicit in the test handoff and run the needed ABI gate in
`rerac-handheld-device`. Continue batching exact duplicate runtime-image
cleanup during builds: image-copy removal currently saves only about 2–4
seconds per run and does not justify disturbing proven loop ownership.

The 21:34 UTC **process-only** review measured about 9m28s from a new ARM
candidate through build, ABI, delta publication and one physical measurement.
Promote a frozen source state only after its relevant native screen and focused
checks pass; rejecting it before ARM compilation saves that full lane. Give the
Luna test agent one conditional ticket containing candidate identity, build
container, ABI, delta base, deployment and exact benchmark command, with
automatic continuation on success. Return the result as one compact evidence
packet (settings, FPS, actual game Hz, lifecycle, image/log paths, late stages
and elapsed phases) so the owner can choose the next edit quickly. The latest
guarded four-image duplicate cleanup took 11 seconds for 221,593,600 bytes;
keep batching it during builds rather than engineering image reuse now. On the
next ARM build, collect existing compilation/link timing as part of that job to
explain the 403-second cost; do not add a separate build or validation pass.

The 22:04 UTC **process-only** review measured a 405.521-second ARM build and
121.052-second SSH execution for the normal physical run, of which 105.959
seconds were launch, measurement and cleanup. Same-executable profile and
scheduler variants used asset-only deltas and avoided another ARM build. A
future narrowly scoped ABI-reuse rule for asset-only derivatives could save
about five seconds per eligible derivative, provided the executable, target
libraries, profile and startup-test inputs remain identical; the current ABI
gate remains in force until that rule is implemented. Continue guarded batch
cleanup after clean run evidence is collected. The two latest four-image
batches each reclaimed 221,593,600 SD2 bytes in under nine seconds. Runtime
image copying itself remains only a two-to-four-second cost per run, so do not
replace its proven loop-ownership model without stronger timing evidence. No
extra verification or benchmark was recommended by this workflow review.

The 22:34 UTC **process-only** review found two avoidable test selections: a
multi-filter quick ticket ran only the profile tests, then a second ticket
selected zero baked-prop tests because they are compiled only with
`--vertex-data-textures`. Future test tickets must name the intended feature
graph and expected selected test names; the runner reports those names, not
just an exit code. A filter correction on unchanged source must reuse the
current frozen candidate rather than trigger another build/deployment. The
valid feature-enabled focused run took 18.28 seconds; time spent on the two
incorrect selections was not measured. The 402.246-second ARM build and
140.471-second physical SSH phase dominate this interval but contained no
demonstrated redundant work. On the next already-planned native screen, record
compile, startup, sample and collection boundaries to identify any removable
latency; do not run a separate diagnostic screen for this. The workflow agent
did not recommend shipped-code changes or repeat data verification.

The 23:04 UTC **process-only** review identified two avoidable handoff delays:
an edit to the tracked handoff during a frozen candidate invalidated a source
preflight, and a missing export caused a focused compile retry. Their durations
were not measured. Freeze all tracked files, including documentation, through
each candidate pipeline; update handoff notes before or after that freeze.
Keep the compile-bearing, feature-matched focused test before ARM promotion.
Neither finding justifies an extra screen, benchmark, or data verification pass.

The 23:34 UTC **process-only** review found three serial preflight stops while
promoting the 160p candidate: stale frozen runtime client, unpublished refreshed
runtime release, and SD2 space 115,802,112 bytes below the 122,507,264-byte
run-image-plus-reserve minimum. The two failed SSH attempts alone cost 10.188
seconds; diagnosis and handoff time was not measured. Future conditional test
tickets must include the exact frozen game/runtime pair, a runtime-only build
and scoped client qualification when `client.py` changed, ABI and both release
publication receipts, and the final benchmark invocation. Prepare independent
runtime packaging during the ARM build if resources allow. Budget reconstructed
releases, transfer staging, the 55,398,400-byte run image and 64 MiB reserve;
plan guarded exact-duplicate cleanup during compilation when needed. Do not
launch until those known dependencies are ready. The successful run's SSH wall
was 139.567 seconds, including 112.071 seconds remote execution and 27.496
seconds of setup/transfer/result time. The 104.528-second launch/measure/cleanup
phase is consistent with prior runs; collect existing phase timestamps in the
next already-planned result packet before changing transport. No extra device
run or broad verification was recommended. All of these are process changes,
not shipped-code suggestions.

The 00:04 UTC **process-only** review found one avoidable preflight failure:
the ARM build ticket omitted the already-inspected
`RERAC_HANDHELD_IMAGE_ID`. The failed preflight's duration was not measured;
none of the subsequent 402.943-second compilation was wasted. Include the
inspected image ID and frozen source identity in one reusable conditional
ticket for build, ABI, delta publication and the single specified physical
run. Prepare these downstream steps before compilation ends, stopping on a
failed gate. The four-image guarded cleanup took 10.385 seconds and overlapped
the build, so its measured critical-path cost was zero. The later successful
run's runtime copy was only 0.530 seconds. Neither figure supports a new
deployment mechanism or another verification run now.

The 00:34 UTC **process-only** review measured 109 seconds between an ABI-reuse
preflight stop and the corrected physical retry. The ABI command had omitted
the inspected image ID even though the build had it. Carry that exact ID
through both commands in one conditional ticket and check its presence in the
normal ABI receipt before continuing; this is receipt inspection, not a new
test run. The build and deployed release were reused. The asset-profile A/B
then reused the exact executable and transferred only 3,343 bytes. Publication-
to-run handoff intervals were 72 and 22 seconds, though their removable share
is unmeasured. Prepare the one benchmark command before publication completes.
No extra verification, cleanup redesign, or shipped-code suggestion came from
this workflow review.

The 01:04 UTC **process-only** review found two physical diagnostic runs that
each completed the roughly nine-minute ARM/build/ABI/deploy/device lane but
both traced only 13 Render systems. Before promoting instrumentation again,
require one matching native diagnostic to emit the specific expected system
names, not just a passing launch. The `--whole-system-timings` native opt-in and
coverage gate now do this: the first local run exposed the same incomplete
coverage (14 Render systems) and stopped ARM promotion; a corrected local run
showed 257 initial plus 14 later Render systems and
`prepare_assets<GpuVertexData>`. A local coverage check takes about 100 seconds
including compile and render on this machine, compared with roughly nine
minutes for one physical lane. When a diagnostic failure repeats, inspect the
pinned framework's lifecycle before another device run. Keep this process gate
specific to instrumented candidates; ordinary performance comparisons do not
need whole-system tracing. The existing guarded duplicate-image cleanup remains
a storage operation, not a new validation pass.

The 01:34 UTC **process-only** review found a 78-second avoidable interval from
an SD2 space-guard rejection to the successful retry; the guard missed by only
5,230,592 bytes after publishing the release. Budget the full new release,
transfer staging, next 55,398,400-byte runtime copy and 64 MiB reserve before
publication, and do any eligible guarded exact-duplicate cleanup during ARM
compilation. Retain the final live space guard and exact-path receipts. The
native diagnostic coverage gate already prevented an extra ARM/device lane;
no added verification or shipped-code change was recommended. The next normal
candidate's four-image cleanup `20261021T014320Z` reclaimed 221,593,600 bytes
before its ARM build, with retrieved/hash-verified receipts.

The 02:04 UTC **process-only** review found no redundant benchmark, failed
preflight or avoidable verification in the preceding interval. ARM compilation
still took 405.4 seconds, native compilation 107.5 seconds and the physical
SSH lane 117.0 seconds, but their removable portions were not established.
Plan eligible SD2 duplicate-image cleanup during the next ARM build rather
than after publication: with 183,959,552 bytes free, the next reconstructed
release, run-time image and reserve exceeded the current space even before
staging. The guarded three-image cleanup `20261021T020514Z` overlapped the
subsequent ARM build, reclaimed 166,195,200 bytes in roughly eight seconds,
and produced a retrieved hash-verified journal. The per-run runtime copy was
only 0.525 seconds in the measured interval; leave its established ownership
and cleanup model intact. Keep the focused/native promotion gate and one
conditional ARM-to-physical ticket, with no full dataset rehash.

The 02:34 UTC **process-only** review identified one avoidable interrupted
focused compilation: the owner canceled on a suspected fixture problem before
confirming it, then fixed the test and reran it. Settle fixture assumptions
before handing off a test ticket and cancel a running test only for a confirmed
invalid result. The elapsed loss was not measured; no extra validation was
recommended. The following ARM build took 403.65 seconds and physical run
119.23 seconds; those were ordinary critical-path work. Its delta transfer
unexpectedly took 224.3 seconds, including 211.75 seconds receive/verify;
investigate only if the slowdown repeats. SD2 then fell below the next-run
space budget. A one-time guarded cleanup removed the old, published and
host-backed 3.67-GB fixture transfer archive in about two seconds, retaining
the live dataset and all releases. This eliminates recurring space-guard
cleanup from the immediate benchmark loop without repeating any full data
verification.

The 03:04 UTC **process-only** review found that the anomalous 211.75-second
delta receive did not recur: the latest receive plus reconstruction took
4.271 seconds. Do not redesign transport for a single unexplained outlier.
The remaining workflow improvement is to queue exact, host-backed staging
files for guarded cleanup as soon as their publication receipts exist, then
reclaim them during compilation if SD2 capacity is tight. The one-time fixture
archive unlink and receipt retrieval took 2.69 seconds; planning and blocked-
deployment avoidance were unmeasured. Preserve published releases, retained
receipts and host backups. The focused compile caught a simple type mismatch
before ARM promotion; no extra test gate or benchmark was recommended.

The 03:34 UTC **process-only** review found no repeated verification, storage
delay or failed handoff. Three successive native prop screens took 92.8,
93.2 and 97.3 seconds, mostly compilation; the ARM build took 334.5 seconds.
Bundle independent diagnostic questions into one native ticket when the same
frozen candidate can answer them together: state required observations before
dispatch, then extract each from the single result. A safely avoided screen
would save about 93 seconds. In this interval, planner output informed the
visibility screen, so independence was not established and separate runs were
appropriate. Keep the short native gate that rejected an ineffective texture
coalescer before ARM, and do not add a confirmation device run merely because
the six-pair physical result was close to its control.

The 04:04 and 04:34 UTC **process-only** reviews found no material workflow
waste. The latest two native screens each took about 102–106 seconds, the ARM
build about 340 seconds, and the device lane about 142 seconds. Each candidate
had one purposeful native screen and at most one physical run; the cold-polling
change was reverted after its ARM measurement. Keep the focused-test, native
screen, single conditional ARM/ABI/deploy/device sequence. No additional
verification, repeated benchmark or workflow change is justified by this
interval.

The 05:04 UTC **process-only** review found one avoidable local screen: the
first run-list candidate's native screen took 143.5 seconds to reveal that the
gameplay wrapper had not delegated the filtered-list method. Add activation
evidence at the actual benchmark entry point to the existing focused-test
ticket, using the same feature graph and frozen source. This can save that
screen's cost minus the focused check's cost when wiring is wrong. The two
subsequent screens evaluated distinct corrected candidates and were not
duplicate validation. No new device run or data verification was recommended.

Baseline physical Kerwan evidence:
`work/handheld/20261020T183418Z-device-game-ee8cb886ecc6` — 17.744 FPS,
35.487 actual game ticks/s at 256×192, Reduced detail, AA/shadows/audio off,
one task-pool thread. The same ARM candidate's Veldin 45-second control is
`work/handheld/20261020T054522Z-device-game-cef0e6054103` — 30.790 FPS,
58.202 actual game ticks/s. The detailed comparison is in
`docs/plan/rg40xxh-performance-2026-10-20.md`.
