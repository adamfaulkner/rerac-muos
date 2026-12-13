//! Moby animation at run time: every placed instance plays its class's sequence 0 in a loop, as the
//! engine does for mobys without an update function (docs/plan/moby_animation.md §2).
//!
//! * Load: `load_anim_classes` parses each class's sequences (`rc_formats::moby_anim`). Ratchet
//!   (class 0) has 134 empty slots on the disc; his sequences are the level's `ratchet_seq` table
//!   (256 slots, slot = sequence id), which the port puts into his class slots (inferred: the player
//!   code fills them at run time; slot 0 is taken as his idle).
//! * Tick: `MobyAnimAdvance` (`rc_formats::moby_anim::advance`) once per 60 Hz tick in `FixedUpdate`
//!   (`Time<Fixed>` = 60 Hz; the game advances once per game frame, 60 Hz on NTSC — inferred).
//! * Palette: after a tick, `MobyAnimEval` (`evaluate`) per distinct (class, state) — instances of a
//!   class that spawned together share the pose, so this is one evaluation per class, not per instance
//!   — copied into every instance's slot range of one storage buffer (`mat4x4` per joint, column i =
//!   F row i), which `moby.wgsl` skins with.
//!
//! Occlusion: `MobyProc` only queues an evaluation job for a moby it draws, so an occluded instance
//! (`AnimInstance::visible == false`, set by `moby_render::update_moby_occlusion`) keeps ticking but is not
//! evaluated; it is evaluated again as soon as it becomes visible.
//!
//! Spawn state (crate::moby_spawn): each instance starts from its state after the level's load pass
//! (`rc_formats::moby_spawn::SpawnState::anim_after_load`: advanced once, class init sequence changes),
//! with its snapshot frame in [`MobyAnim::snapshots`] when key A is one (`fun_00212f90`). A change the game
//! makes in the moby's first update after load ([`MobyAnim::pending`], e.g. the big amoeboids' blend to
//! sequence 1) is applied after the advance of the first tick on which the moby is active by the port's
//! reading of `fun_0020d868`: drawn last frame (passed occlusion), update distance 0xff, or within its
//! update distance of the camera (group activation is not modelled). Instances hidden at spawn
//! ([`MobyAnim::hidden`]) are never evaluated.
//!
//! Scheduler-driven instances ([`MobyAnim::drive`]): the classes with a ported update (bolts, crates, grass)
//! take their state from the moby table after every game tick (crate::gameplay) and are not advanced here.
//!
//! `RC_ANIM=0` freezes every instance at the bind pose (identity palette, no evaluation).

use bevy::prelude::*;
use crate::render_data::ShaderBuffer;
use rc_formats::level::LevelCore;
use rc_formats::moby::LevelMobyClass;
use rc_formats::moby_anim::{self, AnimState, MobyAnimClass, MobyFrame, MobySequence, Rows, IDENTITY};
use rc_formats::moby_spawn::SpawnState;
use std::collections::HashMap;
use std::sync::Arc;
use std::time::{Duration, Instant};

/// Per class (same order as `classes`): its animation data. Classes whose sequences fail to parse get
/// none (bind pose) and a warning.
pub fn load_anim_classes(core: &LevelCore, core_data: &[u8], classes: &[LevelMobyClass]) -> Vec<MobyAnimClass> {
    let block = |name: &str| core.blocks.iter().find(|b| b.name == name).and_then(|b| core_data.get(b.offset..b.offset + b.size));
    classes
        .iter()
        .map(|c| {
            let seqs = if c.o_class == 0 && !core.ratchet_seqs.is_empty() && c.class.sequence_pointers.iter().all(|&p| p == 0) {
                ratchet_sequences(core, &block, c.class.header.joint_count as usize)
            } else {
                match block(&format!("moby_class/{:04}", c.o_class)).map(|blob| moby_anim::parse_sequences(blob, &c.class)) {
                    Some(Ok(s)) => s,
                    Some(Err(e)) => { warn!("moby class {}: sequences not parsed ({e}); drawn in the bind pose", c.o_class); Vec::new() }
                    None => Vec::new(),
                }
            };
            MobyAnimClass::new(&c.class, seqs)
        })
        .collect()
}

fn ratchet_sequences<'a>(core: &LevelCore, block: &dyn Fn(&str) -> Option<&'a [u8]>, joints: usize) -> Vec<Option<MobySequence>> {
    (0..core.ratchet_seqs.len())
        .map(|i| {
            let blob = block(&format!("ratchet_seq/{i:03}"))?;
            // Going Commando's are compressed (`parse_sequence_joints`); R&C1's never are.
            let joints = (core.game == rc_formats::Game::Rac2).then_some(joints);
            moby_anim::parse_sequence_joints(blob, 0, joints).map_err(|e| eprintln!("ratchet_seq {i}: {e}")).ok()
        })
        .collect()
}

/// One animated instance: its class (index into `LevelMobys::classes`), its palette slots and state.
pub struct AnimInstance {
    pub class: usize,
    /// First palette matrix and slot count (≥ joint count, ≥ 1, ≥ highest skinned joint + 1).
    pub base: u32,
    pub slots: u32,
    pub state: AnimState,
    /// Passed the occlusion test this frame (crate::moby_render::update_moby_occlusion).
    pub visible: bool,
}

