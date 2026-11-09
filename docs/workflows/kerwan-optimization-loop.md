# Kerwan performance operating model

Established by the user on 2026-10-20. This file governs the current Kerwan
performance effort alongside `AGENTS.md`, `handheld.md` and
`handheld-iteration.md`.

## Objective and ownership

Before preparing or delegating any diagnostic, check it against the user's
current profiling restrictions. On 2026-11-05 a proposed count census was
written and then removed because its status under the no-profiler boundary
was uncertain; no census workload ran. Prefer existing evidence and normal
on/off gameplay comparisons when diagnostic scope is unclear. The time spent
preparing and removing that draft was not separately measured.

For an ARM build that must use PGO, pass `--pgo-profile` with the explicit
profile path to `cargo xtask test-handheld build`. The build lane resolves and
requires that profile before compilation instead of depending on an inherited
environment variable. A missing profile or conflicting PGO mode fails early.

For PGO builds, inspect compiler mismatch warnings as they arrive when a
modified hot function may invalidate its profile. Decide whether the build is
usable before dispatching dependent packaging or deployment; do not count a
parallel runtime package as wasted unless it actually must be rebuilt. A
03:37 ARM build was deliberately not deployed after `update_tie_lods` lost
its profile, avoiding an unnecessary large SD2 reconstruction; the warning's
emission time was not recorded, so avoidable build time is unknown.
Classify a mismatch by whether the affected path runs during the measured
gameplay or only at level loading; discarded profile counts are not time.
The subsequent `spawn_ties_on` mismatch was accepted for the FPS comparison
because that path loads scenery before the measured sample, consistent with
the user's priority. Reconsider it for tests involving level transitions.

Do not edit any tracked source or documentation while a run is freezing its
source snapshot; the snapshot covers more than Rust. Wait until the tester
reports the snapshot frozen before updating the handoff. On 2026-11-08 a
handoff edit interrupted one run before rendering; the single retry ran after
the edit settled.

- As of 2026-11-03 the user wants all slow planets optimized, starting with Pokitaru’s sustained performance and the separate Umbris stall. Audio must be enabled for playable FPS targets; reduced audio quality, reduced visual detail and shrub omission are allowed. Existing audio-off runs are diagnostics only. Target >30 FPS with correct game ticks, with 60 FPS the longer-term objective.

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

**Pair handoffs and run IDs, 2026-11-09:** Prepare ON/OFF commands and exact
predecessor cleanup together, then advance to OFF immediately after the
existing ON activation/custody gates instead of waiting for a detailed ON
summary. Recent ON-result→OFF-request gaps were131.79s/44.88s/53.81s,
including cleanup and preparation; recoverable time is unknown. Label every
result from its current receipt with planet, level and ON/OFF run IDs, and
derive the image predecessor from that same run's reuse receipt. A prior
summary mislabeled Umbris as Gaspar and another named an already-removed
predecessor; the actual guarded cleanup selected the correct path. This is
receipt-based reporting, not an additional verification stage. Bundle scoped
policy changes with a justified later game publication to avoid a separate
~84MB SD2 reconstruction.

**Durable focused test tickets:** Name the exact filters, feature flags and
expected nonzero selection count, and save the first invocation's output and
exit status under `work/handheld`. In particular, `world_indices` and baked
prop tests require `--vertex-data-textures`; without it the filters can select
zero tests. On 2026-11-07 a featureless invocation selected zero and a later
terminal result was lost across context compaction, requiring one narrow
recovery run. Its avoidable elapsed time was not isolated. Prepare an
already-authorized OFF command while ON runs; the last measured ON-end to
OFF-start interval was77.3s including useful interpretation, with unknown
recoverable time. Do not add a separate verification stage.

