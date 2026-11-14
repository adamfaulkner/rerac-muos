//! **Port-only: frame pacing.** The game runs at 60 Hz (one logic tick per NTSC field) and the port draws no frame
//! between two ticks (nothing is interpolated), so a frame drawn without a tick is the previous picture again, and a
//! frame that runs two ticks skips one: either shows as a stutter. This module keeps one tick per drawn frame and
//! draws at most 60 frames a second.
//!
//! * **Ticks** (`First`, before Bevy's time update): each frame advances `TimeUpdateStrategy::FixedTimesteps(n)`
//!   ticks, `n` from the real time since the last frame start counted in ticks with a remainder that carries over:
//!   while the limiter runs, `n` rounds (a frame a little early or late is still one tick; one that arrives
//!   more than half a tick early still gets its tick, the remainder kept within ±½), so the usual frame is exactly one
//!   tick and only a real hiccup catches up; without the limiter `n` is the plain floor of the elapsed ticks. At
//!   most [`MAX_STEPS`] a frame: time lost in a longer stall (a level load) is dropped.
//! * **Limiter** (`Last`): the frame waits for its deadline. The period follows the primary monitor: at ~60 Hz none
//!   (vsync paces the loop; a second clock beside it would beat against the display and drop a frame now and then);
//!   at a multiple of ~60 Hz (120 Hz ProMotion, 240 Hz) that many refreshes, so the frames stay on the display's own
//!   rhythm; otherwise 1/60 s (a 144 Hz screen without variable refresh still shows some frames longer than others).
//!   The wait sleeps to 0.3 ms before the deadline, then yields until it (the yield loop costs CPU: keep it short).
//!   At ~60 Hz the display's vsync is trusted only while it paces the loop: when the frames come measurably faster
//!   than 60 a second (vsync forced off, a variable-refresh or captured display), the 1/60 s limiter takes over for
//!   the rest of the session. Unpaced, the tick rule above runs a frame that is more than ¼ tick early (and the
//!   remainder clamp drops the debt), so the whole game (movement, music, speech) ran up to a quarter fast.
//!
//! `RC_FRAME_CAP=0` (or `RC_NOVSYNC=1`, which measures headroom) turns the limiter off; frame-exact runs
//! (`crate::determinism`) keep their own one tick per update, without the limiter unless `RC_FRAME_CAP=1`.

use bevy::prelude::*;
use bevy::time::TimeUpdateStrategy;
use bevy::window::{Monitor, PrimaryMonitor};
use std::time::{Duration, Instant};

/// Ticks a frame may run at most (a longer stall's time is dropped).
pub const MAX_STEPS: u32 = 4;
/// The tick period (1/60 s).
const TICK: f64 = 1.0 / crate::determinism::TICK_HZ;

pub struct FramePacePlugin;

/// Whether the gradual policy recently repaid gameplay time.
#[derive(Resource, Default)]
pub(crate) struct RecoveryAudio(pub bool);

#[derive(Resource)]
struct Pace {
    limit: bool,
    gentle: bool,
    was_recovering: bool,
    generation: Option<u64>,
    /// The last frame's start (the ticks' clock).
    last: Option<Instant>,
    /// Elapsed ticks not yet run.
    acc: f64,
    gentle_debt: GentleDebt,
    /// The limiter's next deadline and its period.
    next: Option<Instant>,
    period: Option<Duration>,
    /// The frame interval's moving average (seconds; the ticks' clock).
    avg: f64,
    /// A ~60 Hz display whose vsync does not pace the loop: the 1/60 s limiter runs anyway (module docs).
    unpaced: bool,
}

fn env_is(name: &str, v: &str) -> bool { std::env::var(name).is_ok_and(|x| x.trim() == v) }

