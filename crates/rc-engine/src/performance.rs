//! Normal-clock performance window after pipeline readiness and five seconds of warmup.
//! App update intervals include CPU/render synchronization, not individual GPU execution time.
//! Successful HAL presents are independently recorded with WGPU_GLES_TIMINGS=1.

use bevy::prelude::*;
use bevy::ecs::schedule::ScheduleLabel;
use bevy::render::{Render, RenderApp, RenderSystems};
use bevy::render::renderer::{RenderGraph, RenderGraphSystems};
use bevy::render::view::screenshot::{Screenshot, ScreenshotCaptured};
use std::io::Write;
use std::path::PathBuf;
use std::time::{Duration, Instant};

use crate::handheld_suite::{self, Instrumentation};

pub fn enabled() -> bool {
    handheld_suite::instrumentation().map_or_else(|| std::env::var_os("RC_PERF_SECONDS").is_some(),
        |instrumentation| instrumentation != Instrumentation::Production)
}

// FPS, successful presents and actual game ticks remain measured independently.
// Detailed per-system clocks/marker schedules are optional instrumentation;
// ordinary play does not install them. Full-system profiling implies them.
pub(crate) fn diagnostics_enabled() -> bool {
    if let Some(instrumentation) = handheld_suite::instrumentation() { return instrumentation == Instrumentation::Full; }
    enabled() && (std::env::var("RC_CPU_DIAGNOSTICS").as_deref() != Ok("0")
        || std::env::var("RC_WHOLE_SYSTEM_TIMINGS").as_deref() == Ok("1"))
}

mod whole_systems;

pub(crate) fn wrap_post_update_before_compat_cleanup(app: &mut App) {
    if enabled() && std::env::var("RC_WHOLE_SYSTEM_TIMINGS").as_deref() == Ok("1") {
        whole_systems::install_post_update_before_compat_cleanup(app);
    }
}

pub(crate) fn wrap_render_before_compat_cleanup(app: &mut App) {
    if enabled() && std::env::var("RC_WHOLE_SYSTEM_TIMINGS").as_deref() == Ok("1") {
        whole_systems::install_render_before_compat_cleanup(app);
    }
}

pub struct PerformancePlugin;

#[derive(Resource)]
struct Window {
    seconds: u32,
    report: PathBuf,
    screenshot: PathBuf,
    ready: Option<Instant>,
    start: Option<(Instant, u64)>,
    simulation: CounterContinuity,
    previous: Option<Instant>,
    intervals: Vec<f64>,
    done: bool,
}

/// Only certify endpoint subtraction when the existing frame samples have
/// not observed the game counter going backwards or disappearing.
#[derive(Default)]
struct CounterContinuity {
    start: Option<u64>,
    previous: Option<u64>,
    discontinuous: bool,
}

impl CounterContinuity {
    fn begin(&mut self, value: Option<u64>) {
        self.start = value;
        self.previous = value;
        self.discontinuous = value.is_none();
    }

    fn observe(&mut self, value: Option<u64>) {
        if !matches!((self.previous, value), (Some(a), Some(b)) if b >= a) {
            self.discontinuous = true;
        }
        self.previous = value;
    }

    fn ticks(&self) -> Option<u64> {
        if self.discontinuous { None } else { Some(self.previous?.checked_sub(self.start?)?) }
    }
}

impl Plugin for PerformancePlugin {
    fn build(&self, app: &mut App) {
        if !enabled() { return; }
        assert!(!crate::determinism::deterministic(), "Performance measurement requires normal wall-clock game time");
        if crate::handheld_suite::requested() {
            if diagnostics_enabled() {
                install_main_timings(app);
                install_stage_timings(app);
            }
            return;
        }
        let seconds = std::env::var("RC_PERF_SECONDS").unwrap().parse::<u32>().expect("RC_PERF_SECONDS must be an integer");
        assert!((10..=1800).contains(&seconds), "RC_PERF_SECONDS must be 10..1800");
        let report = std::env::var_os("RC_PERF_REPORT").expect("RC_PERF_REPORT is required").into();
        let screenshot = std::env::var_os("RC_SCREENSHOT").expect("RC_SCREENSHOT is required").into();
        app.insert_resource(Window { seconds, report, screenshot, ready: None, start: None, simulation: CounterContinuity::default(), previous: None, intervals: Vec::new(), done: false })
            .add_systems(Last, measure)
            .add_systems(Update, report_window_policy);
        let diagnostics = diagnostics_enabled();
        println!("performance CPU diagnostics: {diagnostics}; frame intervals, presents and game ticks remain measured");
        if diagnostics {
            install_main_timings(app);
            install_stage_timings(app);
        }
    }

}

