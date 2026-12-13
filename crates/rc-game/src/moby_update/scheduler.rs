//! The moby update scheduler (level01 addresses): the class dispatch of the level's update table, the
//! load pass `FUN_002792d0`, the active-list builder `fun_0020d868` (0x265548) and the per-frame loop
//! `FUN_002793d8` (called by `UpdateMobysPartB` 0x279470 outside the profiler mode), each moby running
//! `MobyAnimAdvance` 0x265260 (unless mode & 0x40) → its update → the matrix rebuild `fun_0020def8` 0x265bd8
//! (unless mode & 4). Spec: `docs/plan/moby_update_catalogue.md` §1 and "In the port: the scheduler".
//!
//! **Active rule** (`fun_0020d868`, read from the disassembly). Walk the moby array from index 0 until the
//! first state byte 0xff; skip state ≥ 0x80 (deleted) and mode & 2. A moby is active when
//! `+0x31 != 0` (drawn last frame), or update distance `+0x30 == 0xff`, or
//! `((d·d − dx²) − dy²) − dz²` has its sign bit clear, with `d = (f32)+0x30` and `dx.. = pos − camera`
//! (0x167240) on VU0 (`vmula.x`, three `vmsuba`/`vmsub` with 1.0). An active moby with group `+0x21 ≥ 0` is
//! **not** added itself: it flags its group, and after the walk every member of every flagged group is
//! added (groups 0..0x70 in order, members in list order, only `state < 0x80` checked, not mode 2 or the
//! distance). Additions go to per-class-slot lists (224 slots, `0x70000000 + slot·8` = head/tail), which are
//! then chained in slot order: **run order = class slot, then direct actives in index order, then
//! group-added members in group order**. Every added moby with mode & 0x1000 goes to the target list
//! 0x1abe80 (NULL-terminated), in addition order.
//!
//! **Loop.** The list is built before any update runs: a moby created during the loop waits a tick, a moby
//! deleted during the loop (state ≥ 0x80) is skipped when reached. The update function is only called when
//! the moby has one (`+0x74 != 0`); group-added mobys without one still get the advance and the matrix.
//!
//! **Load pass** (`FUN_002792d0`, once from `LoadLevelCoreData`): every moby up to the first 0xff with
//! state < 0x80 and no mode 2, in **array order** (no distance gate, no class order), target list cleared.
//!
//! **Dispatch.** The game calls `moby+0x74`, the level table's function for the class. The port keeps the
//! address in [`Moby::update_fn`](crate::moby_runtime::Moby::update_fn) and maps it to a Rust port with
//! [`ported`]; [`port_update_fn`] gives the address to put in `ClassInfo::update_fn` for a class. A class
//! without a port gets `None` there, so `InitMobyInstance` sets mode 2 exactly as for a class with no table
//! entry (such mobys are still advanced/rebuilt when their sequence 0 has ≥ 2 frames, which clears mode 2,
//! or when a group adds them — as in the game).

use crate::hero::physics::V4;
use crate::moby_runtime::{mode, state, Moby, MobyId, MobyTable};
use crate::moby_update::classes::{self, ClassUpdate};
use crate::moby_update::services::{pv, World};
#[allow(unused_imports)]
use crate::moby_update::services::ClassData;
use crate::ps2v::Pf;
use rc_formats::moby_anim::{self, MobyAnimClass};
use std::cell::RefCell;
use std::collections::BTreeMap;
use std::time::Instant;

/// Class-slot lists of the builder (`0x70000000..0x70000700`, 8 bytes each).
pub const CLASS_SLOTS: usize = 0xe0;
/// Group flags of the builder (`0x70000c80..0x70000cf0`).
pub const GROUPS: usize = 0x70;

/// The level-table address the port uses for `o_class` (`Some` only for classes with a Rust port).
pub fn port_update_fn(o_class: i16) -> Option<u32> { classes::for_class(o_class).map(ClassUpdate::key) }

/// [`port_update_fn`], then the external ports.
pub fn update_fn_for(o_class: i16, external: Option<&dyn crate::moby_update::services::ExternalUpdates>) -> Option<u32> {
    port_update_fn(o_class).or_else(|| external.and_then(|e| e.update_fn(o_class)))
}

/// The Rust port behind an update-slot key ([`ClassUpdate::key`]).
pub fn ported(addr: u32) -> Option<ClassUpdate> { ClassUpdate::from_address(addr) }

/// Moby groups `0x1abcc0[g]` (gameplay header +0x48): member lists of runtime moby indices, the last one
/// flagged with bit 15 in the game; here plain lists.
#[derive(Clone, Debug, Default)]
pub struct Groups {
    pub lists: Vec<Option<Vec<u16>>>,
}

impl Groups {
    /// The loader's copy (`InitLevelRenderGlobals` 0x255958): section `s32 count, s32 data_size, pad[2],
    /// s32 offset[count]`, then the data; each list is u16 instance indices ending at bit 15, mapped through
    /// the instance → moby table (`instance_to_moby`; −1 drops an entry), and a list left empty is absent.
    pub fn parse(gameplay: &[u8], instance_to_moby: &dyn Fn(usize) -> Option<usize>) -> Groups {
        let rd = |o: usize| -> Option<i32> { Some(i32::from_le_bytes(gameplay.get(o..o + 4)?.try_into().ok()?)) };
        let Some(base) = rd(0x48).filter(|&b| b > 0).map(|b| b as usize) else { return Groups::default() };
        let (Some(count), Some(_size)) = (rd(base), rd(base + 4)) else { return Groups::default() };
        let offs = base + 0x10;
        let data = offs + 4 * count.max(0) as usize;
        let mut lists = Vec::new();
        for g in 0..count.max(0) as usize {
            let Some(o) = rd(offs + 4 * g) else { break };
            if o < 0 { lists.push(None); continue; }
            let mut p = data + o as usize;
            let mut out = Vec::new();
            while let Some(b) = gameplay.get(p..p + 2) {
                let e = u16::from_le_bytes([b[0], b[1]]);
                if let Some(m) = instance_to_moby((e & 0x7fff) as usize) { out.push(m as u16); }
                if e & 0x8000 != 0 { break; }
                p += 2;
            }
            lists.push(if out.is_empty() { None } else { Some(out) });
        }
        Groups { lists }
    }
}

// ---------------------------------------------------------------------------------------------------
// The moby groups: the engine's group services (G-CLS-023)
//
// A group is a list of the level's moby indices (gameplay +0x48 → `0x1abcc0[g]`, [`Groups`]); a member's +0x21 holds
// its group. Besides the activity rule of the run-list builder above (one active member runs the whole group), the
// engine has five functions a class calls on a group; the level overlays link them only where a class uses them, so
// this table is the set every level has (the callers per level: `docs/plan/gaps.md` G-CLS-023). Any class that issues
// a group command calls these: there is no other group state.
//
// | address (level01) | game | what | here |
// |---|---|---|---|
// | 0x26e008 | `MobyGroupCount(g, skip)` | members alive (state < 0x80) and not in state `skip` (−1: any state) | [`group_count`] |
// | 0x26e090 | `0x26e090(g, c)` | every member's command byte +0xbc = c (dead ones too) | [`group_cmd`] |
// | 0x26e0e0 | `0x26e0e0(g, s)` | every live member's state = s (the "group command" of the teleporters, water managers, switches) | [`group_state`] |
// | 0x26e150 | `0x26e150(&out, g, a, b)` | the walk's first member passing the filter (a, b) | [`group_first`] |
// | 0x26e238 | `0x26e238(&out, cur, a, b)` | the next member after `cur` in `cur`'s group (+0x21) passing the filter | [`group_next`] |
// | level06 0x2f9948 | (Blarg's copy, 1051 / 1108) | park: every member state 0x12, collision off (+0x94 = 0), mode `&~0x1000 \| 1` | [`group_park`] |
// | level06 0x2f99b0 | (Blarg's copy, 1051 / 1108) | unpark: members in 0x12 → state 0, class collision, mode `&~1 \| 0x1000` | [`group_unpark`] |
//
// The walk keeps its cursor in globals (0x160114 the current moby, 0x16010c its list entry, 0x160110 its index): the
// port walks the list directly, which visits the same members in the same order. Its filter (a2, a3), read from the
// level02 copies 0x25b8b8 / 0x25b9a0 (the same code on every level): (0, 0) the live members (state < 0x80), (1, 0)
// every member, (1, 1) the dead ones only, (0, 1) none (the walk runs to the end and returns −1). A group index out of
// range (0x26e150: `g < 0` or `g > [0x15fff4]`; 0x26e238: `cur+0x21 > [0x15fff4]`) or without a list gives none.

