//! One normal-clock process for handheld scene sweeps, route coverage and PGO training.

use crate::determinism::PipelineStatus;
use crate::gameplay::Play;
use crate::level_switch::{LevelChange, LevelEndFrame, LevelGeneration};
use bevy::prelude::*;
use bevy::render::view::screenshot::{Screenshot, ScreenshotCaptured};
use rc_game::hero::{physics, state};
use rc_game::pad::{PadInput, button};
use std::collections::{BTreeMap, HashMap};
use std::fs::OpenOptions;
use std::io::{self, BufWriter, Write};
use std::path::PathBuf;
use std::time::{Duration, Instant};

#[derive(Clone, Copy, PartialEq, Eq)]
enum Mode {
    Render,
    Traverse,
    Glitches,
    Train,
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum Instrumentation {
    Production,
    Light,
    Full,
}

#[derive(Clone)]
struct Config {
    mode: Mode,
    instrumentation: Instrumentation,
    seconds: u64,
    levels: Vec<u32>,
}

impl Config {
    fn parse(script: &str) -> anyhow::Result<Self> {
        let fields: Vec<_> = script.split(':').collect();
        let ["lab", mode, instrumentation, seconds, levels] = fields.as_slice() else {
            anyhow::bail!("expected lab:<mode>:<instrumentation>:<seconds>:<level+...>");
        };
        let mode = match *mode {
            "render" => Mode::Render,
            "traverse" => Mode::Traverse,
            "glitches" => Mode::Glitches,
            "train" => Mode::Train,
            _ => anyhow::bail!("unknown suite mode"),
        };
        let instrumentation = match *instrumentation {
            "production" => Instrumentation::Production,
            "light" => Instrumentation::Light,
            "full" => Instrumentation::Full,
            _ => anyhow::bail!("unknown suite instrumentation"),
        };
        let seconds = seconds.parse()?;
        let levels = levels.split('+').map(str::parse).collect::<Result<Vec<u32>, _>>()?;
        anyhow::ensure!((2..=60).contains(&seconds), "scene duration must be 2..60 seconds");
        anyhow::ensure!(levels.len() <= 19 && levels.iter().all(|&level| level < 19),
            "choose one or more Ratchet & Clank levels 0..18");
        anyhow::ensure!(levels.iter().enumerate().all(|(i, level)| !levels[..i].contains(level)),
            "duplicate level in suite");
        anyhow::ensure!(mode != Mode::Traverse || levels.len() == 1, "traverse requires exactly one planet");
        anyhow::ensure!(mode != Mode::Train || instrumentation == Instrumentation::Production, "training requires production instrumentation");
        anyhow::ensure!(mode != Mode::Glitches || instrumentation != Instrumentation::Production, "glitch detection requires light or full instrumentation");
        Ok(Self { mode, instrumentation, seconds, levels })
    }