#[derive(Resource)]
pub struct MobyAnim {
    pub enabled: bool,
    pub instances: Vec<AnimInstance>,
    pub palette: Handle<ShaderBuffer>,
    pub palette_len: u32,
    /// An instance became visible since the last evaluation: evaluate even without a new tick.
    pub pose_dirty: bool,
    /// Per instance: the snapshot frame key A reads when `seq_a` is `moby_anim::SNAPSHOT_SEQ`.
    pub snapshots: Vec<Option<MobyFrame>>,
    /// Per instance: a sequence change the first active update after load makes (crate::moby_spawn).
    pub pending: Vec<Option<PendingChange>>,
    /// Per instance: hidden (mode bit 1) since the load pass; never evaluated.
    pub hidden: Vec<bool>,
    /// Per instance: the runtime joint-modifier list of a driven moby (`Moby::joint_mods`, its class manipulators:
    /// `rc_game::moby_update::manip`); applied by the evaluation (`evaluate_posed`), which makes the pose private.
    pub mods: Vec<Vec<rc_formats::moby_anim::JointModifier>>,
    ticks: u64,
    evaluated: Option<u64>,
    eval_time: Duration,
    evals: u64,
    poses: usize,
    last_report: f32,
    /// The palette as last uploaded (`palette_len` matrices; identity outside the evaluated instances).
    bytes: Vec<u8>,
    /// Conservative byte ranges changed by the latest ordered palette writes.
    dirty_ranges: Vec<std::ops::Range<usize>>,
    #[cfg(feature = "vertex-data-textures")]
    last_palette_snapshot: Option<std::sync::Weak<crate::vertex_data::UploadSnapshot>>,
    /// One identity matrix as bytes.
    identity: [u8; MATRIX_BYTES],
    /// Per instance: its slot range holds a pose written by the last evaluation (else identity).
    written: Vec<bool>,
    /// MobyProc already visits every draw each frame. Reuse its visible,
    /// palette-reading indices instead of scanning all instances again.
    active_indices: Vec<usize>,
    /// Only ranges written by the previous evaluation may need retirement.
    written_indices: Vec<usize>,
    /// Whether any selected mesh pass actually reads this instance's bones.
    /// Independent of visibility: rigid low LODs still advance their state.
    palette_required: Vec<bool>,
    /// Generic hero instance replaced by a separately rendered gameplay model.
    pub(crate) gameplay_hero_index: Option<usize>,
    /// Only immutable class/frame poses; snapshots and joint modifiers bypass
    /// this cross-frame cache. Cleared on level unload with the resource.
    cached_poses: HashMap<PoseKey, Arc<[u8]>>,
    cached_pose_bytes: usize,
    pose_stats: PoseStats,
}

/// Bytes of one palette matrix.
const MATRIX_BYTES: usize = 64;
const POSE_CACHE_BYTES: usize = 4 * 1024 * 1024;
const POSE_CACHE_ENTRIES: usize = 4096;

#[derive(Default)]
struct PoseStats {
    hits: u64, misses: u64, private: u64, evictions: u64,
    parallel_batches: u64, parallel_jobs: u64, worker_jobs: u64,
}

impl MobyAnim {
    pub fn new(enabled: bool, instances: Vec<AnimInstance>, palette: Handle<ShaderBuffer>, palette_len: u32) -> Self {
        let n = instances.len();
        MobyAnim {
            enabled, instances, palette, palette_len, pose_dirty: false,
            snapshots: vec![None; n], pending: (0..n).map(|_| None).collect(), hidden: vec![false; n], mods: vec![Vec::new(); n],
            ticks: 0, evaluated: None, eval_time: Duration::ZERO, evals: 0, poses: 0, last_report: 0.0,
            bytes: Vec::new(), dirty_ranges: Vec::new(),
            #[cfg(feature = "vertex-data-textures")]
            last_palette_snapshot: None,
            identity: matrix_bytes(&IDENTITY), written: vec![false; n],
            active_indices: (0..n).collect(), written_indices: Vec::new(),
            palette_required: vec![true; n],
            gameplay_hero_index: None,
            cached_poses: HashMap::new(), cached_pose_bytes: 0,
            pose_stats: PoseStats::default(),
        }
    }
}

impl MobyAnim {
    pub(crate) fn begin_visible_frame(&mut self) { self.active_indices.clear(); }

    pub(crate) fn note_visible(&mut self, k: usize, palette_required: bool) {
        if palette_required { self.active_indices.push(k); }
    }

    pub(crate) fn finish_visible_frame(&mut self) {
        // Evaluation preserves instance order, including overlapping ranges.
        self.active_indices.sort_unstable();
        self.active_indices.dedup();
    }

    pub(crate) fn require_palette(&mut self, k: usize, required: bool) {
        let Some(previous) = self.palette_required.get_mut(k) else { return };
        if *previous != required {
            *previous = required;
            self.pose_dirty = true;
        }
    }

