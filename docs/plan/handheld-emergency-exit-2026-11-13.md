# External handheld emergency exit

The user reports Menu+Start can leave a crashed/frozen game stuck indefinitely.
They explicitly want immediate SIGKILL for force quit, independent of engine
cooperation. They cannot recover the device during this work: all fault injection
is local, with disposable processes. Do not deploy or exercise this on the device
merely because unit tests pass; native driver/display recovery remains untested.

## Cause established by source inspection

The installed shortcut is a Bevy Update system, waits for card.idle(), and emits
AppExit. A frozen frame loop never processes it; GPU teardown can also stall
after AppExit. The interactive Python launcher then waits indefinitely for the
game. Several cleanup paths already send SIGKILL but wait without a timeout
thereafter. These are real failure mechanisms, not a recovered crash backtrace.

## Implementation

The interactive muOS-profile application supervisor opens the single built-in
muOS-Keys evdev device read-only, close-on-exec, without grabbing it. It polls
EVIOCGKEY every20ms for guide312 + start311, the firmware-specific Linux codes
already established by the controller mapping. Both buttons must first be
observed released to avoid inheriting the launch chord.

The separate Python process sends SIGKILL directly to its owned, unreaped game
process group. It does not wait for an in-engine quit or a save operation. Its
single waiter prevents PID reuse before signalling. Normal menu exit remains
graceful; the in-engine shortcut is disabled only for externally supervised
muOS play. Missing/ambiguous input or ioctl errors are explicit failures.

The worker and namespace guardian stay alive for compositor, foreground and
mount cleanup. Detached descendants are handled by the existing owned subreaper.
Emergency cause/error is recorded separately from runtime cleanup success.
Post-kill waits on the application/compositor and mount-net worker are bounded;
repeated guardian signals cannot extend the first shutdown deadline. A failed
emergency kill does not re-enter graceful termination in the application finally
block. Cleanups do not target muOS or unrelated processes.

This does not guarantee recovery from an uninterruptible kernel/driver task:
SIGKILL cannot force that task to release its device immediately. No automatic
reboot is added. A long-hold reboot escape would require a watcher that remains
outside the complete cleanup stack and separate on-device recovery validation;
it is not silently approximated with an automatic reboot timer.

## Validation and rollout

Targeted tests live in tools/handheld/tests/test_emergency_exit.py. They use
real disposable frozen/TERM-ignoring process trees, an unrelated live sentinel,
a detached stopped descendant reaped by the existing guardian, key-state
snapshots, exit/kill races, and simulated kernel timeout paths. Run only via
`cargo xtask test-handheld harness --harness-filter test_emergency_exit` inside
the existing development container. Final local result: 9/9 emergency tests passed after review, plus 3/3 focused
existing tests (detached subreaper cleanup, Weston reused-leader protection,
and presentation PID1 guard). Runs `20261113T070708Z-harness-20e9b0e88bc7`
and `20261113T070756Z-harness-3e2d5204ac5a`; exact commands, logs and results
are under `work/emergency-exit-20261113/`. Astra reviewed the final control
flow; its environment-receipt and kill-timeout reporting findings were corrected.
No game, SSH, device, deployment or physical fault-injection operation occurred.

No engine rebuild is required. This changes small runtime Python helpers only;
future rollout should reuse the installed binary, assets and runtime image,
preserve SD2 saves/settings, and avoid a new large game candidate. Installed
d5420 remains unchanged until deliberate native acceptance is possible.