**Replay native inputs:** New `vertex-data-render` runs save the supported,
explicit `RERAC_NATIVE_*` inputs in `native-input-options.json`. Inside
`rerac-dev`, `python3 tools/handheld/src/native_replay.py BASELINE --candidate
GAME --set RERAC_NATIVE_OPTION=1 --run` reuses those inputs, with named
`--set` or `--unset` overrides. It clears unrelated inherited native switches
and creates the new run's normal output paths. Use `--build` instead of
`--candidate GAME` when the change needs a fresh native candidate; it removes
the saved candidate argument while preserving the recorded inputs. Use
`--height` to replace a saved render height for a resolution comparison and
`--level` to select a different game level without reconstructing unrelated
inputs. Use `--seconds N` to turn a saved capture into a normal-clock timed
run or change its duration, and `--capture-frame N` for the reverse; these
options preserve the recorded native inputs and are mutually exclusive.
Override the play script explicitly when a different route is needed.
Before dispatching a movement scout, search the handoff for that planet and
nearby script endpoints or recorded deaths; avoid routes already known to fail
and require a materially new destination. Include the relevant prior safe
endpoint, known failure interval and source receipt in the scout ticket. If a
first scout resembles existing coverage, identify the specific new area that
another endpoint is expected to expose before extending it. Prepare exact
image-free predecessor cleanup while a physical run proceeds, and execute it
once image custody is established. A status request only polls the
existing run; it never authorizes launching another copy, and it does not
cancel an already authorized conditional follow-on leg. For local experiments
where failing a numeric gate is enough to stop, run that screen before captures,
then review images only if the candidate qualifies.
Older runs without a
receipt fail closed and need an explicit ticket; resolved output paths are not
reverse-mapped. A strip screen on 2026-11-07 spent31.8s rendering without its
requested native inputs; this helper targets that omission, not a new test.

**Batch targeted harness filters:** `cargo xtask test-handheld harness` accepts
repeated `--harness-filter` options and runs their union once, in discovery
order. For example, `--harness-filter test_client --harness-filter
test_benchmark_command` selects both without launching separate harness runs.
Keep filters narrow; an empty filter is rejected instead of selecting everything.

For a release already selected for guarded cleanup, `retain_device.py
--release-receipt work/handheld/<deploy-run>/deployment.json=<full-release-id>`
requires that the completed receipt's own `release_id` match the selected ID
before deriving its SD2 path. A receipt's delta base is not the release it
deployed. The existing SD2/idle guard runs without a separate device inspection.

**Reuse the established Podman context, 2026-11-05:** When this session's
sandbox cannot access the rootless Podman runtime, launch subsequent container
work using the already approved elevated invocation within its approval scope.
One native attempt failed before container startup on `/run/user/1000/libpod`
and was immediately relaunched with approval; no render was duplicated and
the delay was not measured. Do not add a separate probe.

**Prepare training collection as one job, 2026-11-05:** Ticket retrieval,
LLVM parsing and exact scratch cleanup together, conditional on successfully
preserving and parsing the host profile. Supply the enrolled host explicitly
and use a preconstructed stdin script with arguments for cleanup; do not build
remote Python with interpolated shell newlines or wrap the guarded cleanup in
`timeout`. A missing host failed one launch locally, and quoting and wrapper
mistakes separately stopped cleanup before mutation. Their individual delays
were not measured; a Pokitaru profile transfer itself took 6.82 seconds.
Open distinct, new receipt and stderr files before invoking remote cleanup;
reusing a refusal receipt name once discarded the subsequent response and
required a separate exact-path existence check.

**Report only observed run stages, 2026-11-05:** A buffered benchmark session
left its last visible message at preflight while the handheld had already run.
Say the run was dispatched and its measurement start is not yet observed;
do not infer that silence means it is still in preflight or ask a listener to
wait on that inference. The measurement marker is collected after exit in the
current path, so unbuffering the outer command alone cannot expose it. Prefer
existing streamed stage messages when available, with no extra SSH round trip,
device write or polling lane. The communication delay was not measured.