/// The member filter of the group walk `0x26e150` / `0x26e238` (its arguments a2, a3).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum GroupWalk {
    /// (0, 0): state < 0x80.
    Alive,
    /// (1, 0): every member.
    Any,
    /// (1, 1): state ≥ 0x80.
    Dead,
    /// (0, 1): no member passes (the walk runs to the end).
    Nothing,
}

impl GroupWalk {
    /// The filter of the call `(a2, a3)`.
    pub fn of(a2: bool, a3: bool) -> GroupWalk {
        match (a2, a3) {
            (false, false) => GroupWalk::Alive,
            (true, false) => GroupWalk::Any,
            (true, true) => GroupWalk::Dead,
            (false, true) => GroupWalk::Nothing,
        }
    }

    fn takes(self, m: &Moby) -> bool {
        let dead = m.state >= 0x80;
        match self {
            GroupWalk::Alive => !dead,
            GroupWalk::Any => true,
            GroupWalk::Dead => dead,
            GroupWalk::Nothing => false,
        }
    }
}

/// The moby ids of group `g` (`0x1abcc0[g]`, list order; none for `g < 0`).
pub fn group_ids(w: &World, g: i8) -> Vec<MobyId> {
    if g < 0 { return Vec::new(); }
    w.svc.groups.lists.get(g as usize).and_then(|l| l.clone()).map(|l| l.into_iter().map(|m| m as MobyId).collect()).unwrap_or_default()
}

/// The list of group `g` as an `i32` index (the classes keep group indices in pvar words).
fn group_list(w: &World, g: i32) -> Vec<MobyId> { i8::try_from(g).map(|g| group_ids(w, g)).unwrap_or_default() }

/// `MobyGroupCount(g, skip_state)` 0x26e008: the members of group `g` that are alive (state < 0x80) and not in
/// `skip_state` (−1: count every live member). No list: 0.
pub fn group_count(w: &World, g: i32, skip_state: i32) -> i32 {
    group_list(w, g)
        .into_iter()
        .filter_map(|i| w.table.mobys.get(i))
        .filter(|m| m.state < 0x80 && (skip_state == -1 || m.state as i32 != skip_state))
        .count() as i32
}

/// `0x26e0e0(g, s)`: every live member's state byte = `s` (a dead member, state ≥ 0x80, is left).
pub fn group_state(w: &mut World, g: i8, s: u8) {
    for m in group_ids(w, g) {
        if let Some(mm) = w.table.mobys.get_mut(m) {
            if (mm.state as i8) >= 0 { mm.state = s; }
        }
    }
}

/// `0x26e090(g, c)`: every member's command byte +0xbc = `c`.
pub fn group_cmd(w: &mut World, g: i8, c: u8) {
    for m in group_ids(w, g) {
        if let Some(mm) = w.table.mobys.get_mut(m) { mm.cmd = c; }
    }
}

/// `0x26e150(&out, g, a2, a3)`: the first member of group `g` (list order) that passes `f` (module table).
pub fn group_first(w: &World, g: i32, f: GroupWalk) -> Option<MobyId> {
    group_list(w, g).into_iter().find(|&i| w.table.mobys.get(i).is_some_and(|m| f.takes(m)))
}

/// `0x26e238(&out, cur, a2, a3)`: the next member after `cur` in `cur`'s group (its +0x21, read unsigned) that passes
/// `f`; none when `cur` is not in its group's list or is its last member.
pub fn group_next(w: &World, cur: MobyId, f: GroupWalk) -> Option<MobyId> {
    let g = w.table.mobys.get(cur)?.group as u8;
    let list = w.svc.groups.lists.get(g as usize)?.as_ref()?;
    let at = list.iter().position(|&e| (e & 0x7fff) as usize == cur)?;
    list[at + 1..].iter().map(|&e| (e & 0x7fff) as usize).find(|&i| w.table.mobys.get(i).is_some_and(|m| f.takes(m)))
}

/// The whole walk `0x26e150` then `0x26e238` until −1: the members of `g` passing `f`, in list order.
pub fn group_walk(w: &World, g: i32, f: GroupWalk) -> Vec<MobyId> {
    group_list(w, g).into_iter().filter(|&i| w.table.mobys.get(i).is_some_and(|m| f.takes(m))).collect()
}

/// Level06 `0x2f9948(g)` (Blarg's group park, 1051 / 1108): every member (no state test) state 0x12, `+0x94 = 0`
/// (collision off), mode `& ~0x1000 | 1` (hidden, not targetable).
pub fn group_park(w: &mut World, g: i32) {
    for i in group_list(w, g) {
        if let Some(m) = w.table.mobys.get_mut(i) {
            m.state = 0x12;
            m.has_collision = false;
            m.mode = (m.mode & !mode::TARGETABLE) | mode::HIDDEN;
        }
    }
}

/// Level06 `0x2f99b0(g)` (Blarg's group unpark): the members in state 0x12 → state 0, `+0x94` = the class's collision
/// (class +0x10), mode `& ~1 | 0x1000`.
pub fn group_unpark(w: &mut World, g: i32) {
    for i in group_list(w, g) {
        let Some(oc) = w.table.mobys.get(i).filter(|m| m.state == 0x12).map(|m| m.o_class) else { continue };
        let coll = w.classes.info(oc).is_some_and(|c| c.has_collision);
        let m = &mut w.table.mobys[i];
        m.state = 0;
        m.has_collision = coll;
        m.mode = (m.mode & !mode::HIDDEN) | mode::TARGETABLE;
    }
}

/// Scheduler state kept between ticks (the groups live in [`Services::groups`](crate::moby_update::Services)).
#[derive(Clone, Debug, Default)]
pub struct Scheduler {
    /// `0x1abe80`: the targetable (mode 0x1000) mobys of the last list, in addition order.
    pub targets: Vec<MobyId>,
    /// The run list of the last tick (for stats and tests).
    pub last_list: Vec<MobyId>,
    profile: SchedulerProfile,
}

/// Sparse diagnostic timings; never used to decide simulation behavior.
#[derive(Clone, Debug, Default)]
struct SchedulerProfile {
    ticks: u32,
    stages_ns: [u128; 5],
    moby_stages_ns: [u128; 4],
    classes: BTreeMap<i16, (u64, u128)>,
}

fn scheduler_diagnostics() -> bool {
    static ON: std::sync::LazyLock<bool> = std::sync::LazyLock::new(||
        std::env::var_os("RC_PERF_SECONDS").is_some()
            && std::env::var("RC_CPU_DIAGNOSTICS").as_deref() == Ok("1"));
    *ON
}

