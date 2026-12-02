// Tie pass: instanced class meshes, colour = the instance's LightTies slot table, GS TFX = MODULATE,
// GS fog (one F per instance), GS mip rule. Rust side: tie_render.rs; lighting: rc_formats::tie_light.
//
// Instance data (`insts[mesh tag]`): the class -> Bevy-world matrix (the game's column-major instance
// matrix with game_to_bevy applied after it; it may scale, shear and mirror, so the entity transform is
// not used for positions), the bounding-sphere centre (Bevy world) with the draw distance in w, the radius,
// and 64 packed RGBA8 colours (0x80 = 1.0).
//
// Per-frame TieProc decision (`lods[2 * mesh tag]`, tie_lod.rs): x = LOD (3 = culled) | F << 8, y = k,
// z = VU qw4.w = 256k, w = qw4.z = 256 - 256k (f32 bits). The next word is the wind shear
// (`lods[2 * mesh tag + 1].xy` = sx, sy, f32 bits; 0 without sway): TieProc shears the instance columns
// `x += sx·z, y += sy·z` (world Z up, about the origin), applied here to the morphed position. Vertices of the
// other LODs are dropped; VU1 program 13507 writes the same F for every vertex of an instance (qw 5.w).
// Fat vertices (13507 L25..L39): position + k * delta (`mulx.xyz vf05, vf05, vf27`, `add.xyzw vf05, vf05,
// vf28`); colour per lane = low byte of avg * w + c0 * z with avg = (c1 + c2) * 0.5, all in VU floats
// (`mulay/maddy vf29, vf30, vf27`, `mulaw ACC, vf29, vf27`, `maddz vf11, vf11, vf27`), palette lanes
// 0x4b000000 + byte. Dinky vertices: the slot colour as is (`lq vf11, 838(vi09)`).
// Texture: same GS rules as tfrag.wgsl (MODULATE, raw display-encoded bytes, As = At * Af >> 7, mip level
// round(log2(z / 32) + K) clamped to 0..MXL).
// Point lights (`LightTies`' third light, crate::world_lights): when the instance's nibble list names any, each slot
// colour the vertex reads (c0, and c1 / c2 of a fat vertex, before the VU blend) gets the merged light on its class
// normal added, clamped at 243. With an empty list (0xffff) nothing changes. The class normals ride in the
// instance record, the lists (one vec4 per instance, x) and the bank (16 vec4, f32 bits) after the per-frame LOD
// words (no bindings of their own: a changed material layout reorders draws and changes lightless frames).

#import bevy_pbr::{
    mesh_functions,
    view_transformations::{position_world_to_clip, position_world_to_view},
}
#import rerac::world_lights::{WorldLight, NO_LIGHTS, InstanceLight, instance_light, instance_lit_packed}

struct TieFog {
    color: vec4<f32>,
    params: vec4<f32>,
    // x: the texture option (crate::graphics; sample_world).
    tex_mode: vec4<f32>,
}

struct TieParams {
    // x = near (32), y = MXL, z = 1: tint by LOD.
    misc: vec4<f32>,
}

struct TieInst {
    model: mat4x4<f32>,
    // xyz = bounding-sphere centre (Bevy world), w = draw distance (world units).
    centre: vec4<f32>,
    // x = bounding radius (world units).
    misc: vec4<f32>,
    colors: array<u32, 64>,
    // The class normals (s16: x | y << 16, z) the point lights use.
    normals: array<vec2<u32>, 64>,
}