For FPS and game speed, report the structured `performance-result.json`
measurement-window values and run ID. A later log counter can extend beyond
that window; one Kalebo report initially used 1,802 later ticks rather than the
1,800 ticks recorded during the measurement. No new run or device check was
needed to correct it.

**Frozen runtime selection, 2026-11-05:** After removing an experiment from
the workspace, select the already-deployed runtime whose frozen client matches
the restored source before dispatching the next run. A mismatch stopped one
run before device access and cost a measured 53 seconds before the matching
retained runtime was selected. Deployment needs zstd in `rerac-dev`; the
separate `rerac-handheld-device` container does not supply it. Preserve the
original job session and owning container when observing a native run; host
PID absence alone did not prove the 131846 container job had ended.

Run `python3 tools/handheld/benchmark_command.py BASELINE --candidate GAME
--runtime-candidate RUNTIME --run` from the host repository directory, with
`RC_HANDHELD_HOST` set; the helper starts its own container. `BASELINE` is a
positional argument. The script need not have executable permission.
When both selected candidates support the versioned planet policy, a runtime
release records LOD1, terrain-U16 and prop-U16 level masks. A benchmark receipt
keeps its exact policy snapshot on replay; a legacy receipt without one remains
policy-free, but may still use different compiled defaults if a different game
candidate is selected. Use `--use-runtime-policy` only when intentionally adopting the
selected runtime's policy. Explicit feature on/off overrides still win. The
terrain-U16 mask controls automatic LOD1 compaction; the existing scoped LOD0
path on levels 9/15/16 remains independent unless the feature is explicitly
disabled. The game resolves these masks on each level load, with the existing
geometry availability and overflow fallbacks. This avoids a game rebuild for
future changes to those three qualified scopes, but does not change cap,
prewarm or other policies.
An incorrect host variable and an attempt to run this helper inside a
container each stopped a 13:27 benchmark before device access. Their delay was
not measured; neither caused a device write.

For runtime stream-capture changes, include early EOF, inherited writers,
bounded overflow and interrupted/error cleanup in the first focused test and
review ticket. A 14:46 review found two such lifecycle gaps after the first
package; the corrected 14:48 package avoided publishing the unsafe version.
The roughly 2½-minute interval included useful fixes and checks, not just
packaging overhead.

For new benchmark switches, prepare both ON and OFF requests and check the
effective game environment before packaging. The common `experimental_option`
helper treats `0` as absent, which broke a proposed explicit-false staging
override until review caught it. Use an enable-style option or an explicit
tri-state contract when false must differ from absence. The retry delay was
not measured; the incorrect version was never deployed.

For diagnostic switches, specify up front whether the result can count as a
playable target pass and what existing launch or log evidence proves the
switch activated. The 15:51 workflow review found that adding these to the
first forwarding ticket could avoid revisions; savings are unmeasured. The
15:21–15:51 trace established no other material workflow waste: device
image reuse copied zero bytes, the runtime delta was small, and review and
preparation overlapped execution.

For two scene comparisons decided in advance, queue the second after the
first run's normal lifecycle gate and inspect the first result during the
second. The 16:21 review noted a possible 16:02–16:05 gap, but its idle
portion and potential saving are unmeasured. Keep the runs separate when the
second decision depends on the first result.

Before drafting a performance experiment, search the existing handoff for the
same mechanism and attach its actual hardware result to the proposal. The
16:21–16:26 bounded-pair draft was withdrawn after finding an earlier neutral
device result; the avoidable portion of that interval is unmeasured. Only
treat a prior result as decisive when the mechanism and conditions match.

Pass the confirmed `RC_HANDHELD_HOST` to deployments as well as benchmarks;
deployment now fails locally before packaging if it is missing. The 16:59
deployment initially used the stale .11 default before being retried at .6;
the isolated delay was not measured and no extra connectivity probe is needed.

Treat focused-test compilation as source ownership: the runner acknowledges
ownership before starting and releases it on completion; queue source edits
until then. A mid-compile edit required two clock filters to rerun. Give the
runner one explicit filter checklist and ask it to acknowledge each result
before the next screen; a missed ring-ramp filter required an extra handoff.
The time savings from these changes are unmeasured.