// Rotation rows depend only on these exact Euler words. Cache the unmirrored
// VU result; sequence spheres, row-3 state, uid changes and grid registration
// still run on every rebuild. Two fixed ways per bucket avoid allocation and
// bound this per-thread cache independently of the scene's moby lifetime.
#[derive(Clone, Copy)]
struct RotationEntry { key: [u32; 3], rows: [[u32; 4]; 3] }
struct RotationCache {
    ways: [[Option<RotationEntry>; 2]; 128],
    next: [u8; 128],
    hits: u64,
    misses: u64,
    nonzero_hits: u64,
    nonzero_misses: u64,
    yaw_only_misses: u64,
}
impl Default for RotationCache {
    fn default() -> Self {
        Self { ways: [[None; 2]; 128], next: [0; 128], hits: 0, misses: 0, nonzero_hits: 0, nonzero_misses: 0, yaw_only_misses: 0 }
    }
}
impl RotationCache {
    fn rows(&mut self, rot: [f32; 3]) -> [[u32; 4]; 3] {
        let key = rot.map(f32::to_bits);
        let mixed = key[0].wrapping_mul(0x9e37_79b1)
            ^ key[1].rotate_left(11).wrapping_mul(0x85eb_ca77)
            ^ key[2].rotate_left(21).wrapping_mul(0xc2b2_ae3d);
        let bucket = (mixed as usize) & (self.ways.len() - 1);
        let nonzero = key.iter().any(|word| word & 0x7fff_ffff != 0);
        for entry in self.ways[bucket].iter().flatten() {
            if entry.key == key {
                self.hits += 1;
                if nonzero { self.nonzero_hits += 1; }
                return entry.rows;
            }
        }
        if scheduler_diagnostics() {
            // add(x, 0) has zero exponent exactly when x does, including
            // signed zero and flushed denormals.
            if key[0] & 0x7f80_0000 == 0 && key[1] & 0x7f80_0000 == 0 && key[2] & 0x7f80_0000 != 0 {
                self.yaw_only_misses += 1;
            }
        }
        let rows = rc_formats::moby_light::rotation_rows(rot);
        let way = self.next[bucket] as usize;
        self.ways[bucket][way] = Some(RotationEntry { key, rows });
        self.next[bucket] ^= 1;
        self.misses += 1;
        if nonzero { self.nonzero_misses += 1; }
        rows
    }
}
thread_local! { static ROTATION_CACHE: RefCell<RotationCache> = RefCell::new(RotationCache::default()); }

pub(crate) fn rotation_rows_cached(rot: [f32; 3]) -> [[u32; 4]; 3] {
    static ENABLED: std::sync::LazyLock<bool> = std::sync::LazyLock::new(||
        std::env::var("RC_MATRIX_ROTATION_CACHE").as_deref() == Ok("1"));
    if !*ENABLED { return rc_formats::moby_light::rotation_rows(rot); }
    ROTATION_CACHE.with(|cache| cache.borrow_mut().rows(rot))
}

// The distance predicate is pure for these raw inputs. The table, camera and
// live state/mode/group checks still run on every list build; only repeated
// PS2 arithmetic is reused. A thread-local cache keeps the game table Send +
// Sync and is safe across separate scenes because equal inputs have equal
// answers, even when an index is reused for another moby.
#[derive(Clone, Copy, PartialEq, Eq)]
struct ActivityKey { position: [u32; 3], camera: [u32; 3], distance: u8 }
#[derive(Clone, Copy)]
struct ActivityEntry { key: ActivityKey, active: bool }
#[derive(Default)]
struct ActivityCache {
    rows: Vec<Option<ActivityEntry>>,
    hits: u64,
    misses: u64,
    broad_x_rejects: u64,
    build_ns: [u128; 2],
    build_calls: [u64; 2],
    skipped_activated: u64,
}
thread_local! { static ACTIVITY_CACHE: RefCell<ActivityCache> = RefCell::new(ActivityCache::default()); }

fn prefetch_mobys() -> bool {
    static ON: std::sync::LazyLock<bool> = std::sync::LazyLock::new(||
        std::env::var("RC_MOBY_PREFETCH").as_deref() == Ok("1"));
    *ON
}

/// Hint only: the record and its state field are both reached through a safe
/// in-bounds reference, and the actual scheduler reads still happen in order.
#[inline(always)]
fn prefetch_state(mobys: &[Moby], index: usize) {
    let Some(moby) = mobys.get(index.saturating_add(8)) else { return };
    let address = std::ptr::addr_of!(moby.state);
    #[cfg(target_arch = "aarch64")]
    unsafe {
        std::arch::asm!("prfm pldl1keep, [{address}]", address = in(reg) address,
            options(readonly, nostack, preserves_flags));
    }
    #[cfg(target_arch = "x86_64")]
    unsafe {
        std::arch::x86_64::_mm_prefetch::<{std::arch::x86_64::_MM_HINT_T0}>(address.cast());
    }
    #[cfg(not(any(target_arch = "aarch64", target_arch = "x86_64")))]
    let _ = address;
}

/// `fun_0020d868` 0x265548: `(run list, target list)` for the camera at `cam` (0x167240).
pub fn build_active_list(table: &MobyTable, cam: V4, groups: &Groups) -> (Vec<MobyId>, Vec<MobyId>) {
    if prefetch_mobys() { build_active_list_matching::<false, false, true>(table, cam, groups, |_| true) }
    else { build_active_list_matching::<false, false, false>(table, cam, groups, |_| true) }
}

/// A fresh run-list projection for searches that only use a few moby kinds.
/// An unrelated active member can still activate a matching member of its
/// group. Filter only the final expansion, preserving that activation rule.
pub fn build_active_list_filtered(
    table: &MobyTable, cam: V4, groups: &Groups, include: impl Fn(&Moby) -> bool,
) -> Vec<MobyId> {
    if prefetch_mobys() { build_active_list_matching::<true, false, true>(table, cam, groups, include).0 }
    else { build_active_list_matching::<true, false, false>(table, cam, groups, include).0 }
}

/// Pure gameplay projections can skip groups without matching members.
/// Recompute against the current post-scheduler table on every call.
pub fn build_active_list_projected(
    table: &MobyTable, cam: V4, groups: &Groups, projection: crate::tick::RunListProjection,
) -> Vec<MobyId> {
    if prefetch_mobys() { build_active_list_matching::<true, true, true>(table, cam, groups, |m| projection.includes(m)).0 }
    else { build_active_list_matching::<true, true, false>(table, cam, groups, |m| projection.includes(m)).0 }
}