    /// Instance `k` belongs to a class the moby scheduler runs (crate::gameplay): its animation state and
    /// snapshot are the table's (`MobyAnimAdvance` ran in the scheduler), so this module never advances it
    /// (`skip_advance`) and drops any spawn-rule change for it.
    pub fn drive(&mut self, k: usize, mut state: AnimState, snapshot: Option<&MobyFrame>, mods: &[rc_formats::moby_anim::JointModifier]) {
        let Some(i) = self.instances.get_mut(k) else { return };
        if self.mods[k] != mods { self.mods[k] = mods.to_vec(); }
        state.skip_advance = true;
        i.state = state;
        let snapshot = snapshot.filter(|_| state.seq_a == moby_anim::SNAPSHOT_SEQ);
        match (&mut self.snapshots[k], snapshot) {
            (Some(destination), Some(source)) => destination.clone_from(source),
            (destination, source) => *destination = source.cloned(),
        }
        self.pending[k] = None;
        self.hidden[k] = false;
    }

    /// Instance `k`'s moby changed its class at run time (`MobyOcclusion::set_class`): its pose is evaluated with
    /// class `class` (index into `LevelMobys::classes`) from now on; its palette range was made to fit it.
    pub fn set_class(&mut self, k: usize, class: usize) {
        let Some(i) = self.instances.get_mut(k) else { return };
        i.class = class;
        self.pose_dirty = true;
    }
}

/// A sequence change waiting for the moby's first active update, with what the activity gate reads.
pub struct PendingChange {
    pub spawn: SpawnState,
    /// moby+0x10 (game units).
    pub position: Vec3,
    /// moby+0x30.
    pub update_distance: u8,
}

impl PendingChange {
    /// `fun_0020d868`'s test, with "drawn last frame" (+0x31) read as the port's occlusion result.
    fn active(&self, drawn: bool, camera: Option<Vec3>) -> bool {
        let d = self.update_distance as f32;
        drawn || self.update_distance == 0xff || camera.is_some_and(|c| (self.position - c).length_squared() <= d * d)
    }
}

/// Identity palette bytes for `n` matrices.
pub fn identity_palette(n: u32) -> Vec<u8> { matrix_bytes(&IDENTITY).repeat(n.max(1) as usize) }

/// One matrix as the shader reads it: 16 little-endian f32, row by row of `Rows`.
fn matrix_bytes(r: &Rows) -> [u8; MATRIX_BYTES] {
    let mut out = [0u8; MATRIX_BYTES];
    for (dst, v) in out.as_chunks_mut::<4>().0.iter_mut().zip(r.iter().flatten()) { *dst = v.to_le_bytes(); }
    out
}

/// The renderer's byte layout equals native Rows on little-endian targets.
/// Copy directly into the final shared allocation, retaining every float bit.
fn pose_bytes(rows: &[Rows]) -> Arc<[u8]> {
    #[cfg(target_endian = "little")]
    { Arc::from(bytemuck::cast_slice(rows)) }
    #[cfg(target_endian = "big")]
    { rows.iter().flat_map(matrix_bytes).collect::<Vec<_>>().into() }
}

/// `RC_ANIM` (default on).
pub fn anim_enabled() -> bool { !std::env::var("RC_ANIM").is_ok_and(|v| v.trim() == "0") }

pub struct MobyAnimPlugin;

impl Plugin for MobyAnimPlugin {
    fn build(&self, app: &mut App) {
        app.insert_resource(Time::<Fixed>::from_hz(60.0))
            .add_systems(FixedUpdate, tick)
            .add_systems(PostUpdate, upload_palette.after(crate::moby_render::update_moby_occlusion)
                .before(bevy::asset::AssetEventSystems));
    }
}

/// `MobyAnimAdvance` for every instance (the update loops skip mode-0x40 mobys), then the pending
/// first-update sequence changes of the instances that are active this tick.
fn tick(anim: Option<ResMut<MobyAnim>>, level: Res<crate::Level>, cams: Query<&Transform, With<Camera3d>>) {
    let Some(mut anim) = anim else { return };
    if !anim.enabled { return; }
    let classes = &level.0.mobys.anim;
    let camera = cams.iter().next().map(crate::game_camera::game_eye);
    let a = &mut *anim;
    for (k, i) in a.instances.iter_mut().enumerate() {
        if !i.state.skip_advance { moby_anim::advance(&mut i.state, &classes[i.class]); }
        // +0x31 (drawn last frame) is 0 before the first frame: InitMobyInstance zeroes it.
        if a.pending[k].as_ref().is_some_and(|p| p.active(a.ticks > 0 && i.visible, camera)) {
            let p = a.pending[k].take().unwrap();
            let snap_before = a.snapshots[k].is_some();
            p.spawn.apply_change(&mut i.state, &classes[i.class], &mut a.snapshots[k]);
            println!(
                "moby anim: first update after load of animation instance {k} at tick {}: seq B {} over {} ticks{}",
                a.ticks + 1, i.state.seq_b, p.spawn.blend_ticks.unwrap_or(0),
                if a.snapshots[k].is_some() && !snap_before { " (from a snapshot of the current pose)" } else { "" }
            );
        }
    }
    anim.ticks += 1;
}