    fn burst(&self) -> usize {
        match self.mode {
            Mode::Train => 0,
            Mode::Glitches => 8,
            _ => 1,
        }
    }
}

pub(crate) fn is_suite_script(script: &str) -> bool { script.starts_with("lab:") }

static CONFIG: std::sync::LazyLock<Option<Config>> = std::sync::LazyLock::new(|| {
    let script = std::env::var("RC_PLAY_SCRIPT").ok().filter(|script| is_suite_script(script))?;
    Some(Config::parse(&script).expect("invalid handheld suite request"))
});

pub(crate) fn requested() -> bool { CONFIG.is_some() }

pub(crate) fn instrumentation() -> Option<Instrumentation> {
    CONFIG.as_ref().map(|config| config.instrumentation)
}

pub(crate) fn configure_instrumentation() {
    let Some(config) = CONFIG.as_ref() else { return };
    if config.instrumentation != Instrumentation::Production {
        std::env::set_var("WGPU_GLES_TIMINGS", "1");
    }
    if config.instrumentation == Instrumentation::Full {
        // The portable simulation uses this marker together with
        // RC_CPU_DIAGNOSTICS to enable its scheduler and collision timers.
        std::env::set_var("RC_PERF_SECONDS", config.seconds.to_string());
        std::env::set_var("RC_CPU_DIAGNOSTICS", "1");
        std::env::set_var("RC_WHOLE_SYSTEM_TIMINGS", "1");
        std::env::set_var("WGPU_GLES_COMMAND_TIMINGS", "1");
    }
}

const THUMB_WIDTH: u32 = 128;
const THUMB_HEIGHT: u32 = 96;
const START_LIMIT: Duration = Duration::from_secs(75);
const CAPTURE_LIMIT: Duration = Duration::from_secs(20);

#[derive(Clone, Copy)]
struct Stop {
    at: Vec3,
    heading: f32,
    warp: bool,
    walk_ticks: u64,
}

fn floor_at(collision: &rc_formats::collision::Collision, at: Vec3, height: f32) -> Option<Vec3> {
    let start = physics::from_f32x3((at + Vec3::Z * height).to_array());
    let end = physics::from_f32x3((at - Vec3::Z * height).to_array());
    let floor = physics::line_world(collision, start, end, 2)?;
    (floor.normal[2] > 0.0).then_some(Vec3::from_array(floor.point))
}

/// Deterministic floor samples spread across the collision mesh. Picking broad
/// upward-facing surfaces avoids most walls, undersides and isolated props.
fn floor_stops(level: &crate::level_load::LoadedLevel, origin: Vec3) -> Vec<Vec3> {
    let Some(collision) = &level.collision else { return Vec::new() };
    // Collision extends well beyond the visible level. Use nearby terrain
    // bounds to prefer ordinary scene surfaces over isolated collision planes.
    let terrain_cell = |at: Vec3| ((at.x / 32.0).floor() as i32, (at.y / 32.0).floor() as i32);
    let mut terrain = HashMap::<(i32, i32), Vec<(Vec3, f32)>>::new();
    for fragment in &level.tfrags {
        let [x, y, z, radius] = fragment.header.bsphere;
        let at = Vec3::new(x, y, z) / 1024.0;
        if at.is_finite() && radius.is_finite() && radius > 0.0 {
            terrain.entry(terrain_cell(at)).or_default().push((at, (radius / 1024.0).clamp(2.0, 20.0)));
        }
    }
    let visible_floor = |at: Vec3| {
        let (x, y) = terrain_cell(at);
        (-1..=1).any(|dx| (-1..=1).any(|dy| {
            terrain.get(&(x + dx, y + dy)).is_some_and(|row| row.iter().any(|(center, radius)| {
                let offset = *center - at;
                Vec2::new(offset.x, offset.y).length_squared() <= (radius + 10.0).powi(2)
                    && offset.z.abs() <= radius + 4.0
            }))
        }))
    };
    let mut candidates = Vec::new();
    for face in rc_formats::collision::collision_triangles(collision) {
        let [a, b, c] = [face.a, face.b, face.c].map(Vec3::from_array);
        // Collision normals use (v2-v0) × (v1-v0).
        let normal = (c - a).cross(b - a);
        let at = (a + b + c) / 3.0;
        let area = normal.z;
        if area > 0.5 && area >= normal.length() * 0.8 && at.is_finite()
            && (4.0..1020.0).contains(&at.x) && (4.0..1020.0).contains(&at.y)
            && at.z > level.death_z + 1.0
        {
            candidates.push((at, area, visible_floor(at)));
        }
    }
    // Some rooms use prop geometry instead of terrain. Keep a fallback for
    // those levels, while sampling terrain-backed cells wherever possible.
    let use_terrain = candidates.iter().filter(|(_, _, near)| *near).take(16).count() == 16;
    if use_terrain { candidates.retain(|(_, _, near)| *near); }
    let lo = candidates.iter().fold(origin, |lo, &(at, _, _)| lo.min(at));
    let hi = candidates.iter().fold(origin, |hi, &(at, _, _)| hi.max(at));
    let size = ((hi - lo) / 8.0).max(Vec3::splat(8.0));
    let bucket = |at: Vec3| (((at.x - lo.x) / size.x) as u32).min(7) * 8
        + (((at.y - lo.y) / size.y) as u32).min(7);
    let mut cells = BTreeMap::new();
    for (at, area, _) in candidates {
        if bucket(at) == bucket(origin) { continue; }
        let best = cells.entry(bucket(at)).or_insert((at, area));
        if area > best.1 { *best = (at, area); }
    }
    cells.into_values().filter_map(|(at, _)| floor_at(collision, at, 0.5)).collect()
}

fn route(level: &crate::level_load::LoadedLevel, origin: Vec3, yaw: f32, mode: Mode) -> Vec<Stop> {
    let mut positions = vec![origin];
    if mode != Mode::Render {
        let mut remaining = floor_stops(level, origin);
        let count = if mode == Mode::Traverse { remaining.len() } else { remaining.len().min(3) };
        for _ in 0..count {
            let last = *positions.last().unwrap();
            let score = |at: Vec3| {
                if mode == Mode::Traverse {
                    last.distance_squared(at)
                } else {
                    -positions.iter().map(|p| p.distance_squared(at)).fold(f32::INFINITY, f32::min)
                }
            };
            let index = remaining.iter().enumerate()
                .min_by(|(_, a), (_, b)| score(**a).total_cmp(&score(**b))).unwrap().0;
            positions.push(remaining.swap_remove(index));
        }
    }
    positions.iter().enumerate().map(|(i, &at)| {
        let heading = positions.get(i + 1).map_or(yaw, |next| {
            let delta = *next - at;
            delta.y.atan2(delta.x)
        });
        // Stop the scripted pad before an unconnected surface ends. Keep
        // the actual unmodified gameplay tick and collision checks in use.
        let safe_heading = level.collision.as_ref().filter(|_| i > 0).and_then(|collision| {
            [0.0, 0.8, -0.8, 1.6, -1.6, std::f32::consts::PI].into_iter()
                .map(|turn| heading + turn)
                .find(|&yaw| {
                    let direction = Vec3::new(yaw.cos(), yaw.sin(), 0.0);
                    [2.0, 5.0, 9.0].into_iter().all(|distance| {
                        floor_at(collision, at + distance * direction, 1.75).is_some()
                    })
                })
        });
        let walk_ticks = if i == 0 { u64::MAX } else if safe_heading.is_some() { 40 } else { 0 };
        Stop { at, heading: safe_heading.unwrap_or(heading), warp: i > 0, walk_ticks }
    }).collect()
}

/// This resource exists only during a suite. Leaving the normal pad path
/// intact also keeps the production build free of extra diagnostic schedules.
#[derive(Resource, Default)]
pub(crate) struct Driver {
    anchor: Option<Stop>,
    pub(crate) active: bool,
    pub(crate) transitioning: bool,
    moving: bool,
    move_start: u64,
}

impl Driver {
    pub(crate) fn input(&self, tick: u64) -> PadInput {
        let mut input = PadInput::neutral();
        if self.moving {
            let tick = tick.saturating_sub(self.move_start);
            let walk_ticks = self.anchor.map_or(0, |stop| stop.walk_ticks);
            if tick < walk_ticks { input.ly = PadInput::axis_byte(-0.85); }
            if walk_ticks == u64::MAX && tick % 93 < 5 { input = input.press(button::CROSS); }
            if tick % 71 < 4 { input = input.press(button::SQUARE); }
        }
        input
    }