fn build_active_list_matching<const FILTERED: bool, const PRUNE_GROUPS: bool, const PREFETCH: bool>(
    table: &MobyTable, cam: V4, groups: &Groups, include: impl Fn(&Moby) -> bool,
) -> (Vec<MobyId>, Vec<MobyId>) {
    let diagnostics = scheduler_diagnostics();
    let started = diagnostics.then(Instant::now);
    let mut skipped_activated = 0u64;
    // Collect in addition order, then stable-bucket by class slot. A vector
    // for every one of the 224 slots allocated repeatedly on the handheld.
    let mut entries = Vec::with_capacity(table.mobys.len());
    let mut counts = [0usize; CLASS_SLOTS];
    let mut group_flag = [false; GROUPS];
    // 0 unknown, 1 irrelevant, 2 relevant. Cross-moby mutations require a
    // fresh answer for every projection, not a cache across ticks.
    let mut group_relevance = [0u8; GROUPS];
    let mut targets = Vec::new();
    let add = |entries: &mut Vec<(usize, MobyId)>, counts: &mut [usize; CLASS_SLOTS], targets: &mut Vec<MobyId>, id: MobyId, m: &Moby| {
        // Projected searches only consume the run list; their separately
        // built target list was immediately discarded by the caller.
        if !FILTERED && m.mode & mode::TARGETABLE != 0 { targets.push(id); }
        let slot = m.class_slot as usize % CLASS_SLOTS;
        entries.push((slot, id));
        counts[slot] += 1;
    };
    ACTIVITY_CACHE.with(|cache| {
        let mut cache = cache.borrow_mut();
        if cache.rows.len() < table.mobys.len() { cache.rows.resize(table.mobys.len(), None); }
        let camera = [cam[0].0, cam[1].0, cam[2].0];
        for (id, m) in table.mobys.iter().enumerate() {
            if PREFETCH { prefetch_state(&table.mobys, id); }
            if m.state == state::END { break; }
            if m.state >= 0x80 || m.mode & mode::NO_UPDATE != 0 { continue; }
            if m.group < 0 {
                if !include(m) { continue; }
            } else {
                let g = m.group as usize % GROUPS;
                // One active anchor is enough. Further anchors cannot change
                // the expanded member list or its class ordering.
                if group_flag[g] {
                    if diagnostics { skipped_activated += 1; }
                    continue;
                }
                if PRUNE_GROUPS {
                    if group_relevance[g] == 0 {
                        let relevant = groups.lists.get(g).and_then(|list| list.as_ref()).is_some_and(|list| {
                            list.iter().filter_map(|&entry| table.mobys.get((entry & 0x7fff) as usize))
                                .any(|member| member.state < 0x80 && include(member))
                        });
                        group_relevance[g] = if relevant { 2 } else { 1 };
                    }
                    if group_relevance[g] == 1 { continue; }
                }
            }
            let active = if m.visible != 0 || m.update_dist == 0xff {
                true
            } else {
                let key = ActivityKey {
                    position: [m.position[0].to_bits(), m.position[1].to_bits(), m.position[2].to_bits()],
                    camera,
                    distance: m.update_dist,
                };
                match cache.rows[id] {
                    Some(entry) if entry.key == key => {
                        if diagnostics { cache.hits += 1; }
                        entry.active
                    }
                    _ => {
                        let far = activity_definitely_far_x(m, cam);
                        if diagnostics && far { cache.broad_x_rejects += 1; }
                        let active = !far && is_active(m, cam);
                        cache.rows[id] = Some(ActivityEntry { key, active });
                        if diagnostics { cache.misses += 1; }
                        active
                    }
                }
            };
            if !active { continue; }
            if m.group >= 0 {
                group_flag[m.group as usize % GROUPS] = true;
                continue;
            }
            add(&mut entries, &mut counts, &mut targets, id, m);
        }
    });
    for (g, &on) in group_flag.iter().enumerate() {
        if !on { continue; }
        let Some(Some(list)) = groups.lists.get(g) else { continue };
        for &e in list {
            let id = (e & 0x7fff) as usize;
            let Some(m) = table.mobys.get(id) else { continue };
            if m.state >= 0x80 || !include(m) { continue; }
            add(&mut entries, &mut counts, &mut targets, id, m);
        }
    }
    let mut offsets = [0usize; CLASS_SLOTS];
    let mut next = 0;
    for (slot, &count) in counts.iter().enumerate() {
        offsets[slot] = next;
        next += count;
    }
    let mut list = vec![0; entries.len()];
    for (slot, id) in entries {
        list[offsets[slot]] = id;
        offsets[slot] += 1;
    }
    if let Some(started) = started {
        ACTIVITY_CACHE.with(|cache| {
            let mut cache = cache.borrow_mut();
            let lane = FILTERED as usize;
            cache.build_ns[lane] += started.elapsed().as_nanos();
            cache.build_calls[lane] += 1;
            cache.skipped_activated += skipped_activated;
        });
    }
    (list, targets)
}

/// A conservative broad rejection for ordinary finite coordinates. The
/// one-unit margin and 2× distance leave the PS2 subtraction/multiply error
/// far from the sign boundary; all unusual values use the exact test below.
#[inline]
fn activity_definitely_far_x(m: &Moby, cam: V4) -> bool {
    let x = m.position[0];
    let camera = f32::from_bits(cam[0].0);
    if x.to_bits() & 0x7fff_ffff > 0x4580_0000 || camera.to_bits() & 0x7fff_ffff > 0x4580_0000 { return false; }
    (x - camera).abs() > (m.update_dist as f32) * 2.0 + 1.0
}

#[cfg(test)]
mod activity_broad_tests {
    use super::*;

    #[test]
    fn prefetched_lists_match_live_order_and_mutations() {
        let mut mobys = Vec::new();
        for id in 0..24 {
            let mut m = Moby::zeroed();
            m.group = -1;
            m.class_slot = (id % 5) as u8;
            m.visible = 1;
            m.position[0] = id as f32;
            if id % 3 == 0 { m.mode |= mode::TARGETABLE; }
            mobys.push(m);
        }
        mobys[1].group = 3;
        mobys[2].group = 3;
        mobys[2].mode |= mode::NO_UPDATE;
        mobys[20].state = state::END;
        let mut table = MobyTable::new(mobys, 0);
        let groups = Groups { lists: vec![None, None, None, Some(vec![2, 2, 1])] };
        let cam = [Pf::ZERO; 4];
        for change in 0..4 {
            match change {
                1 => table.mobys[2].mode |= mode::TARGETABLE,
                2 => table.mobys[1].state = 0x80,
                3 => table.mobys[10].state = state::END,
                _ => {}
            }
            let normal = build_active_list_matching::<false, false, false>(&table, cam, &groups, |_| true);
            let prefetch = build_active_list_matching::<false, false, true>(&table, cam, &groups, |_| true);
            assert_eq!(prefetch, normal);
            for projection in [crate::tick::RunListProjection::HeroTargets, crate::tick::RunListProjection::Targetable] {
                let normal = build_active_list_matching::<true, true, false>(&table, cam, &groups, |m| projection.includes(m));
                let prefetch = build_active_list_matching::<true, true, true>(&table, cam, &groups, |m| projection.includes(m));
                assert_eq!(prefetch, normal);
            }
        }
        prefetch_state(&[], usize::MAX);
    }

    #[test]
    fn visible_and_unlimited_distance_bypass_cached_far_rejection() {
        ACTIVITY_CACHE.with(|cache| *cache.borrow_mut() = ActivityCache::default());
        let mut moby = Moby::zeroed();
        moby.group = -1;
        moby.position[0] = 4096.0;
        moby.update_dist = 1;
        let mut table = MobyTable::new(vec![moby], 0);
        let cam = [Pf::ZERO; 4];
        let groups = Groups::default();
        assert!(build_active_list(&table, cam, &groups).0.is_empty());
        assert!(ACTIVITY_CACHE.with(|cache| cache.borrow().rows[0].is_some_and(|entry| !entry.active)));
        table.mobys[0].visible = 1;
        assert_eq!(build_active_list(&table, cam, &groups).0, [0]);
        table.mobys[0].visible = 0;
        table.mobys[0].update_dist = 255;
        assert_eq!(build_active_list(&table, cam, &groups).0, [0]);
        table.mobys[0].update_dist = 1;
        assert!(build_active_list(&table, cam, &groups).0.is_empty());
    }