For a native ON/OFF screen whose optimization must first select specific
objects, gate OFF on evidence that ON actually selected at least one. The
18:35 actor option was enabled but selected none; its automatically started
control was therefore uninformative. Its duration and potential saving are
unmeasured; an enable marker alone does not establish workload activation.

**Unexplained process kills, 2026-11-05:** After a startup SIGKILL, inspect the
existing run result and the matching kernel-log interval for the affected
process before choosing a retry. A global OOM kill can occur while the run's
cgroup fail counters remain zero. This is targeted failure diagnosis, not a
data recheck or an extra benchmark. The device's kernel-log timestamps may be
in local time. Retain clean detached runtime images even when the application
failed, subject to the exact inode, loop and lifecycle custody checks; an
overly narrow selector delayed relaunch by 185 seconds on November 5.

**Native benchmark settings, 2026-11-04:** Construct each paired run from one
complete settings manifest, explicitly including asynchronous versus synchronous
pipelines, scene, audio and instrumentation, and vary only the intended option.
The test ticket should carry the exact settings or command rather than rely on
an earlier run's defaults. One local pair accidentally used synchronous
pipelines for both sides, spending roughly six minutes on a comparison that did
not match the intended handheld configuration. It remains a valid synchronous
pair; do not repeat it automatically. Print compact result fields and artifact
paths rather than entire JSON reports. Neither rule requires a data check or
an extra device run.

When an experiment needs a particular worker batch or cache hit to exercise the
idea, require activation evidence in the first run's existing output before
launching the control. If the marker is missing, report activation as unknown;
do not treat flat FPS as evidence against an unexercised change. This could
have avoided a roughly two-minute control run during the hover-jet screen, but
the saving is conditional on requiring such evidence in advance.

Keep the original run session until it returns its final result: the end of the
measurement window or an interim log line does not establish that teardown and
collection have finished. One 90-second Umbris run returned after 173 seconds;
it was initially mistaken for an incomplete run, then completed normally.

**Container cancellation, 2026-11-04:** Interrupting the host-side
`podman exec` wrapper does not establish that its in-container Cargo, game,
or Weston children stopped. When a native run is cancelled, retain Cargo/GPU
ownership, inspect only that run's owned process identities inside the
container, stop its exact remaining processes if needed, and wait until they
exit before handing ownership to another run. Do not touch a user game or
another job. If two workloads overlap, their performance measurements are
invalid. This prevents the orphaned-run overlap that cost at least six
minutes during the texture-cache screen.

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

