//! Experimental handheld texture arrays: fixed 128px layers let class parts
//! share one material/draw. Geometry, lighting, alpha tests and game time stay
//! intact; source textures larger than 128px deliberately lose fine detail.

use bevy::asset::RenderAssetUsages;
use bevy::image::{ImageAddressMode, ImageFilterMode, ImageSampler, ImageSamplerDescriptor};
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat, TextureViewDescriptor, TextureViewDimension};
use rc_formats::texture::Texture;
use std::collections::{BTreeMap, HashMap};

const SIDE: u32 = 128;
const LEVELS: u32 = 8;
pub const ENABLED_BIT: u32 = 1 << 31;

pub struct Entry {
    #[cfg_attr(not(feature = "vertex-data-textures"), allow(dead_code))]
    pub bits: u32,
    pub alpha: crate::gs_state::AlphaRange,
}

pub struct WorldAtlas {
    pub image: Handle<Image>,
    pub entries: BTreeMap<usize, Entry>,
}

/// Keep the conservative ES3 minimum of 256 layers. Larger worlds retain the
/// existing per-texture renderer until bank splitting is implemented.
pub fn build(mips: &HashMap<usize, Vec<Texture>>, images: &mut Assets<Image>) -> Option<WorldAtlas> {
    build_refs(mips.iter().map(|(&id, chain)| (id, chain.as_slice())), images)
}

pub fn build_refs<'a>(mips: impl IntoIterator<Item = (usize, &'a [Texture])>, images: &mut Assets<Image>) -> Option<WorldAtlas> {
    let mips: BTreeMap<_, _> = mips.into_iter().collect();
    if mips.is_empty() || mips.len() > 256 { return None; }
    let mut entries = BTreeMap::new();
    let mut bytes = Vec::new();
    for (id, chain) in mips {
        let original = chain.first()?;
        if original.width == 0 || original.height == 0 { return None; }
        let bias = SIDE.ilog2() as i32 - original.width.max(original.height).ilog2() as i32;
        if !(-8..=7).contains(&bias) { return None; }
        let max_mip = (chain.len() as i32 - 1 + bias).clamp(0, LEVELS as i32 - 1) as u32;
        let alpha = crate::gs_state::AlphaRange::of(chain.iter().flat_map(|m| m.rgba.iter().skip(3).step_by(4).copied()).map(gs_alpha));
        let layer = entries.len() as u32;
        entries.insert(id, Entry { bits: ENABLED_BIT | layer | ((bias + 8) as u32) << 10 | max_mip << 14, alpha });
        for mip in 0..LEVELS {
            let side = SIDE >> mip;
            let source_index = (mip as i32 - bias).max(0) as usize;
            let source = &chain[source_index.min(chain.len() - 1)];
            bytes.extend(resize(source, side));
        }
    }
    // wgpu's GLES allocator guesses cube-array targets for layer counts
    // divisible by six. One unreferenced layer keeps this a real 2D array on
    // GLES implementations without texture-view reinterpretation.
    let mut layers = entries.len() as u32;
    if layers == 1 || layers.is_multiple_of(6) {
        let stride = bytes.len() / layers as usize;
        bytes.resize(bytes.len() + stride, 0);
        layers += 1;
    }
    let size = bytes.len();
    let mut image = Image::new_uninit(
        Extent3d { width: SIDE, height: SIDE, depth_or_array_layers: layers },
        TextureDimension::D2, TextureFormat::Rgba8Unorm, RenderAssetUsages::RENDER_WORLD);
    image.texture_descriptor.mip_level_count = LEVELS;
    image.texture_view_descriptor = Some(TextureViewDescriptor { dimension: Some(TextureViewDimension::D2Array), ..default() });
    image.data_order = wgpu::util::TextureDataOrder::LayerMajor;
    image.data = Some(bytes);
    image.sampler = ImageSampler::Descriptor(ImageSamplerDescriptor {
        address_mode_u: ImageAddressMode::Repeat, address_mode_v: ImageAddressMode::Repeat,
        mag_filter: ImageFilterMode::Linear, min_filter: ImageFilterMode::Linear,
        mipmap_filter: ImageFilterMode::Linear, anisotropy_clamp: 1, ..default()
    });
    println!("handheld world texture array: {} textures/{layers} layers, {SIDE}px, {LEVELS} mips, {size} GPU payload bytes; deliberate texture-detail reduction", entries.len());
    Some(WorldAtlas { image: images.add(image), entries })
}

fn gs_alpha(a: u8) -> u8 { if a == 255 { 128 } else { a / 2 } }

