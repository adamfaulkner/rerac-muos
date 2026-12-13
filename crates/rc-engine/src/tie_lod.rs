//! Tie LOD as the game does it: `TieProc` (boot 0x235be8, level01 0x2a9a90) replayed on the CPU every
//! frame for every tie instance, and the per-instance VU1 quadword 4 it uploads (the fat-vertex morph
//! factor and the colour weights of programs 13507 / 224979). Spec: docs/formats/tie_rac1.md §3.5; the
//! shader side is in `assets/shaders/tie.wgsl`, the meshes and material in `tie_render.rs`.
//!
//! Per instance and frame (`update_tie_lods`) two `vec4<u32>` go into a storage buffer every tie
//! material binds (index = instance index = `MeshTag`). The occlusion test (tie +0x18/+0x19 against the
//! frame mask, crate::occlusion) comes first; an occluded instance gets the culled record:
//! x = LOD (0..2, [`LOD_CULLED`] = not drawn) | F << 8 (the GS fog value `TieProc` puts in qw 5.w),
//! y = k (f32 bits), z = qw4.w = 256·k, w = qw4.z = 256 − 256·k (the VU colour weights, f32 bits); the
//! second word is the wind shear (x, y = sx, sy, f32 bits; 0 without sway). The vertex shader drops the
//! vertices of the other LODs, draws fat vertices at `position + k·delta` and blends their colour with the
//! VU's float arithmetic (`vu_fat_color`); a swaying instance also shears the morphed position by its
//! `(sx, sy)` exactly like `ShrubProc` does for shrubs (`rc_formats::tie::wind_sway`).
//!
//! **CPU culling.** An instance `TieProc` does not draw (occluded or culled) also gets `Visibility::Hidden` on
//! its part entities, written only when its state changes, so Bevy does not queue it and the GPU does not
//! run its vertices (all three LODs) just to drop them. The vertex shader's `LOD_CULLED` test stays as the
//! backstop; the per-instance rules are unchanged. The written state takes effect the same frame (the system
//! runs before `VisibilitySystems::VisibilityPropagate`).
//!
//! Environment: `RC_TIE_LOD=0` forces every drawn instance to LOD 0 with k = 0 (culling unchanged);
//! `RC_TIE_LOD_TINT=1` tints LOD 1 red and LOD 2 blue; `RC_TIE_CPU_CULL=0` leaves culled instances visible
//! to Bevy (the vertex shader alone drops them, as before).

use crate::game_camera::{self, LevelFog, NEAR, UNITS};
use bevy::asset::RenderAssetUsages;
use bevy::prelude::*;
use crate::render_data::ShaderBuffer;
use rc_formats::occlusion::OcclBits;
use rc_formats::tfrag_light::ps2;

/// LOD code of an instance `TieProc` does not draw this frame.
pub const LOD_CULLED: u32 = 3;
/// 256.0: the colour-weight scale (`lui at, 0x4380`).
const F256: u32 = 0x4380_0000;
/// Two 16-bit LOD/fog records per word fit 8192 instances in 16 KiB.
#[cfg(feature = "vertex-data-textures")]
pub const FIXED_LOD_BANK_CAPACITY: usize = 8192;

/// What `TieProc` decides for one drawn instance: the packet list (`lod`) and VU1 qw4 = (k, −, z, w).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct TieLodPick {
    pub lod: u32,
    /// Morph factor (qw4.x): fat vertices are drawn at `position + k·delta`.
    pub k: f32,
    /// qw4.w = 256·k: weight of the fat vertex's averaged second/third colour.
    pub w: f32,
    /// qw4.z = 256 − 256·k (VU adder: w + z lies in [256, 256 + 2^-16)): weight of its first colour.
    pub z: f32,
}

impl TieLodPick {
    /// The static paths store qw4 = (0, 0, 256.0, 0) (`por at, zero, zero; lui at, 0x4380; prot3w at, at`).
    fn fixed(lod: u32) -> Self { TieLodPick { lod, k: 0.0, w: 0.0, z: 256.0 } }
    /// The morph paths: `vdiv Q`, qw4 = (Q, 0, 256 − 256·Q, 256·Q) (`vmulq.w`, `vaddq.x`, `vsubw.z`, VU0 FMAC).
    fn morph(lod: u32, num: u32, den: u32) -> Self {
        let q = ps2::div(num, den);
        let w = ps2::mul(F256, q);
        let z = ps2::sub(F256, w);
        TieLodPick { lod, k: f32::from_bits(q), w: f32::from_bits(w), z: f32::from_bits(z) }
    }
}

/// `TieProc` pass 2 (boot 0x236288..0x2364c8) for an instance at view depth `depth` (= max(0, z) of its
/// bounding-sphere centre, world units) and the class `near/mid/far_dist` (header 0x10, `lqc2 vf16`):
/// `vf2 = dists − depth`, then by sign bit
/// * near − depth ≥ 0: LOD 0, k = 0;
/// * far − depth < 0: LOD 2, k = 0;
/// * mid − depth ≥ 0: LOD 0, k = (depth − near) / (mid − near);
/// * otherwise: LOD 1, k = (depth − mid) / (far − mid).
pub fn tie_lod(depth: f32, dists: [f32; 3]) -> TieLodPick {
    let [near, mid, far] = dists.map(f32::to_bits);
    let d = depth.to_bits();
    let (dn, dm, df) = (ps2::sub(near, d), ps2::sub(mid, d), ps2::sub(far, d));
    let neg = |x: u32| x & ps2::SIGN != 0;
    if !neg(dn) { return TieLodPick::fixed(0); }
    if neg(df) { return TieLodPick::fixed(2); }
    if !neg(dm) { return TieLodPick::morph(0, ps2::sub(0, dn), ps2::sub(mid, near)); }
    TieLodPick::morph(1, ps2::sub(0, dm), ps2::sub(far, mid))
}

/// `TieProc` pass 1 (boot 0x235f1c..0x236040) on the camera-space bounding sphere `p` (x = right,
/// y = down, z = forward, world units) with radius `r` and draw distance `dist` (instance distance,
/// already `pminw`ed with the 720.0 cap): `None` when culled, else the depth pass 2 uses, max(0, z)
/// (`vmax.z vf1, vf0, vf2` then `vmr32.xy`).
/// * `dist` = 0 (`beq v0, zero`), `(dist − r) − (z − r) < 0` (beyond the draw distance) or
///   `n/1024 − (z + r) ≥ 0` (wholly in front of the near plane): culled;
/// * wholly outside a side plane, `tan·z − (|x| − r·kf) < 0` (x and y; vf20 = 0x18cdb0, vf22 = 0x18cee0,
///   as for tfrags): culled.
///
/// The occlusion bits (+0x18/+0x19 against the mask copy at 0x70003000, level01 0x2a9dd8..0x2a9e2c) are
/// tested before this, in `update_tie_lods`. Not modelled: the guard-band box test that sends an instance
/// to the clipping program 224979 (same LOD and qw4, the GPU clips instead).
pub fn tie_cull(p: Vec3, r: f32, dist: f32, tans: (f32, f32)) -> Option<f32> {
    if dist.to_bits() == 0 { return None; }
    if (dist - r) - (p.z - r) < 0.0 || NEAR / UNITS - (p.z + r) >= 0.0 { return None; }
    let (tx, ty) = tans;
    let (kx, ky) = ((1.0 + tx * tx).sqrt(), (1.0 + ty * ty).sqrt());
    if tx * p.z - (p.x.abs() - r * kx) < 0.0 || ty * p.z - (p.y.abs() - r * ky) < 0.0 { return None; }
    Some(p.z.max(0.0))
}

