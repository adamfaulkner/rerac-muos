# Long-session Menu+Start freeze investigation

**Update, November14 21:46UTC:** the captured transition panic and Ports return-action
fixes are committed and installed on SD2 (release124a0). The comprehensive render
lifetime sweep found and fixed additional ordering/scene-slot issues; six focused
Rust tests and four normal ship routes pass. [Audit and installation receipts](render-lifecycle-sweep-2026-11-14.md). Earlier pending-install statements below
describe the investigation timeline. The separate external SIGKILL runtime patch
remains uninstalled; no new physical fault was induced.

The user reports a frozen last frame after Menu+Start following prolonged play.
A hard reset boots into the game again; Menu+Start then works in that short
session. Preserve all newer graphics work. No game was launched, stopped,
reconfigured or deployed during this investigation; device access was read-only.

## Observed current state

Read-only evidence: `work/exit-freeze-20261114/collection.json` and
`boot-policy.json`. Installed game is 51eb7e7 (global opaque props), with unchanged
runtime 5badaa. The installed launch.py does **not** contain EmergencyKeys.
Thus the locally implemented f6b1187 external SIGKILL fix remains uninstalled;
the reported incident still exercises the engine's cooperative exit path.

The retained last-game.log shows November14 08:57 UTC frontend/logo startup and
all five EGL cleanup calls returning1 at exit. That is a successful short run,
not evidence identifying the earlier failed long run. The only surviving
session directory is November10 and unrelated; no recent failed session record
was found. At collection no ReRAC/Weston helpers remained, muOS frontend was
alive, and foreground_process was muxfrontend. This is post-recovery state.
Current-boot kernel tail is flooded by display RCQ warnings; it cannot establish
a fault on the previous boot. No previous-boot failure trace was recovered.

Actual startup setting is `resume`; current last_play is empty. Firmware's
frontend.sh invokes resume.sh for resume/last startup. resume.sh reads persistent
last_play and queues that content. Hard reset bypasses orderly reboot handling.
quit.sh's ordinary close does not clear last_play; its orderly reboot policy
and failsafe `osf` path can clear it. Resume behavior is consistent with the
reported relaunch, not proof of a ReRAC self-restart or proof of its crash cause.

## What is not known

The old engine path can stall before or during AppExit, or native graphics
teardown can stall. Alternatively the game can finish and muOS can fail to
restore its display. A frozen last frame alone does not distinguish these.
Duration dependence is consistent with resource accumulation or teardown of a
larger scene state, but neither a leak nor a kernel hang is established here.
Do not blame or revert recent graphics optimizations without evidence.

## Minimal next-incident protocol

1. During ordinary play keep Wi-Fi/SSH available. No artificial freeze or
   repeated reproduction is needed. On the next naturally occurring frozen
   exit, leave it in that state and contact the agent **before hard reset**, if
   practical. Record rough play duration and the last planet/transition.
2. Run the prepared host-side collector from the game repo:
   `python3 work/exit-freeze-20261114/collect.py`.
   It opens only read-only device inputs and writes timestamped snapshots on
   the host, not SD1/SD2. Credentials follow RC_HANDHELD_PASSWORD (defaultroot),
   pinned SSH host key and192.0.2.6. It records process/thread wait locations,
   installed controller, boot identity, recent session stage receipts, log tails
   and kernel messages. Each future run preserves earlier snapshots. No signals,
   framebuffer writes, input injection, data verification or reboot are sent.
3. Interpret the snapshot before attempting recovery:
   - Game alive: determine whether it is still ticking, waiting for a save,
     blocked in EGL teardown, or stuck in a kernel wait.
   - Game gone but worker/Weston alive: inspect compositor/namespace cleanup.
   - All ReRAC processes gone: investigate muOS frontend restart and display
     allocation/state; another engine kill will not fix a missing frontend.
   - SSH unreachable: connectivity loss alone does not prove kernel failure.
     For a later session arrange host-side live log/process streaming before
     playing so evidence survives reset, rather than adding heavy SD logging.