/// Evaluates the palettes after a tick and rewrites the storage buffer's contents when they changed.
fn upload_palette(anim: Option<ResMut<MobyAnim>>, level: Res<crate::Level>, mut buffers: ResMut<Assets<ShaderBuffer>>, time: Res<Time<Real>>) {
    let _system_time = crate::performance::system_scope("moby_anim.upload_palette");
    let Some(mut anim) = anim else { return };
    if anim.evaluated == Some(anim.ticks) && !anim.pose_dirty { return; }
    let first = anim.evaluated.is_none();
    anim.evaluated = Some(anim.ticks);
    anim.pose_dirty = false;
    let t0 = Instant::now();
    let a = &mut *anim;
    let len = a.palette_len.max(1) as usize * MATRIX_BYTES;
    if a.bytes.len() != len {
        a.bytes = identity_palette(a.palette_len);
        #[cfg(feature = "vertex-data-textures")]
        { a.last_palette_snapshot = None; }
    }
    a.dirty_ranges.clear();
    if crate::performance::diagnostics_enabled() && a.evals.is_multiple_of(120) {
        if let Some(k) = a.gameplay_hero_index.filter(|&k| k < a.instances.len()) {
            let i = &a.instances[k];
            let s = &i.state;
            let private = s.seq_a == moby_anim::SNAPSHOT_SEQ || !a.mods[k].is_empty();
            let key = (i.class, s.seq_a, s.frame_a, s.seq_b, s.frame_b, s.t.to_bits(), private.then_some(k));
            let active = a.active_indices.binary_search(&k).is_ok() && i.visible && !a.hidden[k] && a.palette_required[k];
            println!("hidden hero palette diagnostic: active={active} private={private} cached={} joints={}",
                !private && a.cached_poses.contains_key(&key), level.0.mobys.anim[i.class].joint_count);
        }
    }
    let changed = if a.enabled {
        let (changed, poses) = evaluate_all(a, &level.0.mobys.anim);
        a.eval_time += t0.elapsed();
        a.evals += 1;
        a.poses = poses;
        changed
    } else {
        false
    };
    if changed || first {
        #[cfg(feature = "vertex-data-textures")]
        crate::asset_write::set_buffer_with_dirty_ranges(&mut buffers, &a.palette, &a.bytes, &a.dirty_ranges, &mut a.last_palette_snapshot);
        #[cfg(not(feature = "vertex-data-textures"))]
        crate::asset_write::set_buffer(&mut buffers, &a.palette, &a.bytes);
    }
    let now = time.elapsed_secs();
    if a.enabled && now - a.last_report >= 5.0 {
        a.last_report = now;
        println!(
            "moby anim: {} ticks, {} instances, {} distinct poses per tick, palette {} matrices, evaluation {:.3} ms per tick (avg of {}); pose cache {} hits/{} misses/{} private evaluations/{} evictions, {} entries/{} bytes; parallel {} batches/{} jobs/{} worker jobs",
            a.ticks, a.instances.len(), a.poses, a.palette_len, a.eval_time.as_secs_f64() * 1e3 / a.evals.max(1) as f64, a.evals,
            a.pose_stats.hits, a.pose_stats.misses, a.pose_stats.private, a.pose_stats.evictions, a.cached_poses.len(), a.cached_pose_bytes,
            a.pose_stats.parallel_batches, a.pose_stats.parallel_jobs, a.pose_stats.worker_jobs
        );
    }
}

/// (class, seq A, frame A, seq B, frame B, t bits, snapshot owner): instances with equal keys have equal
/// palettes. A snapshot key A is private to its instance.
type PoseKey = (usize, u8, u8, u8, u8, u32, Option<usize>);

/// Brings `anim.bytes` to this tick's palette: identity everywhere except the slot ranges of the visible,
/// not hidden instances, which hold their pose (in instance order, so a later instance wins an overlap).
/// Returns whether any byte changed and the number of distinct poses evaluated.
fn evaluate_all(anim: &mut MobyAnim, classes: &[MobyAnimClass]) -> (bool, usize) {
    static PARALLEL: std::sync::LazyLock<Option<String>> = std::sync::LazyLock::new(||
        std::env::var("RC_PARALLEL_POSES").ok());
    if parallel_pose_policy(PARALLEL.as_deref(), crate::level_load::level_index()) { evaluate_all_parallel(anim, classes) }
    else { evaluate_all_serial(anim, classes) }
}

fn parallel_pose_policy(option: Option<&str>, level: u32) -> bool {
    match option {
        Some("1") => true,
        Some("auto") => level == 18,
        _ => false,
    }
}

fn remember_pose(
    cache: &mut HashMap<PoseKey, Arc<[u8]>>, bytes: &mut usize,
    stats: &mut PoseStats, key: PoseKey, pose: &Arc<[u8]>,
) {
    if key.6.is_some() || pose.len() > POSE_CACHE_BYTES { return; }
    if *bytes + pose.len() > POSE_CACHE_BYTES || cache.len() >= POSE_CACHE_ENTRIES {
        cache.clear();
        *bytes = 0;
        stats.evictions += 1;
    }
    *bytes += pose.len();
    cache.insert(key, pose.clone());
}