    #[test]
    fn conservative_x_rejection_never_rejects_ps2_active_mobys() {
        let mut m = Moby::zeroed();
        let mut cam = [Pf::ZERO; 4];
        let mut rejected = 0;
        let mut check = |m: &Moby, cam: V4| {
            if activity_definitely_far_x(m, cam) {
                rejected += 1;
                assert!(!is_active(m, cam), "false rejection: x={:#010x} cam={:#010x} dist={}",
                    m.position[0].to_bits(), cam[0].0, m.update_dist);
            }
        };
        let coordinates = [0.0, -0.0, f32::from_bits(1), f32::from_bits(0x8000_0001),
            -4096.0, -2048.0, -512.0, -1.0, 1.0, 512.0, 2048.0, 4096.0,
            f32::from_bits(0x4580_0001), f32::INFINITY, f32::NAN];
        for distance in 0..=254 {
            m.update_dist = distance;
            for &camera in &coordinates {
                cam[0] = Pf::b(camera.to_bits());
                for &x in &coordinates {
                    m.position[0] = x;
                    check(&m, cam);
                }
                // Exact and adjacent floats at the broad threshold, both signs.
                for sign in [-1.0, 1.0] {
                    let edge = camera + sign * (2.0 * distance as f32 + 1.0);
                    for bits in [edge.to_bits().wrapping_sub(1), edge.to_bits(), edge.to_bits().wrapping_add(1)] {
                        m.position[0] = f32::from_bits(bits);
                        check(&m, cam);
                    }
                }
            }
        }
        let mut seed = 0x8472_6a91u32;
        for i in 0..200_000 {
            let mut next = || { seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; seed };
            let x = next();
            let camera = next();
            m.position[0] = if i & 1 == 0 { ((x % 8_192_001) as f32 - 4_096_000.0) / 1000.0 } else { f32::from_bits(x) };
            cam[0] = Pf::b(if i & 1 == 0 { (((camera % 8_192_001) as f32 - 4_096_000.0) / 1000.0).to_bits() } else { camera });
            m.position[1] = f32::from_bits(next());
            m.position[2] = f32::from_bits(next());
            cam[1] = Pf::b(next());
            cam[2] = Pf::b(next());
            m.update_dist = (next() % 255) as u8;
            check(&m, cam);
        }
        assert!(rejected > 10_000);
    }
}

/// The per-moby activity test of `fun_0020d868` (without the group step).
pub fn is_active(m: &Moby, cam: V4) -> bool {
    if m.visible != 0 || m.update_dist == 0xff { return true; }
    let p = pv(m.position);
    let r = Pf::from_i32(m.update_dist as i32); // vitof0.x
    let acc = r * r; // vmula.x ACC, vf3, vf3
    let dx = p[0] - cam[0];
    let acc = acc - Pf::ONE * (dx * dx); // vmsubax.x ACC, vf4, vf2
    // The remaining terms are nonnegative squares. A negative accumulator,
    // including -0, cannot become nonnegative after subtracting them.
    if acc.sign() { return false; }
    let dy = p[1] - cam[1];
    let acc = acc - Pf::ONE * (dy * dy); // vmsubay.x
    if acc.sign() { return false; }
    let dz = p[2] - cam[2];
    let v = acc - Pf::ONE * (dz * dz); // vmsubz.x vf2, vf4, vf2
    // A hidden actor with invalid native coordinates cannot pass the radius test.
    !v.sign() && (!cfg!(feature = "native-math") || v.to_f32().is_finite())
}

/// `fun_0020def8` 0x265bd8: rows from the Euler angles (unless mode 0x100, which keeps the stored rows),
/// row 1 negated with mode 0x8000 (also on kept rows, as in the code), the sequence bounding sphere
/// (`+0xf0` cache of the key-A sequence's sphere when A = B, else `((B·t) + A) − A·t`) scaled, rotated and
/// placed at `pos · 1024` into +0x00, and the +0xa8 change counter + 1. The moby-grid re-insert (0x265900,
/// for mobys with collision) is `collision_query::MobyGrid::register`, which the callers with the grid run
/// right after ([`run_moby`], `World::build_matrix`; the loader's through `MobyGrid::build`). A snapshot key
/// A (seq 0xff) uses sequence B's sphere (the snapshot sphere table 0x197180 is not ported).
pub fn rebuild_matrix(m: &mut Moby, class: Option<&MobyAnimClass>) {
    if m.state >= 0x80 { return; }
    let mut rows: [V4; 3] = if m.mode & mode::KEEP_ROWS != 0 {
        [pv(m.rows[0]), pv(m.rows[1]), pv(m.rows[2])]
    } else {
        rotation_rows_cached([m.rotation[0], m.rotation[1], m.rotation[2]]).map(|r| r.map(Pf))
    };
    let sphere_of = |seq: u8| -> Option<V4> {
        let q = class?.sequence(seq)?;
        Some(q.header.sphere.map(|x| Pf(x.to_bits())))
    };
    let (a, b) = (m.anim.seq_a, m.anim.seq_b);
    let sphere: Option<V4> = if a == b {
        if a != m.b71 {
            m.b71 = a;
            if let Some(s) = sphere_of(a) { m.rows[3] = s.map(|x| f32::from_bits(x.0)); }
        }
        Some(pv(m.rows[3]))
    } else {
        let sb = sphere_of(b);
        let sa = if a == moby_anim::SNAPSHOT_SEQ { sb } else { sphere_of(a) };
        match (sa, sb) {
            (Some(sa), Some(sb)) => {
                let t = Pf(m.anim.t.to_bits());
                Some(std::array::from_fn(|k| ((sb[k] * t) + sa[k] * Pf::ONE) - sa[k] * t))
            }
            _ => None,
        }
    };
    if m.mode & mode::MIRROR != 0 {
        for x in &mut rows[1][..3] { *x = Pf::ZERO - *x; }
    }
    for (k, r) in rows.iter().enumerate() { m.rows[k] = r.map(|x| f32::from_bits(x.0)); }
    if let Some(s) = sphere {
        let sc = Pf(m.scale.to_bits());
        let s5 = s.map(|x| x * sc);
        let p = pv(m.position);
        let k1024 = Pf::b(0x4480_0000);
        let p7 = [p[0] * k1024, p[1] * k1024, p[2] * k1024];
        let c: [Pf; 3] = std::array::from_fn(|k| ((rows[0][k] * s5[0] + rows[1][k] * s5[1]) + rows[2][k] * s5[2]) + p7[k] * Pf::ONE);
        m.bsphere = [c[0], c[1], c[2], s5[3]].map(|x| f32::from_bits(x.0));
    }
    let lo = (m.uid_hi as u16).wrapping_add(1);
    m.uid_hi = (m.uid_hi & 0xffff_0000) | lo as u32;
}

/// One moby's step of the loop: advance (unless mode 0x40), update (if it has a function), matrix (unless
/// mode 4). Skipped when the state byte is ≥ 0x80 (deleted earlier in the loop).
pub fn run_moby(w: &mut World, id: MobyId) {
    run_moby_profiled(w, id, None);
}

/// The optional timers are diagnostic only; they never change run order or state.
fn run_moby_profiled(w: &mut World, id: MobyId, mut stages: Option<&mut [u128; 4]>) {
    if w.m(id).state >= 0x80 { return; }
    let mut at = stages.is_some().then(Instant::now);
    let mut mark = |index: usize| {
        if let (Some(stages), Some(start)) = (stages.as_deref_mut(), at) {
            let now = Instant::now();
            stages[index] += now.duration_since(start).as_nanos();
            at = Some(now);
        }
    };
    let o_class = w.m(id).o_class;
    // MobyAnimAdvance with its sound triggers and loop sound (crate::moby_update::anim_sound).
    if w.m(id).mode & mode::NO_ANIM == 0 { crate::moby_update::anim_sound::advance(w, id); }
    mark(0);
    if let Some(addr) = w.m(id).update_fn {
        if let Some(u) = ported(addr) {
            classes::dispatch(u, w, id);
        } else if let Some(ext) = w.external.as_deref_mut() {
            ext.update(addr, id, w.table, w.rng, w.camera, w.counter, w.particles.as_deref_mut());
            // External updates receive the table directly and may create a candidate.
            w.invalidate_target_decoys();
        }
    }
    mark(1);
    if w.m(id).mode & mode::KEEP_MATRIX == 0 {
        let class = w.classes.anim(o_class);
        rebuild_matrix(&mut w.table.mobys[id], class);
        mark(2);
        // MobyBuildMatrix's tail: the moby-grid re-insert (UpdateMobyGrids 0x265900).
        std::sync::Arc::make_mut(&mut w.svc.grid).register(&mut w.table.mobys[id]);
    }
    mark(3);
}