    pub(crate) fn replenish(play: &mut Play) {
        play.game.hero.health = play.game.hero.health.max(4);
        play.game.hero.f510 = 2;
    }

    pub(crate) fn recover(&self, play: &mut Play) {
        let hero = &play.game.hero;
        if hero.fell_out != 0 || hero.health == 0 || !state::implemented(hero.state) {
            if let Some(stop) = self.anchor { warp(play, stop); }
        }
    }
}

fn warp(play: &mut Play, stop: Stop) {
    let hero = &mut play.game.hero;
    hero.pos = physics::from_f32x3((stop.at + Vec3::Z * 0.45).to_array());
    hero.rot[2] = rc_game::ps2v::Pf::f(stop.heading);
    hero.target_yaw = hero.rot[2];
    hero.yaw_vel = rc_game::ps2v::Pf::ZERO;
    hero.vel = physics::V0;
    hero.state = state::FALL;
    hero.substate = 0;
    hero.fell_out = 0;
    hero.damage.events.clear();
    hero.fx.camera_reset = true;
    let moby = hero.hero_moby(play.hero_id);
    hero.write_back(&mut play.game.mobys.mobys[moby]);
    Driver::replenish(play);
}

struct Sample {
    pixels: Vec<u8>,
    dimensions: UVec2,
}

struct Timing {
    start: Instant,
    last: Instant,
    tick: u64,
    frames: usize,
    ms: Vec<f64>,
}

enum Phase {
    Load { started: Instant, generation: Option<u64> },
    Settle { started: Instant, ready: Option<Instant> },
    Measure(Timing),
    Capture { started: Instant, requested: usize },
    Done,
}

#[derive(Resource)]
struct Suite {
    config: Config,
    report: PathBuf,
    phase: Phase,
    planet: usize,
    stops: Vec<Stop>,
    stop: usize,
    reports: Vec<String>,
    samples: BTreeMap<usize, Sample>,
    thumbs: Vec<Vec<u8>>,
    flashes: Vec<Vec<u8>>,
    timing: Option<Timing>,
    origin: Vec3,
    load_ms: f64,
}

pub(crate) struct SuitePlugin;

impl Plugin for SuitePlugin {
    fn build(&self, app: &mut App) {
        let Some(config) = CONFIG.as_ref().cloned() else { return };
        for flag in ["RC_SAVE_DIR", "RC_SETTINGS_FILE", "RC_CACHE", "RC_FRONTEND", "RC_SCENE"] {
            assert_eq!(std::env::var(flag).as_deref(), Ok("0"), "suite requires {flag}=0");
        }
        assert!(!crate::determinism::deterministic(), "suite requires wall-clock gameplay");
        assert_eq!(crate::level_load::level_index(), config.levels[0], "RC_LEVEL must name the first suite level");
        let report = std::env::var_os("RC_PERF_REPORT").expect("suite requires RC_PERF_REPORT").into();
        crate::determinism::ensure_pipeline_status(app);
        app.init_resource::<Driver>()
            .insert_resource(Suite {
                config, report, phase: Phase::Load { started: Instant::now(), generation: None },
                planet: 0, stops: Vec::new(), stop: 0, reports: Vec::new(),
                samples: BTreeMap::new(), thumbs: Vec::new(), flashes: Vec::new(), timing: None,
                origin: Vec3::ZERO, load_ms: 0.0,
            })
            .add_systems(PostUpdate, blank_transition.before(crate::travel_render::view_layers))
            .add_systems(Last, run.before(LevelEndFrame::Retire));
    }
}

// Use the normal transition camera layers before the end-of-frame scenery
// retirement. Even on large levels, the old world must stop presenting before
// the next one allocates its meshes and textures.
fn blank_transition(driver: Res<Driver>, mut travel: ResMut<crate::travel_render::Travel>) {
    travel.set_suite_blank(driver.transitioning);
}

fn run(
    mut suite: ResMut<Suite>,
    mut driver: ResMut<Driver>,
    level: Res<crate::Level>,
    pipelines: Res<PipelineStatus>,
    generation: Res<LevelGeneration>,
    game_frame: Res<crate::display::GameFrame>,
    mut change: ResMut<LevelChange>,
    mut play: Option<ResMut<Play>>,
    mut commands: Commands,
    mut exit: MessageWriter<AppExit>,
) {
    let now = Instant::now();
    let suite = &mut *suite;
    let level_id = suite.config.levels[suite.planet];
    let phase = std::mem::replace(&mut suite.phase, Phase::Done);
    let result = (|| -> anyhow::Result<Phase> {
        if !matches!(phase, Phase::Load { .. } | Phase::Done) {
            anyhow::ensure!(crate::level_load::level_index() == level_id, "unexpected planet change during measurement");
        }
        Ok(match phase {
            Phase::Load { started, generation: previous } => {
                anyhow::ensure!(now.duration_since(started) < START_LIMIT, "planet {level_id} did not load and start gameplay");
                if crate::level_load::level_index() != level_id || previous == Some(generation.0) || play.is_none() {
                    if change.loaded() { change.swap(); }
                    return Ok(Phase::Load { started, generation: previous });
                }
                let play = play.as_deref_mut().unwrap();
                let at = Vec3::from_array(play.game.hero.position());
                suite.stops = route(&level.0, at, play.game.hero.rot[2].to_f32(), suite.config.mode);
                suite.stop = 0;
                suite.load_ms = now.duration_since(started).as_secs_f64() * 1000.0;
                if suite.config.mode != Mode::Render {
                    anyhow::ensure!(suite.stops.len() > 1, "planet {level_id} has no usable route anchors");
                }
                begin_stop(suite, &mut driver, play, now)
            }
            Phase::Settle { started, mut ready } => {
                anyhow::ensure!(now.duration_since(started) < START_LIMIT, "planet {level_id} scene {} did not settle", suite.stop);
                if matches!(pipelines.get(), (total, 0) if total > 0) {
                    let since = *ready.get_or_insert(now);
                    if now.duration_since(since) >= Duration::from_secs(1) {
                        let play = play.as_deref().ok_or_else(|| anyhow::anyhow!("gameplay disappeared before measurement"))?;
                        driver.moving = true;
                        driver.move_start = play.game.counter;
                        suite.origin = Vec3::from_array(play.game.hero.position());
                        println!("handheld suite measurement begin planet={level_id} scene={}", suite.stop);
                        return Ok(Phase::Measure(Timing {
                            start: now, last: now, tick: play.game.counter, frames: 0, ms: Vec::new(),
                        }));
                    }
                } else {
                    ready = None;
                }
                Phase::Settle { started, ready }
            }
            Phase::Measure(mut timing) => {
                timing.frames += 1;
                if suite.config.instrumentation != Instrumentation::Production {
                    timing.ms.push(now.duration_since(timing.last).as_secs_f64() * 1000.0);
                }
                timing.last = now;
                if now.duration_since(timing.start).as_secs_f64() < suite.config.seconds as f64 {
                    return Ok(Phase::Measure(timing));
                }
                println!("handheld suite measurement end planet={level_id} scene={}", suite.stop);
                driver.moving = false;
                suite.timing = Some(timing);
                let play = play.as_deref().ok_or_else(|| anyhow::anyhow!("gameplay disappeared during measurement"))?;
                record_measurement(suite, play)?;
                Phase::Capture { started: now, requested: 0 }
            }
            Phase::Capture { started, mut requested } => {
                anyhow::ensure!(now.duration_since(started) < CAPTURE_LIMIT, "planet {level_id} scene {} capture timed out", suite.stop);
                let count = suite.config.burst();
                if requested < count {
                    let index = requested;
                    let screenshot = if std::env::var("RC_CAPTURE_WINDOW").as_deref() == Ok("1") {
                        Screenshot::primary_window()
                    } else {
                        Screenshot::image(game_frame.image.clone())
                    };
                    commands.spawn(screenshot).observe(
                        move |shot: On<ScreenshotCaptured>, mut suite: ResMut<Suite>| {
                            if let Ok(image) = shot.image.clone().try_into_dynamic() {
                                let image = image.into_rgb8();
                                let mut pixels = Vec::with_capacity((THUMB_WIDTH * THUMB_HEIGHT * 3) as usize);
                                for y in 0..THUMB_HEIGHT {
                                    for x in 0..THUMB_WIDTH {
                                        pixels.extend(image.get_pixel(x * image.width() / THUMB_WIDTH, y * image.height() / THUMB_HEIGHT).0);
                                    }
                                }
                                suite.samples.insert(index, Sample { pixels, dimensions: UVec2::new(image.width(), image.height()) });
                            }
                        });
                    requested += 1;
                }
                if suite.samples.len() != count { return Ok(Phase::Capture { started, requested }); }
                record_visuals(suite)?;
                let play = play.as_deref_mut().ok_or_else(|| anyhow::anyhow!("gameplay disappeared after measurement"))?;
                if suite.stop + 1 < suite.stops.len() {
                    suite.stop += 1;
                    begin_stop(suite, &mut driver, play, now)
                } else if suite.planet + 1 < suite.config.levels.len() {
                    suite.planet += 1;
                    driver.active = false;
                    driver.transitioning = true;
                    change.start_load(suite.config.levels[suite.planet], crate::gameplay::level_spawn_save(None, suite.config.levels[suite.planet]));
                    Phase::Load { started: now, generation: Some(generation.0) }
                } else {
                    suite.finish()?;
                    exit.write(AppExit::Success);
                    Phase::Done
                }
            }
            Phase::Done => Phase::Done,
        })
    })();
    match result {
        Ok(next) => suite.phase = next,
        Err(error) => {
            eprintln!("handheld suite failed: {error:#}");
            exit.write(AppExit::error());
        }
    }
}

fn begin_stop(suite: &Suite, driver: &mut Driver, play: &mut Play, now: Instant) -> Phase {
    let stop = suite.stops[suite.stop];
    if stop.warp { warp(play, stop); }
    driver.anchor = Some(stop);
    driver.active = true;
    driver.transitioning = false;
    driver.moving = false;
    Phase::Settle { started: now, ready: None }
}

fn record_measurement(suite: &mut Suite, play: &Play) -> anyhow::Result<()> {
    let timing = suite.timing.take().unwrap();
    let seconds = timing.last.duration_since(timing.start).as_secs_f64();
    let ticks = play.game.counter.checked_sub(timing.tick)
        .ok_or_else(|| anyhow::anyhow!("game counter reset during measurement"))?;
    anyhow::ensure!(ticks > 0 && timing.frames >= 2, "gameplay or rendering ceased during measurement");
    let at = suite.stops[suite.stop].at.to_array();
    let movement = suite.origin.distance(Vec3::from_array(play.game.hero.position()));
    anyhow::ensure!(movement.is_finite(),
        "planet {} scene {} recorded non-finite movement", suite.config.levels[suite.planet], suite.stop);
    let sorted = {
        let mut sorted = timing.ms.clone();
        sorted.sort_unstable_by(f64::total_cmp);
        sorted
    };
    let percentile = |q: usize| sorted.get((sorted.len() * q).div_ceil(100).saturating_sub(1))
        .map_or_else(|| "null".into(), |v| v.to_string());
    suite.reports.push(format!(
        concat!("{{\"level\":{},\"scene\":{},\"scenes_on_level\":{},\"anchor\":{:?},\"warp\":{},",
            "\"level_load_ms\":{},\"seconds\":{},\"updates\":{},\"updates_per_second\":{},",
            "\"game_ticks\":{},\"game_hz\":{},\"displacement\":{},\"p50_ms\":{},\"p95_ms\":{},",
            "\"p99_ms\":{},\"max_ms\":{},\"frame_intervals_ms\":{:?}"),
        suite.config.levels[suite.planet], suite.stop, suite.stops.len(), at, suite.stops[suite.stop].warp,
        suite.load_ms, seconds, timing.frames, timing.frames as f64 / seconds, ticks,
        ticks as f64 / seconds, movement, percentile(50), percentile(95), percentile(99), percentile(100), timing.ms,
    ));
    Ok(())
}

fn image_difference(a: &Sample, b: &Sample) -> f64 {
    a.pixels.iter().zip(&b.pixels).map(|(a, b)| f64::from(a.abs_diff(*b))).sum::<f64>()
        / (a.pixels.len() as f64 * 255.0)
}

/// An abrupt change that returns to the prior image is more suspicious than
/// steady motion. Score local 16×16 thumbnail regions as well as the whole
/// frame so a localized flicker is not averaged away.
fn local_flash_score(a: &Sample, b: &Sample, c: &Sample) -> f64 {
    let mut worst = 0.0_f64;
    let stride = THUMB_WIDTH as usize * 3;
    for top in (0..THUMB_HEIGHT as usize).step_by(16) {
        for left in (0..stride).step_by(16 * 3) {
            let (mut ab, mut bc, mut ac) = (0_u32, 0_u32, 0_u32);
            for y in top..top + 16 {
                for x in left..left + 16 * 3 {
                    let i = y * stride + x;
                    ab += u32::from(a.pixels[i].abs_diff(b.pixels[i]));
                    bc += u32::from(b.pixels[i].abs_diff(c.pixels[i]));
                    ac += u32::from(a.pixels[i].abs_diff(c.pixels[i]));
                }
            }
            let score = f64::from(ab.min(bc).saturating_sub(ac)) / (16.0 * 16.0 * 3.0 * 255.0);
            worst = worst.max(score);
        }
    }
    worst
}

fn record_visuals(suite: &mut Suite) -> anyhow::Result<()> {
    let samples: Vec<_> = std::mem::take(&mut suite.samples).into_values().collect();
    let report = suite.reports.last_mut().unwrap();
    if let Some(first) = samples.first() {
        anyhow::ensure!(first.dimensions.x > 0 && first.dimensions.y > 0 &&
            samples.iter().all(|sample| sample.dimensions == first.dimensions), "invalid capture dimensions");
        let distances: Vec<_> = samples.windows(2).map(|pair| image_difference(&pair[0], &pair[1])).collect();
        let flash = samples.windows(3).enumerate().map(|(index, trio)| {
            let score = image_difference(&trio[0], &trio[1]).min(image_difference(&trio[1], &trio[2]))
                - image_difference(&trio[0], &trio[2]);
            (index + 1, score.max(0.0), local_flash_score(&trio[0], &trio[1], &trio[2]))
        }).max_by(|(_, a, local_a), (_, b, local_b)| (a * 3.0 + local_a).total_cmp(&(b * 3.0 + local_b)));
        let (index, flash_score, local_score) = flash.unwrap_or((0, 0.0, 0.0));
        let (dark_index, darkest) = samples.iter().enumerate().map(|(i, sample)| {
            let mean = sample.pixels.iter().map(|&x| f64::from(x)).sum::<f64>() / sample.pixels.len() as f64;
            (i, mean)
        }).min_by(|(_, a), (_, b)| a.total_cmp(b)).unwrap();
        let marked = flash_score > 0.06 || local_score > 0.22 || darkest < 3.0;
        let selected = if darkest < 3.0 { dark_index } else if marked { index } else { 0 };
        let visual_index = suite.thumbs.len();
        suite.thumbs.push(samples[selected].pixels.clone());
        let triplet = if marked && samples.len() >= 3 && suite.flashes.len() < 48 {
            let center = selected.clamp(1, samples.len() - 2);
            let first = suite.flashes.len();
            suite.flashes.extend(samples[center - 1..=center + 1].iter().map(|sample| sample.pixels.clone()));
            format!("{:?}", [first, first + 1, first + 2])
        } else {
            "null".into()
        };
        use std::fmt::Write as _;
        write!(report, ",\"visual\":{{\"tile\":{},\"frames\":{},\"width\":{},\"height\":{},\"adjacent_rgb_delta\":{:?},\"flash_score\":{},\"local_flash_score\":{},\"darkest_mean\":{},\"review\":{},\"triplet_tiles\":{}}}",
            visual_index, samples.len(), first.dimensions.x, first.dimensions.y, distances, flash_score, local_score, darkest, marked, triplet)?;
    }
    report.push('}');
    Ok(())
}

fn write_sheet(path: PathBuf, images: &[Vec<u8>]) -> io::Result<()> {
    if images.is_empty() { return Ok(()); }
    let mut file = BufWriter::new(OpenOptions::new().write(true).create_new(true).open(path)?);
    let columns = images.len().min(8);
    let rows = images.len().div_ceil(columns);
    writeln!(file, "P6\n{} {}\n255", columns * THUMB_WIDTH as usize, rows * THUMB_HEIGHT as usize)?;
    let stride = THUMB_WIDTH as usize * 3;
    let black = vec![0; stride];
    for row in 0..rows {
        for y in 0..THUMB_HEIGHT as usize {
            for col in 0..columns {
                let pixels = images.get(row * columns + col)
                    .map_or(&black[..], |image| &image[y * stride..(y + 1) * stride]);
                file.write_all(pixels)?;
            }
        }
    }
    file.flush()
}

impl Suite {
    fn finish(&self) -> io::Result<()> {
        write_sheet(self.report.with_file_name("suite-visuals.ppm"), &self.thumbs)?;
        write_sheet(self.report.with_file_name("suite-flashes.ppm"), &self.flashes)?;
        let mut file = OpenOptions::new().write(true).create_new(true).open(&self.report)?;
        writeln!(file, "{{\"schema\":1,\"kind\":\"rerac-handheld-suite\",\"pid\":{},\"levels\":{:?},\"scenes\":[{}]}}",
            std::process::id(), self.config.levels, self.reports.join(","))
    }
}