impl Plugin for FramePacePlugin {
    fn build(&self, app: &mut App) {
        if crate::determinism::deterministic() {
            // Frame-exact runs keep their one tick per update; `RC_FRAME_CAP=1` still limits them to 60 frames a second
            // (a capture run otherwise renders as fast as the machine allows).
            if env_is("RC_FRAME_CAP", "1") {
                app.insert_resource(Pace { limit: true, gentle: false, was_recovering: false, generation: None, last: None, acc: 0.0, gentle_debt: GentleDebt::default(), next: None, period: None, avg: TICK, unpaced: false }).add_systems(Last, wait);
            }
            return;
        }
        let limit = !env_is("RC_FRAME_CAP", "0") && !env_is("RC_NOVSYNC", "1");
        let gentle = env_is("RC_RECOVER_GENTLE", "1");
        let recover_debt = gentle || env_is("RC_RECOVER_FRAME_DEBT", "1");
        if recover_debt { println!("experimental: bounded gameplay frame-debt recovery enabled"); }
        if gentle { println!("experimental: gradual frame-debt recovery enabled"); }
        app.insert_resource(Pace { limit, gentle, was_recovering: false, generation: None, last: None, acc: 0.0, gentle_debt: GentleDebt::default(), next: None, period: None, avg: TICK, unpaced: false })
            .insert_resource(TimeUpdateStrategy::FixedTimesteps(1));
        if recover_debt {
            app.init_resource::<RecoveryAudio>().add_systems(First, recover_steps.before(bevy::time::TimeSystems));
        }
        else { app.add_systems(First, steps.before(bevy::time::TimeSystems)); }
        if limit { app.add_systems(Last, wait); }
    }
}

/// This frame's ticks (module docs).
fn steps(
    mut pace: ResMut<Pace>, mut strategy: ResMut<TimeUpdateStrategy>,
) {
    let now = Instant::now();
    let Some(last) = pace.last.replace(now) else {
        *strategy = TimeUpdateStrategy::FixedTimesteps(1);
        return;
    };
    let dt = (now - last).as_secs_f64();
    pace.avg += (dt.min(4.0 * TICK) - pace.avg) * 0.05;
    let limit = pace.limit;
    *strategy = TimeUpdateStrategy::FixedTimesteps(advance_debt(&mut pace.acc, (now - last).as_secs_f64() / TICK, limit, false));
}

/// Experimental bounded recovery during normal gameplay only.
fn recover_steps(
    mut pace: ResMut<Pace>, mut strategy: ResMut<TimeUpdateStrategy>,
    play: Option<Res<crate::gameplay::Play>>, menu: Option<Res<crate::menu_render::MenuMode>>,
    scene: Option<Res<crate::scene_render::ActiveScene>>, fade: Option<Res<crate::scene_render::FadeHold>>,
    generation: Option<Res<crate::level_switch::LevelGeneration>>,
    virtual_time: Res<Time<Virtual>>,
    mut recovery_audio: ResMut<RecoveryAudio>,
) {
    let now = Instant::now();
    let Some(last) = pace.last.replace(now) else {
        recovery_audio.0 = false;
        *strategy = TimeUpdateStrategy::FixedTimesteps(1);
        return;
    };
    let elapsed = (now - last).as_secs_f64();
    pace.avg += (elapsed.min(4.0 * TICK) - pace.avg) * 0.05;
    // Only carry debt across ordinary gameplay frames. Discard it at scene,
    // menu and level boundaries and after long suspensions or loads.
    let eligible = play.is_some()
        && !virtual_time.is_paused() && virtual_time.relative_speed_f64() == 1.0
        && menu.as_ref().is_some_and(|m| m.state.mode == rc_game::menus::mode::Mode::Gameplay)
        && !scene.as_ref().is_some_and(|s| s.running)
        && !fade.as_ref().is_some_and(|f| f.frames != 0);
    let current_generation = generation.as_ref().map(|g| g.0);
    let n = recovery_frame(&mut pace, elapsed, eligible, current_generation);
    recovery_audio.0 = pace.gentle && eligible && pace.gentle_debt.repayment_recent > 0.0;
    *strategy = TimeUpdateStrategy::FixedTimesteps(n);
}

fn recovery_frame(pace: &mut Pace, elapsed: f64, eligible: bool, current_generation: Option<u64>) -> u32 {
    let reset = eligible != pace.was_recovering || pace.generation != current_generation || elapsed > 2.0;
    let recover = eligible && pace.was_recovering && !reset;
    if reset { pace.acc = 0.0; pace.gentle_debt = GentleDebt::default(); }
    pace.was_recovering = eligible;
    pace.generation = current_generation;
    let limit = pace.limit;
    let elapsed_ticks = if reset { 0.0 } else { elapsed / TICK };
    if pace.gentle && recover {
        pace.gentle_debt.advance(elapsed_ticks, limit)
    } else {
        advance_debt(&mut pace.acc, elapsed_ticks, limit, recover)
    }
}