/// The per-instance GS fog value: `vadda.y ACC, vf18, vf0; vmaddx.y vf4, vf1, vf18` =
/// `cf24 + depth·cf20`, `vminibcz` with In, `vmaxy.w` with If (vf18 = view context 0x18cf20 =
/// (cf20, cf24, In, If), `UpdateViewContext`), then `ftoi4` into XYZF2 (truncated).
pub fn fog_value(depth: f32, fog: &LevelFog) -> u32 {
    let [dn, df, i_n, i_f] = [fog.near_dist, fog.far_dist, fog.near_intensity, fog.far_intensity].map(f32::to_bits);
    let range = ps2::sub(df, dn);
    let cf20 = ps2::div(ps2::sub(i_f, i_n), ps2::mul(range, 0x3a80_0000));
    let cf24 = ps2::sub(i_n, ps2::mul(ps2::mul(dn, 0x3a80_0000), cf20));
    let f = ps2::max(ps2::min(ps2::add(cf24, ps2::mul(depth.to_bits(), cf20)), i_n), i_f);
    f32::from_bits(f).clamp(0.0, 255.0) as u32
}

/// One colour lane of a fat vertex exactly as VU1 computes it (program 13507 L25..L39, lines 564–700;
/// 224979 lines 588–670): the palette lanes are `0x4b000000 + byte` (V4_8 USN with STMOD 1, STROW
/// 2^23, boot 0x1de8e0), `mulay/maddy` (× 0.5, `addi.y vf27, vf00, I`) averages the second and third
/// slots, `mulaw / maddz` weights `avg·w + c0·z`, every step truncated; the GS takes the low byte
/// (PACKED RGBAQ). `w`, `z` are the qw4 bits of [`TieLodPick`]. The shader's `vu_fat_lane` is this
/// with [`vu_mul`] / [`vu_add`].
#[cfg_attr(not(test), allow(dead_code))] // CPU reference for tie.wgsl, exercised by the tests
pub fn vu_fat_color(c0: u8, c1: u8, c2: u8, w: u32, z: u32) -> u8 {
    let pal = |c: u8| 0x4b00_0000 | c as u32;
    let avg = vu_add(vu_mul(pal(c1), 0x3f00_0000), vu_mul(pal(c2), 0x3f00_0000));
    vu_add(vu_mul(avg, w), vu_mul(pal(c0), z)) as u8
}

/// `ps2::mul` for non-negative operands in 32-bit integer arithmetic (the WGSL `vu_mul`, line for line).
#[cfg_attr(not(test), allow(dead_code))] // CPU reference for tie.wgsl, exercised by the tests
pub fn vu_mul(a: u32, b: u32) -> u32 {
    let (ea, eb) = (((a >> 23) & 0xff) as i32, ((b >> 23) & 0xff) as i32);
    if ea == 0 || eb == 0 { return 0; }
    let (ma, mb) = ((a & 0x7f_ffff) | 0x80_0000, (b & 0x7f_ffff) | 0x80_0000);
    let (ah, al, bh, bl) = (ma >> 12, ma & 0xfff, mb >> 12, mb & 0xfff);
    let mid = ah * bl + al * bh;
    let low = ((mid & 0xfff) << 12) + al * bl;
    let top = ah * bh + (mid >> 12) + (low >> 24); // floor(ma·mb / 2^24)
    let (m, e) = if top >= 0x80_0000 { (top, ea + eb - 126) } else { ((top << 1) | ((low >> 23) & 1), ea + eb - 127) };
    if e < 1 { return 0; }
    if e > 255 { return 0x7fff_ffff; }
    ((e as u32) << 23) | (m & 0x7f_ffff)
}

/// `ps2::add` for non-negative operands (the WGSL `vu_add`).
#[cfg_attr(not(test), allow(dead_code))] // CPU reference for tie.wgsl, exercised by the tests
pub fn vu_add(a: u32, b: u32) -> u32 {
    let (ea, eb) = ((a >> 23) as i32, (b >> 23) as i32);
    if ea == 0 { return b; }
    if eb == 0 { return a; }
    let (hi, lo, eh, el) = if ea >= eb { (a, b, ea, eb) } else { (b, a, eb, ea) };
    let d = (eh - el) as u32;
    if d >= 25 { return hi; }
    let s = ((hi & 0x7f_ffff) | 0x80_0000) + (((lo & 0x7f_ffff) | 0x80_0000) >> d);
    if s >= 0x100_0000 { return (((eh + 1) as u32) << 23) | ((s >> 1) & 0x7f_ffff); }
    ((eh as u32) << 23) | (s & 0x7f_ffff)
}

/// Per-instance inputs of the replay.
#[derive(Clone, Copy, Debug)]
pub struct TieLodInput {
    /// World bounding-sphere centre (game coordinates) and radius (`tie_light::instance_centre`).
    pub sphere: [f32; 4],
    /// Draw distance after the 720.0 cap; 0 = never drawn (also used for instances without a class).
    pub dist: f32,
    /// Class `near/mid/far_dist`.
    pub dists: [f32; 3],
    /// Wind sway: `(mode, origin)` with `mode = (flags_24 & 6) >> 1` and the origin in game coordinates, for
    /// instances of a class `TieProc` sways (`flags_24 & 9 == 0`, mode ≠ 0).
    pub sway: Option<(u16, [f32; 3])>,
}

/// The buffer `update_tie_lods` writes and what it needs.
#[derive(Resource)]
pub struct TieLodState {
    #[cfg(feature = "vertex-data-textures")]
    decision_cache: crate::world_lod_cache::DecisionCache,
    #[cfg(feature = "vertex-data-textures")]
    cached_hist: [usize; 6],
    pub buffer: Handle<ShaderBuffer>,
    #[cfg(feature = "vertex-data-textures")]
    pub fixed_lod_bank: Handle<ShaderBuffer>,
    #[cfg(feature = "vertex-data-textures")]
    fixed_lod_bank_enabled: bool,
    #[cfg(feature = "vertex-data-textures")]
    guarded_motion: bool,
    #[cfg(feature = "vertex-data-textures")]
    guarded_last_mode: Option<bool>,
    #[cfg(feature = "vertex-data-textures")]
    fixed_lod_bytes: Vec<u8>,
    inputs: Vec<TieLodInput>,
    /// Per instance (gameplay order): the load-time occlusion word, runtime tie +0x18.
    occl: Vec<OcclBits>,
    /// The fog `fog_value` uses; `crate::fog_state` keeps it equal to the frame's `GameFog`.
    pub(crate) fog: LevelFog,
    force_lod0: bool,
    last_hist: [usize; 6],
    /// Per instance: its part entities (none for instances that are never drawn).
    entities: Vec<Vec<Entity>>,
    /// Per instance: whether its entities are currently shown (`Visibility::Inherited`).
    shown: Vec<bool>,
    min_lods: Vec<u32>,
    drawn_lods: Vec<u32>,
    draw_revision: u64,
    batches: Vec<(Vec<usize>, Vec<Entity>, bool)>,
    /// `RC_TIE_CPU_CULL` (default on).
    cpu_cull: bool,
    /// Wind sway on (`RC_SWAY`, the shrub switch; default on).
    sway: bool,
    /// What follows the per-instance words in the buffer: one `vec4<u32>` per instance whose x is its point-light
    /// nibble list, then the point-light bank (16 `vec4`; crate::world_lights; tie.wgsl reads both).
    tail: Vec<u8>,
}

