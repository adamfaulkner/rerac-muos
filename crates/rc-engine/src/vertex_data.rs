//! Raw vertex data on devices with no vertex-stage storage buffers.
//!
//! Keep ShaderBuffer's existing CPU bytes and update API. Its render-world
//! representation is RGBA32Uint, accessed with unfiltered textureLoad and
//! bitcasts. The first texel stores the original byte length; padding never
//! changes array lengths or permits out-of-range reads. Explicit UNIFORM
//! sources hold small shared frame constants directly in a uniform buffer.

use bevy::asset::RenderAssetUsages;
use bevy::ecs::system::{lifetimeless::SRes, SystemParamItem};
use bevy::prelude::*;
use bevy::render::render_asset::{AssetExtractionError, PrepareAssetError, RenderAsset, RenderAssetPlugin, RenderAssets};
use bevy::render::render_resource::*;
use bevy::render::renderer::{RenderDevice, RenderQueue};
use crate::render_data::ShaderBuffer;
use bevy::render::{Render, RenderApp, RenderSystems};
use std::sync::{Arc, LazyLock, Mutex, atomic::{AtomicU64, Ordering}};
use std::ops::Range;

const UPLOAD_POOL_MIN: usize = 16 * 1024;
const UPLOAD_POOL_BYTES: usize = 2 * 1024 * 1024;
const UPLOAD_POOL_ENTRIES: usize = 8;

#[derive(Default)]
struct UploadPool { buffers: Vec<Vec<u8>>, bytes: usize, reused: u64, allocated: u64 }

impl UploadPool {
    fn take(&mut self, size: usize) -> Vec<u8> {
        if size >= UPLOAD_POOL_MIN {
            let best = self.buffers.iter().enumerate().filter(|(_, bytes)| bytes.capacity() >= size)
                .min_by_key(|(_, bytes)| bytes.capacity()).map(|(index, _)| index);
            if let Some(index) = best {
                let bytes = self.buffers.swap_remove(index);
                self.bytes -= bytes.capacity();
                self.reused += 1;
                return bytes;
            }
            self.allocated += 1;
        }
        Vec::with_capacity(size)
    }

    fn put(&mut self, mut bytes: Vec<u8>) {
        let capacity = bytes.capacity();
        if !(UPLOAD_POOL_MIN..=UPLOAD_POOL_BYTES).contains(&capacity)
            || self.buffers.len() >= UPLOAD_POOL_ENTRIES || self.bytes + capacity > UPLOAD_POOL_BYTES { return; }
        bytes.clear();
        self.bytes += capacity;
        self.buffers.push(bytes);
    }
}

// Plain byte allocations only: no GPU handles or stale asset references. The
// capacity and entry limits apply to the whole process, across every asset.
static UPLOAD_POOL: LazyLock<Mutex<UploadPool>> = LazyLock::new(|| Mutex::new(UploadPool::default()));

fn upload_bytes(size: usize) -> Vec<u8> {
    if size < UPLOAD_POOL_MIN { Vec::with_capacity(size) } else { UPLOAD_POOL.lock().unwrap().take(size) }
}

fn recycle_upload_bytes<const N: usize>(buffers: [Vec<u8>; N]) {
    if !buffers.iter().any(|bytes| (UPLOAD_POOL_MIN..=UPLOAD_POOL_BYTES).contains(&bytes.capacity())) { return; }
    let mut pool = UPLOAD_POOL.lock().unwrap();
    for bytes in buffers { pool.put(bytes); }
}

pub(crate) fn copy_upload_bytes(bytes: &[u8]) -> Vec<u8> {
    let mut copy = upload_bytes(bytes.len());
    copy.extend_from_slice(bytes);
    copy
}

/// A distinct source asset prevents Bevy's ordinary buffer uploader from
/// duplicating these textures. Delegate byte construction and CPU operations
/// to the original type, preserving its static/dynamic extraction policy.
#[derive(Asset, TypePath, Debug, Default, Deref, DerefMut)]
pub struct VertexDataBuffer {
    #[deref]
    buffer: bevy::render::storage::ShaderBuffer,
    sparse_texture: bool,
    streamed: Option<Arc<UploadSnapshot>>,
}

