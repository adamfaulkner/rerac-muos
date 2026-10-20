// Exact packed boot normal lookup on devices without vertex storage buffers.
#define_import_path rerac::actor_data

struct ActorNormals { packed: array<vec4<u32>, 128>, }
@group(#{MATERIAL_BIND_GROUP}) @binding(5) var<uniform> actor_normals: ActorNormals;

fn actor_normal(index: u32) -> vec2<f32> {
    if index >= 256u { return vec2<f32>(0.0); }
    let packed = actor_normals.packed[index / 2u];
    return bitcast<vec2<f32>>(select(packed.xy, packed.zw, index % 2u == 1u));
}
