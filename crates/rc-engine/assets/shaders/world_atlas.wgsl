#define_import_path rerac::world_atlas

// Metadata: layer[0:7], clamp S/T[8:9], signed mip bias + 8[10:13],
// maximum mip[14:17], array-batching enabled[31]. Zero is the one-layer fallback.
fn sample_atlas(tex: texture_2d_array<f32>, tex_sampler: sampler,
    coordinates: vec2<f32>, lod: f32, maximum: f32, duv: vec4<f32>, mode: f32, metadata: u32) -> vec4<f32> {
    let enabled = (metadata & 0x80000000u) != 0u;
    let bias = select(0.0, f32(i32((metadata >> 10u) & 15u) - 8), enabled);
    let mxl = select(maximum, f32((metadata >> 14u) & 15u), enabled);
    let l = lod + bias;
    let level = select(clamp(floor(l + 0.5), 0.0, mxl), clamp(l, 0.0, mxl), mode > 0.5);
    var uv = coordinates;
    if enabled {
        var clamp_level = ceil(level);
        if mode > 1.5 {
            let gradient = max(dot(duv.xy, duv.xy), dot(duv.zw, duv.zw)) * 128.0 * 128.0;
            clamp_level = ceil(clamp(0.5 * log2(max(gradient, 0.000001)), 0.0, mxl));
        }
        let edge = 0.5 * exp2(clamp_level) / 128.0;
        if (metadata & 256u) != 0u { uv.x = clamp(uv.x, edge, 1.0 - edge); }
        if (metadata & 512u) != 0u { uv.y = clamp(uv.y, edge, 1.0 - edge); }
    }
    let layer = i32(metadata & 255u);
    if mode > 1.5 { return textureSampleGrad(tex, tex_sampler, uv, layer, duv.xy, duv.zw); }
    return textureSampleLevel(tex, tex_sampler, uv, layer, level);
}