impl Scheduler {
    pub fn new() -> Scheduler { Scheduler::default() }

    /// `FUN_002792d0`: the load pass. Returns the number of mobys run.
    pub fn load_pass(&mut self, w: &mut World) -> usize {
        self.targets.clear();
        // `0x15ffbc` as the loader leaves it (the count of 0x263300 over the fresh dynamic slots).
        w.table.free_slot_pass(w.counter);
        let mut list = Vec::new();
        for (id, m) in w.table.mobys.iter().enumerate() {
            if m.state == state::END { break; }
            if m.state & 0x80 == 0 && m.mode & mode::NO_UPDATE == 0 { list.push(id); }
        }
        if w.svc.snapshots.len() < w.table.mobys.len() { w.svc.snapshots.resize(w.table.mobys.len(), None); }
        for &id in &list { run_moby(w, id); }
        // The points the moby-riding particles (types 26 / 55) follow in the UpdateParts that comes next.
        w.refresh_particle_anchors();
        let n = list.len();
        self.last_list = list;
        n
    }

    /// `FUN_002793d8`: one frame of moby updates (build the list with the camera of `w`, run it). Returns the
    /// number of mobys in the list. The free-slot pass 0x263300 (`MobyTable::free_slot_pass`) is the tick's
    /// first call and belongs to the caller (`rc_game::tick::Game::tick`).
    pub fn tick(&mut self, w: &mut World) -> usize {
        let profile_start = scheduler_diagnostics().then(Instant::now);
        // The race cameras' stores of the last camera update (its `rand` draw before the frame's draw callbacks'):
        // classes::units::oltanis_rail_bot.
        classes::units::oltanis_rail_bot::camera_stores(w);
        // The last frame's draw callbacks (their state and rand parts), before any update: classes::draw_callbacks.
        classes::draw_callbacks::run_frame(w);
        w.svc.draw_callbacks.tick = w.counter + 1;
        // The level's scene hook (mode 2 only): classes::cutscene_fx::level_hook.
        classes::cutscene_fx::level_hook(w);
        // The hits the last UpdateParts gave (type 58's fire: particles::type58).
        part_hits(w);
        // The Hoverboard hero code's stores of the last hero update (classes::units::hoverboard).
        classes::units::hoverboard::apply(w);
        let after_hooks = profile_start.map(|_| Instant::now());
        let (list, targets) = build_active_list(w.table, w.camera, &w.svc.groups);
        w.svc.targets.clone_from(&targets);
        self.targets = targets;
        if w.svc.snapshots.len() < w.table.mobys.len() { w.svc.snapshots.resize(w.table.mobys.len(), None); }
        let after_list = profile_start.map(|_| Instant::now());
        if profile_start.is_some() {
            for &id in &list {
                let class = w.m(id).o_class;
                let start = Instant::now();
                run_moby_profiled(w, id, Some(&mut self.profile.moby_stages_ns));
                let elapsed = start.elapsed().as_nanos();
                let entry = self.profile.classes.entry(class).or_default();
                entry.0 += 1;
                entry.1 += elapsed;
            }
        } else {
            for &id in &list { run_moby(w, id); }
        }
        let after_run = profile_start.map(|_| Instant::now());
        // The points the moby-riding particles (types 26 / 55) follow in the UpdateParts that comes next.
        w.refresh_particle_anchors();
        let after_anchors = profile_start.map(|_| Instant::now());
        // `HudBoltAlertShow` 0x227d90 (the hero's frame, after the moby pass): classes::buried_bolts.
        classes::buried_bolts::alert_frame(w);
        let n = list.len();
        self.last_list = list;
        if let (Some(start), Some(hooks), Some(list), Some(run), Some(anchors)) =
            (profile_start, after_hooks, after_list, after_run, after_anchors)
        {
            let end = Instant::now();
            for (i, (a, b)) in [(start, hooks), (hooks, list), (list, run), (run, anchors), (anchors, end)].into_iter().enumerate() {
                self.profile.stages_ns[i] += b.duration_since(a).as_nanos();
            }
            self.profile.ticks += 1;
            if self.profile.ticks == 120 {
                let ms = |ns: u128| ns as f64 / 120.0e6;
                let stages = self.profile.stages_ns.map(ms);
                let mut classes: Vec<_> = self.profile.classes.iter().collect();
                classes.sort_unstable_by(|a, b| b.1.1.cmp(&a.1.1));
                let top = classes.into_iter().take(10).map(|(class, (count, ns))|
                    format!("{class}:{:.3}ms/{:.1}calls", ms(*ns), *count as f64 / 120.0))
                    .collect::<Vec<_>>().join(", ");
                println!("performance scheduler stages: mean ms/tick over 120 ticks: hooks={:.3}, list={:.3}, mobys={:.3}, anchors={:.3}, alert={:.3}; top moby classes: {top}",
                    stages[0], stages[1], stages[2], stages[3], stages[4]);
                let moby = self.profile.moby_stages_ns.map(ms);
                println!("performance moby loop: mean ms/tick over 120 ticks: advance={:.3}, dispatch={:.3}, matrix={:.3}, grid={:.3}",
                    moby[0], moby[1], moby[2], moby[3]);
                ACTIVITY_CACHE.with(|cache| {
                    let mut cache = cache.borrow_mut();
                    println!("performance activity cache: {} hits, {} misses ({} conservative x rejects) across list builds in 120 scheduler ticks", cache.hits, cache.misses, cache.broad_x_rejects);
                    println!("performance run-list builders: full {} calls/{:.3} ms per tick, filtered {} calls/{:.3} ms per tick; skipped {} already active anchors in 120 ticks",
                        cache.build_calls[0], ms(cache.build_ns[0]), cache.build_calls[1], ms(cache.build_ns[1]),
                        cache.skipped_activated);
                    cache.hits = 0;
                    cache.misses = 0;
                    cache.broad_x_rejects = 0;
                    cache.build_ns = [0; 2];
                    cache.build_calls = [0; 2];
                    cache.skipped_activated = 0;
                });
                ROTATION_CACHE.with(|cache| {
                    let mut cache = cache.borrow_mut();
                    println!("performance rotation cache: {} hits, {} misses; nonzero-angle {} hits, {} misses ({} yaw-only) in 120 scheduler ticks",
                        cache.hits, cache.misses, cache.nonzero_hits, cache.nonzero_misses, cache.yaw_only_misses);
                    cache.hits = 0;
                    cache.misses = 0;
                    cache.nonzero_hits = 0;
                    cache.nonzero_misses = 0;
                    cache.yaw_only_misses = 0;
                });
                self.profile = SchedulerProfile::default();
            }
        }
        n
    }
}

// ---------------------------------------------------------------------------------------------------
// Level load: the loader's instance loop, for building the table