For an already identified and authorized obsolete ReRAC-owned directory, check
SD2/foreground and the exact path once, journal the target, then remove that
directory recursively in one idempotent SSH operation. Do not build per-file
deletion scripts or repeat inventories; MTP may be read-only. This avoids the
failed multi-step cleanup that consumed about four minutes on 2026-11-03.
Use the absolute path to the pinned known-hosts file and set the repository
working directory in cleanup tickets: a relative path from the workspace
parent caused a pre-connection host-key failure on 2026-11-04. Retain strict
host-key checking; no additional status lane is needed.
Use that single mount/idle guard in the cleanup operation itself; do not run a
separate device-status lane or multiple status snapshots before it. Such an
extra lane cost about two minutes on 2026-11-04.
Identify a live menu by its established frontend executable and foreground
record, not solely by `pgrep -x muxfrontend`: the same executable was observed
with comm `muxapp`. Require the normal fresh idle/worker/loop checks; do not
reuse a prior PID or assume an alias alone proves idleness. When exact obsolete
paths and the image to retain are already known, a guarded cleanup can run
while the separate ARM build compiles; the saving is unmeasured.
Use the launcher-state semantics in `tools/handheld/src/muos_app_run.py`:
`/tmp/act_go` is a normal persistent action file, and its `launcher` value is
idle; its mere presence does not indicate an application. Pending app/ROM or
safe-quit markers, an active game, or an unknown action still block cleanup.
A guard that incorrectly rejected `act_go` existence caused a roughly
two-minute correction interval on 2026-11-05; do not recreate that guard.
For future exact-path cleanup, stream `tools/handheld/guarded_retention.py` to
the handheld's direct `python3 -` command over the pinned SSH connection, with the selected
absolute lab release/run directories as arguments. It applies the established
guard and returns a JSON receipt; retain that receipt in the host work directory.
Do not wrap the remote command in `timeout`: its process can contain the lab
paths and correctly trip the owned-worker guard. A timeout-wrapped cleanup at
18:14 removed nothing; the direct invocation succeeded. Retry delay unmeasured.
Include the required engine activation marker in the initial option-forwarding
ticket, alongside its environment mapping and selected tests, to avoid another
review/packaging handoff; savings are unmeasured.
In the initial approval request, identify the active and retained releases from
existing deployment/run receipts, the obsolete exact targets, and the run
holding the reusable image. This avoids an approval rejection caused by
mistaking an older backup for an active release; do not inventory game data.
Select the exact paths and retained image before running it. SD2's `rw` mount
does not need an explicit `exec` option; only `noexec` blocks this workflow.
Every cleanup ticket must name the exact authorized paths and retained runtime
dependencies and explicitly prohibit added per-file, receipt or inventory
checks. Use the known mount/idle guard and one recursive delete; avoid target
`stat`, which is unavailable on this firmware. Batch independent completed
paths in the same operation, including separately identified lists when they
are already known; two consecutive cleanups on 2026-11-04 took roughly eight
minutes combined. The saving from combining them is unmeasured.
When the sandbox cannot reach rootless Podman's runtime directory, use the
already successful escalated execution context from the outset for subsequent
container commands; do not repeat the known pre-launch failure.
Ask the test runner to report the run or session ID when it actually starts a
queued job, so a stalled request can be distinguished from an active process.
On a compressed-launch failure, use that exact publication and its image-lease
and runtime-checkout receipts to recover owned state; do not automatically
repack, retransmit, or extract an uncompressed fallback to SD2.
For a small owned tmpfs-only executable probe, provide the remote command with
its required SD2/idle/tmpfs guards and cleanup trap already specified. Do not
add preflight commands such as free-space checks; a GNU `df -B` attempt on
BusyBox on 4 November added a failed step without helping a 0.7-MiB probe.

When a candidate also needs a small runtime change, prepare its runtime package
before or alongside the long game build and prearrange the already-authorized
delta deployment/benchmark ticket. After the game build finishes, review any
new gameplay-path PGO mismatches and proceed directly when acceptable, rather
than introducing a separate handoff between each step. The 2026-11-05 build
took 563 seconds versus 289 seconds previously; the cause and recoverable time
are not established. A compressed transport delta reduces network bytes but
still reconstructs the whole game release on SD2 (81,552,307 B in that run).
Prefer multiple same-binary option comparisons per publication; investigate a
smaller on-disk executable representation separately before claiming reduced
SD wear. Preserve the SD2, memory and cleanup safeguards if doing so.
The 05:15 workflow review identified a possible compressed SquashFS game
package, but the existing `LoopLease` requires unique run-owned image custody
and fixed receipt names, while launch and foreground validation expect an
executable before mounts. A second image needs a separate lease directory,
typed post-mount entrypoint validation, dual-loop failure cleanup and a
zero-copy custody/recovery design. First measure a host-only image built from
an existing frozen candidate; no device write or new game build is needed for
that size screen. Compression, startup, memory and FPS effects are unmeasured;
retain the 600-MiB worker ceiling and existing uncompressed rollback.
The host-only gzip image `work/handheld/20261105T053657Z-packed-squashfs-feasibility/`
measured 30,326,784 B versus an 81,555,222-B candidate, saving 51,228,438 B
per hypothetical complete image publication. Single-thread packaging took
5.772 s on the host. The compressed image is 2.54 times the last 11,955,805-B
network delta. Physical Rilgar trial `20261105T064208Z-device-game-5d8920463060`
subsequently wrote 30,328,403 B, ran 30.371 FPS / 59.443 actual Hz with audio,
and cleaned both loops; uncompressed control was 30.480 / 59.594. Peak worker
cgroup was ~31.15 MiB higher at 570,003,456 B. This is one sample; monitor the
600-MiB ceiling on other scenes. Startup and SIGKILL behavior are not fully
established. See the handoff for active release/image and failure recovery.