impl Clone for VertexDataBuffer {
    fn clone(&self) -> Self {
        // Bevy clones MAIN_WORLD | RENDER_WORLD assets at the extraction
        // boundary. Reuse byte capacity while preserving an independent copy.
        Self { buffer: bevy::render::storage::ShaderBuffer {
            data: self.buffer.data.as_deref().map(copy_upload_bytes),
            buffer_description: self.buffer.buffer_description.clone(),
            asset_usage: self.buffer.asset_usage,
            copy_on_resize: self.buffer.copy_on_resize,
        }, sparse_texture: self.sparse_texture, streamed: self.streamed.clone() }
    }
}

impl VertexDataBuffer {
    pub fn new(data: &[u8], usage: RenderAssetUsages) -> Self {
        Self { buffer: bevy::render::storage::ShaderBuffer::new(data, usage), sparse_texture: false, streamed: None }
    }

    /// Opt in only the large, changing animation palette. Other assets retain
    /// their existing upload policy and do not keep a host-side GPU snapshot.
    pub(crate) fn enable_sparse_texture_updates(&mut self) {
        assert!(!self.buffer.buffer_description.usage.contains(BufferUsages::UNIFORM));
        if self.buffer.data.as_ref().is_some_and(|data| data.len() <= SNAPSHOT_LIMIT) {
            self.sparse_texture = true;
            self.streamed = self.buffer.data.take().map(|data| Arc::new(UploadSnapshot(data)));
        }
    }

    pub(crate) fn source_bytes(&self) -> Option<&[u8]> {
        self.streamed.as_ref().map(|data| data.0.as_slice()).or(self.buffer.data.as_deref())
    }

    pub(crate) fn sparse_updates(&self) -> bool { self.sparse_texture }

    /// Main-world replacement creates this frame's immutable snapshot once.
    /// Extraction clones its Arc, and later writes cannot alter queued bytes.
    pub(crate) fn set_streamed_bytes(&mut self, bytes: &[u8]) {
        assert!(self.sparse_texture);
        self.buffer.data = None;
        self.streamed = Some(Arc::new(UploadSnapshot(copy_upload_bytes(bytes))));
    }
}

const SNAPSHOT_LIMIT: usize = 1024 * 1024;
static SPARSE_FULL_BYTES: AtomicU64 = AtomicU64::new(0);
static SPARSE_WRITTEN_BYTES: AtomicU64 = AtomicU64::new(0);
static SPARSE_UPDATES: AtomicU64 = AtomicU64::new(0);
static SPARSE_REGIONS: AtomicU64 = AtomicU64::new(0);

/// A snapshot belongs to the last successfully prepared texture, so skipped
/// extraction frames, replacement and resize cannot leave an incorrect base.
#[derive(Debug)]
pub struct UploadSnapshot(Vec<u8>);

impl Drop for UploadSnapshot {
    fn drop(&mut self) { recycle_upload_bytes([std::mem::take(&mut self.0)]); }
}

/// Logical payload spans; the physical texture has one preceding header texel.
/// Each span stays in one texture row. Dense/large updates use the old path.
fn changed_rows(previous: &[u8], next: &[u8], width: u32) -> Option<Vec<Range<usize>>> {
    if width == 0 || previous.len() != next.len() || !next.len().is_multiple_of(16)
        || next.len() > SNAPSHOT_LIMIT { return None; }
    let mut regions = Vec::new();
    let mut start = 0;
    while start < next.len() {
        let physical = start / 16 + 1;
        let row_end = ((physical / width as usize + 1) * width as usize - 1) * 16;
        let end = row_end.min(next.len());
        let before = &previous[start..end];
        let after = &next[start..end];
        if before != after {
            let mut chunks = before.as_chunks::<16>().0.iter().zip(after.as_chunks::<16>().0);
            let first = chunks.clone().position(|(a, b)| a != b).unwrap();
            let last = chunks.rposition(|(a, b)| a != b).unwrap();
            regions.push(start + first * 16..start + (last + 1) * 16);
        }
        start = end;
    }
    let bytes: usize = regions.iter().map(|r| r.len()).sum();
    if regions.len() > 8 || bytes.saturating_mul(10) > next.len().saturating_mul(9) { return None; }
    Some(regions)
}

pub struct VertexDataPlugin;

impl Plugin for VertexDataPlugin {
    fn build(&self, app: &mut App) {
        app.init_asset::<ShaderBuffer>()
            .add_plugins(RenderAssetPlugin::<GpuVertexData>::default());
        app.sub_app_mut(RenderApp).add_systems(Render, report_allocations.in_set(RenderSystems::Cleanup));
    }
}

