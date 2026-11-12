# Handheld input edge loss and latency investigation

User reports occasional missed second jumps and a perceived ~50 ms control
response delay. Installed baseline is ec53, with the Swingshot fix. Experimental
asynchronous framebuffer flips were **not installed**, so they cannot explain
this report. Preserve the active user game, personal saves and preferences.

## Demonstrated software fault

The platform delivers ordered button transitions, but `input_map::sample_system`
previously retained only final held state once per rendered frame. Every 60 Hz
game tick in that frame reused `PadFrame`. With native rendering around27 FPS,
a release/repress can occur in the roughly37 ms between snapshots. Both snapshots
then say held; `rc_game::pad::PadState` derives no new press and a second jump
can disappear. A complete brief tap can also disappear.

Bevy0.19.1/gilrs0.11.2 preserve those transitions upstream. The focused test
injects raw gamepad messages through Bevy's actual processing, establishes held
Cross, batches release/repress in one render update, and proves the old snapshot
has no new press. The corrected path delivers a release followed by a fresh
Cross press on consecutive actual game ticks. Original jump timing and jump
buffering rules remain unchanged.

## Narrow fix

Keep `PadFrame` unchanged for menus, movies and scene handling. Ordinary live
gameplay uses processed digital events in a bounded per-button queue. Different
buttons advance together, retaining shoulder+jump chords; the same button's
release/repress advances on separate game ticks. Consumption happens only after
gameplay's early-return checks, so frames with no actual game tick lose no edges.
Use latest analog sticks, and regenerate pressure bytes from delivered buttons.
Normal single presses acquire no intentional additional queue delay.

Track held inputs by physical source before merging: releasing the controller
must not release a button still held on the keyboard. Reset pending input on
controller changes, level unload and non-gameplay ownership (menus, loading,
fly camera, scripts, scenes, front end, death/ordinary fades). Deterministic input
filtering drains messages as well as clearing sampled state. Do not replay taps
collected during a fade after respawn. Pathological floods are bounded at eight
pending transitions per button. Cross-device interleaving is not timestamp-merged;
this does not affect the handheld's single-controller path.

## Validation and native comparison

Inside the existing dev container, focused `cargo xtask test-quick rc-engine
--vertex-data-textures --filter input_map::tests::` passes7 tests. The corrected
exact filter `determinism::pipeline_tests::platform_input_is_observed_before_filter_and_gameplay_samples_after_it`
passes1 test. An earlier wrong module filter selected zero tests and is not
counted as a pass. Logs: `work/handheld/input-latency/`.

ARM build started through the existing harness as
`20261112T061734Z-build-d2665936b80d`, reusing thin LTO and existing PGO data.
Do not rebuild the shared runtime or reverify game data.

Prepared host helpers:
`work/handheld/native-pipeline-experiments/queue_input_latency.py CANDIDATE baseline|fixed`
and `work/handheld/input-latency/inject_buttons.py RUN_NAME`. The isolated15-second
Novalis diagnostic enables normal physical input and traces, with scripts off,
audio on and personal save/settings/cache paths disabled. The injector waits
for the named owned game and gameplay ticks, identifies `muOS-Keys`, and sends
six cycles: Cross held300 ms, released8 ms, pressed80 ms, then released, with
2 seconds between first presses. BTN_EAST is gilrs b1, mapped to Cross by the
existing physical PlayStation-layout profile. It refuses an already-held jump,
never grabs the device, and releases its button in cleanup. Existing exact-run
collection/cleanup helpers retain evidence on the host and remove SD2 wrappers.

Opt-in `RC_INPUT_TRACE=1` now timestamps platform digital edges and delivered
gameplay edges. Together with injection timestamps and existing per-tick hero
trace, these distinguish upstream collection delay, lost events and jump state
transitions. They do **not** measure physical switch-to-panel latency. A full
end-to-end timing claim would need independent observation of the physical
button/display. Frame-cadence, rendering and scanout remain possible contributors
to the reported delay even after button-edge loss is fixed.


## Baseline reproduction on the handheld

Existing installed ec53 rendered the isolated Novalis diagnostic cleanly and
registered six first jumps. Only **two of six** attempts reached double-jump
state0x0e (ticks503 and742); first-jump state0x07 entries were
123,244,364,485,603,722. The old sampler logged17 held-state snapshots, including
initial neutral; it has no timestamped per-transition trace. This matches four
missed release/repress pairs between rendered frames. The controlled pulse
report contains all six requested pairs, with a release gap of about8 ms.
This is a repeatable native failure, in addition to the event-pipeline regression.

Run: `native-pipeline-20261111-level01-reduced-lod0-both-input-baseline` under
`work/handheld/native-pipeline-experiments/`. Image and lifecycle were clean;
the exact SD2 wrapper was collected and removed. The 15-second trace-enabled
run measured28.43 FPS and59.985 game Hz; treat this as diagnostic timing rather
than a new performance comparison. Build `20261112T061734Z-build-d2665936b80d`
passed. Next: delta-deploy fixed candidate, repeat exactly the same pulse run,
then publish only if result/lifecycle are clean. Shared runtime remains reused.


## Fixed native result and installation

The identical six-cycle evdev test on the fixed candidate registered **six of
six double jumps**, with entries into state0x0e at ticks146,265,386,506,626,746.
All24 expected physical transitions appeared in the platform's South messages
and in the delivered gameplay masks, in order with no mismatches; the duplicate
final release generated no extra edge. Both baseline and fixed images/lifecycles
were clean, and both exact temporary SD2 run directories were cleaned.

For these24 injected transitions, injection→platform trace delay was
0.872/18.213/47.018 ms (min/mean/max). Platform trace→gameplay delivery was
0.374/0.898/8.052 ms. The largest measured software wait is before collection,
consistent with render-paced polling at roughly28 FPS. This finite stress sample
is not a general latency distribution, does not include physical switch debounce
or panel response, and does not establish that the perceived50 ms is eliminated.
The change fixes lost transitions; lower input-to-screen latency remains tied
to scheduling/presentation work that needs separate measurement.

Trace-enabled timing was essentially unchanged: baseline28.43 FPS/59.985 game Hz,
fixed28.37 FPS/59.996 Hz over15 seconds. Do not interpret this as a broad
performance benchmark. Fixed evidence:
`work/handheld/native-pipeline-experiments/native-pipeline-20261111-level01-reduced-lod0-both-input-fixed/`.

Code commit `7715157`. Built candidate
`20261112T061734Z-build-d2665936b80d` was delta-deployed fromec53 in
`20261112T062614Z-deploy-599992391000`. Guarded retention
`20261112T062548Z-guarded-retention-a31c1adf554b` removed only backed-up70f.
Normal **Ports → ReRAC** now selects
`e4d0aca8531481a3ef505ae920fc8a952365bc1b26b1d3c0157f0d897f60cfd8`;
executable SHA256 `0dddd747b3ef43b11ac70c24240093cd85f777a6466e1404de6bb5064443e1e7`.
Installation receipt `input-install-20261112T063120Z/receipt.json` in the same
native-pipeline-experiments evidence directory records `preserve_settings=true`,
unchanged shared runtime and untouched save directory. SD2 retains currente4
and older ec53/b4cfa; no experimental flip shim is installed. Device left idle.

Workflow review: future operator tickets should use full absolute helper paths
and exact filters with expected counts. Reuse the successful focused tests and
candidate; no further build, runtime copy, full suite or data verification is
needed to resume. ARM compilation overlapped the baseline device experiment.
