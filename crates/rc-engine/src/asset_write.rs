//! **Port-only: writes to GPU-backed assets that only count when something changed.** Every `Assets::get_mut` marks the
//! asset modified, and Bevy then uploads it again (a `ShaderBuffer` through `queue.write_buffer`, which allocates a
//! staging buffer per write; a `Mesh` through the mesh allocator, its vertices and its indices): the systems that
//! rebuild a buffer every frame would upload it every frame even when the bytes are the same. [`set_buffer`] compares
//! first and copies in place.

use bevy::prelude::*;
use crate::render_data::ShaderBuffer;

/// Sets `h`'s contents to `bytes` unless they already are (no change, no upload); true when it wrote.
pub fn set_buffer(buffers: &mut Assets<ShaderBuffer>, h: &Handle<ShaderBuffer>, bytes: &[u8]) -> bool {
    #[cfg(feature = "vertex-data-textures")]
    if buffers.get(h).is_some_and(ShaderBuffer::sparse_updates) {
        if buffers.get(h).and_then(ShaderBuffer::source_bytes) == Some(bytes) { return false; }
        let Some(mut buffer) = buffers.get_mut(h) else { return false };
        buffer.set_streamed_bytes(bytes);
        return true;
    }
    if buffers.get(h).and_then(|b| b.data.as_deref()).is_some_and(|d| d == bytes) { return false; }
    let Some(mut b) = buffers.get_mut(h) else { return false };
    match b.data.as_mut() {
        Some(d) if d.len() == bytes.len() => d.copy_from_slice(bytes),
        _ => {
            #[cfg(feature = "vertex-data-textures")]
            let copy = crate::vertex_data::copy_upload_bytes(bytes);
            #[cfg(not(feature = "vertex-data-textures"))]
            let copy = bytes.to_vec();
            b.data = Some(copy);
        }
    }
    true
}

/// Palette producer knows the ranges it changed. Trust them only while the
/// asset still holds exactly the snapshot that producer last published.
#[cfg(feature = "vertex-data-textures")]
pub fn set_buffer_with_dirty_ranges(
    buffers: &mut Assets<ShaderBuffer>, h: &Handle<ShaderBuffer>, bytes: &[u8],
    ranges: &[std::ops::Range<usize>], last: &mut Option<std::sync::Weak<crate::vertex_data::UploadSnapshot>>,
) -> bool {
    let trusted = buffers.get(h).is_some_and(|buffer| {
        buffer.sparse_updates() && last.as_ref().is_some_and(|token| buffer.snapshot_matches(token))
            && buffer.source_bytes().is_some_and(|old| old.len() == bytes.len())
            && ranges.iter().all(|range| range.start <= range.end && range.end <= bytes.len())
    });
    let changed = if trusted {
        let old = buffers.get(h).and_then(ShaderBuffer::source_bytes).unwrap();
        if ranges.iter().any(|range| old[range.clone()] != bytes[range.clone()]) {
            let Some(mut buffer) = buffers.get_mut(h) else { *last = None; return false };
            buffer.set_streamed_bytes_with_hint(bytes, ranges);
            true
        } else { false }
    } else {
        set_buffer(buffers, h, bytes)
    };
    *last = buffers.get(h).and_then(ShaderBuffer::snapshot_token);
    changed
}