/// `InitMobyInstance`'s view of a class blob (header fields by offset) with its slot and update address.
/// (`has_collision` = class +0x10 ≠ 0: `moby+0x94`, the grid registration and the collision kernels' test.)
pub fn class_info(class: &rc_formats::moby::MobyClass, slot: u8, update_fn: Option<u32>) -> crate::moby_runtime::ClassInfo {
    let h = &class.header;
    crate::moby_runtime::ClassInfo {
        slot,
        no_header: false,
        update_fn,
        b06: h.metal_count,
        b0c: h.sequence_count,
        b0e: h.lod_trans,
        b0f: h.shadow,
        has_collision: h.collision != 0,
        scale: h.scale,
        glow: (h.glow_rgba != 0).then_some(h.glow_rgba as u32),
        mode_bits: h.mode_bits as u16,
        ty: h.ty,
        seq0: None,
        has_sounds: h.sound_defs != 0,
    }
}

/// The loader's instance loop over every record as if every spawn test passed (runtime index = instance
/// index): for tools and tests that want the whole instance list. The level loader is [`load_level_mobys`].
pub fn load_static_mobys(
    instances: &[rc_formats::gameplay::MobyInstance],
    classes: &mut crate::moby_update::ClassTable,
    pvars: &[Option<Vec<u8>>],
) -> Vec<Moby> {
    let all = rc_formats::moby_spawn::SpawnTest { spawn: true, b1: 0, b4: 0, b6: 0 };
    let tests: Vec<_> = instances.iter().map(|i| rc_formats::moby_spawn::SpawnTest {
        b1: if i.spawn_flags == 0 { 0xfe } else { 0xff },
        b4: i.unknown_10 as i16,
        b6: i.unknown_10 as i16,
        ..all
    }).collect();
    load_level_mobys(instances, classes, pvars, &tests).mobys
}

/// The static mobys the loader created, and its instance ↔ moby maps.
#[derive(Clone, Debug, Default)]
pub struct LevelStatics {
    /// The created mobys in runtime order (moby index = position here).
    pub mobys: Vec<Moby>,
    /// `0x1acc00`: gameplay instance → runtime moby index (None: not created on this load).
    pub instance_to_moby: Vec<Option<MobyId>>,
    /// Runtime moby index → gameplay instance.
    pub moby_to_instance: Vec<usize>,
    /// Instances the spawn test rejected, in instance order. The game has no in-level path that creates them
    /// (only the loader reads the instance records): they appear on a later load of the level whose save state
    /// passes the test (`rc_formats::moby_spawn::spawn_test`, e.g. the flag-2 records once their mission is done).
    pub pending: Vec<usize>,
}

impl LevelStatics {
    /// The loader's groups (gameplay +0x48) through this load's instance → moby map.
    pub fn groups(&self, gameplay: &[u8]) -> Groups {
        Groups::parse(gameplay, &|i| self.instance_to_moby.get(i).copied().flatten())
    }
}

/// The is-rooted ground snap of the loader's instance loop (`InitLevelRenderGlobals` 0x255958, after the position is
/// copied): a record with +0x4c ≠ 0 (`is_rooted`) gets z = `GroundHeight(0.5, position, 0)` + +0x50 (`rooted_distance`)
/// when that height is above 0 (a miss gives 0: the record's z stays). `GroundHeight` 0x26e618 is `CollLine_Fix` from
/// 0.5 above the position down to z = 0.01, flags 2, against the world mesh. [L] The game's line also meets the
/// mobys the loop made before this record (`MobyBuildMatrix` registers each one's collision as it is created): on the
/// disc that matters for one record, Hoven's 346 (index 322), which lands on the class-19 moby #129 at 25.5 in the game
/// and on the ground at 24.1 here. Applied to the records themselves, so every load of them (the level's, the death reload's, the
/// renderer's placements) uses the snapped height. 311 records on 13 levels (Oltanis's Qwark at the PDA stand: 74 →
/// the floor at 72.6). Returns how many moved.
pub fn root_instances(instances: &mut [rc_formats::gameplay::MobyInstance], mesh: &rc_formats::collision::Collision) -> usize {
    let mut moved = 0;
    for inst in instances.iter_mut().filter(|i| i.is_rooted != 0) {
        let [x, y, z] = inst.position;
        let h = crate::collision_query::coll_line(mesh, [x, y, z + 0.5], [x, y, f32::from_bits(0x3c23_d70a)], crate::collision_query::QueryFlags(2))
            .map_or(0.0, |o| o.point[2]);
        if 0.0 < h {
            inst.position[2] = h + inst.rooted_distance;
            moved += 1;
        }
    }
    moved
}

/// The loader's instance loop (`InitLevelRenderGlobals` 0x255958, after `InitMobyInstance`): the records whose
/// spawn test passed (`tests`, `rc_formats::moby_spawn::loader_spawns`) become consecutive mobys; the others
/// get `0x1acc00[i] = −1` and no slot. Per created moby: +0xb2 spawn id, +0xb1 / +0xb4 / +0xb6 from the test,
/// +0xb0 = record +0x04, scale = class scale · instance scale, draw / update distance, position, Euler, group,
/// occlusion word, pvars (`pvars` indexed by pvar index, moby links already remapped:
/// `rc_formats::gameplay::parse_pvars_spawned`), mode bits (OR'd into the class's +0x44 as well, so later
/// instances and `CreateMoby` see them: `classes` is updated), `MobyBuildMatrix`, ambient and light word. The
/// is-rooted ground snap is applied to the records before (`root_instances`, the engine's level load).
pub fn load_level_mobys(
    instances: &[rc_formats::gameplay::MobyInstance],
    classes: &mut crate::moby_update::ClassTable,
    pvars: &[Option<Vec<u8>>],
    tests: &[rc_formats::moby_spawn::SpawnTest],
) -> LevelStatics {
    let mut out = LevelStatics { mobys: Vec::with_capacity(instances.len()), ..Default::default() };
    for (i, inst) in instances.iter().enumerate() {
        let t = tests.get(i).copied().unwrap_or(rc_formats::moby_spawn::SpawnTest { spawn: true, b1: 0xff, b4: 0, b6: 0 });
        if !t.spawn {
            out.instance_to_moby.push(None);
            out.pending.push(i);
            continue;
        }
        let id = out.mobys.len();
        out.instance_to_moby.push(Some(id));
        out.moby_to_instance.push(i);
        let oc = inst.o_class as i16;
        let info = classes.classes.get(&oc).map(|c| c.0);
        let mut m = Moby::init_instance(id as u32, oc, info.as_ref());
        crate::moby_update::anim_sound::init(&mut m, classes.classes.get(&oc).and_then(|c| c.1.as_ref()));
        m.spawn_id = inst.spawn_id as i16;
        m.spawn_flag = t.b1;
        m.b4 = t.b4;
        m.mission = inst.unknown_4 as u8;
        m.b6 = t.b6;
        if let Some(c) = info.filter(|c| !c.no_header) { m.scale = f32::from_bits((Pf(c.scale.to_bits()) * Pf(inst.scale.to_bits())).0); }
        m.draw_dist = inst.draw_distance as i16;
        m.update_dist = inst.update_distance as u8;
        m.position = [inst.position[0], inst.position[1], inst.position[2], 0.0];
        m.rotation = [inst.rotation[0], inst.rotation[1], inst.rotation[2], 0.0];
        m.group = inst.group as i8;
        m.occlusion = if inst.occlusion == 0 { 0 } else { 0x7f80 };
        m.pvars = inst.pvar(pvars).map(|p| p.to_vec()).unwrap_or_default();
        if let Some(c) = classes.classes.get_mut(&oc) { c.0.mode_bits |= inst.mode(); }
        m.mode |= inst.mode();
        if m.has_class {
            let anim = classes.classes.get(&oc).and_then(|c| c.1.as_ref());
            rebuild_matrix(&mut m, anim);
        }
        let rgb = inst.ambient_rgb();
        m.ambient = [rgb[0], rgb[1], rgb[2], 0];
        m.light = inst.light_word();
        out.mobys.push(m);
    }
    out
}