fn resize(source: &Texture, side: u32) -> Vec<u8> {
    let mut output = Vec::with_capacity((side * side * 4) as usize);
    for y in 0..side {
        let y0 = y * source.height / side;
        let y1 = ((y + 1) * source.height / side).max(y0 + 1).min(source.height);
        for x in 0..side {
            let x0 = x * source.width / side;
            let x1 = ((x + 1) * source.width / side).max(x0 + 1).min(source.width);
            let mut sum = [0u32; 4];
            for sy in y0..y1 {
                for sx in x0..x1 {
                    let at = ((sy * source.width + sx) * 4) as usize;
                    for (lane, total) in sum.iter_mut().enumerate() {
                        *total += u32::from(if lane == 3 { gs_alpha(source.rgba[at + lane]) } else { source.rgba[at + lane] });
                    }
                }
            }
            let count = (y1 - y0) * (x1 - x0);
            output.extend(sum.map(|sum| ((sum + count / 2) / count) as u8));
        }
    }
    output
}

/// A single-layer fallback still has the same array binding layout.
#[cfg_attr(not(feature = "vertex-data-textures"), allow(dead_code))]
pub fn array_view(image: &mut Image) {
    if image.texture_descriptor.size.depth_or_array_layers == 1 {
        image.texture_descriptor.size.depth_or_array_layers = 2;
        if let Some(data) = &mut image.data { data.resize(data.len() * 2, 0); }
        image.data_order = wgpu::util::TextureDataOrder::LayerMajor;
    }
    image.texture_view_descriptor = Some(TextureViewDescriptor { dimension: Some(TextureViewDimension::D2Array), ..default() });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn layers_have_stable_ids_complete_mips_and_gs_alpha() {
        let red = Texture { width: 1, height: 1, rgba: vec![255, 0, 0, 255] };
        let blue = Texture { width: 1, height: 1, rgba: vec![0, 0, 255, 128] };
        let mut images = Assets::<Image>::default();
        let atlas = build(&HashMap::from([(99, vec![red]), (2, vec![blue])]), &mut images).unwrap();
        let image = images.get(&atlas.image).unwrap();
        let stride: usize = (0..LEVELS).map(|mip| ((SIDE >> mip).pow(2) * 4) as usize).sum();
        let data = image.data.as_ref().unwrap();
        assert_eq!(data.len(), stride * 2);
        assert_eq!(&data[..4], &[0, 0, 255, 64]);
        assert_eq!(&data[stride - 4..stride], &[0, 0, 255, 64]);
        assert_eq!(&data[stride..stride + 4], &[255, 0, 0, 128]);
        assert_eq!(atlas.entries[&2].bits & 255, 0);
        assert_eq!(atlas.entries[&99].bits & 255, 1);
        assert_eq!((atlas.entries[&99].bits >> 10) & 15, 15); // +7 mip bias
        assert_eq!((atlas.entries[&99].bits >> 14) & 15, 7);
        assert_eq!(image.texture_descriptor.size.depth_or_array_layers, 2);
        assert_eq!(image.texture_descriptor.mip_level_count, LEVELS);
    }

    #[test]
    fn area_filter_and_layer_limit_are_bounded() {
        let texture = Texture { width: 2, height: 2, rgba: vec![0, 0, 0, 0, 100, 0, 0, 128, 0, 100, 0, 128, 100, 100, 0, 255] };
        assert_eq!(resize(&texture, 1), [50, 50, 0, 64]);
        let oversized = (0..257).map(|id| (id, vec![texture.clone()])).collect();
        let mut images = Assets::<Image>::default();
        assert!(build(&oversized, &mut images).is_none());
        assert!(images.is_empty());
    }

    #[test]
    fn six_layers_use_an_unreferenced_padding_layer_for_gles() {
        let textures = (0..6).map(|id| (id, vec![Texture { width: 1, height: 1, rgba: vec![id as u8, 0, 0, 255] }])).collect();
        let mut images = Assets::<Image>::default();
        let atlas = build(&textures, &mut images).unwrap();
        let image = images.get(&atlas.image).unwrap();
        assert_eq!(image.texture_descriptor.size.depth_or_array_layers, 7);
        assert_eq!(atlas.entries.len(), 6);
        let bytes = image.data.as_ref().unwrap();
        let stride = bytes.len() / 7;
        assert!(bytes[6 * stride..].iter().all(|&byte| byte == 0));
    }

    #[test]
    fn single_texture_fallback_has_a_real_array_allocation() {
        let mut image = Image::new_fill(Extent3d { width: 1, height: 1, depth_or_array_layers: 1 },
            TextureDimension::D2, &[1, 2, 3, 128], TextureFormat::Rgba8Unorm, RenderAssetUsages::RENDER_WORLD);
        array_view(&mut image);
        assert_eq!(image.texture_descriptor.size.depth_or_array_layers, 2);
        assert_eq!(image.data.as_deref(), Some(&[1, 2, 3, 128, 0, 0, 0, 0][..]));
        assert_eq!(image.texture_view_descriptor.unwrap().dimension, Some(TextureViewDimension::D2Array));
    }
}
