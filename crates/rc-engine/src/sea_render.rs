//! The seas and the other liquid surfaces the level code draws from a draw callback (docs/plan/world_animation.md §3.3;
//! the class updates, their data and state: `rc_game::water::sea`). Every tick, each registered `Callback::Sea(port)`
//! becomes one or more draw groups of the shared draw-callback material (crate::fx_draw::FxPrimMaterial, its
//! `PrimBuf`): textured, vertex-coloured, fogged GS strips, in callback order. `RC_SEA=0` turns the drawing off.
//!
//! **The liquid grid** (`0x2ce830(state)`: `0x2ce130`, `0x2775c8`, `0x277900`, `0x2ce720`). Per block (7×7 cells,
//! row-major) with a non-zero flag whose centre (`origin + (7b + 3.5)·cell`, z = the record's z) is nearer the camera
//! than √(record w) (400 on every level): one strip of the module's 124 vertices, grid point `order[k]` at
//! `origin + (7b + col, 7r + row)·cell` and the record's z, ST = `st[k]·scale`, RGBA = the block's colour k. The texture
//! is the module's 64×64 image (`0x277b20`): frames `a = tex + (c/p mod n)` and `b = tex + ((c/p + 1) mod n)` of the FX
//! textures (c = the tick counter `0x15f5cc`, p = ticks per frame), `t = c/p − ⌊c/p⌋` (`f32`), each texel
//! `trunc(A·(1 − t) + B·t)` per byte with A, B = the **stored** CLUT entry of the texel's index (the EE indexes the CLUT
//! as stored, not in the GS's CSM1 order), sent as PSMCT24. GS: `ALPHA = FIX << 32 | 0x64`, TEST 0x5360a (FIX ≥ 0x61:
//! no alpha test, Z written) or 0x5370b (vertex A = 0 fails AREF 0x70 with RGB_ONLY: colour only), MODULATE, fog on with
//! the record's own fog (`+0x20..+0x32`: near 10000 / far 260080 integer units on every level, FOGCOL per level); the
//! restore puts the level fog back. The port draws FIX 0x80 as an opaque world surface (`(Cs − Cd)·1 + Cd = Cs`, Z
//! written) and FIX < 0x61 as a display-blend effect with `As = FIX` (the texture's alpha set to 0x80 and the vertex
//! alpha to FIX: `At·Av >> 7 = FIX`) and no Z.
//!
//! **The ocean 1111** (`0x30a908`, list 1). F, L = the camera's forward and left rows (0x1679d0) flattened (z = 0) and
//! normalised; N0/N1 = cam − 75F ∓ 87L, F0/F1 = cam + reach·F ∓ 750L, all at the sea z (`0x161e18`):
//! 1. the far band: one 12-vertex strip `L(t), R(t)` for t = 0, 0.2 … 1 (`N0 + t(F0 − N0)`, `N1 + t(F1 − N1)`), colour
//!    `FastTweenColor(t, pvar 0, pvar 1)`, ST 0, FX 0x16, ALPHA 0x3200000044 (the vertex alpha mixes), TEST 0x513f1;
//! 2. while `pvar 5 < cam z − pvar 9`: the wall `FastDrawQuadReal` F0, F1 from the sea up to `cam z − pvar 9`, colours
//!    pvar 1 (bottom) / pvar 2 (top), FX 0x16, ALPHA 0x44 (the hero-state 0x1d / `0x16d180` exceptions: not modelled);
//! 3. with `f = min(1 − (cam z − sea z)/pvar 11, 1) ≥ 0`: the surface, per layer (FX `pvar 7 + layer + 0x28`, ALPHA
//!    0x8000000048 additive): four rows of four S×S quads around the camera (x, y from −2S by S, at `cam + (x, y) + 1`),
//!    ST `x/(2S)·scale + scroll`, colour `FastTweenColor(min(d/(2S), 1), tween(f, 0, pvar 3), tween(f, 0, pvar 4))`, d =
//!    the vertex's distance to the camera. The callback's fog-intensity override (`0x16d668/c`) is restored before any
//!    `UpdateViewContext` reads it, so the level fog applies [L].
//!
//! **The Hoven liquid 1901** (`0x30be68`, after-ties list): FIX 0x7f `0x64` blend with TEST 0x5360a (Z written) for group
//! 1 (FX 0x2c, while the camera is in the moby's cuboid; ST + its scroll) and group 2 layer 0 (FX 0x2f, ST + scroll 0),
//! then group 2 layer 1 with `ALPHA = fix2 << 32 | 0x68` (`Cs·FIX + Cd`, FX 0x30, ST + scroll 1). The port draws the
//! FIX 0x7f passes as opaque world surfaces [L: 127/128 of the source, at most one level off] and the additive pass as a
//! display-blend effect with `As = FIX`.
//!
//! **The liquid meshes (G-REN-026)** (`rc_game::water::sea::MeshSet`; [`mesh_prims`] = the generic strip emitters level01
//! `0x21fda8` / `0x21fa98`): every mesh whose sphere passes `FastBSphereCheck(256, sphere)` (the particles' view test of
//! the camera as last drawn), one strip per stored strip, per pass: the ST rule (stored · scale, the lava scroll, the
//! sphere map `0x2667fc`, 1848's reflection map `0x30ef18` + scroll), the colour rule (one RGBA, the lava pattern, the
//! stored colours), the texture (an FX, an animated FX blend made like the grid's image, or the grid's own image and
//! fog). ALPHA `FIX << 32 | 0x64` with TEST 0x50000 (Z GEQUAL): FIX 0x80 = an opaque world surface, a lower FIX a
//! display-blend effect with `As = FIX` (the texture's alpha forced to 0x80, the vertex alpha = FIX) over it. Users:
//! level 9's lava flows (two passes, FIX 0x80 / 0x60) before its grid and its ten grid-textured meshes after it; 854's
//! seven gated grids (one shared image and fog, [`grid_prims_into`]); 293 (12) / 1418 (14) (FX a stored, FX b sphere
//! map at FIX 0x40); 1848 (FX 40 reflection at FIX 0x20, list 1).
//!
//! **Order.** Opaque surfaces go to the main opaque pass (their Z makes the order irrelevant). The effect draws of the
//! after-ties list go first among the effects (`TIES_BIAS`), the list-1 draws just before the other list-1 callbacks
//! (`SEA_LIST1_BIAS`). The display-blend pass runs after the world's own translucent draws, so a translucent moby part in
//! front of an after-ties effect draw is drawn before it instead of after (crate::display_blend).

use crate::display_blend::DisplayEffect;
use crate::fx_draw::{FxPrimMaterial, FxPrimParams, PrimBuf, LIST1_BIAS};
use crate::game_camera::{game_eye, GameFog, LevelFog, TfragFog};
use bevy::asset::RenderAssetUsages;
use bevy::camera::visibility::NoFrustumCulling;
use bevy::image::{ImageAddressMode, ImageFilterMode, ImageSampler, ImageSamplerDescriptor};
use bevy::mesh::PrimitiveTopology;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};
use rc_formats::sea::{GRID_BLOCK_CELLS, GRID_BLOCK_POINTS, GRID_STRIP_LEN, GRID_TEXTURE_SIDE};
use rc_game::moby_update::classes::draw_callbacks::Callback;
use rc_game::water::sea::{self as gs, GridAnim, SeaData, SeaKind};
use std::collections::HashMap;

/// `RC_SEA=0` turns the sea drawing off.
pub fn enabled() -> bool { !std::env::var("RC_SEA").is_ok_and(|v| v.trim() == "0") }

fn grid_height_policy(override_value: Option<&str>, planet_performance: bool) -> bool {
    match override_value {
        Some(value) => value == "1",
        None => planet_performance,
    }
}

/// The effect draws of the after-ties list: before every other effect.
const TIES_BIAS: f32 = -2.0e6;
/// The list-1 sea draws: just before the other list-1 callbacks (crate::fx_draw).
const SEA_LIST1_BIAS: f32 = LIST1_BIAS - 1.0e3;

/// FX textures the ocean and the Hoven liquid use (`GetEffectTex` numbers in their callbacks).
const OCEAN_BAND_FX: usize = 0x16;
const HOVEN_G1_FX: usize = 0x2c;
const HOVEN_FX: [usize; 2] = [0x2f, 0x30];

/// A grid's animation frames as the module reads them: the stored 8-bit indices and the stored CLUT (1024 bytes).
#[derive(Clone, Debug, Default)]
pub struct GridFrames {
    pub frames: Vec<(Vec<u8>, Vec<u8>)>,
}

/// The level data the drawing needs beyond `rc_game::water::sea`: the raw frames of every animated liquid image (the
/// grids', 854's shared one, the lava flows'), by animation.
#[derive(Clone, Debug, Default)]
pub struct LevelSea {
    pub anim_frames: HashMap<GridAnim, GridFrames>,
}