fn evaluate_all_serial(anim: &mut MobyAnim, classes: &[MobyAnimClass]) -> (bool, usize) {
    let MobyAnim { instances, hidden, snapshots, mods, bytes, dirty_ranges, identity, written, active_indices, written_indices, palette_required,
        cached_poses, cached_pose_bytes, pose_stats, .. } = anim;
    #[cfg(not(feature = "vertex-data-textures"))]
    let _ = &dirty_ranges;
    let mut changed = false;
    let mut put = |bytes: &mut Vec<u8>, at: usize, src: &[u8]| {
        let Some(dst) = bytes.get_mut(at..at + src.len()) else { return };
        if dst != src {
            dst.copy_from_slice(src);
            changed = true;
            #[cfg(feature = "vertex-data-textures")]
            dirty_ranges.push(at..at + src.len());
        }
    };
    let draws = |k: usize, i: &AnimInstance| i.visible && !hidden[k] && palette_required[k];
    // Slots written last time whose instance is not evaluated now go back to identity first.
    for &k in written_indices.iter() {
        let i = &instances[k];
        if active_indices.binary_search(&k).is_ok() && draws(k, i) { continue; }
        written[k] = false;
        for s in 0..i.slots as usize { put(bytes, (i.base as usize + s) * MATRIX_BYTES, identity); }
    }
    written_indices.clear();
    // Pose bytes per distinct key (all its matrices; an instance takes the first `slots`).
    let mut memo: HashMap<PoseKey, Arc<[u8]>> = HashMap::new();
    for &k in active_indices.iter() {
        let i = &instances[k];
        if !draws(k, i) { continue; }
        let s = &i.state;
        // A snapshot or a modifier list makes the pose the instance's own.
        let snap = (s.seq_a == moby_anim::SNAPSHOT_SEQ || !mods[k].is_empty()).then_some(k);
        let key = (i.class, s.seq_a, s.frame_a, s.seq_b, s.frame_b, s.t.to_bits(), snap);
        let pose = memo.entry(key).or_insert_with(|| {
            if snap.is_none() {
                if let Some(pose) = cached_poses.get(&key) {
                    pose_stats.hits += 1;
                    return pose.clone();
                }
                pose_stats.misses += 1;
            } else {
                pose_stats.private += 1;
            }
            let f = moby_anim::evaluate_posed(&classes[i.class], s, snapshots[k].as_ref(), &[], &mods[k]);
            let pose = pose_bytes(&f);
            remember_pose(cached_poses, cached_pose_bytes, pose_stats, key, &pose);
            pose
        });
        let at = i.base as usize * MATRIX_BYTES;
        let n = pose.len().min(i.slots as usize * MATRIX_BYTES);
        // The rest of the range (slots past the joint count) is never written: it stays identity.
        put(bytes, at, &pose[..n]);
        written[k] = true;
        written_indices.push(k);
    }
    (changed, memo.len())
}

