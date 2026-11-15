#import bevy_core_pipeline::fullscreen_vertex_shader::FullscreenVertexOutput

@group(0) @binding(0) var frame_texture: texture_2d<f32>;
@group(0) @binding(1) var frame_sampler: sampler;

@fragment
fn fragment(in: FullscreenVertexOutput) -> @location(0) vec4<f32> {
    // The completed frame is opaque to the display, regardless of GS alpha.
    let pixel = textureSample(frame_texture, frame_sampler, in.uv);
#ifdef RERAC_HANDHELD_BRIGHTER
    return vec4<f32>(pow(max(pixel.rgb, vec3<f32>(0.0)), vec3<f32>(0.60)), 1.0);
#else ifdef RERAC_HANDHELD_BRIGHT
    return vec4<f32>(pow(max(pixel.rgb, vec3<f32>(0.0)), vec3<f32>(0.75)), 1.0);
#else
    return vec4<f32>(pixel.rgb, 1.0);
#endif
}