/// The animations the level's sea ports draw with.
fn anims(d: &rc_game::water::world::LevelWaterData) -> Vec<(usize, GridAnim)> {
    let mut out = Vec::new();
    let sets = |port: usize, sets: &[gs::MeshSet], out: &mut Vec<(usize, GridAnim)>| {
        for p in sets.iter().flat_map(|s| &s.passes) {
            if let gs::MeshTex::Anim(a) = p.tex { out.push((port, a)); }
        }
    };
    for p in &d.sea {
        match &p.data {
            SeaData::Grid(g) => {
                out.push((p.port, gs::grid_anim(&g.grid)));
                sets(p.port, &g.extras, &mut out);
            }
            SeaData::GridSet(g) => out.push((p.port, g.anim)),
            SeaData::Meshes(m) => sets(p.port, std::slice::from_ref(&**m), &mut out),
            _ => {}
        }
    }
    out
}

/// Reads the raw FX frames of every liquid grid on the level (`water`: the level's water data).
pub fn load(core: &rc_formats::level::LevelCore, index: &[u8], core_data: &[u8], water: &crate::water_render::LevelWater) -> LevelSea {
    let mut out = LevelSea::default();
    let Some(d) = water.data.as_ref() else { return out };
    let grids = anims(d);
    if grids.is_empty() { return out; }
    let h = &core.header;
    let entries: Vec<rc_formats::particle_tex::FxTextureEntry> = match (h.fx_textures.count, h.fx_textures.offset) {
        (n, o) if n > 0 && o > 0 => rc_formats::buf::Buf(index).pod_slice(o as usize, n as usize, "fx_textures").unwrap_or_default(),
        _ => Vec::new(),
    };
    let Ok(bank) = rc_formats::particle_tex::core_bank(core, core_data, "fx_bank") else {
        eprintln!("sea: no FX bank: the liquid grids are not drawn");
        return out;
    };
    let side = GRID_TEXTURE_SIDE as i32;
    for (port, g) in grids {
        if out.anim_frames.contains_key(&g) { continue; }
        let frames: Option<Vec<(Vec<u8>, Vec<u8>)>> = (0..g.frames as usize)
            .map(|k| {
                let e = entries.get(g.tex as usize + k)?;
                if (e.width, e.height) != (side, side) { return None; }
                let img = rc_formats::particle_tex::bank_texture_image(bank, e.palette, e.texture, side, side).ok()?;
                Some((img.indices.to_vec(), img.clut.to_vec()))
            })
            .collect();
        match frames {
            Some(frames) => {
                out.anim_frames.insert(g, GridFrames { frames });
            }
            None => eprintln!("sea: {}: FX frames {}..+{} are not all 64×64: not drawn", gs::PORTS[port].name, g.tex, g.frames),
        }
    }
    out
}

/// The module's 64×64 image for tick `counter` (module doc), RGBA with the alpha at 0x80 (1.0; PSMCT24).
pub fn grid_image(frames: &GridFrames, period: u8, counter: u64, out: &mut Vec<u8>) {
    let n = frames.frames.len() as u64;
    out.clear();
    if n == 0 || period == 0 { return; }
    let p = period as u64;
    let q = counter / p;
    let t = counter as f32 / period as f32 - q as f32;
    let (a, b) = (&frames.frames[(q % n) as usize], &frames.frames[((q + 1) % n) as usize]);
    let s = 1.0 - t;
    // Palette entries repeat across thousands of pixels. Weight each channel
    // once per palette entry, preserving the original multiply-then-add order.
    let mut weighted_a = [[0.0; 3]; 256];
    let mut weighted_b = [[0.0; 3]; 256];
    let count_a = a.1.len() / 4;
    let count_b = b.1.len() / 4;
    for (dst, src) in weighted_a.iter_mut().zip(a.1.chunks_exact(4)) {
        for c in 0..3 { dst[c] = src[c] as f32 * s; }
    }
    for (dst, src) in weighted_b.iter_mut().zip(b.1.chunks_exact(4)) {
        for c in 0..3 { dst[c] = src[c] as f32 * t; }
    }
    for (&ia, &ib) in a.0.iter().zip(&b.0) {
        assert!((ia as usize) < count_a && (ib as usize) < count_b, "liquid palette index out of bounds");
        let (ca, cb) = (&weighted_a[ia as usize], &weighted_b[ib as usize]);
        for c in 0..3 { out.push((ca[c] + cb[c]) as u8); }
        out.push(0x80);
    }
}

/// `FastTweenColor(t, a, b)` 0x2221a8: per byte `trunc(a·(1 − t) + b·t)`.
pub fn tween(t: f32, a: u32, b: u32) -> u32 {
    let s = 1.0 - t;
    (0..4).fold(0u32, |acc, k| {
        let (x, y) = ((a >> (8 * k)) & 0xff, (b >> (8 * k)) & 0xff);
        acc | (((x as f32 * s + y as f32 * t) as u32 & 0xff) << (8 * k))
    })
}

/// Which texture a group samples.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
enum Tex {
    /// FX texture n; `true`: its alpha forced to 0x80 (a FIX blend reads `As = FIX` through the vertex alpha).
    Fx(usize, bool),
    /// An animated liquid image (a grid's, 854's, the lava flows').
    Anim(GridAnim),
}

/// A display-blend effect's GS equation.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Blend {
    /// ALPHA 0x44: `(Cs − Cd)·As + Cd`.
    Mix,
    /// ALPHA 0x48 (or 0x68 with As = FIX): `Cs·As + Cd`.
    Add,
    /// ALPHA 0x62 with As = FIX: `Cd − Cs·FIX`.
    Sub,
}

impl Blend {
    fn of(additive: bool) -> Blend { if additive { Blend::Add } else { Blend::Mix } }
}