/// Only independent pose math runs on the worker. Both executors join before
/// palette writes, which retain instance order (including overlapping ranges).
fn evaluate_all_parallel(anim: &mut MobyAnim, classes: &[MobyAnimClass]) -> (bool, usize) {
    use bevy::tasks::{ComputeTaskPool, TaskPoolBuilder};
    let MobyAnim { instances, hidden, snapshots, mods, bytes, dirty_ranges, identity, written, active_indices, written_indices,
        palette_required, cached_poses, cached_pose_bytes, pose_stats, .. } = anim;
    #[cfg(not(feature = "vertex-data-textures"))]
    let _ = &dirty_ranges;
    let instances = &instances[..];
    let snapshots = &snapshots[..];
    let mods = &mods[..];
    let draws = |k: usize| instances[k].visible && !hidden[k] && palette_required[k];
    let key_for = |k: usize| {
        let i = &instances[k];
        let s = &i.state;
        (i.class, s.seq_a, s.frame_a, s.seq_b, s.frame_b, s.t.to_bits(),
            (s.seq_a == moby_anim::SNAPSHOT_SEQ || !mods[k].is_empty()).then_some(k))
    };
    let mut memo: HashMap<PoseKey, Option<Arc<[u8]>>> = HashMap::new();
    let mut jobs = Vec::new();
    for &k in active_indices.iter() {
        if !draws(k) { continue; }
        let key = key_for(k);
        let std::collections::hash_map::Entry::Vacant(entry) = memo.entry(key) else { continue };
        let cached = if key.6.is_none() { cached_poses.get(&key).cloned() } else { None };
        if cached.is_some() { pose_stats.hits += 1; }
        else {
            if key.6.is_none() { pose_stats.misses += 1; }
            else { pose_stats.private += 1; }
            jobs.push((key, k));
        }
        entry.insert(cached);
    }
    let caller = std::thread::current().id();
    let evaluate = |index: usize, key: PoseKey, k: usize| {
        let i = &instances[k];
        let rows = moby_anim::evaluate_posed(&classes[i.class], &i.state,
            snapshots[k].as_ref(), &[], &mods[k]);
        (index, key, pose_bytes(&rows), std::thread::current().id() != caller)
    };
    let mut results = if jobs.len() >= 4 {
        let pool = ComputeTaskPool::get_or_init(|| TaskPoolBuilder::new().num_threads(1).build());
        let results = pool.scope_with_executor(false, None, |scope| {
            let (mut caller_work, mut worker_work) = (0usize, 0usize);
            for (index, &(key, k)) in jobs.iter().enumerate() {
                let weight = classes[instances[k].class].joint_count.max(1);
                let evaluate = &evaluate;
                let task = async move { evaluate(index, key, k) };
                if caller_work <= worker_work {
                    scope.spawn_on_scope(task);
                    caller_work += weight;
                } else {
                    scope.spawn(task);
                    worker_work += weight;
                }
            }
        });
        pose_stats.parallel_batches += 1;
        pose_stats.parallel_jobs += results.len() as u64;
        static REPORTED: std::sync::Once = std::sync::Once::new();
        REPORTED.call_once(|| println!("parallel pose evaluation: scoped CPU batches joined before ordered palette writes"));
        results
    } else {
        jobs.iter().enumerate().map(|(index, &(key, k))| evaluate(index, key, k)).collect()
    };
    results.sort_unstable_by_key(|result| result.0);
    for (_, key, pose, worker) in results {
        pose_stats.worker_jobs += u64::from(worker);
        remember_pose(cached_poses, cached_pose_bytes, pose_stats, key, &pose);
        memo.insert(key, Some(pose));
    }
    let mut changed = false;
    let mut put = |at: usize, source: &[u8]| {
        if let Some(destination) = bytes.get_mut(at..at + source.len()) {
            if destination != source {
                destination.copy_from_slice(source);
                changed = true;
                #[cfg(feature = "vertex-data-textures")]
                dirty_ranges.push(at..at + source.len());
            }
        }
    };
    // Retire hidden ranges before applying visible ranges in original order.
    for &k in written_indices.iter() {
        if active_indices.binary_search(&k).is_ok() && draws(k) { continue; }
        let i = &instances[k];
        written[k] = false;
        for slot in 0..i.slots as usize { put((i.base as usize + slot) * MATRIX_BYTES, identity); }
    }
    written_indices.clear();
    for &k in active_indices.iter() {
        let i = &instances[k];
        if !draws(k) { continue; }
        let pose = memo[&key_for(k)].as_ref().expect("joined pose missing");
        let n = pose.len().min(i.slots as usize * MATRIX_BYTES);
        put(i.base as usize * MATRIX_BYTES, &pose[..n]);
        written[k] = true;
        written_indices.push(k);
    }
    (changed, memo.len())
}

#[cfg(test)]
mod tests {
    #[test]
    fn planet_parallel_pose_policy_follows_level_and_override() {
        assert!(super::parallel_pose_policy(Some("auto"), 18));
        assert!(!super::parallel_pose_policy(Some("auto"), 9));
        assert!(!super::parallel_pose_policy(Some("0"), 18));
        assert!(super::parallel_pose_policy(Some("1"), 9));
        assert!(!super::parallel_pose_policy(None, 18));
    }
    use super::*;


    #[test]
    fn driven_snapshots_follow_live_sequence_and_clear_on_reveal() {
        let mut state = AnimState { seq_a: 0, frame_a: 0, seq_b: 0, frame_b: 0, t: 0.0,
            speed: 1.0, rate: 1.0, flags: 0, trigger_count: 0, skip_advance: false };
        let instance = AnimInstance { class: 0, base: 0, slots: 1, state, visible: true };
        let mut anim = MobyAnim::new(true, vec![instance], Handle::default(), 1);
        let frame = |byte| MobyFrame { header: rc_formats::moby_anim::MobyFrameHeader::default(),
            quats: Vec::new(), scales: Vec::new(), trans: Vec::new(), payload: vec![byte; 16] };
        let first = frame(1);
        let second = frame(2);
        let mods = [moby_anim::JointModifier { joint: 0, mode: 0, weight: 1.0,
            quat: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3], trans: [1.0, 0.0, 0.0] }];
        anim.pending[0] = Some(PendingChange { spawn: SpawnState { hidden: false, deleted: false,
            sequence: 0, frame: 0, blend_ticks: None, change_at: None, speed: None,
            mode_bits: 0, mode_clear: 0, position: None, runs_load_pass: true },
            position: Vec3::ZERO, update_distance: 0 });
        anim.hidden[0] = true;
        anim.drive(0, state, Some(&first), &mods);
        state.skip_advance = true;
        assert_eq!(anim.instances[0].state, state);
        assert!(anim.snapshots[0].is_none());
        assert_eq!(anim.mods[0], mods);
        assert!(anim.pending[0].is_none());
        assert!(!anim.hidden[0]);