/// Separate fractional wall-clock time from whole missed ticks. Repay at most
/// 10% extra ticks over time, without exceeding three steps in any frame.
#[derive(Default)]
struct GentleDebt { nominal: f64, debt: u32, credit: f64, repayment_recent: f64 }

impl GentleDebt {
    fn advance(&mut self, elapsed_ticks: f64, limit: bool) -> u32 {
        self.repayment_recent = (self.repayment_recent - elapsed_ticks).max(0.0);
        self.nominal += elapsed_ticks;
        let due = if limit {
            let mut n = self.nominal.round().max(0.0);
            if n == 0.0 && self.nominal > 0.25 { n = 1.0; }
            n as u32
        } else { self.nominal.floor() as u32 };
        self.nominal -= due as f64;
        self.nominal = if limit { self.nominal.clamp(-0.5, 0.5) } else { self.nominal.clamp(0.0, 1.0) };
        let mut steps = due.min(3);
        self.debt = self.debt.saturating_add(due.saturating_sub(steps)).min(60);
        if self.debt != 0 {
            // Ten elapsed ticks earn one extra tick. Keep fractional credit
            // through repayment rather than clipping it before subtraction.
            self.credit += elapsed_ticks.min(3.0);
            if steps < 3 && self.credit >= 10.0 {
                steps += 1;
                self.debt -= 1;
                self.credit -= 10.0;
                self.repayment_recent = 60.0;
            }
            self.credit = self.credit.min(10.0);
        } else { self.credit = 0.0; }
        steps
    }
}

/// Bound recovery to three fixed steps per rendered frame and one second of
/// debt. The ordinary pacing path keeps its original stall-dropping behavior.
fn advance_debt(acc: &mut f64, elapsed_ticks: f64, limit: bool, recover: bool) -> u32 {
    *acc += elapsed_ticks;
    let n = if limit {
        let mut n = acc.round().max(0.0);
        if n == 0.0 && *acc > 0.25 { n = 1.0; }
        n
    } else {
        acc.floor()
    };
    let n = n.min(if recover { 3.0 } else { MAX_STEPS as f64 });
    *acc -= n;
    *acc = if recover { acc.clamp(if limit { -0.5 } else { 0.0 }, 60.0) }
        else if limit { acc.clamp(-0.5, 0.5) } else { acc.clamp(0.0, 1.0) };
    n as u32
}

/// The limiter's period for a monitor of `mhz` millihertz (module docs): None at ~60 Hz.
fn period_for(mhz: Option<u32>) -> Option<Duration> {
    let hz = mhz.map(|m| m as f64 / 1000.0).filter(|&h| h > 1.0);
    let Some(hz) = hz else { return Some(Duration::from_secs_f64(TICK)) };
    let k = (hz / 60.0).round();
    if k >= 1.0 && (hz / k - 60.0).abs() < 1.5 {
        if k == 1.0 { return None; }
        return Some(Duration::from_secs_f64(k / hz));
    }
    Some(Duration::from_secs_f64(TICK))
}