fn report_allocations(assets: Res<RenderAssets<GpuVertexData>>, mut previous: Local<Option<(usize, u64, u64)>>, mut frames: Local<u32>) {
    if crate::performance::enabled() {
        *frames += 1;
        if *frames == 60 {
            let mut pool = UPLOAD_POOL.lock().unwrap();
            println!("vertex data upload pool: {} reused, {} allocated over 60 frames; {} retained capacity bytes in {} buffers (limit {})", pool.reused, pool.allocated, pool.bytes, pool.buffers.len(), UPLOAD_POOL_BYTES);
            (pool.reused, pool.allocated) = (0, 0);
            println!("sparse palette uploads: {} partial updates/{} row spans, {} bytes written versus {} full payload bytes over 60 frames", SPARSE_UPDATES.swap(0, Ordering::Relaxed), SPARSE_REGIONS.swap(0, Ordering::Relaxed), SPARSE_WRITTEN_BYTES.swap(0, Ordering::Relaxed), SPARSE_FULL_BYTES.swap(0, Ordering::Relaxed));
            *frames = 0;
        }
    }
    if std::env::var("RC_RENDER_DIAG").as_deref() != Ok("1") { return; }
    let mut counts = (0, 0, 0);
    for (_, data) in assets.iter() {
        if let GpuVertexData::Texture { extent, byte_len, .. } = data {
            counts.0 += 1;
            counts.1 += *byte_len as u64;
            counts.2 += u64::from(extent.width) * u64::from(extent.height) * 16;
        }
    }
    if *previous != Some(counts) {
        info!("vertex data textures: {} assets, {} payload bytes, {} allocated texture bytes (current assets; excludes driver and other GPU allocations)", counts.0, counts.1, counts.2);
        *previous = Some(counts);
    }
}

fn dimensions(bytes: usize, maximum: u32) -> Result<(u32, u32), String> {
    let bytes = u32::try_from(bytes).map_err(|_| "Vertex data exceeds the 32-bit shader address space")?;
    if maximum == 0 { return Err("Device has no 2D textures".into()); }
    let texels = u64::from(bytes).div_ceil(16) + 1;
    // A power-of-two row makes every shader lookup use masks/shifts instead
    // of division by a runtime texture dimension. Keep small assets compact.
    let maximum_width = 1u32 << (31 - maximum.min(2048).leading_zeros());
    let width = (texels.min(u64::from(maximum_width)) as u32).next_power_of_two();
    let height = texels.div_ceil(u64::from(width));
    if height > u64::from(maximum) { return Err("Vertex data exceeds the actual texture dimension limit".into()); }
    Ok((width, height as u32))
}

fn pack(bytes: &[u8], maximum: u32) -> Result<(Extent3d, Vec<u8>), String> {
    let (width, height) = dimensions(bytes.len(), maximum)?;
    let capacity = (u64::from(width) * u64::from(height) * 16) as usize;
    let mut packed = upload_bytes(capacity);
    packed.extend_from_slice(&(bytes.len() as u32).to_le_bytes());
    packed.resize(16, 0);
    // Shader readers expose complete u32 words (byte length / 4). Zero an
    // incomplete last word as well as the allocation padding, so aligned
    // record reads can use physical bounds without fetching the header.
    // The source bytes and original byte-length header stay unchanged.
    packed.extend_from_slice(&bytes[..bytes.len() / 4 * 4]);
    packed.resize(capacity, 0);
    Ok((Extent3d { width, height, depth_or_array_layers: 1 }, packed))
}

pub enum GpuVertexData {
    Texture { texture: Texture, view: TextureView, extent: Extent3d, byte_len: usize, snapshot: Option<Arc<UploadSnapshot>> },
    /// Small, shared frame constants use the uniform cache rather than texel
    /// reads in every vertex/fragment. The source marks these with UNIFORM.
    Uniform { buffer: Buffer, byte_len: usize },
}

impl RenderAsset for GpuVertexData {
    type SourceAsset = ShaderBuffer;
    type Param = (SRes<RenderDevice>, SRes<RenderQueue>);

    fn asset_usage(source: &ShaderBuffer) -> RenderAssetUsages {
        source.asset_usage
    }

    fn byte_len(source: &ShaderBuffer) -> Option<usize> {
        Some(source.source_bytes().map_or(source.buffer_description.size as usize, <[u8]>::len))
    }