impl TieLodState {
    pub fn new(mut inputs: Vec<TieLodInput>, occl: Vec<OcclBits>, fog: LevelFog, buffers: &mut Assets<ShaderBuffer>, level: u32) -> Self {
        assert_eq!(inputs.len(), occl.len(), "one occlusion word per tie instance");
        if let Some(cap) = tie_quality_cap(level) {
            let selective = selective_prop_cap_enabled(level, cap,
                std::env::var("RC_KALEBO_SELECTIVE_PROP_CAP").as_deref() == Ok("1"));
            let mut changed = false;
            for input in &mut inputs {
                cap_tie_distance(input, cap);
                if selective { changed |= cap_small_tie_distance(input, cap); }
            }
            if changed { println!("experimental: selectively shortened Kalebo prop distances"); }
        }
        #[cfg(feature = "vertex-data-textures")]
        let guarded_motion = guarded_hold_policy(level, std::env::var("RC_TIE_GUARDED_HOLD").ok().as_deref(),
            std::env::var("RC_TIE_MAX_DISTANCE").as_deref() == Ok("planet-performance"))
            && std::env::var("RC_CACHE_WORLD_LODS").as_deref() == Ok("1")
            && inputs.iter().all(|i| i.sphere.iter().all(|v| v.is_finite() && v.abs() <= 1_000_000.0)
                && i.sphere[3] >= 0.0 && i.dist.is_finite() && i.dist >= 0.0);
        let init: Vec<u32> = inputs.iter().flat_map(|_| [LOD_CULLED, 0, 0, 0, 0, 0, 0, 0]).collect();
        // After the instance words: every nibble list empty (0xffff), an empty bank (crate::world_lights).
        let mut tail = vec![0u8; inputs.len() * 16 + crate::world_lights::BANK_BYTES];
        for i in 0..inputs.len() { tail[i * 16..i * 16 + 4].copy_from_slice(&0xffffu32.to_le_bytes()); }
        let mut data = u32_bytes(&init);
        data.extend_from_slice(&tail);
        // MAIN_WORLD too: rewritten every frame at the same size (see tfrag_lod).
        let buffer = buffers.add(ShaderBuffer::new(&data, RenderAssetUsages::default()));
        #[cfg(feature = "vertex-data-textures")]
        let (fixed_lod_bank, fixed_lod_bytes) = {
            let bytes = vec![0u8; FIXED_LOD_BANK_CAPACITY * 2];
            let mut bank = ShaderBuffer::new(&bytes, RenderAssetUsages::default());
            bank.buffer_description.usage = bevy::render::render_resource::BufferUsages::UNIFORM
                | bevy::render::render_resource::BufferUsages::COPY_DST;
            (buffers.add(bank), bytes)
        };
        let force_lod0 = std::env::var("RC_TIE_LOD").is_ok_and(|v| v.trim() == "0");
        let cpu_cull = !std::env::var("RC_TIE_CPU_CULL").is_ok_and(|v| v.trim() == "0");
        let n = inputs.len();
        TieLodState {
            #[cfg(feature = "vertex-data-textures")]
            decision_cache: crate::world_lod_cache::DecisionCache::new("tie"),
            #[cfg(feature = "vertex-data-textures")]
            cached_hist: [0; 6],
            buffer,
            #[cfg(feature = "vertex-data-textures")]
            fixed_lod_bank,
            #[cfg(feature = "vertex-data-textures")]
            fixed_lod_bank_enabled: false,
            #[cfg(feature = "vertex-data-textures")]
            guarded_motion,
            #[cfg(feature = "vertex-data-textures")]
            guarded_last_mode: None,
            #[cfg(feature = "vertex-data-textures")]
            fixed_lod_bytes,
            inputs, occl, fog, force_lod0, last_hist: [usize::MAX; 6], entities: vec![Vec::new(); n], shown: vec![true; n], min_lods: vec![0; n], drawn_lods: vec![LOD_CULLED; n], draw_revision: 0, batches: Vec::new(), cpu_cull, sway: sway_enabled(), tail }
    }

    /// crate::world_lights: the ties' nibble lists and the bank bytes, into the buffer after the instance words.
    pub fn set_point_lights(&mut self, lists: &[u16], bank: &[u8], buffers: &mut Assets<ShaderBuffer>) {
        let n = self.inputs.len();
        for (i, &l) in lists.iter().take(n).enumerate() { self.tail[i * 16..i * 16 + 4].copy_from_slice(&(l as u32).to_le_bytes()); }
        self.tail[n * 16..n * 16 + bank.len()].copy_from_slice(bank);
        // Only a changed tail marks the buffer (crate::asset_write: every get_mut is an upload).
        let same = buffers.get(&self.buffer).and_then(|b| b.data.as_deref()).is_some_and(|d| d.len() >= self.tail.len() && d[d.len() - self.tail.len()..] == self.tail[..]);
        if same { return; }
        if let Some(mut buf) = buffers.get_mut(&self.buffer) {
            if let Some(d) = buf.data.as_mut() {
                let at = d.len() - self.tail.len();
                d[at..].copy_from_slice(&self.tail);
            }
        }
    }

    /// Instance `ii`'s part entities (spawned visible).
    pub fn set_entities(&mut self, ii: usize, entities: Vec<Entity>) {
        #[cfg(feature = "vertex-data-textures")]
        self.decision_cache.invalidate();
        if let Some(e) = self.entities.get_mut(ii) { *e = entities; }
    }

    #[cfg(feature = "vertex-data-textures")]
    pub fn set_baked_min_lod(&mut self, instance: usize, lod: u32) {
        if self.min_lods[instance] != lod { self.decision_cache.invalidate(); }
        self.min_lods[instance] = lod;
    }

    #[cfg(all(target_os = "linux", feature = "vertex-data-textures"))]
    pub fn expand_for_prop_simplifier(&mut self, instance: usize) {
        let radius = &mut self.inputs[instance].sphere[3];
        if radius.is_finite() && *radius >= 0.0 { *radius = (*radius + 0.501).next_up(); }
        self.decision_cache.invalidate();
    }

    #[cfg(feature = "vertex-data-textures")]
    pub fn drawn_lod(&self, instance: usize) -> u32 { self.drawn_lods[instance] }

