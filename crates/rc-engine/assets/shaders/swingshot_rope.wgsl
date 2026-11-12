// Rope vertices are already in world space (rope_mesh, identity entity transform).
// Keep the unlit sRGB texture, doubled GS alpha and ordinary alpha blending;
// importing the PBR fragment would compile unused, unsupported shadow sampling.
#import bevy_pbr::{forward_io::Vertex, mesh_view_bindings::view}

@group(#{MATERIAL_BIND_GROUP}) @binding(0) var rope_texture: texture_2d<f32>;
@group(#{MATERIAL_BIND_GROUP}) @binding(1) var rope_sampler: sampler;

struct RopeVertexOutput {
    @builtin(position) position: vec4<f32>,
    @location(0) uv: vec2<f32>,
}

@vertex
fn vertex(v: Vertex) -> RopeVertexOutput {
    var out: RopeVertexOutput;
    out.position = view.clip_from_world * vec4<f32>(v.position, 1.0);
    out.uv = v.uv;
    return out;
}

@fragment
fn fragment(v: RopeVertexOutput) -> @location(0) vec4<f32> {
    return textureSample(rope_texture, rope_sampler, v.uv);
}