    fn take_gpu_data(source: &mut ShaderBuffer, previous: Option<&Self>) -> Result<ShaderBuffer, AssetExtractionError> {
        assert!(!source.copy_on_resize, "Vertex data textures require CPU-provided updates, not GPU-only buffer resize");
        let data = source.data.take();
        let streamed = source.streamed.take();
        if data.is_none() && streamed.is_none() && previous.is_some() {
            return Err(AssetExtractionError::AlreadyExtracted);
        }
        let mut extracted = source.clone();
        extracted.data = data;
        extracted.streamed = streamed;
        Ok(extracted)
    }

    fn prepare_asset(
        mut source: ShaderBuffer,
        _: AssetId<ShaderBuffer>,
        (device, queue): &mut SystemParamItem<Self::Param>,
        previous: Option<&Self>,
    ) -> Result<Self, PrepareAssetError<ShaderBuffer>> {
        let uniform = source.buffer_description.usage.contains(BufferUsages::UNIFORM);
        let mut owned_data = source.data.take();
        let streamed = source.streamed.take();
        if owned_data.is_none() && streamed.is_none() {
            if uniform {
                assert!(source.buffer_description.size <= device.limits().max_uniform_buffer_binding_size);
            } else {
                dimensions(source.buffer_description.size as usize, device.limits().max_texture_dimension_2d)
                    .expect("Vertex data texture allocation exceeds device limits");
            }
            owned_data = Some(vec![0; source.buffer_description.size as usize]);
        }
        let data = streamed.as_ref().map(|bytes| bytes.0.as_slice())
            .unwrap_or_else(|| owned_data.as_deref().unwrap());
        if uniform {
            assert!(!data.is_empty() && data.len().is_multiple_of(16));
            assert!(data.len() <= device.limits().max_uniform_buffer_binding_size as usize);
            let buffer = match previous {
                Some(Self::Uniform { buffer, byte_len }) if *byte_len == data.len() => buffer.clone(),
                _ => device.create_buffer(&BufferDescriptor {
                    label: Some("ReRAC shared frame uniform"), size: data.len() as u64,
                    usage: BufferUsages::UNIFORM | BufferUsages::COPY_DST, mapped_at_creation: false,
                }),
            };
            queue.write_buffer(&buffer, 0, data);
            let byte_len = data.len();
            if previous.is_some() { if let Some(data) = owned_data.take() { recycle_upload_bytes([data]); } }
            return Ok(Self::Uniform { buffer, byte_len });
        }
        let (width, height) = dimensions(data.len(), device.limits().max_texture_dimension_2d)
            .expect("Vertex data texture allocation exceeds device limits");
        let extent = Extent3d { width, height, depth_or_array_layers: 1 };
        let (texture, view) = match previous {
            Some(Self::Texture { texture, view, extent: old_extent, .. }) if *old_extent == extent => (texture.clone(), view.clone()),
            _ => {
                let texture = device.create_texture(&TextureDescriptor {
                    label: Some("ReRAC integer vertex data"), size: extent,
                    mip_level_count: 1, sample_count: 1, dimension: TextureDimension::D2,
                    format: TextureFormat::Rgba32Uint,
                    usage: TextureUsages::TEXTURE_BINDING | TextureUsages::COPY_DST,
                    view_formats: &[],
                });
                let view = texture.create_view(&TextureViewDescriptor::default());
                (texture, view)
            }
        };
        let sparse = source.sparse_texture && data.len() <= SNAPSHOT_LIMIT && data.len().is_multiple_of(16);
        let regions = if sparse {
            match previous {
                Some(Self::Texture { extent: old, snapshot: Some(snapshot), .. }) if *old == extent => changed_rows(&snapshot.0, data, width),
                _ => None,
            }
        } else { None };
        if let Some(regions) = regions {
            let bytes: usize = regions.iter().map(|range| range.len()).sum();
            for range in &regions {
                let physical = range.start / 16 + 1;
                let texels = (range.len() / 16) as u32;
                queue.write_texture(
                    TexelCopyTextureInfo { texture: &texture, mip_level: 0,
                        origin: Origin3d { x: physical as u32 % width, y: physical as u32 / width, z: 0 }, aspect: TextureAspect::All },
                    &data[range.clone()],
                    TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(texels * 16), rows_per_image: Some(1) },
                    Extent3d { width: texels, height: 1, depth_or_array_layers: 1 },
                );
            }
            SPARSE_UPDATES.fetch_add(1, Ordering::Relaxed);
            SPARSE_REGIONS.fetch_add(regions.len() as u64, Ordering::Relaxed);
            SPARSE_WRITTEN_BYTES.fetch_add(bytes as u64, Ordering::Relaxed);
            SPARSE_FULL_BYTES.fetch_add(u64::from(width) * u64::from(height) * 16, Ordering::Relaxed);
            if !regions.is_empty() {
                static REPORTED: std::sync::Once = std::sync::Once::new();
                REPORTED.call_once(|| println!("sparse palette texture updates: exact changed row spans; full uploads retained for initialization and resize"));
            }
        } else {
            let (_, packed) = pack(data, device.limits().max_texture_dimension_2d).unwrap();
            queue.write_texture(
                TexelCopyTextureInfo { texture: &texture, mip_level: 0, origin: Origin3d::ZERO, aspect: TextureAspect::All },
                &packed,
                TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(width * 16), rows_per_image: Some(height) }, extent,
            );
            if sparse {
                SPARSE_WRITTEN_BYTES.fetch_add(packed.len() as u64, Ordering::Relaxed);
                SPARSE_FULL_BYTES.fetch_add(packed.len() as u64, Ordering::Relaxed);
            }
            if previous.is_some() { recycle_upload_bytes([packed]); }
        }
        let byte_len = data.len();
        let snapshot = if sparse { streamed.or_else(|| owned_data.take().map(|data| Arc::new(UploadSnapshot(data)))) }
            else { if previous.is_some() { if let Some(data) = owned_data.take() { recycle_upload_bytes([data]); } } None };
        Ok(Self::Texture { texture, view, extent, byte_len, snapshot })
    }
}