/// Installed after all gameplay and renderer plugins so their `finish` hooks
/// have registered RenderAsset and material systems before timing wraps them.
pub struct WholeSystemTimingPlugin;

impl Plugin for WholeSystemTimingPlugin {
    fn build(&self, app: &mut App) {
        if enabled() && std::env::var("RC_WHOLE_SYSTEM_TIMINGS").as_deref() == Ok("1") {
            if let Some(render) = app.get_sub_app_mut(bevy::render::RenderApp) {
                render.add_plugins(RenderWholeSystemTimingPlugin);
            }
        }
    }

    fn finish(&self, app: &mut App) {
        if enabled() && std::env::var("RC_WHOLE_SYSTEM_TIMINGS").as_deref() == Ok("1") {
            whole_systems::install_main(app);
        }
    }
}

struct RenderWholeSystemTimingPlugin;

impl Plugin for RenderWholeSystemTimingPlugin {
    fn build(&self, _: &mut App) {}

    fn finish(&self, app: &mut App) {
        whole_systems::install_render(app);
    }
}

fn report_window_policy(
    settings: Option<Res<bevy::winit::WinitSettings>>,
    windows: Query<&bevy::window::Window, With<bevy::window::PrimaryWindow>>,
    mut previous: Local<Option<(bool, bevy::winit::UpdateMode)>>,
) {
    let (Some(settings), Some(window)) = (settings, windows.iter().next()) else { return };
    let state = (window.focused, settings.update_mode(window.focused));
    if *previous != Some(state) {
        println!("performance window policy: focused={}; actual={:?}; default={:?}",
            state.0, state.1, bevy::winit::WinitSettings::game().update_mode(state.0));
        *previous = Some(state);
    }
}

/// Sparse wall/thread-CPU timings of the serialized GLES render schedule.
/// Wall time includes driver waits; thread CPU time excludes those waits. These
/// are diagnostic boundaries, not GPU timestamps or part of the FPS verdict.
#[derive(Resource, Default)]
struct Stages {
    previous: Option<(Instant, f64, std::thread::ThreadId)>,
    wall: [f64; 13],
    cpu: [f64; 13],
    migrated: [bool; 13],
    frames: u32,
}

fn thread_seconds() -> f64 {
    #[cfg(unix)]
    {
        let mut time = libc::timespec { tv_sec: 0, tv_nsec: 0 };
        // SAFETY: clock_gettime writes one initialized, correctly sized struct.
        if unsafe { libc::clock_gettime(libc::CLOCK_THREAD_CPUTIME_ID, &mut time) } == 0 {
            return time.tv_sec as f64 + time.tv_nsec as f64 * 1e-9;
        }
    }
    0.0
}

fn record(stages: &mut Stages, boundary: usize, names: &[&str], label: &str) {
    let now = (Instant::now(), thread_seconds(), std::thread::current().id());
    if boundary > 0 {
        if let Some(last) = stages.previous {
            stages.wall[boundary - 1] += now.0.duration_since(last.0).as_secs_f64() * 1000.0;
            if now.2 == last.2 {
                stages.cpu[boundary - 1] += (now.1 - last.1).max(0.0) * 1000.0;
            } else {
                stages.migrated[boundary - 1] = true;
            }
        }
    }
    stages.previous = Some(now);
    if boundary != names.len() { return; }
    stages.frames += 1;
    if stages.frames != 60 { return; }
    let values: Vec<_> = names.iter().enumerate().map(|(i, name)| {
        let cpu = if stages.migrated[i] { "n/a".into() } else { format!("{:.3}", stages.cpu[i] / 60.0) };
        format!("{name}={:.3}/{cpu}", stages.wall[i] / 60.0)
    }).collect();
    println!("performance {label} stages: mean wall/marker-thread-CPU ms over 60 frames (n/a on thread migration; excludes other workers): {}", values.join(", "));
    stages.wall.fill(0.0);
    stages.cpu.fill(0.0);
    stages.migrated.fill(false);
    stages.frames = 0;
}