4. After evidence collection, select recovery for the actual live process state.
   Do not blindly kill the entire runtime or restart muOS over active helpers.
   A truly uninterruptible kernel task may still require a hard reset.
5. The external-force-quit patch is the next mitigation to qualify when recovery
   is available. Update only its small runtime helpers, keeping current game,
   graphics settings and saves. One normal long-play exit can then exercise the
   new path. It cannot be called a fix for frontend/display failure without that
   distinction. No hardware deployment or destructive test is authorized by
   this diagnostic note itself.

The user should not need to type debugging commands on the handheld: the host
agent can collect the snapshot over SSH while the frozen state is preserved.

## Captured incident at 20:47 UTC; two concrete bugs

User reported a crash during travel from the logging planet toward a space
station. Snapshot `work/exit-freeze-20261114/snapshot-20261114T204818Z/`
contains the live collection, persistent crash.log in details.json, installed
muOS/Ports scripts and recovery receipt. The captured engine trace selects
destination6; use that trace rather than guessing the planet identity.

Engine panic: deferred insertion of `(Visibility, Transform)` into entity2685v1
whose generation had already advanced. This immediately followed outgoing-world
retirement at transition start. Persistent crash.log contains the same command
failure on November12 as well. Both `gameplay::upload` and afterimage `draw`
can call ExtraMobys::show_slot after Update retirement despawns their cached
entities. Play and ghost caches remain alive during flight. The local fix gates
both PostUpdate upload systems throughout Travel::blanked(), leaving flight's
separate actor rendering enabled. Destination upload resumes when the new level
unblanks. It does not suppress all ECS errors or change the graphics experiments.
Two focused actor lifecycle tests pass, including a deferred-command regression
covering retirement, uninterrupted flight work and upload after arrival.

The engine exited and all five EGL cleanup calls succeeded. No game/Weston/
controller processes remained. The muOS foreground marker remained rerac-launcher,
act_go was app, and app_go was absent. Actual installed scripts establish why:
our Ports script calls SETUP_APP, which overwrites act_go with app. That branch
only advances to appmenu when an app_go request exists. A real ROMS/Ports content
launch does not have that request. The frontend therefore loops without opening
a menu. Application-based test wrappers masked this by supplying app_go, whose
branch automatically selected appmenu after the wrapper exited.

Confirmed recovery: after acquiring the play lock and checking no game/helpers
or pending launches remained, changed only /tmp/act_go from app to appmenu.
The existing frontend created muxapp PID24540, foreground became muxfrontend,
and the same process remained alive in three samples. No kill, reboot, game
launch, save change, or installed-file change was needed. This confirms a menu
handoff failure for this incident; it does not prove every prior freeze shared
that cause. The changing secondary frontend.sh PID was not killed: background
mixer jobs can inherit its command line.

Local Ports fix restores the previous valid menu action immediately after
SETUP_APP (app maps to appmenu; unknown action falls back to explore). It does
this before starting the game, so wrapper force-kill also cannot leave app
without a queued application. The existing brightness restoration and engine
exit status are preserved. A local shell fixture exercises the actual wrapper
with content/application entry and normal/panic status, without accessing muOS.

Neither the transition fix nor corrected Ports script is installed yet. Current
51eb7 remains selected; uncommitted graphics experiments are untouched. The
external emergency SIGKILL runtime patch also remains uninstalled. This capture
shows why SIGKILL alone would not repair this particular frozen screen: the game
was already gone and the menu action was wrong.

Validation receipts: `work/transition-exit-20261114/test.log` (2/2 actor
lifecycle tests) and `work/handheld/20261114T205343Z-harness-5ec3d57fb0bb/`
(1 shell test covering8 entry/exit combinations). No physical reproduction was
induced and no production ARM build was made for these changes in this task.