pub fn layout_entry(binding: u32, visibility: ShaderStages) -> BindGroupLayoutEntry {
    BindGroupLayoutEntry {
        binding, visibility, count: None,
        ty: BindingType::Texture { sample_type: TextureSampleType::Uint, view_dimension: TextureViewDimension::D2, multisampled: false },
    }
}

pub fn append_binding(
    group: &mut UnpreparedBindGroup,
    binding: u32,
    handle: &Handle<ShaderBuffer>,
    assets: &RenderAssets<GpuVertexData>,
) -> Result<(), AsBindGroupError> {
    let data = assets.get(handle).ok_or(AsBindGroupError::RetryNextUpdate)?;
    let GpuVertexData::Texture { view, .. } = data else { panic!("Expected a vertex-data texture") };
    group.bindings.0.push((binding, OwnedBindingResource::TextureView(TextureViewDimension::D2, view.clone())));
    Ok(())
}

pub fn uniform_layout_entry(binding: u32, visibility: ShaderStages) -> BindGroupLayoutEntry {
    BindGroupLayoutEntry { binding, visibility, count: None,
        ty: BindingType::Buffer { ty: BufferBindingType::Uniform, has_dynamic_offset: false, min_binding_size: None },
    }
}

pub fn append_uniform_binding(group: &mut UnpreparedBindGroup, binding: u32,
    handle: &Handle<ShaderBuffer>, assets: &RenderAssets<GpuVertexData>,
) -> Result<(), AsBindGroupError> {
    let data = assets.get(handle).ok_or(AsBindGroupError::RetryNextUpdate)?;
    let GpuVertexData::Uniform { buffer, .. } = data else { panic!("Expected a shared frame uniform") };
    group.bindings.0.push((binding, OwnedBindingResource::Buffer(buffer.clone())));
    Ok(())
}