/// One draw of this tick.
struct Group {
    tex: Tex,
    /// `None`: an opaque world surface; `Some(blend)`: a display-blend effect.
    effect: Option<Blend>,
    fog: TfragFog,
    bias: f32,
    prims: PrimBuf,
    grid: Option<(RetainedKey, bool)>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct GridKey {
    port: usize,
    scale: u32,
    z: u32,
    alpha: u8,
    visible: Vec<usize>,
}

/// A pool pass retains its last published scroll/alpha within the explicit
/// reduced-animation cadence. The callback owner and pass prevent slot reuse
/// from displaying another pool's geometry when visibility changes.
#[derive(Clone, Debug, PartialEq, Eq)]
struct PoolKey {
    port: usize,
    owner: usize,
    pass: u8,
    bucket: u64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
enum RetainedKey { Grid(GridKey), Pool(PoolKey), PoolStatic(PoolStaticKey), Ocean(OceanSlotKey) }

#[derive(Clone, Debug, PartialEq, Eq)]
struct PoolStaticKey { port: usize, owner: usize, pass: u8 }

#[cfg(feature = "vertex-data-textures")]
const POOL_BANK_CAPACITY: usize = 256;

#[cfg(feature = "vertex-data-textures")]
fn pool_uv_value_safe(value: f32) -> bool {
    value.is_finite() && value.abs() <= 1_000_000.0 && (value == 0.0 || value.abs() >= 1.0e-12)
}

#[cfg(feature = "vertex-data-textures")]
fn pool_motion(scroll: [f32; 2], alpha: Option<u8>) -> [f32; 4] {
    [scroll[0], scroll[1], alpha.map_or(-1.0, |a| a as f32 / 128.0), 0.0]
}

#[cfg(feature = "vertex-data-textures")]
fn update_pool_motion(values: &mut [[f32; 4]], stamps: &mut [Option<PoolKey>], slot: usize, stamp: PoolKey, motion: [f32; 4], force: bool) -> bool {
    if !force && stamps[slot].as_ref() == Some(&stamp) { return false; }
    let changed = values[slot].map(f32::to_bits) != motion.map(f32::to_bits);
    values[slot] = motion;
    stamps[slot] = Some(stamp);
    changed
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct OceanSlotKey { port: usize, owner: usize, pass: usize, generation: u64 }

#[derive(Clone, Debug, PartialEq, Eq)]
struct OceanKey {
    port: usize, owner: usize, bucket: u64,
    pvars: [u8; 0x30], camera: [u32; 3], rows: [[u32; 3]; 2], surface: bool,
}

#[derive(Clone)]
struct OceanCached { key: OceanKey, generation: u64, passes: Vec<(usize, bool)> }

fn reusable_ocean(cached: &OceanCached, key: &OceanKey, mut slot_is_live: impl FnMut(usize, &OceanSlotKey) -> bool) -> bool {
    cached.key == *key && cached.passes.iter().enumerate().all(|(pass, _)| {
        slot_is_live(pass, &OceanSlotKey { port: key.port, owner: key.owner, pass, generation: cached.generation })
    })
}

fn reusable_grid(key: &GridKey, previous: Option<&GridKey>, mesh_exists: bool, uniform_height: bool) -> bool {
    !key.visible.is_empty() && mesh_exists && previous.is_some_and(|old|
        old.port == key.port && old.scale == key.scale && old.alpha == key.alpha && old.visible == key.visible
            && (uniform_height || old.z == key.z))
}

fn reusable_pool(key: &PoolKey, previous: Option<&RetainedKey>, mesh_exists: bool, half_rate: bool, old_tick: Option<u64>, tick: u64) -> bool {
    half_rate && old_tick.is_some_and(|old| tick >= old) && mesh_exists
        && matches!(previous, Some(RetainedKey::Pool(old)) if old == key)
}

fn invalidate_rewound_keys(keys: &mut Vec<Option<RetainedKey>>, old_tick: Option<u64>, tick: u64) {
    if old_tick.is_some_and(|old| tick < old) { keys.clear(); }
}

/// The ocean's pieces for one callback (module doc), `rows` = the camera's forward and left rows (game space).
pub fn ocean_groups(pv: &[u8], run: &gs::SeaRun, t: &rc_formats::sea::OceanTables, cam: [f32; 3], rows: [[f32; 3]; 2]) -> Vec<(usize, bool, PrimBuf)> {
    use gs::ocean_pvar as o;
    let w = |k: usize| u32::from_le_bytes(pv[4 * k..4 * k + 4].try_into().unwrap());
    let f = |off: usize| f32::from_le_bytes(pv[off..off + 4].try_into().unwrap());
    let mut out = Vec::new();
    let flat = |v: [f32; 3]| -> [f32; 3] {
        let l = (v[0] * v[0] + v[1] * v[1]).sqrt();
        if l == 0.0 { [0.0; 3] } else { [v[0] / l, v[1] / l, 0.0] }
    };
    let (fw, lf) = (flat(rows[0]), flat(rows[1]));
    let z = run.sea_z;
    let at = |a: f32, b: f32| [cam[0] + fw[0] * a + lf[0] * b, cam[1] + fw[1] * a + lf[1] * b, z];
    let reach = f(o::REACH);
    let (n0, n1, f0, f1) = (at(-75.0, -87.0), at(-75.0, 87.0), at(reach, -750.0), at(reach, 750.0));
    let lerp = |a: [f32; 3], b: [f32; 3], t: f32| [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])];
    // 1. The far band.
    let mut band = PrimBuf::default();
    band.strip((0..6).flat_map(|i| {
        let t = (2 * i) as f32 / 10.0;
        let c = tween(t, w(0), w(1));
        [(lerp(n0, f0, t), [0.0, 0.0], c), (lerp(n1, f1, t), [0.0, 0.0], c)]
    }));
    out.push((OCEAN_BAND_FX, false, band));
    // 2. The wall.
    let top = cam[2] - f(o::WALL_DROP);
    if f(o::SEA_Z) < top {
        let mut wall = PrimBuf::default();
        wall.quad([f0, [f0[0], f0[1], top], f1, [f1[0], f1[1], top]], [[0.0; 2]; 4], [w(1), w(2), w(1), w(2)]);
        out.push((OCEAN_BAND_FX, false, wall));
    }
    // 3. The surface.
    let fade = (1.0 - (cam[2] - z) / f(o::FADE)).min(1.0);
    if fade >= 0.0 {
        let (c3, c4) = (tween(fade, 0, w(3)), tween(fade, 0, w(4)));
        let s = f(o::TILE);
        let base = pvar_i32(pv, o::FX);
        for layer in 0..2 {
            let mut b = PrimBuf::default();
            let (k, [su, sv]) = (t.scale[layer], run.scroll[layer]);
            let vert = |x: f32, y: f32| {
                let p = [cam[0] + x + 1.0, cam[1] + y + 1.0, z];
                let d = ((p[0] - cam[0]).powi(2) + (p[1] - cam[1]).powi(2) + (p[2] - cam[2]).powi(2)).sqrt() / (s + s);
                (p, [x / (s + s) * k + su, y / (s + s) * k + sv], tween(d.min(1.0), c3, c4))
            };
            let mut y = -2.0 * s;
            while y < s + s {
                let mut row = Vec::new();
                let mut x = -2.0 * s;
                while x < s + s {
                    row.extend([vert(x, y), vert(x, y + s), vert(x + s, y), vert(x + s, y + s)]);
                    x += s;
                }
                b.strip(row);
                y += s;
            }
            if let Ok(fx) = usize::try_from(base + layer as i32 + 0x28) { out.push((fx, true, b)); }
        }
    }
    out
}

fn pvar_i32(pv: &[u8], o: usize) -> i32 { i32::from_le_bytes(pv[o..o + 4].try_into().unwrap()) }

/// The grid's strips this tick (module doc): None when no block is near enough.
pub fn grid_prims(r: &rc_formats::sea::LiquidGrid, module: &rc_formats::sea::LiquidGridModule, scale: f32, z: f32, alpha: u8, cam: [f32; 3]) -> PrimBuf {
    let mut b = PrimBuf::default();
    grid_prims_into(&mut b, r, module, scale, z, alpha, cam);
    b
}

/// [`grid_prims`] appended to `b` (854 draws its seven records with one image and fog).
pub fn grid_prims_into(b: &mut PrimBuf, r: &rc_formats::sea::LiquidGrid, module: &rc_formats::sea::LiquidGridModule, scale: f32, z: f32, alpha: u8, cam: [f32; 3]) {
    let bx = r.blocks()[0];
    for k in visible_grid_blocks(r, z, cam) {
            let (i, j) = (k % bx, k / bx);
            let cols = &r.colours[k];
            b.strip((0..GRID_STRIP_LEN).map(|v| {
                let o = module.order[v] as usize;
                let (col, row) = (o % GRID_BLOCK_POINTS, o / GRID_BLOCK_POINTS);
                let p = [r.origin[0] + (i * GRID_BLOCK_CELLS + col) as f32 * r.cell[0], r.origin[1] + (j * GRID_BLOCK_CELLS + row) as f32 * r.cell[1], z];
                let st = module.st[v];
                (p, [st[0] * scale, st[1] * scale], (cols[v] & 0x00ff_ffff) | (alpha as u32) << 24)
            }));
    }
}

fn visible_grid_blocks(r: &rc_formats::sea::LiquidGrid, z: f32, cam: [f32; 3]) -> Vec<usize> {
    let [bx, by] = r.blocks();
    let n = GRID_BLOCK_CELLS as f32;
    let mut visible = Vec::new();
    for j in 0..by {
        for i in 0..bx {
            let k = j * bx + i;
            if r.flags.get(k).copied().unwrap_or(0) == 0 { continue; }
            let c = [r.origin[0] + (i as f32 * n + n * 0.5) * r.cell[0], r.origin[1] + (j as f32 * n + n * 0.5) * r.cell[1], z];
            let d2 = (c[0] - cam[0]).powi(2) + (c[1] - cam[1]).powi(2) + (c[2] - cam[2]).powi(2);
            // The MAC sign of `d² − w`: drawn only when negative.
            if (d2 - r.cull_dist2).partial_cmp(&0.0) != Some(std::cmp::Ordering::Less) { continue; }
            visible.push(k);
        }
    }
    visible
}

/// One pass of a liquid mesh set for this tick (`rc_game::water::sea::MeshSet`; the generic strip emitters level01
/// `0x21fda8` / `0x21fa98`): every mesh whose sphere passes `FastBSphereCheck(256, sphere)` (`view`; None: all), each
/// strip with the pass's ST and the set's colours, alpha `alpha` (0x80 for an opaque pass, the FIX for a blend).
pub fn mesh_prims(set: &gs::MeshSet, pass: &gs::MeshPass, counter: u64, cam: [f32; 3], view: Option<&rc_game::particles::BSphereView>, alpha: u8, scroll: [f32; 2]) -> PrimBuf {
    let mut b = PrimBuf::default();
    let f = gs::flow_offset(counter);
    for m in &set.meshes {
        if let (Some(v), Some(sp)) = (view, m.sphere) {
            if v.culled(set.far, sp) { continue; }
        }
        for (s, normals) in m.strips.iter().zip(&m.normals) {
            b.strip(s.pos.iter().zip(&s.st).enumerate().map(|(i, (p, st))| {
                let uv = match pass.st {
                    gs::MeshSt::Stored { scale } => [st[0] * scale, st[1] * scale],
                    gs::MeshSt::Flow { k, add } => [st[0], st[1] + (k * f + add)],
                    gs::MeshSt::SphereMap => gs::sphere_map_st(*p, normals.get(i).copied().unwrap_or_default(), cam),
                    gs::MeshSt::EnvMap { scale } => gs::env_map_st(*p, normals.get(i).copied().unwrap_or_default(), cam, scroll, scale),
                };
                let c = match set.colour {
                    gs::MeshColour::Const(c) => c,
                    gs::MeshColour::Flow => gs::flow_colour(i),
                    gs::MeshColour::Stored => s.rgba.get(i).copied().unwrap_or(0x8080_8080),
                };
                (*p, uv, (c & 0x00ff_ffff) | (alpha as u32) << 24)
            }));
        }
    }
    b
}

/// The Hoven liquid's strips of one group with an ST scroll.
fn strip_prims(strips: &[rc_formats::sea::StripMesh], scroll: [f32; 2], alpha: Option<u8>) -> PrimBuf {
    let mut b = PrimBuf::default();
    for s in strips {
        b.strip(s.pos.iter().zip(&s.st).zip(&s.rgba).map(|((p, st), c)| {
            let c = match alpha { Some(a) => (c & 0x00ff_ffff) | (a as u32) << 24, None => *c };
            (*p, [st[0] + scroll[0], st[1] + scroll[1]], c)
        }));
    }
    b
}

#[cfg(feature = "vertex-data-textures")]
fn pool_base_prims(strips: &[rc_formats::sea::StripMesh]) -> PrimBuf {
    let mut b = PrimBuf::default();
    for s in strips {
        b.strip(s.pos.iter().zip(&s.st).zip(&s.rgba).map(|((p, st), c)| (*p, *st, *c)));
    }
    b
}

/// The draw groups of one liquid mesh set (`rc_game::water::sea::MeshSet`), one per pass in order: a FIX 0x80 pass
/// (`(Cs − Cd)·1 + Cd = Cs`, Z written) as an opaque world surface, a lower FIX as a display-blend effect with
/// `As = FIX` (the texture's alpha forced to 0x80, the vertex alpha = FIX) on top of it (Z test GEQUAL: the same
/// strip passes). `grid` = the port's grid image, FIX and fog for a [`gs::MeshTex::Grid`] pass; `anim` makes an
/// animated image for this tick (false: its frames are missing, the pass is skipped).
#[allow(clippy::too_many_arguments)]
fn mesh_set_groups(groups: &mut Vec<Group>, set: &gs::MeshSet, counter: u64, cam: [f32; 3], view: &rc_game::particles::BSphereView, bias: f32, level_fog: TfragFog, grid: Option<(GridAnim, u8, TfragFog)>, scroll: [f32; 2], anim: &mut dyn FnMut(GridAnim) -> bool) {
    for (j, pass) in set.passes.iter().enumerate() {
        let (tex, fix, fog) = match pass.tex {
            gs::MeshTex::Fx(n) => (Tex::Fx(n as usize, pass.fix < 0x80), pass.fix, level_fog),
            gs::MeshTex::Anim(a) => {
                if !anim(a) { continue; }
                (Tex::Anim(a), pass.fix, level_fog)
            }
            gs::MeshTex::Grid => {
                let Some((a, fix, fog)) = grid else { continue };
                (Tex::Anim(a), fix, fog)
            }
        };
        let opaque = fix >= 0x80 || (matches!(pass.tex, gs::MeshTex::Grid) && fix >= 0x61);
        let prims = mesh_prims(set, pass, counter, cam, Some(view), if opaque { 0x80 } else { fix }, scroll);
        groups.push(Group { tex, effect: (!opaque).then_some(Blend::Mix), fog, bias: bias + j as f32 * 0.25, prims, grid: None });
    }
}

// ---------------------------------------------------------------------------------------------------
// Bevy

type Slot = (Entity, Handle<Mesh>, Handle<FxPrimMaterial>, bool);

#[derive(Resource, Default)]
struct SeaDraw {
    slots: Vec<Option<Slot>>,
    fx: HashMap<(usize, bool), Handle<Image>>,
    anim_images: HashMap<GridAnim, Handle<Image>>,
    anim_ticks: HashMap<GridAnim, u64>,
    grid_owner: Option<std::sync::Weak<rc_game::water::world::LevelWaterData>>,
    grid_keys: Vec<Option<RetainedKey>>,
    oceans: HashMap<(usize, usize), OceanCached>,
    ocean_generation: u64,
    #[cfg(feature = "vertex-data-textures")]
    pool_bank: Option<Handle<crate::render_data::ShaderBuffer>>,
    #[cfg(feature = "vertex-data-textures")]
    pool_values: Vec<[f32; 4]>,
    #[cfg(feature = "vertex-data-textures")]
    pool_stamps: Vec<Option<PoolKey>>,
    #[cfg(feature = "vertex-data-textures")]
    pool_uv_safe: HashMap<(usize, usize, u8), bool>,
    drawn: Option<u64>,
    pixels: Vec<u8>,
}

/// An optional four-tick cadence retains the liquid surface but publishes
/// its animated texture less often. The first publication is immediate, and
/// callers still rebuild visibility and geometry each frame.
fn animation_due(previous_tick: Option<u64>, counter: u64, half_rate: bool) -> bool {
    !half_rate || previous_tick.is_none_or(|previous| counter < previous || counter / 4 != previous / 4)
}

pub struct SeaRenderPlugin;

impl Plugin for SeaRenderPlugin {
    fn build(&self, app: &mut App) {
        if !enabled() { return; }
        app.init_resource::<SeaDraw>().add_systems(crate::level_switch::LevelUnload, crate::level_switch::reset::<SeaDraw>).add_systems(PostUpdate, draw.before(bevy::asset::AssetEventSystems));
    }
}

type MainCamera<'w, 's> = Query<'w, 's, &'static Transform, (With<Camera3d>, Without<crate::sky_render::SkyCamera>)>;

fn repeat_sampler() -> ImageSampler {
    ImageSampler::Descriptor(ImageSamplerDescriptor {
        address_mode_u: ImageAddressMode::Repeat,
        address_mode_v: ImageAddressMode::Repeat,
        mag_filter: ImageFilterMode::Linear,
        min_filter: ImageFilterMode::Linear,
        ..default()
    })
}

fn fx_handle(st: &mut SeaDraw, images: &mut Assets<Image>, fx: Option<&[Option<rc_formats::texture::Texture>]>, i: usize, opaque_alpha: bool) -> Option<Handle<Image>> {
    if let Some(h) = st.fx.get(&(i, opaque_alpha)) { return Some(h.clone()); }
    let t = fx?.get(i)?.as_ref()?;
    let h = crate::fx_draw::fx_image(images, t);
    let h = if opaque_alpha {
        let mut img = images.get(&h)?.clone();
        if let Some(d) = img.data.as_mut() { for a in d.iter_mut().skip(3).step_by(4) { *a = 0x80; } }
        images.add(img)
    } else {
        h
    };
    st.fx.insert((i, opaque_alpha), h.clone());
    Some(h)
}

#[allow(clippy::too_many_arguments)]
fn draw(
    mut commands: Commands,
    state: ResMut<SeaDraw>,
    play: Option<Res<crate::gameplay::Play>>,
    cams: MainCamera,
    fog: Option<Res<GameFog>>,
    level: Res<crate::Level>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut images: ResMut<Assets<Image>>,
    mut materials: ResMut<Assets<FxPrimMaterial>>,
    #[cfg(feature = "vertex-data-textures")]
    dummy_bank: Res<crate::fx_draw::FxDummyBank>,
    #[cfg(feature = "vertex-data-textures")]
    mut buffers: ResMut<Assets<crate::render_data::ShaderBuffer>>,
    mut vis: Query<&mut Visibility>,
    particles: Option<Res<crate::particle_render::ParticleSim>>,
) {
    let st = state.into_inner();
    let Some(p) = play.as_deref() else { return };
    let Some(cam_t) = cams.iter().next() else { return };
    let counter = p.game.counter;
    if st.drawn == Some(counter) { return; }
    let previous_counter = st.drawn;
    invalidate_rewound_keys(&mut st.grid_keys, previous_counter, counter);
    if previous_counter.is_some_and(|old| counter < old) {
        st.oceans.clear();
        #[cfg(feature = "vertex-data-textures")]
        st.pool_stamps.clear();
        #[cfg(feature = "vertex-data-textures")]
        st.pool_uv_safe.clear();
    }
    st.drawn = Some(counter);
    let level_fog = fog.map(|f| f.uniform).unwrap_or_else(|| TfragFog::new(&level.0.fog));
    let missile = crate::visibomb_view::missile_view(play.as_deref());
    let cam = game_eye(cam_t).to_array();
    let to_game = |v: Vec3| [v.x, -v.z, v.y];
    let rows = [to_game(*cam_t.forward()), to_game(*cam_t.left())];
    let fx = level.0.particles.textures.as_ref().map(|t| t.fx_textures.as_slice());
    let water = &p.svc.water;
    let owner = water.data.as_ref().map(std::sync::Arc::downgrade);
    if !matches!((&st.grid_owner, &owner), (Some(old), Some(new)) if std::sync::Weak::ptr_eq(old, new)) {
        st.grid_owner = owner;
        st.grid_keys.clear();
        st.oceans.clear();
        #[cfg(feature = "vertex-data-textures")]
        st.pool_stamps.clear();
        #[cfg(feature = "vertex-data-textures")]
        st.pool_uv_safe.clear();
    }
    let cbs = &p.svc.draw_callbacks;
    let view = crate::particle_render::bsphere_view(cam_t, particles.map_or_else(|| crate::particle_render::view_tans(None), |s| s.view_tan));
    let all_visible = crate::visibomb_view::all_visible(Some(p));
    let registered = cbs.ties.iter().map(|e| (true, e)).chain(cbs.list1.iter().map(|e| (false, e)));
    let mut groups: Vec<Group> = Vec::new();
    let half_rate = std::env::var("RC_HALF_RATE_SEA_ANIMATION").as_deref() == Ok("1");
    // Optional reduced-detail water keeps the surface and its first moving
    // layer but drops secondary shimmer and the duplicate scrolling overlay.
    let simple_sea = std::env::var("RC_SIMPLE_SEA").as_deref() == Ok("1");
    #[cfg(feature = "vertex-data-textures")]
    let pool_bank_enabled = level.0.particles.level == 11 && half_rate
        && std::env::var("RC_POOL_MOTION_BANK").as_deref() == Ok("1");
    #[cfg(feature = "vertex-data-textures")]
    let pool_bank = if pool_bank_enabled {
        if st.pool_values.len() != POOL_BANK_CAPACITY { st.pool_values = vec![[0.0, 0.0, -1.0, 0.0]; POOL_BANK_CAPACITY]; }
        if st.pool_bank.as_ref().is_none_or(|handle| buffers.get(handle).is_none()) {
            use bevy::render::render_resource::BufferUsages;
            let mut bank = crate::render_data::ShaderBuffer::new(bytemuck::cast_slice(&st.pool_values), RenderAssetUsages::default());
            bank.buffer_description.usage = BufferUsages::UNIFORM | BufferUsages::COPY_DST;
            st.pool_bank = Some(buffers.add(bank));
        }
        st.pool_bank.clone()
    } else { None };
    #[cfg(feature = "vertex-data-textures")]
    let mut pool_records: Vec<(usize, PoolKey, [f32; 4])> = Vec::new();
    static HOLD_OCEAN: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    let hold_ocean = level.0.particles.level == 11 && half_rate && *HOLD_OCEAN.get_or_init(|| std::env::var("RC_OCEAN_HOLD").as_deref() == Ok("1"));
    static SKIP_POOL_L2: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    let skip_pool_l2 = level.0.particles.level == 11 && *SKIP_POOL_L2.get_or_init(|| std::env::var("RC_SEA_SKIP_POOL_L2").as_deref() == Ok("1"));
    static GRID_HEIGHT_UNIFORM: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    let uniform_grid_height = level.0.particles.level == 5 && *GRID_HEIGHT_UNIFORM.get_or_init(|| {
        let override_value = std::env::var("RC_GRID_HEIGHT_UNIFORM").ok();
        let preset = std::env::var("RC_TIE_MAX_DISTANCE").as_deref() == Ok("planet-performance");
        let enabled = grid_height_policy(override_value.as_deref(), preset);
        if enabled { println!("experimental: Rilgar liquid grid uses live uniform height"); }
        enabled
    });
    // The animated images of this tick, made once each.
    let mut made: Vec<GridAnim> = Vec::new();
    let mut anim = |a: GridAnim, st: &mut SeaDraw, images: &mut Assets<Image>| -> bool {
        if made.contains(&a) { return true; }
        let Some(frames) = level.0.sea.anim_frames.get(&a) else { return false };
        if st.anim_images.get(&a).is_some_and(|h| images.get(h).is_none()) {
            st.anim_images.remove(&a);
            st.anim_ticks.remove(&a);
        }
        if st.anim_images.contains_key(&a) && !animation_due(st.anim_ticks.get(&a).copied(), counter, half_rate) {
            made.push(a);
            return true;
        }
        grid_image(frames, a.period, counter, &mut st.pixels);
        let h = st.anim_images.entry(a).or_insert_with(|| {
            let mut img = Image::new_uninit(
                Extent3d { width: GRID_TEXTURE_SIDE, height: GRID_TEXTURE_SIDE, depth_or_array_layers: 1 },
                TextureDimension::D2,
                TextureFormat::Rgba8Unorm,
                RenderAssetUsages::RENDER_WORLD,
            );
            img.sampler = repeat_sampler();
            images.add(img)
        });
        if let Some(mut img) = images.get_mut(&*h) {
            img.data = Some(st.pixels.clone());
            st.anim_ticks.insert(a, counter);
        }
        made.push(a);
        true
    };
    for (k, (ties, &(cb, id))) in registered.enumerate() {
        let Callback::Sea(port) = cb else { continue };
        let port = port as usize;
        let Some(m) = p.game.mobys.mobys.get(id) else { continue };
        let Some(data) = gs::data(water, port) else { continue };
        let run = &water.sea.run[port];
        let bias = if ties { TIES_BIAS } else { SEA_LIST1_BIAS } + (k * 4) as f32;
        match (gs::PORTS[port].kind, data) {
            (SeaKind::Grid(gp), SeaData::Grid(g)) => {
                if !gs::grid_draws(port, &m.pvars, &p.svc.volumes, cam) { continue; }
                // The animated image of this tick.
                let ga = gs::grid_anim(&g.grid);
                if !anim(ga, st, &mut images) { continue; }
                let r = &g.grid;
                let lf = LevelFog { color: r.fog_rgb, near_dist: r.fog[0], far_dist: r.fog[1], near_intensity: r.fog[2], far_intensity: r.fog[3] };
                // With 0x15f458 = 1 (the Visibomb's view) the set-up keeps the level fog and FOGCOL (`0x2c1978`).
                let grid_fog = if missile { level_fog } else { TfragFog::new(&lf) };
                let opaque = run.fix >= 0x61;
                let alpha = if opaque { 0x80 } else { run.fix };
                let key = GridKey { port, scale: gp.scale.to_bits(), z: run.z.to_bits(), alpha,
                    visible: visible_grid_blocks(&g.grid, run.z, cam) };
                let slot = groups.len();
                let old_grid = st.grid_keys.get(slot).and_then(Option::as_ref).and_then(|key| match key { RetainedKey::Grid(grid) => Some(grid), _ => None });
                let grid_height = uniform_grid_height && run.z.is_finite();
                let retained = reusable_grid(&key, old_grid,
                    st.slots.get(slot).and_then(Option::as_ref).is_some_and(|(_, mesh, _, _)| meshes.get(mesh).is_some()), grid_height);
                if grid_height && retained && old_grid.is_some_and(|old| old.z != key.z) {
                    static REPORTED: std::sync::Once = std::sync::Once::new();
                    REPORTED.call_once(|| println!("Rilgar liquid grid: retained visible geometry across a live height change"));
                }
                let mut prims = if retained { PrimBuf::default() } else { grid_prims(&g.grid, &g.module, gp.scale, run.z, alpha, cam) };
                if grid_height && !retained { prims.flatten_grid_height(); }
                groups.push(Group { tex: Tex::Anim(ga), effect: (!opaque).then_some(Blend::Mix), fog: grid_fog, bias, prims, grid: Some((RetainedKey::Grid(key), retained)) });
                // Level 9's lava meshes (317's callback `0x2ef750`): the flows before the grid, the grid-textured ones
                // after it with its image, fog and FIX.
                for (j, set) in g.extras.iter().enumerate() {
                    let b = if set.before_grid { bias - 1.0 - j as f32 } else { bias + 1.0 + j as f32 };
                    mesh_set_groups(&mut groups, set, counter, cam, &view, b, level_fog, Some((ga, run.fix, grid_fog)), [0.0; 2], &mut |a| anim(a, st, &mut images));
                }
            }
            (SeaKind::Ocean, SeaData::Ocean(t)) => {
                if m.pvars.len() < 0x30 { continue; }
                if !hold_ocean || !run.sea_z.is_finite() || !cam.into_iter().chain(rows.into_iter().flatten()).all(f32::is_finite) {
                    for (j, (fxi, additive, prims)) in ocean_groups(&m.pvars, run, t, cam, rows).into_iter().enumerate() {
                        groups.push(Group { tex: Tex::Fx(fxi, false), effect: Some(Blend::of(additive)), fog: level_fog, bias: bias + j as f32 * 0.25, prims, grid: None });
                    }
                    continue;
                }
                // Keep camera and pvars exact, and check the live surface gate;
                // only visual bob/scroll/color can be held for up to 3 ticks.
                let fade_off = gs::ocean_pvar::FADE;
                let fade = f32::from_le_bytes(m.pvars[fade_off..fade_off + 4].try_into().unwrap());
                let surface = (1.0 - (cam[2] - run.sea_z) / fade).min(1.0) >= 0.0;
                let key = OceanKey { port, owner: id, bucket: counter / 4,
                    pvars: m.pvars[..0x30].try_into().unwrap(), camera: cam.map(f32::to_bits),
                    rows: rows.map(|row| row.map(f32::to_bits)), surface };
                let cached = st.oceans.get(&(port, id));
                let start = groups.len();
                let reusable = cached.as_ref().is_some_and(|cached| reusable_ocean(cached, &key, |pass, slot_key| {
                    let slot = start + pass;
                    matches!(st.grid_keys.get(slot).and_then(Option::as_ref), Some(RetainedKey::Ocean(old)) if old == slot_key)
                        && st.slots.get(slot).and_then(Option::as_ref).is_some_and(|(_, mesh, _, _)| meshes.get(mesh).is_some())
                }));
                if reusable {
                    static REPORTED: std::sync::Once = std::sync::Once::new();
                    REPORTED.call_once(|| println!("experimental: retaining Pokitaru ocean meshes within four-tick cadence"));
                    let cached = cached.unwrap();
                    for (j, (fxi, additive)) in cached.passes.iter().copied().enumerate() {
                        let slot_key = OceanSlotKey { port, owner: id, pass: j, generation: cached.generation };
                        groups.push(Group { tex: Tex::Fx(fxi, false), effect: Some(Blend::of(additive)), fog: level_fog,
                            bias: bias + j as f32 * 0.25, prims: PrimBuf::default(), grid: Some((RetainedKey::Ocean(slot_key), true)) });
                    }
                } else {
                    let ocean = ocean_groups(&m.pvars, run, t, cam, rows);
                    let passes = ocean.iter().map(|(fxi, additive, _)| (*fxi, *additive)).collect();
                    st.ocean_generation = st.ocean_generation.wrapping_add(1);
                    let generation = st.ocean_generation;
                    st.oceans.insert((port, id), OceanCached { key: key.clone(), generation, passes });
                    for (j, (fxi, additive, prims)) in ocean.into_iter().enumerate() {
                        let slot_key = OceanSlotKey { port, owner: id, pass: j, generation };
                        groups.push(Group { tex: Tex::Fx(fxi, false), effect: Some(Blend::of(additive)), fog: level_fog,
                            bias: bias + j as f32 * 0.25, prims, grid: Some((RetainedKey::Ocean(slot_key), false)) });
                    }
                }
            }
            (SeaKind::Hoven, SeaData::Hoven(h)) => {
                if gs::hoven_group1_drawn(&m.pvars, &p.svc.volumes, cam) {
                    groups.push(Group { tex: Tex::Fx(HOVEN_G1_FX, false), effect: None, fog: level_fog, bias, prims: strip_prims(&h.groups[0], run.g1_scroll, None), grid: None });
                }
                groups.push(Group { tex: Tex::Fx(HOVEN_FX[0], false), effect: None, fog: level_fog, bias: bias + 1.0, prims: strip_prims(&h.groups[1], run.scroll[0], None), grid: None });
                groups.push(Group { tex: Tex::Fx(HOVEN_FX[1], true), effect: Some(Blend::Add), fog: level_fog, bias: bias + 2.0, prims: strip_prims(&h.groups[1], run.scroll[1], Some(h.fix2)), grid: None });
            }
            (SeaKind::GridSet, SeaData::GridSet(g)) => {
                // 854's callback `0x2ea048`: the shared image and fog (`0x2a4818`), the gated records, the fog restore.
                if !anim(g.anim, st, &mut images) { continue; }
                let opaque = g.fix >= 0x61;
                let mut prims = PrimBuf::default();
                for (r, gate) in &g.grids {
                    if !gs::grid_set_drawn(*gate, &m.pvars, &p.svc.volumes, cam, all_visible) { continue; }
                    grid_prims_into(&mut prims, r, &g.module, gs::aridia_ref::SCALE, r.origin[2], if opaque { 0x80 } else { g.fix }, cam);
                }
                let lf = LevelFog { color: g.fog_rgb, near_dist: g.fog[0], far_dist: g.fog[1], near_intensity: g.fog[2], far_intensity: g.fog[3] };
                // (`0x2a4818` has no Visibomb-view branch: the record's fog always.)
                groups.push(Group { tex: Tex::Anim(g.anim), effect: (!opaque).then_some(Blend::Mix), fog: TfragFog::new(&lf), bias, prims, grid: None });
            }
            (SeaKind::Pool(pm), SeaData::Pool(d)) => {
                // 1903 / 1919's callbacks `0x31db50` / `0x31e930` (rc_game::water::sea::pool_ref): L0 (with the shimmer's
                // two FIX passes while its alpha is up) and L2 behind B's camera gate, L1's two scrolls always.
                let (pr, tex) = (&run.pool, pm.fx.map(|t| t as usize));
                let full = gs::pool_drawn(pm, &m.pvars, &p.svc.volumes, cam);
                let mut passes = Vec::new();
                if full {
                    // L0: `ALPHA 0x44`, or (1649) `FIX << 32 | 0x64` drawn as the mix with As = FIX.
                    passes.push((Tex::Fx(tex[0], d.l0_fix.is_some()), Blend::Mix, &d.layers[0], pr.l0[0], d.l0_fix, 0));
                    if !simple_sea && pr.alpha != 0 {
                        for k in 0..2 {
                            let fix = gs::pool_fix(d.fix[k], pr.alpha);
                            let blend = if pm.shimmer[k].0 { Blend::Add } else { Blend::Sub };
                            passes.push((Tex::Fx(tex[1], true), blend, &d.layers[0], pr.l0[1 + k], Some(fix), 1 + k as u8));
                        }
                    }
                }
                for k in 0..if simple_sea { 1 } else { 2 } { passes.push((Tex::Fx(tex[2], false), Blend::Add, &d.layers[1], pr.l1[k], None, 3 + k as u8)); }
                if full && !skip_pool_l2 {
                    passes.push((Tex::Fx(tex[3], false), Blend::Add, &d.layers[2], pr.l2, None, 5));
                } else if full {
                    static REPORTED: std::sync::Once = std::sync::Once::new();
                    REPORTED.call_once(|| println!("experimental: skipping the pool sea L2 additive layer"));
                }
                for (j, (t, b, strips, scroll, alpha, pass)) in passes.into_iter().enumerate() {
                    let slot = groups.len();
                    let pool_key = PoolKey { port, owner: id, pass, bucket: counter / 4 };
                    #[cfg(feature = "vertex-data-textures")]
                    let banked = pool_bank.is_some() && slot < POOL_BANK_CAPACITY && scroll.into_iter().all(pool_uv_value_safe)
                        && *st.pool_uv_safe.entry((port, id, pass)).or_insert_with(|| strips.iter()
                            .flat_map(|strip| strip.st.iter().flatten()).copied().all(pool_uv_value_safe));
                    #[cfg(not(feature = "vertex-data-textures"))]
                    let banked = false;
                    let key = if banked { RetainedKey::PoolStatic(PoolStaticKey { port, owner: id, pass }) }
                        else { RetainedKey::Pool(pool_key.clone()) };
                    let mesh_exists = st.slots.get(slot).and_then(Option::as_ref).is_some_and(|(_, mesh, _, _)| meshes.get(mesh).is_some());
                    let retained = if banked { mesh_exists && st.grid_keys.get(slot).and_then(Option::as_ref) == Some(&key) }
                        else { reusable_pool(&pool_key, st.grid_keys.get(slot).and_then(Option::as_ref), mesh_exists, half_rate, previous_counter, counter) };
                    #[cfg(feature = "vertex-data-textures")]
                    if banked {
                        pool_records.push((slot, pool_key, pool_motion(scroll, alpha)));
                    }
                    let prims = if retained { PrimBuf::default() } else if banked {
                        #[cfg(feature = "vertex-data-textures")]
                        { pool_base_prims(strips) }
                        #[cfg(not(feature = "vertex-data-textures"))]
                        { unreachable!() }
                    } else { strip_prims(strips, scroll, alpha) };
                    groups.push(Group { tex: t, effect: Some(b), fog: level_fog, bias: bias + j as f32 * 0.25, prims, grid: Some((key, retained)) });
                }
            }
            (SeaKind::TwoTex(_) | SeaKind::EnvOverlay | SeaKind::Reflect(_), SeaData::Meshes(set)) => {
                mesh_set_groups(&mut groups, set, counter, cam, &view, bias, level_fog, None, run.scroll[0], &mut |a| anim(a, st, &mut images));
            }
            _ => {}
        }
    }
    // Show the groups in slots 0.., hide the rest.
    let n = groups.len();
    #[cfg(feature = "vertex-data-textures")]
    let mut pool_records = pool_records.into_iter().peekable();
    #[cfg(feature = "vertex-data-textures")]
    let mut pool_bank_dirty = false;
    for (k, g) in groups.into_iter().enumerate() {
        #[cfg(feature = "vertex-data-textures")]
        let pool_record = if pool_records.peek().is_some_and(|(slot, _, _)| *slot == k) { pool_records.next() } else { None };
        #[cfg(feature = "vertex-data-textures")]
        let pool_scroll = pool_record.is_some();
        if st.grid_keys.len() <= k { st.grid_keys.resize_with(k + 1, || None); }
        let (grid_key, retained) = match g.grid { Some((key, retained)) => (Some(key), retained), None => (None, false) };
        if grid_key.is_none() { st.grid_keys[k] = None; }
        let img = match g.tex {
            Tex::Fx(i, a) => fx_handle(st, &mut images, fx, i, a),
            Tex::Anim(a) => st.anim_images.get(&a).cloned(),
        };
        if st.slots.len() <= k { st.slots.push(None); }
        let (Some(img), false) = (img, !retained && g.prims.is_empty()) else {
            hide(&mut vis, &mut st.slots[k]);
            #[cfg(feature = "vertex-data-textures")]
            if k < st.pool_stamps.len() { st.pool_stamps[k] = None; }
            continue;
        };
        #[cfg(feature = "vertex-data-textures")]
        if let Some((slot, stamp, motion)) = pool_record {
            if st.pool_stamps.len() != POOL_BANK_CAPACITY { st.pool_stamps.resize_with(POOL_BANK_CAPACITY, || None); }
            pool_bank_dirty |= update_pool_motion(&mut st.pool_values, &mut st.pool_stamps, slot, stamp, motion, !retained);
            static REPORTED: std::sync::Once = std::sync::Once::new();
            REPORTED.call_once(|| println!("experimental: pool sea uses a shared animation bank"));
        } else if k < st.pool_stamps.len() { st.pool_stamps[k] = None; }
        let mut params = match g.effect { None => FxPrimParams::opaque(), Some(Blend::Sub) => FxPrimParams::subtract(), Some(b) => FxPrimParams::blend(b == Blend::Add) };
        #[cfg(feature = "vertex-data-textures")]
        if pool_scroll { params.misc.z = k as f32; }
        let grid_height = uniform_grid_height && matches!(&grid_key, Some(RetainedKey::Grid(key)) if f32::from_bits(key.z).is_finite());
        if let Some(RetainedKey::Grid(key)) = &grid_key {
            if grid_height { params.misc.z = f32::from_bits(key.z); }
        }
        let effect = g.effect.is_some();
        if let Some((e, mesh, mat, shown)) = &mut st.slots[k] {
            if !retained {
                let exists = meshes.get(&*mesh).is_some();
                g.prims.update(&mut meshes, mesh);
                st.grid_keys[k] = if exists { grid_key } else { None };
            }
            let need = materials.get(&*mat).is_none_or(|m| m.texture != img || m.params.misc != params.misc
                || (grid_height && m.params.misc.z.to_bits() != params.misc.z.to_bits())
                || m.grid_height != grid_height || m.fog != g.fog || m.order != g.bias
                || {
                    #[cfg(feature = "vertex-data-textures")]
                    { m.pool_scroll != pool_scroll || m.vertex_bank != *if pool_scroll { pool_bank.as_ref().unwrap() } else { &dummy_bank.0 } }
                    #[cfg(not(feature = "vertex-data-textures"))]
                    { false }
                });
            if need {
                if let Some(mut m) = materials.get_mut(&*mat) {
                    m.texture = img;
                    m.params = params;
                    m.grid_height = grid_height;
                    m.fog = g.fog;
                    m.order = g.bias;
                    #[cfg(feature = "vertex-data-textures")]
                    {
                        m.pool_scroll = pool_scroll;
                        m.vertex_bank = if pool_scroll { pool_bank.as_ref().unwrap().clone() } else { dummy_bank.0.clone() };
                    }
                }
            }
            let mut ec = commands.entity(*e);
            if effect { ec.insert(DisplayEffect); } else { ec.remove::<DisplayEffect>(); }
            if !*shown {
                *shown = true;
                if let Ok(mut v) = vis.get_mut(*e) { *v = Visibility::Inherited; }
            }
            continue;
        }
        let mut mesh = Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::default());
        g.prims.write(&mut mesh);
        let mesh = meshes.add(mesh);
        let mat = materials.add(FxPrimMaterial { texture: img, fog: g.fog, params, grid_height, order: g.bias,
            #[cfg(feature = "vertex-data-textures")]
            vertex_bank: if pool_scroll { pool_bank.as_ref().unwrap().clone() } else { dummy_bank.0.clone() },
            #[cfg(feature = "vertex-data-textures")]
            retained: false,
            #[cfg(feature = "vertex-data-textures")]
            large_bank: false,
            #[cfg(feature = "vertex-data-textures")]
            pool_scroll,
        });
        let mut ec = commands.spawn((Mesh3d(mesh.clone()), MeshMaterial3d(mat.clone()), Transform::IDENTITY, NoFrustumCulling, Visibility::Inherited, Name::new(format!("sea draw {k}"))));
        if effect { ec.insert(DisplayEffect); }
        st.slots[k] = Some((ec.id(), mesh, mat, true));
        st.grid_keys[k] = grid_key;
    }
    for s in st.slots.iter_mut().skip(n) { hide(&mut vis, s); }
    #[cfg(feature = "vertex-data-textures")]
    if pool_bank_dirty {
        if let Some(mut bank) = pool_bank.as_ref().and_then(|handle| buffers.get_mut(handle)) {
            bank.data = Some(bytemuck::cast_slice(&st.pool_values).to_vec());
        }
    }
}