/// The limiter (module docs).
fn wait(mut pace: ResMut<Pace>, monitors: Query<&Monitor, With<PrimaryMonitor>>) {
    let mut period = period_for(monitors.iter().next().and_then(|m| m.refresh_rate_millihertz));
    if period.is_none() && pace.avg < 0.97 * TICK { pace.unpaced = true; }
    if pace.unpaced { period = period.or(Some(Duration::from_secs_f64(TICK))); }
    if period != pace.period {
        pace.period = period;
        pace.next = None;
    }
    let Some(period) = period else { return };
    let now = Instant::now();
    // A deadline more than a period behind (a stall) starts the rhythm again from now.
    let deadline = match pace.next {
        Some(d) if d + period > now => d,
        _ => now,
    };
    let spin = Duration::from_micros(300);
    if deadline > now + spin { std::thread::sleep(deadline - now - spin); }
    while Instant::now() < deadline { std::thread::yield_now(); }
    pace.next = Some(deadline + period);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn bounded_gameplay_debt_recovers_without_extra_elapsed_time() {
        let mut debt = 0.0;
        assert_eq!(advance_debt(&mut debt, 60.0, false, true), 3);
        assert_eq!(debt, 57.0);
        for _ in 0..19 { assert_eq!(advance_debt(&mut debt, 0.0, false, true), 3); }
        assert_eq!(debt, 0.0);
        assert_eq!(advance_debt(&mut debt, 1.0, false, true), 1);
        assert_eq!(debt, 0.0);
        assert_eq!(advance_debt(&mut debt, 500.0, false, true), 3);
        assert_eq!(debt, 60.0);
        assert_eq!(advance_debt(&mut debt, 0.0, false, false), MAX_STEPS);
        assert_eq!(debt, 1.0, "leaving recovery discards old debt");
    }

    #[test]
    fn gradual_recovery_preserves_nominal_ticks_and_uses_only_spare_slots() {
        let mut pace = GentleDebt::default();
        assert_eq!((0..300).map(|_| pace.advance(2.0, false)).sum::<u32>(), 600);
        assert_eq!(pace.debt, 0);
        assert_eq!(pace.advance(60.0, false), 3);
        assert_eq!(pace.debt, 57);
        assert_eq!((0..320).map(|_| pace.advance(2.0, false)).sum::<u32>(), 697);
        assert_eq!(pace.debt, 0);
        assert_eq!(pace.advance(60.0, false), 3);
        for _ in 0..100 { assert_eq!(pace.advance(3.0, false), 3); }
        assert_eq!(pace.debt, 57, "no repayment without a spare step");

        let mut sixty = GentleDebt::default();
        assert_eq!(sixty.advance(60.0, false), 3);
        assert_eq!((0..100).map(|_| sixty.advance(1.0, false)).sum::<u32>(), 110);
        assert_eq!(sixty.debt, 47);

        let mut limited = GentleDebt::default();
        let mut total = 0;
        for _ in 0..100 {
            total += limited.advance(0.6, true);
            total += limited.advance(1.4, true);
        }
        assert_eq!(total, 200, "limiter jitter must not create or lose ticks");
        assert_eq!(limited.debt, 0);

        let mut blocked = GentleDebt::default();
        assert_eq!(blocked.advance(60.0, false), 3);
        for _ in 0..100 { assert_eq!(blocked.advance(3.0, false), 3); }
        assert_eq!(blocked.repayment_recent, 0.0, "audio must not compress without actual repayment");
    }

    #[test]
    fn recovery_drops_debt_at_boundaries_and_long_suspensions() {
        let mut pace = Pace { limit: false, gentle: false, was_recovering: false, generation: None, last: None, acc: 0.0, gentle_debt: GentleDebt::default(), next: None, period: None, avg: TICK, unpaced: false };
        assert_eq!(recovery_frame(&mut pace, TICK, true, Some(0)), 0);
        assert_eq!(recovery_frame(&mut pace, 1.0, true, Some(0)), 3);
        assert_eq!(pace.acc, 57.0);
        assert_eq!(recovery_frame(&mut pace, TICK, false, Some(0)), 0);
        assert_eq!(pace.acc, 0.0, "menu or scene entry clears debt");
        assert_eq!(recovery_frame(&mut pace, TICK, true, Some(0)), 0);
        assert_eq!(recovery_frame(&mut pace, 1.0, true, Some(0)), 3);
        assert_eq!(recovery_frame(&mut pace, TICK, true, Some(1)), 0);
        assert_eq!(pace.acc, 0.0, "level switch clears debt");
        assert_eq!(recovery_frame(&mut pace, 2.1, true, Some(1)), 0);
        assert_eq!(pace.acc, 0.0, "suspension time is not replayed");

        pace.gentle = true;
        assert_eq!(recovery_frame(&mut pace, 1.0, true, Some(1)), 3);
        assert_eq!(pace.gentle_debt.debt, 57);
        assert_eq!(recovery_frame(&mut pace, TICK, false, Some(1)), 0);
        assert_eq!(pace.gentle_debt.debt, 0, "gentle debt must also clear at a menu");
    }

    #[test]
    fn the_period_follows_the_display() {
        assert_eq!(period_for(Some(60_000)), None);
        assert_eq!(period_for(Some(59_940)), None);
        let p = |mhz| period_for(Some(mhz)).unwrap().as_secs_f64();
        assert!((p(120_000) - 2.0 / 120.0).abs() < 1e-9);
        assert!((p(119_880) - 2.0 / 119.88).abs() < 1e-9);
        assert!((p(240_000) - 4.0 / 240.0).abs() < 1e-9);
        assert!((p(144_000) - TICK).abs() < 1e-9);
        assert!((period_for(None).unwrap().as_secs_f64() - TICK).abs() < 1e-9);
    }
}