#ifdef RERAC_VERTEX_DATA_TEXTURES
#import rerac::world_atlas::sample_atlas
@group(#{MATERIAL_BIND_GROUP}) @binding(0) var tex: texture_2d_array<f32>;
#else
@group(#{MATERIAL_BIND_GROUP}) @binding(0) var tex: texture_2d<f32>;
#endif
@group(#{MATERIAL_BIND_GROUP}) @binding(1) var tex_sampler: sampler;
#ifdef RERAC_VERTEX_DATA_TEXTURES
@group(#{MATERIAL_BIND_GROUP}) @binding(2) var<uniform> fog: TieFog;
#else
@group(#{MATERIAL_BIND_GROUP}) @binding(2) var<storage, read> fog: TieFog;
#endif
@group(#{MATERIAL_BIND_GROUP}) @binding(3) var<uniform> params: TieParams;
#ifdef RERAC_VERTEX_DATA_TEXTURES
@group(#{MATERIAL_BIND_GROUP}) @binding(4) var insts_data: texture_2d<u32>;
#else
@group(#{MATERIAL_BIND_GROUP}) @binding(4) var<storage, read> insts: array<TieInst>;
#endif

#ifdef RERAC_VERTEX_DATA_TEXTURES
@group(#{MATERIAL_BIND_GROUP}) @binding(5) var lods_data: texture_2d<u32>;
#else
@group(#{MATERIAL_BIND_GROUP}) @binding(5) var<storage, read> lods: array<vec4<u32>>;
#endif

#ifdef RERAC_FIXED_BAKED_TIE
// Fixed baked geometry needs only TieProc's LOD and fog word. The compacted
// index stream already selected each instance's geometry, and the 16 KiB
// uniform bank avoids a vertex-data texture fetch for every remaining vertex.
// Two 16-bit LOD/fog records share each word, so Kerwan's 5105 ties fit.
struct FixedTieLodBank { words: array<vec4<u32>, 1024>, }
@group(#{MATERIAL_BIND_GROUP}) @binding(6) var<uniform> fixed_tie_lods: FixedTieLodBank;
#endif

#ifdef RERAC_VERTEX_DATA_TEXTURES
#import rerac::vertex_data::{data_words, data_u32, data_vec2u, data_record_vec4u, data_vec2f, data_vec3f, data_record_vec4f, data_record_mat4f}
#endif

fn read_fog() -> TieFog {
    return fog;
}

#ifdef RERAC_VERTEX_DATA_TEXTURES
struct TieTextureInst { model: mat4x4<f32>, centre: vec4<f32>, misc: vec4<f32>, }
fn read_inst(index: u32) -> TieTextureInst {
    let o = index * 216u;
    return TieTextureInst(data_record_mat4f(insts_data, o), data_record_vec4f(insts_data, o + 16u), data_record_vec4f(insts_data, o + 20u));
}
#endif

fn read_inst_color(instance: u32, index: u32) -> u32 {
#ifdef RERAC_VERTEX_DATA_TEXTURES
    if index >= 64u { return 0u; }
    return data_u32(insts_data, instance * 216u + 24u + index);
#else
    return insts[instance].colors[index];
#endif
}

fn read_inst_normal(instance: u32, index: u32) -> vec2<u32> {
#ifdef RERAC_VERTEX_DATA_TEXTURES
    if index >= 64u { return vec2<u32>(0u); }
    return data_vec2u(insts_data, instance * 216u + 88u + index * 2u);
#else
    return insts[instance].normals[index];
#endif
}

fn read_inst_model(instance: u32) -> mat4x4<f32> {
#ifdef RERAC_VERTEX_DATA_TEXTURES
    return data_record_mat4f(insts_data, instance * 216u);
#else
    return insts[instance].model;
#endif
}

fn lods_length() -> u32 {
#ifdef RERAC_VERTEX_DATA_TEXTURES
    return data_words(lods_data) / 4u;
#else
    return arrayLength(&lods);
#endif
}

fn read_lod(index: u32) -> vec4<u32> {
#ifdef RERAC_VERTEX_DATA_TEXTURES
    return data_record_vec4u(lods_data, index * 4u);
#else
    return lods[index];
#endif
}


// The texture option (crate::graphics, `read_fog().tex_mode.x`): 0 Original = the GS level round(L) clamped to 0..MXL (one
// level, bilinear inside it); 1 Smooth = L unrounded, the two nearest levels blended by the sampler (no switch line);
// 2 Sharp = the GPU's own level from the UV footprint `duv` (dx, dy), anisotropic. The sampler's mip filter is linear:
// an integer level reads that level alone, as the GS does.
fn sample_world(uv: vec2<f32>, l: f32, mxl: f32, duv: vec4<f32>, metadata: u32) -> vec4<f32> {
#ifdef RERAC_ORIGINAL_TEXTURES
    let mode = 0.0;
#else
    let mode = read_fog().tex_mode.x;
#endif
#ifdef RERAC_VERTEX_DATA_TEXTURES
    return sample_atlas(tex, tex_sampler, uv, l, mxl, duv, mode, metadata);
#else
    if mode > 1.5 {
        return textureSampleGrad(tex, tex_sampler, uv, duv.xy, duv.zw);
    }
    let level = select(clamp(floor(l + 0.5), 0.0, mxl), clamp(l, 0.0, mxl), mode > 0.5);
    return textureSampleLevel(tex, tex_sampler, uv, level);
#endif
}

// `lods` = 2n instance words (decision, sway), n (nibble list, -, -, -), then the bank.
fn tie_count() -> u32 { return (lods_length() - 16u) / 3u; }

fn bank() -> array<WorldLight, 8> {
    let b = 3u * tie_count();
    var ls: array<WorldLight, 8>;
    for (var k = 0u; k < 8u; k += 1u) {
        ls[k] = WorldLight(bitcast<vec4<f32>>(read_lod(b + 2u * k)), bitcast<vec4<f32>>(read_lod(b + 2u * k + 1u)));
    }
    return ls;
}

// Slot `j`'s colour with the instance's merged point light.
fn lit_slot(rgba: u32, j: u32, il: InstanceLight, tag: u32) -> u32 {
    let p = read_inst_normal(tag, j);
    let n = vec3<f32>(f32(bitcast<i32>(p.x << 16u) >> 16u), f32(bitcast<i32>(p.x) >> 16u), f32(bitcast<i32>(p.y << 16u) >> 16u)) / 32768.0;
    return instance_lit_packed(rgba, il, n, read_inst_model(tag), 243.0);
}

struct TieVertex {
    @builtin(instance_index) instance_index: u32,
    @location(0) position: vec3<f32>,
    @location(1) uv: vec2<f32>,
    // light slot | TEX1 K (s12, 1/16) << 20
    @location(2) info: u32,
    // The compact baked path stores LOD with the instance tag and draws
    // the retail endpoint without a distance morph.
#ifdef RERAC_FIXED_BAKED_TIE
#else
    // morph slot 1 | slot 2 << 6 | fat << 12 | LOD << 13
    @location(3) morph: u32,
    @location(4) delta: vec3<f32>,
#endif
#ifdef RERAC_VERTEX_DATA_TEXTURES
    @location(5) texture_meta: u32,
#endif
#ifdef RERAC_FIXED_BAKED_TIE
    @location(6) baked: vec2<u32>,
#else
#ifdef RERAC_BAKED_TIE
    @location(6) baked: vec4<u32>,
#endif
#endif
}

struct TieVertexOutput {
    @builtin(position) position: vec4<f32>,
    @location(0) uv: vec2<f32>,
#ifdef RERAC_GLES
    @location(1) color: vec4<f32>,
#else
    @location(1) @interpolate(linear) color: vec4<f32>,
#endif
    @location(2) @interpolate(flat) fog: f32,
    // Camera depth in raw units, perspective-correct (= n / Q per pixel).
    @location(3) depth: f32,
    @location(4) @interpolate(flat) k: f32,
    // Debug tint: 0 none, 1 LOD 1, 2 LOD 2.
    @location(5) @interpolate(flat) tint: u32,
#ifdef RERAC_VERTEX_DATA_TEXTURES
    @location(6) @interpolate(flat) texture_meta: u32,
#endif
}

#ifdef RERAC_NATIVE_MATH
// Q24 weights sum to exactly one. The weighted sum fits in u32 even when
// both source colors are 255, so the low color byte never wraps.
fn fixed_fat_lane(c0: u32, c1: u32, c2: u32, phase: u32) -> u32 {
    let average = (c1 + c2) >> 1u;
    return (c0 * (16777216u - phase) + average * phase) >> 24u;
}
#else
// VU FMAC product of two non-negative floats, truncated (rc_formats ps2::mul; tie_lod::vu_mul).
fn vu_mul(a: u32, b: u32) -> u32 {
    let ea = i32((a >> 23u) & 0xffu);
    let eb = i32((b >> 23u) & 0xffu);
    if (ea == 0 || eb == 0) { return 0u; }
    let ma = (a & 0x7fffffu) | 0x800000u;
    let mb = (b & 0x7fffffu) | 0x800000u;
    let ah = ma >> 12u;
    let al = ma & 0xfffu;
    let bh = mb >> 12u;
    let bl = mb & 0xfffu;
    let mid = ah * bl + al * bh;
    let low = ((mid & 0xfffu) << 12u) + al * bl;
    let top = ah * bh + (mid >> 12u) + (low >> 24u);
    var m = top;
    var e = ea + eb - 126;
    if (top < 0x800000u) {
        m = (top << 1u) | ((low >> 23u) & 1u);
        e = ea + eb - 127;
    }
    if (e < 1) { return 0u; }
    if (e > 255) { return 0x7fffffffu; }
    return (u32(e) << 23u) | (m & 0x7fffffu);
}

// VU FMAC sum of two non-negative floats, truncated (ps2::add; tie_lod::vu_add).
fn vu_add(a: u32, b: u32) -> u32 {
    let ea = i32(a >> 23u);
    let eb = i32(b >> 23u);
    if (ea == 0) { return b; }
    if (eb == 0) { return a; }
    var hi = a;
    var lo = b;
    var eh = ea;
    var el = eb;
    if (eb > ea) {
        hi = b;
        lo = a;
        eh = eb;
        el = ea;
    }
    let d = u32(eh - el);
    if (d >= 25u) { return hi; }
    let s = ((hi & 0x7fffffu) | 0x800000u) + (((lo & 0x7fffffu) | 0x800000u) >> d);
    if (s >= 0x1000000u) { return (u32(eh + 1) << 23u) | ((s >> 1u) & 0x7fffffu); }
    return (u32(eh) << 23u) | (s & 0x7fffffu);
}
// One colour lane of a fat vertex (tie_lod::vu_fat_color): bytes c0, c1, c2, weights w, z (f32 bits).
fn vu_fat_lane(c0: u32, c1: u32, c2: u32, w: u32, z: u32) -> u32 {
    let avg = vu_add(vu_mul(0x4b000000u | c1, 0x3f000000u), vu_mul(0x4b000000u | c2, 0x3f000000u));
    return vu_add(vu_mul(avg, w), vu_mul(0x4b000000u | c0, z)) & 0xffu;
}
#endif

@vertex
fn vertex(v: TieVertex) -> TieVertexOutput {
    var out: TieVertexOutput;
#ifdef RERAC_FIXED_BAKED_TIE
    let tag = v.baked.y >> 2u;
    let vlod = v.baked.y & 3u;
#else
#ifdef RERAC_BAKED_TIE
    let tag = v.baked.w;
#else
    let tag = mesh_functions::get_tag(v.instance_index);
#endif
    let vlod = (v.morph >> 13u) & 3u;
#endif
#ifdef RERAC_FIXED_BAKED_TIE
    let word = tag >> 1u;
    let packed = fixed_tie_lods.words[word >> 2u][word & 3u];
    let lod = vec4<u32>((packed >> ((tag & 1u) * 16u)) & 0xffffu, 0u, 0u, 0u);
#else
    let lod = read_lod(2u * tag);
#endif
    if ((lod.x & 3u) != vlod) {
        // Reject other LODs before fetching the instance matrix/centre.
        out.position = vec4<f32>(2.0, 2.0, 2.0, 1.0);
        return out;
    }
#ifdef RERAC_FIXED_BAKED_TIE
    let world = v.position;
#else
    let k = bitcast<f32>(lod.y);
#ifdef RERAC_BAKED_TIE
    let pos = v.position + k * v.delta;
    let sw = bitcast<vec2<f32>>(read_lod(2u * tag + 1u).xy);
    let origin = read_inst_model(tag)[3].xyz;
    let height = pos.y - origin.y;
    let world = pos + vec3<f32>(sw.x * height, 0.0, -sw.y * height);
#else
    #ifdef RERAC_VERTEX_DATA_TEXTURES
    var inst_value = read_inst(tag);
    let inst = &inst_value;
    #else
    let inst = &insts[tag];
    #endif
    let pos = v.position + k * v.delta;
    let sw = bitcast<vec2<f32>>(read_lod(2u * tag + 1u).xy);
    var world: vec3<f32>;
    if (sw.x != 0.0 || sw.y != 0.0) {
        var off = ((*inst).model * vec4<f32>(pos, 0.0)).xyz;
        off = vec3<f32>(off.x + sw.x * off.y, off.y, off.z - sw.y * off.y);
        world = off + (*inst).model[3].xyz;
    } else {
        world = ((*inst).model * vec4<f32>(pos, 1.0)).xyz;
    }
#endif
#endif
    out.position = position_world_to_clip(world);
    out.uv = v.uv;
#ifdef RERAC_FIXED_BAKED_TIE
    out.color = unpack4x8unorm(v.baked.x) * (255.0 / 128.0);
#else
#ifdef RERAC_BAKED_TIE
    var c0 = v.baked.x;
#else
    var c0 = read_inst_color(tag, v.info & 63u);
    let list = read_lod(2u * tie_count() + tag).x & 0xffffu;
    var il = InstanceLight(vec3<f32>(0.0), vec3<f32>(0.0), 0.0, false);
    if (list != NO_LIGHTS) {
        il = instance_light(list, bank(), (*inst).centre.xyz);
        if (il.hit) { c0 = lit_slot(c0, v.info & 63u, il, tag); }
    }
#endif
    var rgba = c0;
#ifdef RERAC_BAKED_TIE
    var baked_color = round(unpack4x8unorm(c0) * 255.0);
#endif
    // A fixed LOD has weights (0,256), whose exact VU result is c0.
    // Avoid the four-lane integer float emulation for these static colors.
    // Morphing vertices retain the original bit-exact calculation below.
    if (((v.morph >> 12u) & 1u) != 0u && (lod.z != 0u || lod.w != 0x43800000u)) {
#ifdef RERAC_BAKED_TIE
        var c1 = v.baked.y;
        var c2 = v.baked.z;
#else
        var c1 = read_inst_color(tag, v.morph & 63u);
        var c2 = read_inst_color(tag, (v.morph >> 6u) & 63u);
        if (il.hit) {
            c1 = lit_slot(c1, v.morph & 63u, il, tag);
            c2 = lit_slot(c2, (v.morph >> 6u) & 63u, il, tag);
        }
#endif
#ifdef RERAC_BAKED_TIE
        // Handheld quality tradeoff: blend the baked palette bytes directly.
        // This avoids emulating VU floating-point operations in integer ALU
        // for every morphing vertex. Fixed colors and both endpoints remain
        // exact; intermediate morph colors may differ by a few byte steps.
        let average = floor((round(unpack4x8unorm(c1) * 255.0) + round(unpack4x8unorm(c2) * 255.0)) * 0.5);
        baked_color = floor(mix(baked_color, average, k));
#else
        rgba = 0u;
#ifdef RERAC_NATIVE_MATH
        let phase = u32(clamp(k, 0.0, 1.0) * 16777216.0);
#endif
        for (var i = 0u; i < 32u; i += 8u) {
#ifdef RERAC_NATIVE_MATH
            let lane = fixed_fat_lane((c0 >> i) & 0xffu, (c1 >> i) & 0xffu, (c2 >> i) & 0xffu, phase);
#else
            let lane = vu_fat_lane((c0 >> i) & 0xffu, (c1 >> i) & 0xffu, (c2 >> i) & 0xffu, lod.z, lod.w);
#endif
            rgba |= lane << i;
        }
#endif
    }
#ifdef RERAC_BAKED_TIE
    out.color = baked_color / 128.0;
#else
    out.color = unpack4x8unorm(rgba) * (255.0 / 128.0);
#endif
#endif
    out.depth = -position_world_to_view(world).z * 1024.0;
    out.fog = f32(lod.x >> 8u) / 255.0;
    out.k = f32(bitcast<i32>(v.info) >> 20u) / 16.0;
    out.tint = select(0u, vlod, params.misc.z > 0.5);
#ifdef RERAC_VERTEX_DATA_TEXTURES
    out.texture_meta = v.texture_meta;
#endif
#ifdef RERAC_GLES
    // Cancel perspective interpolation for the GS screen-space attributes.
    out.color *= out.position.w;
#endif
    return out;
}

fn srgb_to_linear(c: vec3<f32>) -> vec3<f32> {
    let lo = c / 12.92;
    let hi = pow((c + 0.055) / 1.055, vec3<f32>(2.4));
    return select(hi, lo, c <= vec3<f32>(0.04045));
}

@fragment
fn fragment(raw: TieVertexOutput) -> @location(0) vec4<f32> {
    var in = raw;
#ifdef RERAC_GLES
    // Fragment position.w is reciprocal clip w, not vertex clip w.
    in.color *= raw.position.w;
#endif
    let duv = vec4<f32>(dpdx(in.uv), dpdy(in.uv));
#ifdef RERAC_VERTEX_DATA_TEXTURES
    let metadata = in.texture_meta;
#else
    let metadata = 0u;
#endif
    let t = sample_world(in.uv, log2(in.depth / params.misc.x) + in.k, params.misc.y, duv, metadata);
    var rgb = min(t.rgb * in.color.rgb, vec3<f32>(1.0));
    if (read_fog().color.w > 0.5) {
        rgb = mix(read_fog().color.rgb, rgb, in.fog);
    }
    if (in.tint == 1u) { rgb = mix(rgb, vec3<f32>(1.0, 0.0, 0.0), 0.5); }
    if (in.tint == 2u) { rgb = mix(rgb, vec3<f32>(0.0, 0.2, 1.0), 0.5); }
    let a_s = min(floor(round(t.a * 255.0) * round(in.color.a * 128.0) / 128.0), 255.0);
    // GS TEST_1 alpha test (ATST GEQUAL AREF, AFAIL RGB_ONLY): which half of the split this draw is (gs_state.rs).
#ifdef GS_ATEST_PASS
    if (a_s < f32(#{GS_AREF})) { discard; }
#endif
#ifdef GS_ATEST_FAIL
    if (a_s >= f32(#{GS_AREF})) { discard; }
#endif
    return vec4<f32>(srgb_to_linear(rgb), a_s / 128.0);
}