    #[cfg(feature = "vertex-data-textures")]
    pub fn enable_fixed_lod_bank(&mut self) {
        assert!(self.inputs.len() <= FIXED_LOD_BANK_CAPACITY);
        self.fixed_lod_bank_enabled = true;
        // Fixed baked props deliberately freeze decorative wind with their
        // pretransformed geometry. Keep the compact no-texture-fetch path.
        self.sway = false;
        self.decision_cache.invalidate();
    }

    #[cfg(feature = "vertex-data-textures")]
    pub fn draw_revision(&self) -> u64 { self.draw_revision }

    #[cfg(feature = "vertex-data-textures")]
    pub fn add_baked_batch(&mut self, instances: Vec<usize>, entities: Vec<Entity>) {
        self.decision_cache.invalidate();
        self.batches.push((instances, entities, true));
    }
}

/// `RC_TIE_LOD_TINT=1`.
pub fn tint_enabled() -> bool { std::env::var("RC_TIE_LOD_TINT").is_ok_and(|v| v.trim() == "1") }

/// Apply the launch-fixed quality cap once to the existing per-instance draw
/// distance. A two-ULP outward margin keeps boundary spheres visible.
fn cap_tie_distance(input: &mut TieLodInput, cap: f32) {
    let radius = input.sphere[3];
    if !radius.is_finite() || radius < 0.0 || !input.dist.is_finite() || input.dist <= 0.0 { return; }
    let limit = (cap + radius).next_up().next_up();
    if limit.is_finite() && input.dist > limit { input.dist = limit; }
}

fn selective_prop_cap_enabled(level: u32, base: f32, enabled: bool) -> bool {
    enabled && level == 16 && base == 200.0
}

fn guarded_hold_policy(level: u32, option: Option<&str>, preset: bool) -> bool {
    matches!(level, 9 | 12 | 15 | 16) && match option {
        Some(value) => value == "1",
        None => preset && matches!(level, 15 | 16),
    }
}

/// Experimental angular-size cap: keep large structures at the base distance.
fn cap_small_tie_distance(input: &mut TieLodInput, base: f32) -> bool {
    let radius = input.sphere[3];
    if !radius.is_finite() || radius <= 0.0 || !base.is_finite() || base < 120.0 { return false; }
    let before = input.dist.to_bits();
    cap_tie_distance(input, (radius * 65.5).clamp(120.0, base));
    before != input.dist.to_bits()
}

#[derive(Clone, Copy, Debug, PartialEq)]
enum TieQualityCap { Disabled, Fixed(f32), PlanetPerformance }

impl TieQualityCap {
    fn parse(value: Option<&str>) -> Self {
        if value == Some("planet-performance") { return Self::PlanetPerformance; }
        value.and_then(|s| s.parse::<f32>().ok()).filter(|cap| cap.is_finite() && *cap > 0.0)
            .map_or(Self::Disabled, Self::Fixed)
    }

    fn for_level(self, game: crate::disc_source::Game, level: u32) -> Option<f32> {
        match self {
            Self::Disabled => None,
            Self::Fixed(cap) => Some(cap),
            Self::PlanetPerformance => match level {
                // Keep the authored draw distances on Rilgar. A short cap
                // drops large sections of the skyline when turning at the ship.
                5 if game == crate::disc_source::Game::Rac2 => Some(100.0),
                4 | 7 | 11 | 18 => Some(120.0),
                12 | 13 | 16 => Some(200.0),
                _ => None,
            },
        }
    }
}

fn tie_quality_cap(level: u32) -> Option<f32> {
    // The requested policy is launch-fixed, but its result belongs to the
    // current level; never cache the first planet's resolved distance.
    static POLICY: std::sync::OnceLock<TieQualityCap> = std::sync::OnceLock::new();
    let policy = *POLICY.get_or_init(|| TieQualityCap::parse(std::env::var("RC_TIE_MAX_DISTANCE").ok().as_deref()));
    let cap = policy.for_level(crate::disc_source::current(), level);
    if let Some(cap) = cap {
        println!("experimental: distant static props capped at {cap} units (level {level}, policy {policy:?})");
    } else if policy == TieQualityCap::PlanetPerformance {
        println!("experimental: distant static props uncapped (level {level}, policy PlanetPerformance)");
    }
    cap
}

/// One instance's record: (LOD | F << 8, k, w, z). `scale`: the Detail distance option on the class LOD distances
/// (crate::graphics; 1 = the game's, the draw distance is never scaled).
fn record(inp: &TieLodInput, eye: Vec3, rows: [Vec3; 3], fog: &LevelFog, force_lod0: bool, tans: (f32, f32), scale: f32, guarded: bool) -> ([u32; 4], usize) {
    let [x, y, z, r] = inp.sphere;
    let d = Vec3::new(x, y, z) - eye;
    let p = Vec3::new(rows[0].dot(d), rows[1].dot(d), rows[2].dot(d));
    // The cap 0x160fe0 (720, already in `inp.dist`): 144 in the Visibomb's view (crate::visibomb_view::SHORT_FAR).
    let dist = if crate::visibomb_view::SHORT_FAR.load(std::sync::atomic::Ordering::Relaxed) { inp.dist.min(crate::visibomb_view::SHORT_TIE_CAP) } else { inp.dist };
    let result = if guarded && dist != 0.0 {
        let margin = d.length() * 0.051 + 0.251;
        tie_cull(p, r + margin, dist + margin, tans)
    } else { tie_cull(p, r, dist, tans) };
    let Some(depth) = result else { return ([LOD_CULLED, 0, 0, 0], 0) };
    let dists = if scale == 1.0 { inp.dists } else { inp.dists.map(|d| d * scale) };
    let pick = if force_lod0 { TieLodPick::fixed(0) } else { tie_lod(depth, dists) };
    let bin = match (pick.lod, pick.w != 0.0) { (0, false) => 1, (0, true) => 2, (1, _) => 3, _ => 4 };
    ([pick.lod | fog_value(depth, fog) << 8, pick.k.to_bits(), pick.w.to_bits(), pick.z.to_bits()], bin)
}

/// `RC_SWAY` (default on; the shrub renderer reads the same switch).
fn sway_enabled() -> bool { !std::env::var("RC_SWAY").is_ok_and(|v| v.trim() == "0") }

/// Low bits of the EE address of a tie's 0x40-byte matrix block (`TieProc`: `(block >> 9) & 0x1ff`). Only
/// bits 9..17 reach the sway phase; the heap base is run-time state, taken as 0 (as in `shrub_render`).
const SWAY_BLOCK_BASE: u32 = 0;