fn hide(vis: &mut Query<&mut Visibility>, s: &mut Option<Slot>) {
    let Some((e, _, _, shown)) = s else { return };
    if !*shown { return; }
    *shown = false;
    if let Ok(mut v) = vis.get_mut(*e) { *v = Visibility::Hidden; }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn grid_height_policy_respects_preset_and_explicit_overrides() {
        assert!(!grid_height_policy(None, false));
        assert!(grid_height_policy(None, true));
        assert!(grid_height_policy(Some("1"), false));
        assert!(!grid_height_policy(Some("0"), true));
        assert!(!grid_height_policy(Some("invalid"), true));
    }

    #[cfg(feature = "vertex-data-textures")]
    #[test]
    fn shared_pool_motion_tracks_cadence_owner_and_alpha() {
        assert!(pool_uv_value_safe(0.0) && pool_uv_value_safe(-15.5));
        assert!(!pool_uv_value_safe(f32::NAN) && !pool_uv_value_safe(f32::INFINITY));
        assert!(!pool_uv_value_safe(f32::MIN_POSITIVE) && !pool_uv_value_safe(1_000_001.0));
        let mut values = vec![[0.0, 0.0, -1.0, 0.0]; 2];
        let mut stamps = vec![None; 2];
        let key = PoolKey { port: 3, owner: 7, pass: 2, bucket: 5 };
        let m = pool_motion([0.75, -0.25], Some(128));
        assert_eq!(m, [0.75, -0.25, 1.0, 0.0]);
        assert!(update_pool_motion(&mut values, &mut stamps, 0, key.clone(), m, false));
        assert!(!update_pool_motion(&mut values, &mut stamps, 0, key.clone(), pool_motion([9.0, 9.0], Some(0)), false));
        assert_eq!(values[0], m, "motion holds within the bucket");
        assert!(update_pool_motion(&mut values, &mut stamps, 0, key.clone(), pool_motion([9.0, 9.0], Some(0)), true));
        assert_eq!(values[0], [9.0, 9.0, 0.0, 0.0], "rebuilt geometry publishes live motion");
        let mut next = key.clone(); next.bucket += 1;
        assert!(update_pool_motion(&mut values, &mut stamps, 0, next.clone(), pool_motion([-1.0, 2.0], None), false));
        assert_eq!(values[0], [-1.0, 2.0, -1.0, 0.0]);
        next.owner += 1;
        assert!(update_pool_motion(&mut values, &mut stamps, 0, next, pool_motion([0.0; 2], Some(255)), false));
        assert_eq!(values[0][2], 255.0 / 128.0);
        assert!(update_pool_motion(&mut values, &mut stamps, 1, key, pool_motion([0.0; 2], Some(0)), false));
        assert_eq!(values[1][2], 0.0, "slot reassignment has its own motion");
    }

    #[test]
    fn ocean_reuse_requires_matching_geometry_inputs_and_every_owned_mesh() {
        let key = OceanKey { port: 3, owner: 7, bucket: 5, pvars: [0; 0x30], camera: [0; 3], rows: [[0; 3]; 2], surface: true };
        let cached = OceanCached { key: key.clone(), generation: 19, passes: vec![(4, false), (5, true)] };
        let slots = [OceanSlotKey { port: 3, owner: 7, pass: 0, generation: 19 },
            OceanSlotKey { port: 3, owner: 7, pass: 1, generation: 19 }];
        let live = |pass: usize, expected: &OceanSlotKey| slots.get(pass) == Some(expected);
        assert!(reusable_ocean(&cached, &key, live));
        assert!(!reusable_ocean(&cached, &key, |pass, expected| pass != 1 && live(pass, expected)));
        assert!(!reusable_ocean(&OceanCached { generation: 20, ..cached.clone() }, &key, live));
        assert!(!reusable_ocean(&cached, &key, |pass, expected| slots.get(1 - pass) == Some(expected)), "shifted passes must rebuild");
        let mut disappeared = cached.clone();
        disappeared.key.surface = false;
        disappeared.generation = 20;
        assert!(!reusable_ocean(&disappeared, &key, live), "surface reappearance must rebuild");
        let mut changes = Vec::new();
        let mut next = key.clone(); next.port += 1; changes.push(next);
        let mut next = key.clone(); next.owner += 1; changes.push(next);
        let mut next = key.clone(); next.bucket += 1; changes.push(next);
        let mut next = key.clone(); next.pvars[7] = 1; changes.push(next);
        let mut next = key.clone(); next.camera[0] = 1; changes.push(next);
        let mut next = key.clone(); next.rows[1][2] = 1; changes.push(next);
        let mut next = key.clone(); next.surface = false; changes.push(next);
        for changed in changes { assert!(!reusable_ocean(&cached, &changed, live)); }
    }

    #[test]
    fn pool_reuse_tracks_owner_pass_cadence_and_resets() {
        let key = PoolKey { port: 2, owner: 7, pass: 3, bucket: 5 };
        let old = RetainedKey::Pool(key.clone());
        assert!(reusable_pool(&key, Some(&old), true, true, Some(20), 21));
        assert!(!reusable_pool(&key, Some(&old), true, false, Some(20), 21));
        assert!(!reusable_pool(&key, Some(&old), false, true, Some(20), 21));
        assert!(!reusable_pool(&key, Some(&old), true, true, Some(21), 20));
        assert!(!reusable_pool(&key, Some(&old), true, true, None, 21));
        for changed in [PoolKey { owner: 8, ..key.clone() }, PoolKey { pass: 4, ..key.clone() }, PoolKey { bucket: 6, ..key.clone() }] {
            assert!(!reusable_pool(&changed, Some(&old), true, true, Some(20), 21));
        }
        // A pass can be absent during the rewind and return in the same
        // bucket; no stale key from the old timeline may survive.
        let mut keys = vec![Some(old)];
        invalidate_rewound_keys(&mut keys, Some(23), 20);
        assert!(keys.is_empty());
    }

    #[test]
    fn half_rate_animation_updates_on_first_bucket_change_and_reset() {
        assert!(animation_due(None, 1, true));
        assert!(!animation_due(Some(1), 3, true));
        assert!(animation_due(Some(1), 5, true));
        assert!(!animation_due(Some(5), 7, true));
        assert!(animation_due(Some(5), 1, true));
        assert!(animation_due(Some(3), 1, true));
        assert!(animation_due(Some(1), 1, false));
    }

    #[test]
    fn grid_reuse_requires_the_same_visible_blocks_and_live_mesh() {
        let grid = rc_formats::sea::LiquidGrid {
            addr: 0, origin: [0.0; 3], cull_dist2: 2500.0, cell: [10.0, 10.0], cells: [14, 7],
            fog: [0.0; 4], fog_rgb: [0; 3], period: 1, flags: vec![1, 1],
            colours: vec![[0; GRID_STRIP_LEN]; 2], tex: 0, frames: 1,
        };
        assert_eq!(visible_grid_blocks(&grid, 0.0, [35.0, 35.0, 0.0]), vec![0]);
        assert_eq!(visible_grid_blocks(&grid, 0.0, [70.0, 35.0, 0.0]), vec![0, 1]);
        assert_eq!(visible_grid_blocks(&grid, 0.0, [85.0, 35.0, 0.0]), vec![1]); // strict distance boundary
        let key = GridKey { port: 0, scale: 1.0f32.to_bits(), z: 0.0f32.to_bits(), alpha: 32, visible: vec![0] };
        assert!(reusable_grid(&key, Some(&key), true, false));
        assert!(!reusable_grid(&key, Some(&key), false, false));
        assert!(!reusable_grid(&key, None, true, false));
        let shifted = GridKey { z: 1.0f32.to_bits(), ..key.clone() };
        assert!(reusable_grid(&shifted, Some(&key), true, true), "live uniform height permits reuse");
        assert!(!reusable_grid(&shifted, Some(&key), false, true), "missing mesh still rebuilds");
        for changed in [
            GridKey { port: 1, ..key.clone() },
            GridKey { scale: 2.0f32.to_bits(), ..key.clone() },
            GridKey { z: 1.0f32.to_bits(), ..key.clone() },
            GridKey { alpha: 64, ..key.clone() },
            GridKey { visible: vec![0, 1], ..key.clone() },
            GridKey { visible: Vec::new(), ..key.clone() },
        ] {
            assert!(!reusable_grid(&changed, Some(&key), true, false));
            if changed.z == key.z { assert!(!reusable_grid(&changed, Some(&key), true, true)); }
        }
        let empty = GridKey { visible: Vec::new(), ..key };
        assert!(!reusable_grid(&empty, Some(&empty), true, true));
    }

    #[test]
    fn grid_owner_weak_token_detects_copy_on_write() {
        let mut data = std::sync::Arc::new(rc_game::water::world::LevelWaterData::default());
        let old = std::sync::Arc::downgrade(&data);
        assert!(std::sync::Weak::ptr_eq(&old, &std::sync::Arc::downgrade(&data)));
        std::sync::Arc::make_mut(&mut data).light_xy[0] = 1.0;
        assert!(!std::sync::Weak::ptr_eq(&old, &std::sync::Arc::downgrade(&data)));
    }

    #[test]
    fn tween_is_per_byte_and_truncates() {
        assert_eq!(tween(0.0, 0x1020_3040, 0xffff_ffff), 0x1020_3040);
        assert_eq!(tween(1.0, 0x1020_3040, 0xffff_ffff), 0xffff_ffff);
        // 0x40·0.5 + 0x41·0.5 = 64.5 → 64.
        assert_eq!(tween(0.5, 0x40, 0x41) & 0xff, 0x40);
    }

    #[test]
    fn grid_image_blends_two_frames_by_the_tick() {
        let clut = |c: [u8; 4]| { let mut v = vec![0u8; 1024]; v[..4].copy_from_slice(&c); v };
        let f = GridFrames { frames: vec![(vec![0; 4], clut([0, 0, 0, 0])), (vec![0; 4], clut([100, 200, 40, 0]))] };
        let mut px = Vec::new();
        // period 10, tick 5: frames 0 → 1 at t = 0.5.
        grid_image(&f, 10, 5, &mut px);
        assert_eq!(&px[..4], &[50, 100, 20, 0x80]);
        // tick 15: frames 1 → 0 at 0.5.
        grid_image(&f, 10, 15, &mut px);
        assert_eq!(&px[..4], &[50, 100, 20, 0x80]);
    }

    #[test]
    fn weighted_palette_matches_per_pixel_blending() {
        let indices_a: Vec<u8> = (0..4096).map(|i| (i * 37) as u8).collect();
        let indices_b: Vec<u8> = (0..4096).map(|i| (i * 71 + i / 256) as u8).collect();
        let palette_a: Vec<u8> = (0..1024).map(|i| (i * 13 + i / 4) as u8).collect();
        let palette_b: Vec<u8> = (0..1024).map(|i| (i * 29 + i / 7) as u8).collect();
        let frames = GridFrames { frames: vec![(indices_a, palette_a), (indices_b, palette_b)] };
        for counter in [0, 1, 7, 15, 29, 30, 47, 59, 12345] {
            let mut actual = Vec::new();
            grid_image(&frames, 30, counter, &mut actual);
            let q = counter / 30;
            let t = counter as f32 / 30.0 - q as f32;
            let (a, b) = (&frames.frames[(q % 2) as usize], &frames.frames[((q + 1) % 2) as usize]);
            let mut expected = Vec::new();
            for (&ia, &ib) in a.0.iter().zip(&b.0) {
                for c in 0..3 {
                    expected.push((a.1[4 * ia as usize + c] as f32 * (1.0 - t) + b.1[4 * ib as usize + c] as f32 * t) as u8);
                }
                expected.push(0x80);
            }
            assert_eq!(actual, expected, "tick {counter}");
        }
    }
}