/// The spawn test's save inputs for level slot `level` of a game state (`LoadLevelCoreData`'s copy of the
/// mission bytes 0x14c050 → 0x15fc88, the killed bits 0x14c190, the spawner slots 0x14d590). This visit's
/// death bits 0x1ba950 and the per-id flags 0x1bbb04 are left empty (no save chunk of the port holds them;
/// empty on a first visit, as in the Novalis savestate).
pub fn spawn_save(level: &crate::game_state::LevelState) -> rc_formats::moby_spawn::SpawnSave {
    let mut s = rc_formats::moby_spawn::SpawnSave { missions: level.missions, killed: level.killed, ..Default::default() };
    for (slot, d) in s.spawner.iter_mut().zip(&level.bolt_drops) { *slot = d.first; }
    s
}

/// The visit's bits for the death reload's spawn test (`LoadLevelCoreData(0, 1)`, G-CLS-030): the death bits of this
/// visit `0x1ba950` ([`SaveBits::death_level`]), the per-id flags `0x1bbb04` ([`SaveBits::collected`]) and the persistent
/// death bits `0x14c190 + L·0x100` this visit set ([`SaveBits::death`], not yet in the saved game's chunk the loader's
/// `spawn_save` copied).
pub fn add_visit_bits(s: &mut rc_formats::moby_spawn::SpawnSave, v: &crate::moby_update::services::SaveBits, level: u32) {
    s.visit_death.extend(v.death_level.iter().map(|&id| id as i32));
    for (&id, &f) in &v.collected { s.id_flags.insert(id as i32, f); }
    for &(l, id) in &v.death {
        if l != level || id < 0 { continue; }
        let id = id as usize;
        if let Some(b) = s.killed.get_mut(id >> 3) { *b |= 1 << (id & 7); }
    }
}

/// The hits the last `UpdateParts` gave Ratchet (`Particles::hits`: type 58's `0x26eaa8(damage, hero, owner, 1, pos,
/// dir)`), as their hit records.
fn part_hits(w: &mut World) {
    // Type 40's fresh flame lines: `CollLine_Fix(a, b, 0, owner, {dir, owner, 0x10001, 1.0})` against the mobys.
    let lines = w.particles.as_deref_mut().map(|p| std::mem::take(&mut p.lines)).unwrap_or_default();
    for l in lines {
        use crate::moby_update::services::{pf, pv, HitTemplate};
        let owner = (l.owner as usize).checked_sub(1).filter(|&o| o < w.table.mobys.len());
        let t = HitTemplate { dir: pv(l.dir), attacker: owner, flags: 0x1_0001, damage: pf(1.0), w20: 1, ..Default::default() };
        crate::moby_update::services::line_hit_in(w.table, w.svc, w.classes, w.coll, pv(l.a), pv(l.b), 0, owner, &t);
    }
    let Some(hits) = w.particles.as_deref_mut().map(|p| std::mem::take(&mut p.hits)) else { return };
    let Some(hero) = w.hero_moby else { return };
    for h in hits {
        let Some(owner) = (h.owner as usize).checked_sub(1).filter(|&o| o < w.table.mobys.len()) else { continue };
        crate::moby_update::creature::attack::hit_moby(w, hero, owner, h.damage, 1, h.pos, h.dir);
    }
}

#[cfg(test)]
mod root_tests {
    #[test]
    fn early_axis_rejection_matches_original_ps2_sign_rule() {
        use super::{is_active, pv, Moby, Pf};
        fn original(m: &Moby, cam: [Pf; 4]) -> bool {
            if m.visible != 0 || m.update_dist == 0xff { return true; }
            let p = pv(m.position);
            let d = [p[0] - cam[0], p[1] - cam[1], p[2] - cam[2]];
            let sq = d.map(|x| x * x);
            let r = Pf::from_i32(m.update_dist as i32);
            let acc = ((r * r - Pf::ONE * sq[0]) - Pf::ONE * sq[1]) - Pf::ONE * sq[2];
            !acc.sign() && (!cfg!(feature = "native-math") || acc.to_f32().is_finite())
        }
        let mut seed = 0x8e17_34cdu32;
        let mut next = || { seed = seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223); seed };
        let mut moby = Moby::default();
        for i in 0..200_000u32 {
            moby.position = [f32::from_bits(next()), f32::from_bits(next()), f32::from_bits(next()), 0.0];
            moby.update_dist = (next() & 0xff) as u8;
            moby.visible = u8::from(i % 101 == 0);
            let cam = [Pf(next()), Pf(next()), Pf(next()), Pf::ZERO];
            assert_eq!(is_active(&moby, cam), original(&moby, cam), "case {i}");
        }
        for bits in [0, 0x8000_0000, 1, 0x8000_0001, 0x7f80_0000, 0xff80_0000, 0x7fff_ffff, 0xffff_ffff] {
            moby.position = [f32::from_bits(bits), -0.0, 0.0, 0.0];
            moby.update_dist = 0;
            moby.visible = 0;
            let cam = [Pf::ZERO; 4];
            assert_eq!(is_active(&moby, cam), original(&moby, cam), "bits {bits:#x}");
        }
    }

    #[test]
    fn rotation_cache_preserves_vu_words_across_hits_and_evictions() {
        let mut cache = super::RotationCache::default();
        let rotations = [[0.0, 0.0, 0.0], [-0.0, 0.0, 0.0], [0.1, -0.2, 0.3],
            [1.5, -1.0, 2.0], [0.1, -0.2, 0.3]];
        for rot in rotations {
            assert_eq!(cache.rows(rot), rc_formats::moby_light::rotation_rows(rot));
        }
        assert!(cache.hits > 0);
        for i in 0..1024 {
            let rot = [i as f32 * 0.03125, (i % 19) as f32 * 0.125, -0.375];
            assert_eq!(cache.rows(rot), rc_formats::moby_light::rotation_rows(rot));
        }
        for rot in rotations {
            assert_eq!(cache.rows(rot), rc_formats::moby_light::rotation_rows(rot));
        }
        assert!(cache.misses >= 1024);
    }

    /// `InitLevelRenderGlobals`' ground snap on Oltanis: Qwark at the PDA stand (851, `is_rooted` 1, offset 0, placed at
    /// z 74) stands on the floor under him (72.609); a record without the flag keeps its z.
    #[test]
    fn rooted_records_stand_on_the_ground() {
        let (Some(core), Some(g)) = (rc_formats::test_data::core(14), rc_formats::test_data::gameplay(14)) else { eprintln!("skipped: no extracted/"); return };
        let mesh = rc_formats::collision::parse_collision(&core.core, &core.data).unwrap();
        let mut inst = rc_formats::gameplay::parse_moby_instances(&g).unwrap();
        let before = inst.clone();
        let moved = super::root_instances(&mut inst, &mesh);
        let rooted = inst.iter().filter(|i| i.is_rooted != 0).count();
        eprintln!("Oltanis: {moved} of {rooted} rooted records moved (the others have no ground under them and keep their z)");
        assert!(0 < moved && moved <= rooted);
        let q = inst.iter().find(|i| i.o_class == 851).unwrap();
        assert!((q.position[2] - 72.609).abs() < 0.01, "Qwark on the floor: {}", q.position[2]);
        for (a, b) in inst.iter().zip(&before).filter(|(a, _)| a.is_rooted == 0) { assert_eq!(a.position, b.position); }
    }
}