pub fn update_tie_lods(
    state: Option<ResMut<TieLodState>>,
    occl: Option<ResMut<crate::occlusion::OcclusionFrame>>,
    mut buffers: ResMut<Assets<ShaderBuffer>>,
    cams: Query<(&Transform, Option<&Projection>), With<Camera3d>>,
    (time, fixed, gfx): (Res<Time>, Res<Time<Fixed>>, Res<crate::graphics::GraphicsSettings>),
    mut last_print: Local<f32>,
    mut vis: Query<&mut Visibility>,
) {
    let _system_time = crate::performance::system_scope("tie_lod.update_tie_lods");
    let scale = gfx.detail.lod_scale();
    let (Some(mut state), Some((cam, proj))) = (state, cams.iter().next()) else { return };
    let tans = game_camera::projection_tans(proj);
    let (eye, [fwd, left, up]) = (game_camera::game_eye(cam), game_camera::game_rows(cam));
    let rows = [-left, -up, fwd];
    let tick = (fixed.elapsed().as_nanos() / fixed.timestep().as_nanos().max(1)) as u32;
    let mask = occl.as_ref().map(|o| o.mask);
    #[cfg(feature = "vertex-data-textures")]
    let cache_inputs = crate::world_lod_cache::Inputs::new(state.buffer.id(), eye, rows,
        [tans.0, tans.1, game_camera::projection_far(proj), scale],
        [state.fog.near_dist, state.fog.far_dist, state.fog.near_intensity, state.fog.far_intensity], mask,
        crate::visibomb_view::SHORT_FAR.load(std::sync::atomic::Ordering::Relaxed));
    #[cfg(feature = "vertex-data-textures")]
    let guarded = state.guarded_motion && state.fixed_lod_bank_enabled && !cache_inputs.short_far()
        && eye.is_finite() && eye.abs().max_element() <= 1_000_000.0
        && rows.iter().all(|row| row.is_finite())
        && tans.0.is_finite() && tans.0 > 0.0 && tans.1.is_finite() && tans.1 > 0.0
        && game_camera::projection_far(proj).is_finite() && scale.is_finite();
    #[cfg(feature = "vertex-data-textures")]
    if state.guarded_last_mode != Some(guarded) {
        state.decision_cache.invalidate();
        state.guarded_last_mode = Some(guarded);
    }
    #[cfg(feature = "vertex-data-textures")]
    if let Some(counts) = if state.sway && state.inputs.iter().any(|input| input.sway.is_some()) { None }
        else { state.decision_cache.lookup_with_guarded_tie(cache_inputs, guarded) } {
        if let Some(mut o) = occl { o.ties = counts; }
        let hist = state.cached_hist;
        report_histogram(&mut state, hist, time.elapsed_secs(), &mut last_print);
        return;
    }
    // hist: occluded, culled, LOD0, LOD0 morphing, LOD1, LOD2.
    let mut hist = [0usize; 6];
    let mut words = Vec::with_capacity(state.inputs.len() * 8);
    for (ii, (inp, bits)) in state.inputs.iter().zip(&state.occl).enumerate() {
        // TieProc: `mask[+0x19] & +0x18 == 0 → next`, before the draw-distance and sphere tests.
        if mask.as_ref().is_some_and(|m| !bits.visible(m)) {
            hist[0] += 1;
            words.extend_from_slice(&[LOD_CULLED, 0, 0, 0, 0, 0, 0, 0]);
            continue;
        }
        #[cfg(not(feature = "vertex-data-textures"))]
        let guarded = false;
        let (mut rec, mut bin) = record(inp, eye, rows, &state.fog, state.force_lod0, tans, scale, guarded);
        let minimum = state.min_lods[ii];
        if rec[0] & 0xff < minimum {
            rec = [(rec[0] & !0xff) | minimum, 0, 0, F256];
            bin = if minimum == 1 { 3 } else { 4 };
        }
        hist[bin + 1] += 1;
        words.extend_from_slice(&rec);
        // `TieProc`'s sway block: the same shear as `ShrubProc`'s, phased by the matrix block's 512-byte page.
        let sway = match inp.sway {
            Some((mode, origin)) if state.sway => {
                let block = SWAY_BLOCK_BASE.wrapping_add((ii as u32).wrapping_mul(0x40));
                let rel = [origin[0] - eye.x, origin[1] - eye.y, origin[2] - eye.z];
                match rc_formats::tie::wind_sway(mode, block, tick, rel) {
                    Some([sx, sy]) => [sx.to_bits(), sy.to_bits(), 0, 0],
                    None => [0; 4],
                }
            }
            _ => [0; 4],
        };
        words.extend_from_slice(&sway);
    }
    let mut draw_changed = false;
    for (lod, record) in state.drawn_lods.iter_mut().zip(words.as_chunks::<8>().0) {
        let next = record[0] & 0xff;
        draw_changed |= *lod != next;
        *lod = next;
    }
    if draw_changed { state.draw_revision = state.draw_revision.wrapping_add(1); }
    // Show / hide the instances whose drawn state changed (x & 0xff is the LOD, LOD_CULLED = not drawn).
    if state.cpu_cull {
        let st = &mut *state;
        for (ii, rec) in words.as_chunks::<8>().0.iter().enumerate() {
            let drawn = rec[0] & 0xff != LOD_CULLED;
            if drawn == st.shown[ii] || st.entities[ii].is_empty() { continue; }
            st.shown[ii] = drawn;
            let want = if drawn { Visibility::Inherited } else { Visibility::Hidden };
            for &e in &st.entities[ii] {
                if let Ok(mut v) = vis.get_mut(e) { *v = want; }
            }
        }
        for (instances, entities, shown) in &mut st.batches {
            let drawn = instances.iter().any(|&instance| words[instance * 8] & 0xff != LOD_CULLED);
            if drawn == *shown { continue; }
            *shown = drawn;
            let want = if drawn { Visibility::Inherited } else { Visibility::Hidden };
            for &entity in entities.iter() {
                if let Ok(mut visibility) = vis.get_mut(entity) { *visibility = want; }
            }
        }
    }
    let counts = crate::occlusion::CullCounts { occluded: hist[0], culled: hist[1], drawn: hist[2..].iter().sum() };
    if let Some(mut o) = occl { o.ties = counts; }
    #[cfg(feature = "vertex-data-textures")]
    if state.fixed_lod_bank_enabled {
        pack_fixed_lods(&mut state.fixed_lod_bytes, &words);
        crate::asset_write::set_buffer(&mut buffers, &state.fixed_lod_bank, &state.fixed_lod_bytes);
    }
    let mut d = u32_bytes(&words);
    d.extend_from_slice(&state.tail);
    crate::asset_write::set_buffer(&mut buffers, &state.buffer, &d);
    #[cfg(feature = "vertex-data-textures")]
    { state.cached_hist = hist; state.decision_cache.store(cache_inputs, counts); }
    report_histogram(&mut state, hist, time.elapsed_secs(), &mut last_print);
}

fn report_histogram(state: &mut TieLodState, hist: [usize; 6], now: f32, last_print: &mut f32) {
    if hist != state.last_hist && now - *last_print >= 1.0 {
        *last_print = now;
        state.last_hist = hist;
        println!(
            "tie LODs: occluded {}, culled {}, LOD0 {} + {} morphing, LOD1 {} (morphing), LOD2 {}",
            hist[0], hist[1], hist[2], hist[3], hist[4], hist[5]
        );
    }
}

fn u32_bytes(v: &[u32]) -> Vec<u8> { v.iter().flat_map(|x| x.to_le_bytes()).collect() }