After an interrupted deployment, inspect only that exact transaction's owned
status and publication receipt. Reuse a completed release, wait for a receiver
that is still running, or resume a staged transfer if supported; remove a
partial stage only when its ownership and state are clear. This can avoid
retransmitting a delta and rewriting a complete executable to SD2.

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

Reuse the recorded runtime-rootfs and SDK provenance as well: `validate_lab`
checks that their recorded receipts and expected root directories exist, but
does not walk or hash those trees on each build or ABI run. This assumes the
established image and mounted inputs; it does not claim a fresh content check.
If the image or mounted source is deliberately changed, update its provenance
for that new input rather than adding an automatic full-scan fallback.

For recorded game releases, the current runtime also reuses executable and
runtime-image provenance without rehashing those large inputs on every launch.
It retains path, regular-file and owned loop-inode checks; the loop receipt
marks `content_reverified: false`. The first physical run with this runtime
completed cleanly. Delta staging can use up to 64 MiB of `/dev/shm` when its
existing no-swap, free-memory and tmpfs-space guards pass, falling back to SD2
otherwise. This avoids unnecessary SD2 staging writes for common deltas.

For temporary AArch64 PGO training, use the same frozen game sources and compiler
for generation and profile-use builds. LLVM raw profiles from Rust 1.99.1 need
the matching LLVM 23 tool at `work/handheld/access/rust-llvm-1.99.1/lib/rustlib/x86_64-unknown-linux-gnu/bin/llvm-profdata`.
Direct throwaway instrumented ABI output to `LLVM_PROFILE_FILE=/dev/null` in
the actual ABI process, including an ABI step invoked by a benchmark helper;
the training process must instead receive its owned tmpfs profile path. On
2026-11-05 an initial trainer launch failed at ABI before gameplay because its
profile destination was missing; the corrected ABI was launched 37 seconds later.
The opt-in training runtime writes each completed profile into an exact owned
`/run` tmpfs directory for retrieval and cleanup. Stream it through `gzip -1`
and decompress on the host: the Umbris profile transferred 9,075,324 B instead
of 43,164,016 B in 6.3 seconds, with no SD2 profile write. Parse with the
matching LLVM tool before removing the exact scratch file and empty directory.
Instrumented training FPS is diagnostic, not an acceptance measurement.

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
For physical parameter comparisons, use both the last passing `request.json`
and `performance-result.json`'s `requested` settings. The request argv omits
environment-controlled options such as direct presentation, metal, shrubs,
sea and audio; explicitly carry every baseline option into the new command,
changing only the intended knob. The 2026-11-04 Umbris run accidentally
omitted four such settings, producing an incomparable workload and wasting a
long device run. This reads prior run records, not the game dataset. The device lane reuses the
frozen ABI only while its ABI-sensitive `tools/handheld/src/main.py` and related
tool sources match the passing receipt. A temporary native-only CLI edit once
invalidated that reuse; its fallback ABI check ran in `rerac-dev`, which lacks
`/runtime`, and failed before game launch. Remove an unneeded temporary edit or
run a genuinely required new ABI check in `rerac-handheld-device`; keep the
frozen game/runtime release and do not rebuild for a runner mistake.