        state.seq_a = moby_anim::SNAPSHOT_SEQ;
        anim.drive(0, state, Some(&first), &mods);
        assert_eq!(anim.snapshots[0].as_ref(), Some(&first));
        anim.drive(0, state, Some(&second), &mods);
        assert_eq!(anim.snapshots[0].as_ref(), Some(&second));
        anim.drive(0, state, None, &mods);
        assert!(anim.snapshots[0].is_none());
        anim.drive(0, state, Some(&first), &mods);
        state.seq_a = 0;
        anim.drive(0, state, Some(&second), &[]);
        assert!(anim.snapshots[0].is_none(), "ordinary sequence must discard a stale snapshot");
        assert!(anim.mods[0].is_empty());
    }

    #[test]
    fn parallel_pose_batches_preserve_serial_bytes_with_live_inputs_and_overlaps() {
        let Some(core) = rc_formats::test_data::core(0) else { eprintln!("skipped: no extracted/"); return };
        let models = rc_formats::moby::parse_level_mobys(&core.core, &core.data).unwrap();
        let classes = load_anim_classes(&core.core, &core.data, &models);
        let ci = models.iter().position(|c| c.o_class == 0).expect("Veldin Ratchet");
        let class = &classes[ci];
        let slots = class.joint_count as u32 + 2;
        let make = || {
            let instances = (0..8).map(|k| AnimInstance { class: ci, base: (k % 3) * slots,
                slots, state: AnimState::spawn(class), visible: true }).collect();
            let mut anim = MobyAnim::new(true, instances, Handle::default(), slots * 3);
            anim.bytes = identity_palette(anim.palette_len);
            anim
        };
        let mut serial = make();
        let mut parallel = make();
        let snapshot = class.sequence(0).expect("Ratchet sequence 0").frames[0].clone();
        for frame in 0usize..192 {
            for (k, instance) in serial.instances.iter_mut().enumerate() {
                instance.state.t = (frame * 8 + k) as f32 / 2048.0;
                instance.visible = (frame + k) % 7 != 0;
                serial.hidden[k] = (frame + k) % 11 == 0;
                serial.palette_required[k] = (frame + k) % 5 != 0;
            }
            serial.mods[0] = vec![moby_anim::JointModifier { joint: 0, mode: 0, weight: 1.0,
                quat: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3], trans: [frame as f32 / 512.0, 0.0, 0.0] }];
            serial.instances[1].state.seq_a = moby_anim::SNAPSHOT_SEQ;
            let mut live_snapshot = snapshot.clone();
            live_snapshot.payload[..2].copy_from_slice(&(frame as i16 * 16).to_le_bytes());
            serial.snapshots[1] = Some(live_snapshot);
            for (destination, source) in parallel.instances.iter_mut().zip(&serial.instances) {
                destination.state = source.state;
                destination.visible = source.visible;
            }
            parallel.hidden.clone_from(&serial.hidden);
            parallel.palette_required.clone_from(&serial.palette_required);
            parallel.mods.clone_from(&serial.mods);
            parallel.snapshots.clone_from(&serial.snapshots);
            serial.active_indices = (0..serial.instances.len())
                .filter(|&k| serial.instances[k].visible && serial.palette_required[k]).collect();
            parallel.active_indices.clone_from(&serial.active_indices);
            assert_eq!(evaluate_all_serial(&mut serial, &classes), evaluate_all_parallel(&mut parallel, &classes));
            assert_eq!(parallel.bytes, serial.bytes, "frame {frame}: preserve every byte and overlapping write order");
            assert!(parallel.cached_pose_bytes <= POSE_CACHE_BYTES);
            assert!(parallel.cached_poses.len() <= POSE_CACHE_ENTRIES);
        }
        assert!(parallel.pose_stats.parallel_batches > 0);
        assert!(parallel.pose_stats.worker_jobs > 0, "real worker must execute scoped jobs");
        println!("parallel pose fixture: serial-exact bytes across 192 live modifier/snapshot/visibility/rigid/overlap frames; worker execution and bounded cache verified");
    }

    #[test]
    fn pose_serialization_preserves_every_float_word() {
        let special = [0, 0x8000_0000, 1, 0x7f80_0000, 0xff80_0000,
            0x7fc0_1234, 0x7f80_0001, 0xffc0_5678];
        let rows: Vec<Rows> = (0u32..256).map(|matrix| std::array::from_fn(|row|
            std::array::from_fn(|column| {
                let word = matrix * 16 + (row * 4 + column) as u32;
                f32::from_bits(if word < special.len() as u32 { special[word as usize] }
                    else { word.wrapping_mul(0x9e37_79b9).rotate_left(7) })
            }))).collect();
        let expected: Vec<u8> = rows.iter().flat_map(matrix_bytes).collect();
        assert_eq!(&*pose_bytes(&rows), expected);
        assert!(pose_bytes(&[]).is_empty());
        println!("pose serialization: exact little-endian words including signed zero, subnormals, infinities and NaN payloads");
    }

    #[test]
    fn rigid_mesh_pose_skip_restores_live_bones_without_hiding_or_freezing_animation() {
        let Some(core) = rc_formats::test_data::core(0) else { eprintln!("skipped: no extracted/"); return };
        let models = rc_formats::moby::parse_level_mobys(&core.core, &core.data).unwrap();
        let classes = load_anim_classes(&core.core, &core.data, &models);
        let ci = models.iter().position(|c| c.o_class == 0).expect("Veldin Ratchet");
        let class = &classes[ci];
        assert!(class.joint_count > 0);
        let slots = class.joint_count as u32 + 2;
        let instance = AnimInstance { class: ci, base: 0, slots, state: AnimState::spawn(class), visible: true };
        let mut anim = MobyAnim::new(true, vec![instance], Handle::default(), slots);
        anim.bytes = identity_palette(slots);
        assert_eq!(evaluate_all(&mut anim, &classes).1, 1);
        assert!(anim.written[0]);
        anim.require_palette(0, false);
        assert!(anim.pose_dirty);
        assert_eq!(evaluate_all(&mut anim, &classes).1, 0);
        assert_eq!(anim.bytes, identity_palette(slots), "retire the old pose, including spare slots");
        anim.pose_dirty = false;
        anim.require_palette(0, false);
        assert!(!anim.pose_dirty, "unchanged mesh consumption is not a new upload");
        for tick in 0..8 {
            assert!(anim.instances[0].visible, "rigid drawing is independent of animation visibility");
            moby_anim::advance(&mut anim.instances[0].state, class);
            anim.mods[0] = vec![moby_anim::JointModifier { joint: 0, mode: 0, weight: 1.0,
                quat: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3], trans: [tick as f32, 0.0, 0.0] }];
            assert_eq!(evaluate_all(&mut anim, &classes), (false, 0));
        }
        anim.require_palette(0, true); // High geometry or a metal pass reappeared.
        assert!(anim.pose_dirty, "restore even on a frame without a new game tick");
        assert_eq!(evaluate_all(&mut anim, &classes).1, 1);
        let current = moby_anim::evaluate_posed(class, &anim.instances[0].state, None, &[], &anim.mods[0]);
        let pose: Vec<_> = current.iter().flat_map(matrix_bytes).collect();
        let mut expected = identity_palette(slots);
        expected[..pose.len()].copy_from_slice(&pose);
        assert_eq!(anim.bytes, expected, "resumption evaluates the live state and modifiers");
        println!("rigid pose fixture: skipped evaluation keeps animation visible; full current bones and modifiers restored");
    }

    #[test]
    fn handheld_pose_cache_matches_uncached_frames_with_live_modifiers_snapshots_and_eviction() {
        let Some(core) = rc_formats::test_data::core(0) else { eprintln!("skipped: no extracted/"); return };
        let models = rc_formats::moby::parse_level_mobys(&core.core, &core.data).unwrap();
        let classes = load_anim_classes(&core.core, &core.data, &models);
        let ci = models.iter().position(|c| c.o_class == 0).expect("Veldin Ratchet");
        let class = &classes[ci];
        assert!(class.joint_count > 0);
        let slots = class.joint_count as u32 + 2;
        let make = || {
            let instances = (0..3).map(|k| AnimInstance { class: ci, base: k * slots, slots,
                state: AnimState::spawn(class), visible: true }).collect();
            let mut a = MobyAnim::new(true, instances, Handle::default(), 3 * slots);
            a.bytes = identity_palette(a.palette_len);
            a
        };
        let mut cached = make();
        evaluate_all(&mut cached, &classes);
        let first_key = *cached.cached_poses.keys().next().expect("immutable pose cached");
        let first_pose = cached.cached_poses[&first_key].clone();
        evaluate_all(&mut cached, &classes);
        assert!(Arc::ptr_eq(&first_pose, &cached.cached_poses[&first_key]), "reuse allocation across frames");
        let snapshot = class.sequence(0).expect("Ratchet sequence 0").frames[0].clone();
        for frame in 0..POSE_CACHE_ENTRIES + 8 {
            cached.instances[2].state.t = frame as f32 / 8192.0;
            cached.instances[0].visible = frame % 5 != 0;
            cached.mods[0] = vec![moby_anim::JointModifier { joint: 0, mode: 0, weight: 1.0,
                quat: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3], trans: [frame as f32 / 32.0, 0.0, 0.0] }];
            cached.instances[1].state.seq_a = moby_anim::SNAPSHOT_SEQ;
            cached.instances[1].state.t = 0.25;
            let mut live_snapshot = snapshot.clone();
            live_snapshot.payload[..2].copy_from_slice(&(frame as i16).wrapping_mul(16).to_le_bytes());
            cached.snapshots[1] = Some(live_snapshot);
            let mut uncached = make();
            for (dst, src) in uncached.instances.iter_mut().zip(&cached.instances) {
                dst.state = src.state;
                dst.visible = src.visible;
            }
            uncached.mods.clone_from(&cached.mods);
            uncached.snapshots.clone_from(&cached.snapshots);
            uncached.bytes.clone_from(&cached.bytes);
            uncached.written.clone_from(&cached.written);
            uncached.written_indices.clone_from(&cached.written_indices);
            assert_eq!(evaluate_all(&mut cached, &classes), evaluate_all(&mut uncached, &classes));
            assert_eq!(cached.bytes, uncached.bytes, "frame {frame}");
            assert!(cached.cached_poses.keys().all(|key| key.6.is_none()));
            assert!(cached.cached_pose_bytes <= POSE_CACHE_BYTES);
            assert!(cached.cached_poses.len() <= POSE_CACHE_ENTRIES);
        }
        assert!(cached.pose_stats.evictions > 0, "exercise the cache bounds under pressure");
    }
}