/// Fixed baked props consume only the LOD byte and the fog byte in record x.
#[cfg(feature = "vertex-data-textures")]
fn pack_fixed_lods(bank: &mut [u8], words: &[u32]) {
    assert_eq!(bank.len(), FIXED_LOD_BANK_CAPACITY * 2);
    assert_eq!(words.len() % 8, 0);
    assert!(words.len() / 8 <= FIXED_LOD_BANK_CAPACITY);
    for (slot, record) in bank.chunks_exact_mut(2).zip(words.chunks_exact(8)) {
        debug_assert!(record[0] <= u16::MAX as u32, "fixed tie LOD/fog exceeds 16 bits");
        slot.copy_from_slice(&(record[0] as u16).to_le_bytes());
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn guarded_tie_bounds_cover_small_camera_motion() {
        let rotation = Quat::from_rotation_y(0.035);
        let rows = [rotation * Vec3::X, rotation * Vec3::Y, rotation * Vec3::Z];
        let eye = Vec3::new(0.20, 0.02, 0.0);
        let tans = (0.9, 0.7);
        for i in 0..20_000 {
            let fi = i as f32;
            let centre = Vec3::new((fi * 0.73).sin() * 240.0,
                (fi * 0.17).cos() * 180.0, (fi * 0.31).sin() * 250.0);
            let radius = 0.5 + (i % 20) as f32;
            let dist = 15.0 + (i % 186) as f32;
            let d = centre - eye;
            let new_p = Vec3::new(rows[0].dot(d), rows[1].dot(d), rows[2].dot(d));
            if tie_cull(new_p, radius, dist, tans).is_some() {
                let margin = centre.length() * 0.051 + 0.251;
                assert!(tie_cull(centre, radius + margin, dist + margin, tans).is_some(), "instance {i}");
            }
        }
    }

    #[test]
    fn planet_performance_cap_resolves_each_level_and_preserves_fixed_overrides() {
        use crate::disc_source::Game;
        let preset = TieQualityCap::parse(Some("planet-performance"));
        for level in [4, 7, 11, 18] { assert_eq!(preset.for_level(Game::Rac1, level), Some(120.0)); }
        for level in [12, 13, 16] { assert_eq!(preset.for_level(Game::Rac1, level), Some(200.0)); }
        for level in [0, 1, 5, 17, 255] { assert_eq!(preset.for_level(Game::Rac1, level), None); }
        assert_eq!(preset.for_level(Game::Rac2, 5), Some(100.0));
        for level in [5, 16, 18] { assert_eq!(TieQualityCap::parse(Some("150")).for_level(Game::Rac1, level), Some(150.0)); }
        for value in [None, Some(""), Some("0"), Some("-1"), Some("NaN"), Some("inf"), Some("invalid")] {
            assert_eq!(TieQualityCap::parse(value).for_level(Game::Rac1, 5), None);
        }
    }

    #[test]
    fn planet_guarded_hold_is_level_scoped_and_overrideable() {
        for level in [15, 16] { assert!(guarded_hold_policy(level, None, true)); }
        for level in [5, 9, 12] { assert!(!guarded_hold_policy(level, None, true)); }
        assert!(!guarded_hold_policy(15, Some("0"), true));
        assert!(guarded_hold_policy(9, Some("1"), true));
        assert!(!guarded_hold_policy(5, Some("1"), true));
        assert!(!guarded_hold_policy(15, None, false));
    }

    #[test]
    fn selective_prop_cap_keeps_large_and_invalid_bounds() {
        assert!(selective_prop_cap_enabled(16, 200.0, true));
        assert!(!selective_prop_cap_enabled(5, 200.0, true));
        assert!(!selective_prop_cap_enabled(16, 120.0, true));
        assert!(!selective_prop_cap_enabled(16, 200.0, false));
        let input = |r| TieLodInput { sphere: [0.0, 0.0, 0.0, r], dist: 720.0, dists: [0.0; 3], sway: None };
        let mut small = input(1.0);
        cap_tie_distance(&mut small, 200.0);
        assert!(cap_small_tie_distance(&mut small, 200.0));
        assert_eq!(small.dist.to_bits(), 121.0f32.next_up().next_up().to_bits());
        let mut large = input(4.0);
        cap_tie_distance(&mut large, 200.0);
        let original = large.dist.to_bits();
        assert!(!cap_small_tie_distance(&mut large, 200.0));
        assert_eq!(large.dist.to_bits(), original);
        for radius in [0.0, -1.0, f32::NAN, f32::INFINITY] {
            let mut exceptional = input(radius);
            let before = exceptional.dist.to_bits();
            assert!(!cap_small_tie_distance(&mut exceptional, 200.0));
            assert_eq!(exceptional.dist.to_bits(), before);
        }
    }

    #[test]
    fn distant_quality_cap_preserves_near_extents_and_exceptional_bounds() {
        let mut input = TieLodInput { sphere: [0.0, 0.0, 0.0, 10.0], dist: 720.0, dists: [0.0; 3], sway: None };
        cap_tie_distance(&mut input, 200.0);
        let visible = |depth| tie_cull(Vec3::new(0.0, 0.0, depth), 10.0, input.dist, (1.0, 1.0)).is_some();
        assert!(visible(205.0));
        assert!(visible(210.0));
        assert!(!visible(211.0));
        for radius in [f32::NAN, f32::INFINITY, -1.0] {
            let mut invalid = TieLodInput { sphere: [0.0, 0.0, 0.0, radius], dist: 720.0, dists: [0.0; 3], sway: None };
            cap_tie_distance(&mut invalid, 200.0);
            assert_eq!(invalid.dist, 720.0);
        }
        let mut short = TieLodInput { sphere: [0.0, 0.0, 0.0, 10.0], dist: 100.0, dists: [0.0; 3], sway: None };
        cap_tie_distance(&mut short, 200.0);
        assert_eq!(short.dist, 100.0, "never extend original draw distance");
    }

    #[cfg(feature = "vertex-data-textures")]
    #[test]
    fn cached_tie_updates_match_fresh_buffers_visibility_and_rebinding() {
        let make = |cached| {
            let mut app = App::new();
            app.add_plugins(MinimalPlugins).init_resource::<crate::graphics::GraphicsSettings>();
            let mut buffers = Assets::<ShaderBuffer>::default();
            let fwd = game_camera::game_rows(&Transform::default())[0];
            let inputs = [10.0, 30.0, 700.0].map(|d| TieLodInput {
                sphere: [fwd.x*d, fwd.y*d, fwd.z*d, 1.0], dist: 720.0, dists: [10.0, 20.0, 30.0], sway: None });
            let fog = LevelFog { color: [0; 3], near_dist: 0.0, far_dist: 500_000.0, near_intensity: 255.0, far_intensity: 0.0 };
            let mut state = TieLodState::new(inputs.to_vec(), vec![OcclBits::ALWAYS; 3], fog, &mut buffers, 0);
            state.enable_fixed_lod_bank();
            state.decision_cache.set_enabled(cached);
            let entities: Vec<_> = (0..3).map(|_| app.world_mut().spawn(Visibility::Inherited).id()).collect();
            for (i, &entity) in entities.iter().enumerate() { state.set_entities(i, vec![entity]); }
            app.world_mut().spawn((Camera3d::default(), Transform::default(), Projection::Perspective(PerspectiveProjection::default())));
            app.insert_resource(buffers).insert_resource(state).add_systems(Update, update_tie_lods);
            (app, entities)
        };
        let (mut cached, a) = make(true);
        let (mut fresh, b) = make(false);
        for frame in 0..96 {
            for app in [&mut cached, &mut fresh] {
                let world = app.world_mut();
                let mut state = world.remove_resource::<TieLodState>().unwrap();
                state.fog.near_intensity = 255.0 - ((frame / 12) % 2) as f32;
                if frame == 30 { state.set_baked_min_lod(0, 2); }
                if frame == 60 { state.set_baked_min_lod(0, 0); }
                let mut buffers = world.resource_mut::<Assets<ShaderBuffer>>();
                if frame % 15 == 0 {
                    let mut bank = [0u8; crate::world_lights::BANK_BYTES]; bank[0] = frame as u8;
                    state.set_point_lights(&[0xffff, frame as u16, 0xffff], &bank, &mut buffers);
                }
                if frame == 72 {
                    let len = buffers.get(&state.buffer).unwrap().data.as_ref().unwrap().len();
                    state.buffer = buffers.add(ShaderBuffer::new(&vec![0; len], RenderAssetUsages::default()));
                }
                world.insert_resource(state);
                world.resource_mut::<crate::graphics::GraphicsSettings>().detail = if frame / 24 % 2 == 0 { crate::graphics::Detail::Original } else { crate::graphics::Detail::Reduced };
                let mut query = world.query_filtered::<(&mut Transform, &mut Projection), With<Camera3d>>();
                for (mut transform, mut projection) in query.iter_mut(world) {
                    transform.translation.x = (frame / 8) as f32 * 0.25;
                    transform.rotation = Quat::from_rotation_y((frame / 16) as f32 * 0.05);
                    if let Projection::Perspective(p) = &mut *projection { p.fov = 1.0 + (frame / 20) as f32 * 0.03; }
                }
                app.update();
            }
            let x = cached.world().resource::<TieLodState>();
            let y = fresh.world().resource::<TieLodState>();
            assert_eq!(x.drawn_lods, y.drawn_lods, "frame{frame}");
            assert_eq!(x.draw_revision, y.draw_revision);
            assert_eq!(cached.world().resource::<Assets<ShaderBuffer>>().get(&x.buffer).unwrap().data,
                fresh.world().resource::<Assets<ShaderBuffer>>().get(&y.buffer).unwrap().data, "frame{frame}: all LOD/fog/light bytes");
            let xb = cached.world().resource::<Assets<ShaderBuffer>>();
            let yb = fresh.world().resource::<Assets<ShaderBuffer>>();
            let bank = xb.get(&x.fixed_lod_bank).unwrap().data.as_ref().unwrap();
            assert_eq!(Some(bank), yb.get(&y.fixed_lod_bank).unwrap().data.as_ref(), "frame{frame}: fixed LOD/fog bank");
            let records = xb.get(&x.buffer).unwrap().data.as_ref().unwrap();
            for ii in 0..3 {
                assert_eq!(&bank[ii * 2..ii * 2 + 2], &records[ii * 32..ii * 32 + 2], "frame{frame}: instance {ii}");
            }
            for (&a, &b) in a.iter().zip(&b) {
                assert_eq!(cached.world().get::<Visibility>(a), fresh.world().get::<Visibility>(b));
            }
        }
        assert!(cached.world().resource::<TieLodState>().decision_cache.window_hits() > 0);
        println!("tie LOD cache: fresh-exact bytes, revisions and visibility across camera/projection/detail/fog/minimum-LOD/light-tail/buffer changes");
    }

    #[cfg(feature = "vertex-data-textures")]
    #[test]
    fn fixed_lod_bank_packs_kerwan_and_capacity_boundaries() {
        let mut bank = vec![0u8; FIXED_LOD_BANK_CAPACITY * 2];
        let records: Vec<u32> = (0..FIXED_LOD_BANK_CAPACITY)
            .flat_map(|i| [((i as u32 & 255) << 8) | (i as u32 & 3), 0, 0, 0, 0, 0, 0, 0]).collect();
        pack_fixed_lods(&mut bank, &records);
        for i in [0, 1, 7, 8, 4095, 4096, 5104, 8191] {
            let packed = u32::from_le_bytes(bank[(i / 2) * 4..(i / 2) * 4 + 4].try_into().unwrap());
            let decoded = (packed >> ((i & 1) * 16)) & 0xffff;
            assert_eq!(decoded, records[i * 8], "instance {i}");
        }
        assert_eq!(bank.len(), 16 * 1024);
    }

    const D: [f32; 3] = [10.0, 20.0, 30.0];

    fn close(a: f32, b: f32) -> bool { (a - b).abs() < 1e-5 }

    #[test]
    fn lod_boundaries() {
        let p = |d: f32| tie_lod(d, D);
        assert_eq!(p(0.0), TieLodPick::fixed(0));
        assert_eq!(p(10.0), TieLodPick::fixed(0)); // near − depth = +0: not negative
        let a = p(12.5);
        assert!(a.lod == 0 && close(a.k, 0.25) && close(a.w, 64.0) && close(a.z, 192.0), "{a:?}");
        let b = p(20.0); // mid − depth = +0: still LOD 0, fully morphed
        assert!(b.lod == 0 && b.k == 1.0 && b.w == 256.0 && b.z == 0.0, "{b:?}");
        let c = p(20.5);
        assert!(c.lod == 1 && close(c.k, 0.05), "{c:?}");
        let e = p(30.0); // far − depth = +0: LOD 1 at k = 1, not LOD 2
        assert!(e.lod == 1 && e.k == 1.0, "{e:?}");
        assert_eq!(p(30.01), TieLodPick::fixed(2));
        assert_eq!(p(719.0), TieLodPick::fixed(2));
        // k stays in (0, 1] on the morph paths.
        for i in 1..4000 {
            let t = tie_lod(10.0 + i as f32 * 0.005, D);
            assert!(t.k > 0.0 && t.k <= 1.0 && t.w + t.z > 255.99 && t.w + t.z < 256.01, "{t:?}");
        }
        // 10/20/1024 classes (the other common Novalis set) morph LOD 1 over 20..1024.
        let f = tie_lod(522.0, [10.0, 20.0, 1024.0]);
        assert!(f.lod == 1 && close(f.k, 0.5), "{f:?}");
        // The tests run in the game's order: far < depth wins over depth <= mid.
        assert_eq!(tie_lod(15.0, [10.0, 20.0, 12.0]), TieLodPick::fixed(2));
    }

    #[test]
    fn culling() {
        assert_eq!(tie_cull(Vec3::new(0.0, 0.0, 50.0), 5.0, 720.0, crate::game_camera::default_tans()), Some(50.0));
        assert_eq!(tie_cull(Vec3::new(0.0, 0.0, 50.0), 5.0, 0.0, crate::game_camera::default_tans()), None);
        assert_eq!(tie_cull(Vec3::new(0.0, 0.0, 50.0), 5.0, 49.0, crate::game_camera::default_tans()), None); // centre beyond the draw distance
        assert_eq!(tie_cull(Vec3::new(0.0, 0.0, 50.0), 5.0, 50.0, crate::game_camera::default_tans()), Some(50.0));
        assert_eq!(tie_cull(Vec3::new(0.0, 0.0, -10.0), 5.0, 720.0, crate::game_camera::default_tans()), None); // behind
        assert_eq!(tie_cull(Vec3::new(0.0, 0.0, -2.0), 5.0, 720.0, crate::game_camera::default_tans()), Some(0.0)); // straddles the camera: depth 0
        assert_eq!(tie_cull(Vec3::new(100.0, 0.0, 50.0), 5.0, 720.0, crate::game_camera::default_tans()), None); // right of the frustum
        assert!(tie_cull(Vec3::new(33.0, 0.0, 50.0), 5.0, 720.0, crate::game_camera::default_tans()).is_some()); // overlaps the side plane
    }

    #[test]
    fn fog_matches_the_tfrag_line() {
        // Novalis: F = 255 at depth 0 down to 102 at 240 units, linear in depth.
        let fog = LevelFog { color: [105, 127, 180], near_dist: 0.0, far_dist: 245760.0, near_intensity: 255.0, far_intensity: 102.0 };
        assert_eq!(fog_value(0.0, &fog), 255);
        assert_eq!(fog_value(120.0, &fog), 178); // 255 − 76.5, truncated
        assert_eq!(fog_value(240.0, &fog), 102);
        assert_eq!(fog_value(700.0, &fog), 102);
    }

    #[test]
    #[cfg(not(feature = "native-math"))]
    fn integer_vu_ops_match_the_float_model() {
        let mut s = 0x1234_5678u32;
        let mut rnd = || { s ^= s << 13; s ^= s >> 17; s ^= s << 5; s };
        for i in 0..200_000 {
            let (mut a, mut b) = (rnd() & 0x7fff_ffff, rnd() & 0x7fff_ffff);
            if i % 3 == 0 { a = 0x4b00_0000 | (a & 0xff); b = (b & 0x007f_ffff) | 0x4300_0000; } // palette × weight range
            if i % 7 == 0 { b = 0; }
            if (a >> 23) & 0xff < 64 || (b >> 23) & 0xff < 64 || (a >> 23) & 0xff > 190 || (b >> 23) & 0xff > 190 { continue; }
            assert_eq!(vu_mul(a, b), ps2::mul(a, b), "mul {a:08x} {b:08x}");
            assert_eq!(vu_add(a, b), ps2::add(a, b), "add {a:08x} {b:08x}");
        }
        let lane = |c0: u8, c1: u8, c2: u8, w: u32, z: u32| {
            let pal = |c: u8| 0x4b00_0000 | c as u32;
            let avg = vu_add(vu_mul(pal(c1), 0x3f00_0000), vu_mul(pal(c2), 0x3f00_0000));
            vu_add(vu_mul(avg, w), vu_mul(pal(c0), z)) as u8
        };
        for depth in [10.0f32, 10.001, 11.0, 13.3, 15.0, 17.77, 19.99, 20.0] {
            let p = tie_lod(depth, D);
            for (c0, c1, c2) in [(0u8, 0u8, 0u8), (7, 200, 13), (128, 128, 128), (255, 0, 255), (60, 61, 62)] {
                assert_eq!(lane(c0, c1, c2, p.w.to_bits(), p.z.to_bits()), vu_fat_color(c0, c1, c2, p.w.to_bits(), p.z.to_bits()));
            }
        }
    }

    #[test]
    #[cfg(not(feature = "native-math"))]
    fn fat_colour_blend() {
        let at = |depth: f32| { let p = tie_lod(depth, D); (p.w.to_bits(), p.z.to_bits()) };
        // k = 0 (static LOD) gives the first slot exactly; k = 1 the truncated average of the other two.
        for (c0, c1, c2) in [(0u8, 0u8, 0u8), (7, 200, 13), (255, 254, 255), (128, 0, 1)] {
            let (w, z) = at(5.0);
            assert_eq!(vu_fat_color(c0, c1, c2, w, z), c0);
            let (w, z) = at(20.0);
            assert_eq!(vu_fat_color(c0, c1, c2, w, z), ((c1 as u32 + c2 as u32) / 2) as u8);
        }
        // Halfway: 0.5·c0 + 0.5·avg, truncated (possibly one lower from the truncated products).
        let (w, z) = at(15.0);
        let v = vu_fat_color(100, 200, 200, w, z);
        assert!(v == 150 || v == 149, "{v}");
        // 256 − 256k goes through the VU adder, which drops the bits of 256k more than one below 256's LSB
        // before subtracting: w + z is never below 256 (up to 2^-16 above), so a lane never falls under
        // 2^31 (where the low byte would wrap) and black stays black.
        for depth in [10.001f32, 10.3, 12.345, 19.999] {
            let (w, z) = at(depth);
            let sum = f64::from(f32::from_bits(w)) + f64::from(f32::from_bits(z));
            assert!((256.0..256.0 + 1.0 / 65536.0).contains(&sum), "{depth}: {sum}");
            assert_eq!(vu_fat_color(0, 0, 0, w, z), 0);
            // The truncated products can cost one step: white may dim to 254 while morphing.
            assert!(matches!(vu_fat_color(255, 255, 255, w, z), 254 | 255));
        }
    }

    #[test]
    #[cfg(feature = "native-math")]
    fn fixed_colour_blend_never_wraps() {
        const ONE: u32 = 1 << 24;
        let fixed = |c0: u32, c1: u32, c2: u32, phase: u32| {
            (c0 * (ONE - phase) + ((c1 + c2) >> 1) * phase) >> 24
        };
        for i in 0..=10_000 {
            let phase = (u64::from(ONE) * i / 10_000) as u32;
            assert_eq!(fixed(0u32, 0, 0, phase), 0);
            assert_eq!(fixed(255, 255, 255, phase), 255);
            assert!((40..=200).contains(&fixed(40, 255, 145, phase)));
        }
        assert_eq!(fixed(7, 201, 14, 0), 7);
        assert_eq!(fixed(7, 201, 14, ONE), 107);
    }

    #[test]
    fn handheld_morph_color_error_against_ps2_reference() {
        let mut random = 0x67cd_3921u32;
        let mut next = || { random ^= random << 13; random ^= random >> 17; random ^= random << 5; random };
        for _ in 0..200_000 {
            let depth = (next() % 100_001) as f32 / 2500.0;
            let pick = tie_lod(depth, D);
            let [c0, c1, c2] = std::array::from_fn::<_, 3, _>(|_| (next() & 255) as u8);
            let average = ((u16::from(c1) + u16::from(c2)) / 2) as f32;
            let approximate = (f32::from(c0) * (1.0 - pick.k) + average * pick.k).floor() as u8;
            let exact = vu_fat_color(c0, c1, c2, pick.w.to_bits(), pick.z.to_bits());
            assert!(approximate.abs_diff(exact) <= 2, "{depth}: {c0}/{c1}/{c2}: {approximate} vs {exact}");
            if pick.k == 0.0 { assert_eq!(approximate, c0); }
            if pick.k == 1.0 { assert_eq!(approximate, average as u8); }
        }
    }
}
