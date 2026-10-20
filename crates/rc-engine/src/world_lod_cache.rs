//! Exact reuse of immutable world LOD decisions, scoped to one level resource.

use bevy::prelude::*;
use crate::{occlusion::CullCounts, render_data::ShaderBuffer};
use rc_formats::occlusion::VisMask;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct Inputs {
    buffer: AssetId<ShaderBuffer>,
    eye: [u32; 3],
    rows: [[u32; 3]; 3],
    projection: [u32; 4],
    fog: [u32; 4],
    mask: Option<VisMask>,
    short_far: bool,
}

impl Inputs {
    pub(crate) fn new(buffer: AssetId<ShaderBuffer>, eye: Vec3, rows: [Vec3; 3],
        projection: [f32; 4], fog: [f32; 4], mask: Option<VisMask>, short_far: bool) -> Self {
        Self { buffer, eye: eye.to_array().map(f32::to_bits),
            rows: rows.map(|r| r.to_array().map(f32::to_bits)),
            projection: projection.map(f32::to_bits), fog: fog.map(f32::to_bits), mask, short_far }
    }
}

pub(crate) struct DecisionCache {
    enabled: bool,
    label: &'static str,
    inputs: Option<Inputs>,
    counts: CullCounts,
    hits: u32,
    misses: u32,
    reported: bool,
}

impl DecisionCache {
    pub(crate) fn new(label: &'static str) -> Self {
        Self { enabled: std::env::var("RC_CACHE_WORLD_LODS").as_deref() == Ok("1"),
            label, inputs: None, counts: CullCounts::default(), hits: 0, misses: 0, reported: false }
    }

    pub(crate) fn invalidate(&mut self) { self.inputs = None; }

    pub(crate) fn lookup(&mut self, inputs: Inputs) -> Option<CullCounts> {
        if !self.enabled { return None; }
        let hit = self.inputs == Some(inputs);
        self.hits += u32::from(hit);
        self.misses += u32::from(!hit);
        if self.hits + self.misses == 60 {
            if crate::performance::enabled() {
                println!("world LOD cache ({}): {} reused/{} evaluated over 60 frames", self.label, self.hits, self.misses);
            }
            (self.hits, self.misses) = (0, 0);
        }
        if hit && !self.reported {
            self.reported = true;
            println!("world LOD cache: {} decisions reused with identical inputs", self.label);
        }
        hit.then_some(self.counts)
    }

    pub(crate) fn store(&mut self, inputs: Inputs, counts: CullCounts) {
        if self.enabled { self.inputs = Some(inputs); self.counts = counts; }
    }

    #[cfg(test)]
    pub(crate) fn set_enabled(&mut self, enabled: bool) { self.enabled = enabled; self.invalidate(); }

    #[cfg(all(test, feature = "vertex-data-textures"))]
    pub(crate) fn window_hits(&self) -> u32 { self.hits }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_lod_cache_invalidates_every_input_and_resource_binding() {
        let mut assets = Assets::<ShaderBuffer>::default();
        let a = assets.add(ShaderBuffer::new(&[0; 16], Default::default()));
        let b = assets.add(ShaderBuffer::new(&[0; 16], Default::default()));
        let key = Inputs::new(a.id(), Vec3::ZERO, [Vec3::X, Vec3::Y, Vec3::Z],
            [0.63, 0.48, 500.0, 1.0], [0.0, 100.0, 255.0, 0.0], Some([0xff; 128]), false);
        let counts = CullCounts { occluded: 1, culled: 2, drawn: 3 };
        let mut cache = DecisionCache::new("fixture");
        cache.set_enabled(true);
        assert!(cache.lookup(key).is_none());
        cache.store(key, counts);
        assert_eq!(cache.lookup(key), Some(counts));
        let mut variants = Vec::new();
        for i in 0..3 { let mut next = key; next.eye[i] ^= 0x8000_0000; variants.push(next); }
        for i in 0..3 { for j in 0..3 { let mut next = key; next.rows[i][j] ^= 1; variants.push(next); } }
        for i in 0..4 { let mut next = key; next.projection[i] ^= 1; variants.push(next); }
        for i in 0..4 { let mut next = key; next.fog[i] ^= 1; variants.push(next); }
        let mut next = key; next.mask.as_mut().unwrap()[127] ^= 1; variants.push(next);
        let mut next = key; next.mask = None; variants.push(next);
        let mut next = key; next.short_far = true; variants.push(next);
        let mut next = key; next.buffer = b.id(); variants.push(next);
        for next in variants { assert!(cache.lookup(next).is_none()); assert_eq!(cache.lookup(key), Some(counts)); }
        cache.invalidate(); assert!(cache.lookup(key).is_none());
        cache.store(key, counts); cache.set_enabled(false); assert!(cache.lookup(key).is_none());
        println!("world LOD input cache: all camera/projection/fog/mask/short-far/binding bits, explicit invalidation and disabled path passed");
    }
}