/// Preserve the ordinary image/sampler/uniform derive and its exact encase
/// layout, then append integer textures and optional shared uniform bindings.
#[macro_export]
macro_rules! vertex_data_material {
    ($material:ty, $base:ident, $key:ty, $key_value:expr,
     { $($(#[$attribute:meta])* $field:ident: $field_type:ty),* $(,)? },
     { $($binding:literal => $buffer:ident: $visibility:expr),* $(,)? }
     $(, { $($uniform_binding:literal => $uniform_buffer:ident: $uniform_visibility:expr),* $(,)? })?) => {
        #[derive(bevy::render::render_resource::AsBindGroup)]
        pub struct $base { $($(#[$attribute])* $field: $field_type),* }

        impl bevy::render::render_resource::AsBindGroup for $material {
            type Data = $key;
            type Param = (
                <$base as bevy::render::render_resource::AsBindGroup>::Param,
                bevy::ecs::system::lifetimeless::SRes<bevy::render::render_asset::RenderAssets<$crate::vertex_data::GpuVertexData>>,
            );

            fn label() -> &'static str { stringify!($material) }
            fn bind_group_data(&self) -> Self::Data { ($key_value)(self) }

            fn unprepared_bind_group(
                &self,
                layout: &bevy::render::render_resource::BindGroupLayout,
                device: &bevy::render::renderer::RenderDevice,
                param: &mut bevy::ecs::system::SystemParamItem<'_, '_, Self::Param>,
                force_no_bindless: bool,
            ) -> Result<bevy::render::render_resource::UnpreparedBindGroup, bevy::render::render_resource::AsBindGroupError> {
                let base = $base { $($field: self.$field.clone()),* };
                let mut group = base.unprepared_bind_group(layout, device, &mut param.0, force_no_bindless)?;
                $($crate::vertex_data::append_binding(&mut group, $binding, &self.$buffer, &param.1)?;)*
                $($($crate::vertex_data::append_uniform_binding(&mut group, $uniform_binding, &self.$uniform_buffer, &param.1)?;)*)?
                Ok(group)
            }

            fn bind_group_layout_entries(
                device: &bevy::render::renderer::RenderDevice,
                force_no_bindless: bool,
            ) -> Vec<bevy::render::render_resource::BindGroupLayoutEntry> {
                let mut entries = <$base as bevy::render::render_resource::AsBindGroup>::bind_group_layout_entries(device, force_no_bindless);
                $(entries.push($crate::vertex_data::layout_entry($binding, $visibility));)*
                $($(entries.push($crate::vertex_data::uniform_layout_entry($uniform_binding, $uniform_visibility));)*)?
                entries.sort_by_key(|entry| entry.binding);
                entries
            }
        }
    };
}

#[cfg(test)]
mod gpu_tests;

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn sparse_texture_rows_reconstruct_full_uploads_and_reject_unsafe_bases() {
        for width in [1u32, 2, 16, 64, 2048] {
            for count in [0usize, 16, 32, 256, 4096, 32_768, 195_904] {
                if dimensions(count, width).is_err() { continue; }
                let before: Vec<u8> = (0..count).map(|i| (i as u8).wrapping_mul(37)).collect();
                let mut next = before.clone();
                for frame in 0..32usize {
                    if count > 0 {
                        for at in [0, count - 1, (width as usize * 16 - 16).min(count - 1), (frame * 193) % count] {
                            next[at] = next[at].wrapping_add((frame + 1) as u8);
                        }
                    }
                    let (extent, mut actual) = pack(&before, width).unwrap();
                    let expected = pack(&next, width).unwrap().1;
                    if let Some(regions) = changed_rows(&before, &next, extent.width) {
                        assert!(regions.len() <= 8);
                        for range in regions {
                            assert!(range.start.is_multiple_of(16) && range.end.is_multiple_of(16));
                            assert_eq!((range.start / 16 + 1) / extent.width as usize,
                                ((range.end - 1) / 16 + 1) / extent.width as usize, "a write must not cross a row");
                            actual[16 + range.start..16 + range.end].copy_from_slice(&next[range]);
                        }
                    } else { actual = expected.clone(); }
                    assert_eq!(actual, expected, "width{width}/bytes{count}/frame{frame}");
                }
                assert!(changed_rows(&before, &before, width).unwrap().is_empty());
            }
        }
        let base = vec![0u8; 65_536];
        let mut changed = base.clone();
        for (index, word) in [0x8000_0000u32, 0x7fc1_2345, 1, 0xffff_ffff].into_iter().enumerate() {
            changed[32_752 + index * 4..32_756 + index * 4].copy_from_slice(&word.to_le_bytes());
        }
        let regions = changed_rows(&base, &changed, 2048).unwrap();
        assert!(!regions.is_empty() && regions.iter().map(Range::len).sum::<usize>() < 128);
        assert!(changed_rows(&[], &changed, 2048).is_none(), "resize needs a full header and padding update");
        assert!(changed_rows(&[0; 17], &[0; 17], 64).is_none(), "partial logical words retain the full pack path");
        assert!(changed_rows(&base, &changed, 0).is_none());
        let large = vec![0u8; SNAPSHOT_LIMIT + 16];
        assert!(changed_rows(&large, &large, 2048).is_none());
        let mut asset = ShaderBuffer::new(&base, RenderAssetUsages::default());
        asset.enable_sparse_texture_updates();
        let clone = asset.clone();
        assert!(clone.sparse_texture);
        assert!(Arc::ptr_eq(asset.streamed.as_ref().unwrap(), clone.streamed.as_ref().unwrap()), "extraction shares immutable bytes without a copy");
        let mut buffers = Assets::<ShaderBuffer>::default();
        let handle = buffers.add(asset);
        assert!(crate::asset_write::set_buffer(&mut buffers, &handle, &changed));
        assert_eq!(buffers.get(&handle).unwrap().source_bytes(), Some(changed.as_slice()));
        assert!(!crate::asset_write::set_buffer(&mut buffers, &handle, &changed));
        assert_eq!(clone.source_bytes(), Some(base.as_slice()), "queued extraction must retain its original version");
        println!("sparse texture rows: exact reconstruction, bit patterns, header/row boundaries, unchanged/resize/dense fallback and frozen extraction passed");
    }

    #[test]
    fn actor_normal_uniform_preserves_source_bytes_and_render_only_usage() {
        let bytes: Vec<_> = (0..2048).map(|i| (i as u8).wrapping_mul(37)).collect();
        let normals = crate::render_data::actor_normals(&bytes);
        assert!(normals.buffer_description.usage.contains(BufferUsages::UNIFORM));
        assert_eq!(normals.asset_usage, RenderAssetUsages::RENDER_WORLD);
        assert_eq!(normals.data.as_deref(), Some(bytes.as_slice()));
        let clone = normals.clone();
        assert_eq!(clone.data, normals.data);
        assert_eq!(clone.buffer_description, normals.buffer_description);
    }


    #[test]
    fn upload_pool_reuses_allocations_and_bounds_total_capacity() {
        let mut pool = UploadPool::default();
        let mut bytes = pool.take(196_608);
        bytes.extend_from_slice(&vec![0xa5; 196_608]);
        let address = bytes.as_ptr();
        pool.put(bytes);
        let bytes = pool.take(196_600);
        assert_eq!(bytes.as_ptr(), address);
        assert!(bytes.is_empty(), "a reused allocation has no old logical contents");
        pool.put(bytes);
        for size in [16_384, 32_768, 65_536, 196_608, 524_288, 1_048_576, 2_097_152, 2_097_153].into_iter().cycle().take(96) {
            let mut bytes = pool.take(size);
            bytes.extend((0..size).map(|i| (i as u8).wrapping_mul(37)));
            assert_eq!(bytes.len(), size);
            pool.put(bytes);
            assert_eq!(pool.bytes, pool.buffers.iter().map(Vec::capacity).sum::<usize>());
            assert!(pool.bytes <= UPLOAD_POOL_BYTES);
            assert!(pool.buffers.len() <= UPLOAD_POOL_ENTRIES);
        }
        for size in [0, 1, 16_383, 16_384, 196_608] {
            let original: Vec<_> = (0..size).map(|i| (i as u8).wrapping_mul(19)).collect();
            assert_eq!(copy_upload_bytes(&original), original);
        }
        let payload = vec![0x5a; 196_608];
        let mut source = ShaderBuffer::new(&payload, RenderAssetUsages::default());
        source.buffer_description.label = Some("clone boundary");
        source.copy_on_resize = true;
        let clone = source.clone();
        source.data.as_mut().unwrap()[0] ^= 0xff;
        assert_eq!(clone.data.as_deref(), Some(payload.as_slice()));
        assert_eq!(clone.buffer_description, source.buffer_description);
        assert_eq!(clone.asset_usage, source.asset_usage);
        assert!(clone.copy_on_resize);
    }

    #[test]
    fn handheld_release_diagnostics_have_real_system_names() {
        use bevy::ecs::system::{IntoSystem, System};
        let system = IntoSystem::into_system(|| {});
        assert!(system.name().to_string().contains("vertex_data::tests::"));
    }

    #[test]
    fn raw_bits_survive_header_padding_and_row_boundaries() {
        for count in [0, 1, 3, 4, 15, 16, 17, 255, 256, 257, 4096] {
            let bytes: Vec<_> = (0..count).map(|i| (i * 37 + 13) as u8).collect();
            let (extent, packed) = pack(&bytes, 64).unwrap();
            assert_eq!(u32::from_le_bytes(packed[..4].try_into().unwrap()) as usize, bytes.len());
            let complete = count / 4 * 4;
            assert_eq!(&packed[16..16 + complete], &bytes[..complete]);
            assert!(packed[4..16].iter().chain(&packed[16 + complete..]).all(|&byte| byte == 0));
            // Every aligned vec4 must equal four independent logical reads,
            // including odd byte lengths, the last row and physical padding.
            for word in (0..packed.len() / 4).step_by(4) {
                let mut expected = [0u8; 16];
                for lane in 0..4 {
                    let offset = (word + lane) * 4;
                    if offset < complete {
                        expected[lane * 4..lane * 4 + 4].copy_from_slice(&bytes[offset..offset + 4]);
                    }
                }
                let offset = 16 + word * 4;
                let actual = packed.get(offset..offset + 16).unwrap_or(&[0; 16]);
                assert_eq!(actual, expected, "byte length {count}, word {word}");
            }
            assert_eq!(packed.len(), extent.width as usize * extent.height as usize * 16);
            assert!(extent.width <= 64 && extent.height <= 64);
            assert!(extent.width.is_power_of_two());
        }
        let special: Vec<_> = [0x80000000u32, 0x7fc12345, 0xff123456, 0x3f800000]
            .into_iter().flat_map(u32::to_le_bytes).collect();
        assert_eq!(&pack(&special, 64).unwrap().1[16..32], &special);
    }

    #[test]
    fn oversized_data_fails_before_allocation() {
        assert!(dimensions(0, 0).is_err());
        assert_eq!(dimensions(0, 1).unwrap(), (1, 1));
        assert!(dimensions(1, 1).is_err());
        assert!(dimensions(usize::MAX, 8192).is_err());
        assert!(dimensions(64 * 64 * 16, 64).is_err()); // header needs one texel too
        assert!(dimensions(64 * 64 * 16 - 16, 64).is_ok());
        // Odd advertised limits must still produce power-of-two rows and
        // reject capacity overflow before allocating the packed payload.
        assert_eq!(dimensions(17, 3).unwrap(), (2, 2));
        assert_eq!(dimensions(80, 3).unwrap(), (2, 3));
        assert!(dimensions(81, 3).is_err());
    }

    #[test]
    fn integer_texture_reader_compiles_for_real_gles_320() {
        use naga::back::glsl;
        let helpers = include_str!("../assets/shaders/vertex_data.wgsl").lines()
            .filter(|line| !line.starts_with('#')).collect::<Vec<_>>().join("\n");
        let actors = include_str!("../assets/shaders/actor_data.wgsl").lines()
            .filter(|line| !line.starts_with('#')).collect::<Vec<_>>().join("\n")
            .replace("#{MATERIAL_BIND_GROUP}", "0");
        let source = format!("{helpers}\n{actors}\n\
            @group(0) @binding(0) var words: texture_2d<u32>;\n\
            @vertex fn vertex(@builtin(vertex_index) id: u32) -> @builtin(position) vec4<f32> {{\n\
                let matrix = data_mat4f(words, id * 16u);\n\
                let offset = data_vec3f(words, 0u) + vec3<f32>(actor_normal(id), 0.0);\n\
                return matrix * vec4<f32>(offset + vec3<f32>(data_vec2f(words, 4u), data_f32(words, 6u)), 1.0);\n\
            }}");
        let module = naga::front::wgsl::parse_str(&source).unwrap();
        let info = naga::valid::Validator::new(naga::valid::ValidationFlags::all(), naga::valid::Capabilities::all())
            .validate(&module).unwrap();
        let mut output = String::new();
        let options = glsl::Options { version: glsl::Version::new_gles(320), ..Default::default() };
        let pipeline = glsl::PipelineOptions { shader_stage: naga::ShaderStage::Vertex, entry_point: "vertex".into(), multiview: None };
        glsl::Writer::new(&mut output, &module, &info, &options, &pipeline, Default::default())
            .unwrap().write().unwrap();
        assert!(output.contains("usampler2D") && output.contains("texelFetch"), "{output}");
        assert!(output.contains("uintBitsToFloat"), "{output}");
        assert!(output.contains("std140"), "{output}");
        assert!(!output.contains("std430"), "{output}");
    }
}