Use `tools/handheld/benchmark_command.py <baseline-run> --candidate <game> \
--runtime-candidate <runtime>` to prepare the command and environment from a
prior run. Select the current game and runtime explicitly; add `--enable` or
`--disable` for intended environment-controlled differences. The helper emits
JSON, sets unspecified switches to zero, and reads only the two prior run
records. Add `--run` to execute the resulting plan in `rerac-handheld-device`
with `/workspace/rerac` as working directory, so the `/runtime` mount is
available. Set `RC_HANDHELD_HOST` to the enrolled device address first; the
launcher forwards the existing host, optional password and image ID by variable
name without printing credentials. Deployments still run in `rerac-dev` for
zstd. Its focused harness checks cover baseline switches, rebinding and the
device-container launch envelope; no extra device preflight is added.
When changing scenes, start from that scene's prior requested settings or name
its scene-specific switches explicitly: deriving Umbris from Kalebo omitted
Umbris's prior moby prewarm. A missing prewarm changes the comparison; record
the difference instead of automatically repeating the run.

Current audio-enabled starting-scene reference records under `work/handheld/`:

| Scene | Host baseline run | Scene-specific setting |
|---|---|---|
| Pokitaru 11 | `20261105T092310Z-device-game-d83b29030d2e` | Shared pool bank ON |
| Rilgar 05 | `20261105T093655Z-device-game-f83adce1c10a` | Grid-height uniform ON |
| Kalebo 16 | `20261105T093917Z-device-game-c8f93353bfea` | Grid-height uniform OFF |
| Umbris 07 | `20261105T101020Z-device-game-e634eaa36054` | Moby prewarm ON |

Select the latest frozen game/runtime explicitly when replaying a reference;
the records supply settings, not an instruction to recheck game data.
For a decided two-scene job, prepare both `benchmark_command.py ... --run`
calls up front and join them conditionally. Each may use the same prior host
baseline for settings while overriding its own `--level`, `--seconds`, and
option switches; device-side custody selects the latest eligible reusable
runtime image automatically. The runner's first acknowledgment must include the
started session/run ID, rather than merely saying it is preparing the command.
The same-binary device lane also compares the frozen runtime's client with
the local client. Defer client edits until current-runtime experiments finish;
if it was already edited, temporarily use the exact frozen client's source
for the existing run and restore the local edit afterward, without repackaging
the runtime or touching game data.
Keep Veldin and Kerwan measurements separate; native FPS is directional only.

When related edits are independent and their focused correctness checks can
still identify failures, batch them behind one native capture/performance
screen before the ARM build. A separately screened edit took about 3–4 minutes
in the 2 November loop; retain separate screens when an earlier result decides
whether the next edit is worth making.
For an option A/B, prequeue an uninstrumented off/on pair with all other
settings identical. Add a count-only diagnostic afterward only when activation
evidence is needed to decide the next step. On 4 November, enabling counters in
the first cache-on screen left their overhead unresolved and required a third
screen; the uninstrumented pair was neutral and could have ended that test.
When independent review is already underway, resolve its safety and coverage
questions before launching an expensive GPU-test rebuild when feasible; cheap
independent work can proceed in parallel. For visual comparisons, request
matched deterministic frame/state captures first; realtime performance-run
captures may differ simply because the game has advanced a different number of
ticks. If device access is unavailable, batch reviewed candidates before a new
ARM build instead of scheduling successive builds that cannot yet be deployed.
Keep the latest passing ARM artifact ready as a fallback and collect qualifying
source changes in one pending batch. When a candidate is already ready and the
device is unavailable, wait for access or an explicit artifact deadline before
refreshing it; if access returns unexpectedly, choose between the ready artifact
and waiting for the latest candidate. Before a time-dependent focused test,
derive its duration from the behavior under test and assert that it actually
activated, so a short passing run cannot miss the relevant path. For temporary
probes, check the insertion function and variable scope and specify the
expected measured-call count before dispatch. For audio equality, compare
matched deterministic-frame captures first; use separate realtime runs for
performance. The
09:04–09:11 build was superseded before deployment while access was unavailable,
costing roughly seven minutes of host build time and no SD2 writes.
Derive comparison tickets from the reference request, including the effective
metal, level, height, thread and diagnostics settings. For tooling changes,
name the relevant success and failure cases before dispatching one focused
test batch.

