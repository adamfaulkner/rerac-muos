//! The game's byte-backed shader data, with the same CPU update API on both paths.

#[cfg(not(feature = "vertex-data-textures"))]
pub use bevy::render::storage::ShaderBuffer;

#[cfg(feature = "vertex-data-textures")]
pub use crate::vertex_data::VertexDataBuffer as ShaderBuffer;

/// The 256 two-component boot normals fit exactly in 128 uniform vec4s.
/// The ordinary storage representation keeps the same original byte layout.
pub fn actor_normals(bytes: &[u8]) -> ShaderBuffer {
    assert_eq!(bytes.len(), 256 * 8);
    #[allow(unused_mut)]
    let mut buffer = ShaderBuffer::new(bytes, bevy::asset::RenderAssetUsages::RENDER_WORLD);
    #[cfg(feature = "vertex-data-textures")]
    { buffer.buffer_description.usage = bevy::render::render_resource::BufferUsages::UNIFORM
        | bevy::render::render_resource::BufferUsages::COPY_DST; }
    buffer
}