#[derive(Resource, Default)]
struct MainStages(Stages);

#[derive(ScheduleLabel, Debug, Clone, PartialEq, Eq, Hash)]
enum MainMark { Begin, AfterFirst, AfterInput, AfterFixed, AfterUpdate, AfterSpawn, AfterPost, End }

fn main_mark<const N: usize>(mut stages: ResMut<MainStages>) {
    record(&mut stages.0, N, &["first", "input", "state_and_fixed", "update", "spawn_scene", "post_update", "last"], "main");
    if N == 7 { system_timings::frame_end(); }
}

/// Inclusive system times: nested scopes must not be added to their parent.
/// Enabled only for a performance run with CPU diagnostics, with one sparse report
/// per sixty main frames. Scope CPU clocks stay on their calling thread.
pub fn system_scope(label: &'static str) -> Option<system_timings::Scope> {
    system_timings::begin(label)
}

/// Fine-grained RenderAsset clocks are useful only in the explicit whole-system
/// diagnostic run; ordinary CPU diagnostics keep the cheaper stage markers.
pub fn render_asset_scope(label: &'static str) -> Option<system_timings::Scope> {
    static DETAILED: std::sync::LazyLock<bool> = std::sync::LazyLock::new(||
        std::env::var("RC_WHOLE_SYSTEM_TIMINGS").as_deref() == Ok("1"));
    if *DETAILED { system_scope(label) } else { None }
}

mod system_timings {
    use super::thread_seconds;
    use std::{collections::BTreeMap, sync::{LazyLock, Mutex}, thread::ThreadId, time::Instant};

    static ENABLED: LazyLock<bool> = LazyLock::new(super::diagnostics_enabled);
    static TOTAL: LazyLock<Mutex<Total>> = LazyLock::new(|| Mutex::new(Total::default()));
    #[derive(Default)]
    struct Row { calls: u64, wall: f64, cpu: f64, migrated: bool }
    #[derive(Default)]
    struct Total { frames: u32, rows: BTreeMap<&'static str, Row> }