For already-decided independent scene or setting comparisons, queue the next
run as soon as the previous run has finished and its lifecycle is clean; analyze
the completed host artifacts while the next run starts. Stop on execution or
cleanup failures. Adaptive experiments still wait for the result that selects
the next setting. On 4 November, gaps between serial run results and the next
launch ranged from 33 to 205 seconds, although some included useful analysis.
The 5 November moving-format comparison had a 135-second gap between clean
compressed completion and uncompressed launch; prequeue a decided control and
carry the image lease forward after cleanup. Its recoverable share is unknown.
The 5 November ocean pair still had a 166.8-second gap after ON's successful
lifecycle result because metrics and receipts were inspected first. Dispatch
the predecided pair as one conditional job: launch OFF immediately on harness
success and read ON's metrics while OFF runs. Stop if the harness fails.
Record each job's container, original session ID and artifact path; wait on the
original session. If process inspection is needed, use the owning container's
PID namespace: absence from the host namespace did not mean a run had ended.
Track the next 30-minute workflow review deadline in task state and dispatch the
read-only review at a normal tool return when due, without pausing active jobs.
When an existing device option can bound a proposed optimization without a new
publication, start that already-chosen comparison alongside independent local
work instead of waiting for the local screen. Keep provenance attached to the
frozen build snapshot when the working tree advances during that run.

Select the frozen control, scene, quality and counter mode before implementing
an experiment. Match instrumentation in timed comparisons; diagnostic counters
can explain the work but must not bias the speed control. Reuse an existing
matching binary when available, without rescanning game data.
Before dispatching an A/B pair, check whether the OFF path adds experimental
bookkeeping absent from the intended baseline. If it does, a small ON/OFF
difference may overstate the real gain; use a matching frozen baseline where
needed and state exactly what the comparison measures.
Before publishing, compare new positive-count PGO mismatches with the retained
build and distinguish per-frame or per-tick code from startup-only work. If a
small local gain introduces a new hot mismatch, explicitly decide whether the
potential gain justifies device writes and time, or whether to stop/retrain
first. The 5 November audio experiment's new hot mismatch preceded a 30.32 MB
publication and roughly five minutes of A/B runs; a pre-publication rejection
could have saved that, but the physical outcome was not known at the time.
For event timelines, identify the measurement clock origin and pre-measurement
HAL windows explicitly. Align timestamped events to their windows; if a scene
return or start marker lacks a timestamp, report a bounded interval rather than
anchoring it to the end of a nearby window.
For a signed A/B result, record each run ID beside its actual option value and
FPS before calculating the direction; do not infer ON/OFF from run order. An
archived comparison was initially read backwards because its option labels
were omitted from the handoff. The time saved by this rule is unmeasured.
Specify `rerac-handheld-device` and the AArch64 target for handheld compilation,
including small synthetic programs. For plugin-removal experiments, inspect
nested plugin registrations and required resources in the selected configuration
before handing off a build; a missed light-gizmo dependency cost one failed
native cycle of roughly three minutes.
Every run ticket must identify either current source or the exact frozen
candidate path, along with the scene and instrumentation; consult its existing
build receipt when choosing the candidate. This avoids accidentally timing an
older binary. For focused tests, choose boundary inputs within the documented
contract unless rejection itself is the behavior under test.
During source snapshotting, hold tracked-file edits until the build agent
confirms the snapshot is complete; do not edit code being compiled. Include
the starting state (fresh launch versus level swap) when screening a new
option, and check that it is initialized in that state before dispatching.
If the handheld's connection is already known to be uncertain, check it once
while the ARM build runs so access recovery can overlap useful work.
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