    pub struct Scope { label: &'static str, wall: Instant, cpu: f64, thread: ThreadId }
    pub(super) fn begin(label: &'static str) -> Option<Scope> {
        (*ENABLED).then(|| Scope { label, wall: Instant::now(), cpu: thread_seconds(), thread: std::thread::current().id() })
    }
    impl Drop for Scope {
        fn drop(&mut self) {
            let wall = self.wall.elapsed().as_secs_f64() * 1000.0;
            let cpu = (thread_seconds() - self.cpu).max(0.0) * 1000.0;
            let mut total = TOTAL.lock().unwrap();
            let row = total.rows.entry(self.label).or_default();
            row.calls += 1;
            row.wall += wall;
            row.cpu += cpu;
            row.migrated |= self.thread != std::thread::current().id();
        }
    }
    pub(super) fn frame_end() {
        if !*ENABLED { return; }
        let mut total = TOTAL.lock().unwrap();
        total.frames += 1;
        if total.frames < 60 { return; }
        let rows: Vec<_> = total.rows.iter().map(|(label, row)| {
            let cpu = if row.migrated { "n/a".into() } else { format!("{:.3}", row.cpu / 60.0) };
            format!("{label}={}calls/{:.3}wall/{cpu}CPU", row.calls, row.wall / 60.0)
        }).collect();
        println!("performance systems: inclusive mean ms/main-frame over 60 frames: {}", rows.join(", "));
        total.frames = 0;
        total.rows.clear();
    }
}

fn install_main_timings(app: &mut App) {
    app.init_resource::<MainStages>()
        .add_systems(MainMark::Begin, main_mark::<0>)
        .add_systems(MainMark::AfterFirst, main_mark::<1>)
        .add_systems(MainMark::AfterInput, main_mark::<2>)
        .add_systems(MainMark::AfterFixed, main_mark::<3>)
        .add_systems(MainMark::AfterUpdate, main_mark::<4>)
        .add_systems(MainMark::AfterSpawn, main_mark::<5>)
        .add_systems(MainMark::AfterPost, main_mark::<6>)
        .add_systems(MainMark::End, main_mark::<7>);
    // A marker has no parallel work. Run it directly to avoid task dispatch
    // overhead and keep main-loop CPU boundaries on their calling thread.
    for label in [MainMark::Begin, MainMark::AfterFirst, MainMark::AfterInput,
        MainMark::AfterFixed, MainMark::AfterUpdate, MainMark::AfterSpawn, MainMark::AfterPost, MainMark::End]
    {
        app.world_mut().schedule_scope(label, |_world, schedule| {
            schedule.set_executor(bevy::ecs::schedule::SingleThreadedExecutor::new());
        });
    }
    let mut order = app.world_mut().resource_mut::<bevy::app::MainScheduleOrder>();
    order.insert_before(First, MainMark::Begin);
    order.insert_after(First, MainMark::AfterFirst);
    order.insert_after(PreUpdate, MainMark::AfterInput);
    order.insert_after(bevy::app::RunFixedMainLoop, MainMark::AfterFixed);
    order.insert_after(Update, MainMark::AfterUpdate);
    order.insert_after(bevy::app::SpawnScene, MainMark::AfterSpawn);
    order.insert_after(PostUpdate, MainMark::AfterPost);
    order.insert_after(Last, MainMark::End);
}

fn mark<const N: usize>(mut stages: ResMut<Stages>) {
    record(&mut stages, N, &["extract_commands", "prepare_assets", "prepare_meshes", "create_views", "specialize", "prepare_views", "queue", "sort", "resources", "bind_groups", "render_submit", "cleanup", "post_cleanup"], "render");
}

#[derive(Resource, Default)]
struct GraphStages(Stages);

fn graph_mark<const N: usize>(mut stages: ResMut<GraphStages>) {
    record(&mut stages.0, N, &["begin", "encode_views", "submit_driver", "finish"], "graph");
}

fn install_stage_timings(app: &mut App) {
    let Some(render) = app.get_sub_app_mut(RenderApp) else { return; };
    use RenderSystems as S;
    render.init_resource::<Stages>().add_systems(Render, (
        mark::<0>.before(S::ExtractCommands),
        mark::<1>.after(S::ExtractCommands).before(S::PrepareAssets).before(S::PrepareMeshes),
        mark::<2>.after(S::PrepareAssets).before(S::PrepareMeshes),
        mark::<3>.after(S::PrepareMeshes).before(S::CreateViews),
        mark::<4>.after(S::CreateViews).before(S::Specialize),
        mark::<5>.after(S::Specialize).before(S::PrepareViews),
        mark::<6>.after(S::PrepareViews).before(S::Queue),
        mark::<7>.after(S::Queue).before(S::PhaseSort),
        mark::<8>.after(S::PhaseSort).before(S::Prepare),
        mark::<9>.after(S::PrepareResourcesFlush).before(S::PrepareBindGroups),
        mark::<10>.after(S::Prepare).before(S::Render),
        mark::<11>.after(S::Render).before(S::Cleanup),
        mark::<12>.after(S::Cleanup).before(S::PostCleanup),
        mark::<13>.after(S::PostCleanup),
    ));
    use RenderGraphSystems as G;
    render.init_resource::<GraphStages>().add_systems(RenderGraph, (
        graph_mark::<0>.before(G::Begin),
        graph_mark::<1>.after(G::Begin).before(G::Render),
        graph_mark::<2>.after(G::Render).before(G::Submit),
        graph_mark::<3>.after(G::Submit).before(G::Finish),
        graph_mark::<4>.after(G::Finish),
    ));
}

fn percentile(sorted: &[f64], percent: usize) -> f64 {
    sorted[(sorted.len() * percent).div_ceil(100).saturating_sub(1).min(sorted.len() - 1)]
}

#[cfg(any(test, all(feature = "gles", not(target_arch = "wasm32"))))]
fn draw_finish_profile_requested(value: Option<&str>) -> bool { value == Some("1") }

fn measure(
    mut window: ResMut<Window>,
    pipelines: Res<crate::determinism::PipelineStatus>,
    ticks: Res<crate::determinism::GameTicks>,
    play: Option<Res<crate::gameplay::Play>>,
    mut commands: Commands,
    mut exit: MessageWriter<AppExit>,
) {
    if window.done { return; }
    let now = Instant::now();
    if window.start.is_none() {
        let (total, waiting) = pipelines.get();
        if total == 0 || waiting != 0 { window.ready = None; return; }
        let ready = *window.ready.get_or_insert(now);
        if now.duration_since(ready) < Duration::from_secs(5) { return; }
        window.start = Some((now, ticks.0));
        window.simulation.begin(play.as_ref().map(|play| play.game.counter));
        window.previous = Some(now);
        println!("performance window: {} seconds begin after pipeline readiness and 5-second warmup; normal game time", window.seconds);
        return;
    }
    window.simulation.observe(play.as_ref().map(|play| play.game.counter));
    let last = window.previous.replace(now).unwrap();
    window.intervals.push(now.duration_since(last).as_secs_f64() * 1000.0);
    let (start, first_tick) = window.start.unwrap();
    let elapsed = now.duration_since(start).as_secs_f64();
    if elapsed < f64::from(window.seconds) { return; }
    window.done = true;
    let frames = window.intervals.len();
    let mut sorted = window.intervals.clone();
    sorted.sort_unstable_by(f64::total_cmp);
    let game_ticks = ticks.0.saturating_sub(first_tick);
    if let Some(actual) = window.simulation.ticks() {
        println!("performance simulation: {actual} Game::counter ticks / {elapsed:.6}s = {:.3} Hz; fixed-schedule ticks {game_ticks}; world pauses are excluded from Game::counter", actual as f64 / elapsed);
    } else {
        println!("performance simulation: unavailable Game::counter discontinuity / {elapsed:.6}s; fixed-schedule ticks {game_ticks};");
    }
    let report = format!(concat!(
        "{{\"schema\":1,\"kind\":\"rerac-normal-clock-performance\",",
        "\"seconds\":{},\"frames\":{},\"fps\":{},\"mean_ms\":{},\"p50_ms\":{},\"p95_ms\":{},\"p99_ms\":{},\"max_ms\":{},",
        "\"game_ticks\":{},\"game_hz\":{},\"frame_intervals_ms\":{:?}}}"),
        elapsed, frames, frames as f64 / elapsed, elapsed * 1000.0 / frames as f64,
        percentile(&sorted, 50), percentile(&sorted, 95), percentile(&sorted, 99), sorted[frames - 1],
        game_ticks, game_ticks as f64 / elapsed, window.intervals);
    let written = std::fs::OpenOptions::new().write(true).create_new(true).open(&window.report)
        .and_then(|mut file| file.write_all(report.as_bytes()));
    if let Err(error) = written {
        eprintln!("performance report failed: {error}");
        exit.write(AppExit::error());
        return;
    }
    println!("performance complete: {:.2} FPS, p95 {:.2} ms, {:.2} game ticks/s, report {}", frames as f64 / elapsed, percentile(&sorted, 95), game_ticks as f64 / elapsed, window.report.display());
    // Synchronized draw profiling is separate from ordinary present counts.
    // It is opt-in because glFinish changes scheduling and can interrupt audio.
    #[cfg(all(feature = "gles", not(target_arch = "wasm32")))]
    if draw_finish_profile_requested(std::env::var("RC_DRAW_FINISH_PROFILE").ok().as_deref()) {
        wgpu::hal::gles::request_draw_finish_profile();
    }
    let path = window.screenshot.clone();
    commands.spawn(Screenshot::primary_window()).observe(move |shot: On<ScreenshotCaptured>, mut exit: MessageWriter<AppExit>| {
        let result = shot.image.clone().try_into_dynamic().map_err(|error| format!("{error:?}"))
            .and_then(|image| image.to_rgb8().save(&path).map_err(|error| error.to_string()));
        match result {
            Ok(()) => { println!("performance screenshot saved to {}", path.display()); exit.write(AppExit::Success); }
            Err(error) => { eprintln!("performance screenshot failed: {error}"); exit.write(AppExit::error()); }
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn simulation_counter_discontinuity_invalidates_rate() {
        let mut c = CounterContinuity::default();
        c.begin(Some(100));
        for v in [110, 110, 5, 150] { c.observe(Some(v)); }
        assert_eq!(c.ticks(), None);
        c.begin(Some(100));
        c.observe(Some(110));
        c.observe(Some(110));
        assert_eq!(c.ticks(), Some(10));
        c.observe(Some(0));
        assert_eq!(c.ticks(), None);
        c.begin(Some(100));
        c.observe(None);
        assert_eq!(c.ticks(), None);
    }

    #[test]
    fn draw_finish_profile_is_explicitly_opt_in() {
        assert!(!draw_finish_profile_requested(None));
        for value in ["", "0", "true", "false", "2"] {
            assert!(!draw_finish_profile_requested(Some(value)));
        }
        assert!(draw_finish_profile_requested(Some("1")));
    }

    #[test]
    fn frame_percentiles_retain_stalls_and_handle_short_windows() {
        let samples = [10.0, 11.0, 12.0, 150.0];
        assert_eq!(percentile(&samples, 50), 11.0);
        assert_eq!(percentile(&samples, 95), 150.0);
        assert_eq!(percentile(&samples, 99), 150.0);
        assert_eq!(percentile(&[35.0], 50), 35.0);
    }

    #[test]
    fn handheld_main_clock_preserves_fixed_ticks() {
        #[derive(Resource, Default)]
        struct Ticks(u64);
        fn tick(mut ticks: ResMut<Ticks>) { ticks.0 += 1; }
        let run = |profile, serial| {
            let mut app = App::new();
            app.add_plugins(MinimalPlugins)
                .insert_resource(bevy::time::TimeUpdateStrategy::FixedTimesteps(2))
                .insert_resource(Time::<Fixed>::from_hz(60.0))
                .init_resource::<Ticks>().add_systems(FixedUpdate, tick);
            if profile { install_main_timings(&mut app); }
            // MinimalPlugins leaves unused schedules absent. Initialize the
            // actual order, including empty boundaries, before checking that
            // serial execution covers every main and fixed schedule.
            let mut labels = app.world().resource::<bevy::app::MainScheduleOrder>().labels.clone();
            labels.extend(app.world().resource::<bevy::app::FixedMainScheduleOrder>().labels.iter().copied());
            for label in &labels { app.init_schedule(*label); }
            if serial { assert_eq!(crate::handheld_profile::serial_main_schedules(&mut app), labels.len()); }
            for _ in 0..5 { app.update(); }
            let frames = app.world().get_resource::<MainStages>().map(|s| s.0.frames);
            (app.world().resource::<Ticks>().0, frames)
        };
        let control = run(false, false);
        let unprofiled_serial = run(false, true);
        let measured = run(true, false);
        let serial = run(true, true);
        assert!(control.0 > 0);
        assert_eq!(unprofiled_serial, control);
        assert_eq!(measured.0, control.0);
        assert_eq!(measured.1, Some(5));
        assert_eq!(serial, measured);
    }

    #[test]
    fn handheld_continuous_window_updates_preserve_clock_and_cover_both_focus_states() {
        let mut app = App::new();
        app.add_plugins(MinimalPlugins).insert_resource(Time::<Fixed>::from_hz(60.0))
            .insert_resource(bevy::winit::WinitSettings::desktop_app());
        let timestep = app.world().resource::<Time<Fixed>>().timestep();
        crate::handheld_profile::continuous_window_updates(&mut app);
        let settings = app.world().resource::<bevy::winit::WinitSettings>();
        assert_eq!(settings.update_mode(true), bevy::winit::UpdateMode::Continuous);
        assert_eq!(settings.update_mode(false), bevy::winit::UpdateMode::Continuous);
        assert_eq!(app.world().resource::<Time<Fixed>>().timestep(), timestep);
    }
}
