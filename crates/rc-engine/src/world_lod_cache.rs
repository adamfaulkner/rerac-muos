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
    pub(crate) fn short_far(&self) -> bool { self.short_far }

    pub(crate) fn new(buffer: AssetId<ShaderBuffer>, eye: Vec3, rows: [Vec3; 3],
        projection: [f32; 4], fog: [f32; 4], mask: Option<VisMask>, short_far: bool) -> Self {
        Self { buffer, eye: eye.to_array().map(f32::to_bits),
            rows: rows.map(|r| r.to_array().map(f32::to_bits)),
            projection: projection.map(f32::to_bits), fog: fog.map(f32::to_bits), mask, short_far }
    }

    // A deliberately reduced-detail mode may hold the last evaluated world
    // LODs for one render frame during small camera motion. All other inputs
    // remain exact; larger or non-finite motion refreshes immediately.
    fn same_non_camera(self, next: Self) -> bool {
        self.buffer == next.buffer && self.projection == next.projection && self.fog == next.fog
            && self.mask == next.mask && self.short_far == next.short_far
    }

    fn small_camera_motion(self, next: Self) -> bool {
        if !self.same_non_camera(next) { return false; }
        let close = |a: [u32; 3], b: [u32; 3], limit: f32| {
            let mut squared = 0.0;
            for (a, b) in a.into_iter().zip(b) {
                let (a, b) = (f32::from_bits(a), f32::from_bits(b));
                if !a.is_finite() || !b.is_finite() { return false; }
                squared += (a - b) * (a - b);
            }
            squared <= limit * limit
        };
        close(self.eye, next.eye, 0.05)
            && self.rows.into_iter().zip(next.rows).all(|(a, b)| close(a, b, 0.002))
    }

    // Frobenius norm bounds the operator norm of the view-row difference;
    // callers can conservatively enlarge object bounds by 0.05 * distance.
    fn guarded_tie_motion(self, next: Self) -> bool {
        if !self.same_non_camera(next) || self.short_far { return false; }
        let squared = |a: &[u32], b: &[u32]| -> Option<f32> {
            a.iter().zip(b).try_fold(0.0, |sum, (&a, &b)| {
                let (a, b) = (f32::from_bits(a), f32::from_bits(b));
                (a.is_finite() && b.is_finite()).then_some(sum + (a - b) * (a - b))
            })
        };
        let Some(eye) = squared(&self.eye, &next.eye) else { return false };
        let rows = self.rows.iter().zip(next.rows.iter()).try_fold(0.0, |sum, (a, b)| Some(sum + squared(a, b)?));
        eye <= 0.25 * 0.25 && rows.is_some_and(|sum| sum <= 0.05 * 0.05)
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
    motion_hold: bool,
    held_motion: bool,
    reported_motion: bool,
    pending_motion: Option<Inputs>,
    reported_saved_motion: bool,
}

impl DecisionCache {
    pub(crate) fn new(label: &'static str) -> Self {
        Self { enabled: std::env::var("RC_CACHE_WORLD_LODS").as_deref() == Ok("1"),
            label, inputs: None, counts: CullCounts::default(), hits: 0, misses: 0, reported: false,
            motion_hold: std::env::var("RC_WORLD_LOD_MOTION_HOLD").as_deref() == Ok("1"),
            held_motion: false, reported_motion: false, pending_motion: None, reported_saved_motion: false }
    }

    pub(crate) fn invalidate(&mut self) { self.inputs = None; self.held_motion = false; self.pending_motion = None; }

    pub(crate) fn lookup(&mut self, inputs: Inputs) -> Option<CullCounts> {
        self.lookup_with_guarded_tie(inputs, false)
    }

    pub(crate) fn lookup_with_guarded_tie(&mut self, inputs: Inputs, guarded_tie: bool) -> Option<CullCounts> {
        if !self.enabled { return None; }
        if !self.reported_saved_motion && self.pending_motion.is_some_and(|skipped|
            skipped.same_non_camera(inputs) && (skipped.eye != inputs.eye || skipped.rows != inputs.rows)) {
            self.reported_saved_motion = true;
            println!("experimental: {} world LOD motion state skipped", self.label);
        }
        self.pending_motion = None;
        // After a motion hold, refresh on the very next call even if the
        // camera returned to the previous evaluated position.
        let exact = !self.held_motion && self.inputs == Some(inputs);
        let held = !exact && !self.held_motion && self.inputs.is_some_and(|prior|
            if guarded_tie { prior.guarded_tie_motion(inputs) }
            else { self.motion_hold && prior.small_camera_motion(inputs) });
        let hit = exact || held;
        self.held_motion = held;
        if held { self.pending_motion = Some(inputs); }
        self.hits += u32::from(hit);
        self.misses += u32::from(!hit);
        if self.hits + self.misses == 60 {
            if crate::performance::enabled() {
                println!("world LOD cache ({}): {} reused/{} evaluated over 60 frames", self.label, self.hits, self.misses);
            }
            (self.hits, self.misses) = (0, 0);
        }
        if exact && !self.reported {
            self.reported = true;
            println!("world LOD cache: {} decisions reused with identical inputs", self.label);
        }
        if held && !self.reported_motion {
            self.reported_motion = true;
            if guarded_tie { println!("experimental: guarded fixed-prop LODs held for one frame"); }
            else { println!("experimental: {} world LODs held for one small-motion frame", self.label); }
        }
        hit.then_some(self.counts)
    }

    pub(crate) fn store(&mut self, inputs: Inputs, counts: CullCounts) {
        if self.enabled { self.inputs = Some(inputs); self.counts = counts; self.held_motion = false; self.pending_motion = None; }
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
    fn bounded_motion_hold_refreshes_after_one_frame_and_rejects_other_changes() {
        let mut assets = Assets::<ShaderBuffer>::default();
        let buffer = assets.add(ShaderBuffer::new(&[0; 16], Default::default()));
        let key = Inputs::new(buffer.id(), Vec3::ZERO, [Vec3::X, Vec3::Y, Vec3::Z],
            [0.63, 0.48, 500.0, 1.0], [0.0, 100.0, 255.0, 0.0], Some([0xff; 128]), false);
        let counts = CullCounts { occluded: 1, culled: 2, drawn: 3 };
        let mut cache = DecisionCache::new("motion-fixture");
        cache.set_enabled(true);
        cache.motion_hold = true;
        cache.store(key, counts);
        let mut moved = key;
        moved.eye[0] = 0.04f32.to_bits();
        moved.rows[0][1] = 0.001f32.to_bits();
        assert_eq!(cache.lookup(moved), Some(counts));
        assert!(cache.lookup(moved).is_none(), "a held motion must refresh next frame");
        cache.store(moved, counts);
        let mut next = moved;
        next.eye[0] = 0.07f32.to_bits();
        assert_eq!(cache.lookup(next), Some(counts));
        let mut following = next;
        following.eye[0] = 0.08f32.to_bits();
        assert!(cache.lookup(following).is_none());
        assert!(cache.reported_saved_motion);
        cache.store(moved, counts);
        let mut far = moved;
        far.eye[0] = 0.2f32.to_bits();
        assert!(cache.lookup(far).is_none());
        let mut changed_mask = moved;
        changed_mask.mask.as_mut().unwrap()[0] ^= 1;
        assert!(cache.lookup(changed_mask).is_none());
        let mut changed_projection = moved;
        changed_projection.projection[0] ^= 1;
        assert!(cache.lookup(changed_projection).is_none());
        let mut changed_fog = moved;
        changed_fog.fog[0] ^= 1;
        assert!(cache.lookup(changed_fog).is_none());
        let mut changed_view = moved;
        changed_view.short_far = true;
        assert!(cache.lookup(changed_view).is_none());
        let other = assets.add(ShaderBuffer::new(&[0; 16], Default::default()));
        let mut changed_owner = moved;
        changed_owner.buffer = other.id();
        assert!(cache.lookup(changed_owner).is_none());
        let mut diagonal = moved;
        diagonal.eye[0] = 0.08f32.to_bits();
        diagonal.eye[1] = 0.04f32.to_bits();
        assert!(cache.lookup(diagonal).is_none());
        let mut invalid = moved;
        invalid.eye[1] = f32::NAN.to_bits();
        assert!(cache.lookup(invalid).is_none());
        cache.invalidate();
        assert!(cache.lookup(moved).is_none());
    }

    #[test]
    fn guarded_tie_hold_is_one_frame_and_rejects_large_or_invalid_motion() {
        let mut assets = Assets::<ShaderBuffer>::default();
        let buffer = assets.add(ShaderBuffer::new(&[0; 16], Default::default()));
        let key = Inputs::new(buffer.id(), Vec3::ZERO, [Vec3::X, Vec3::Y, Vec3::Z],
            [0.63, 0.48, 500.0, 1.0], [0.0, 100.0, 255.0, 0.0], Some([0xff; 128]), false);
        let counts = CullCounts { occluded: 1, culled: 2, drawn: 3 };
        let mut cache = DecisionCache::new("guarded-tie-fixture");
        cache.set_enabled(true);
        cache.store(key, counts);
        let rotation = Quat::from_rotation_y(0.035);
        let moved = Inputs::new(buffer.id(), Vec3::new(0.20, 0.02, 0.0),
            [rotation * Vec3::X, rotation * Vec3::Y, rotation * Vec3::Z],
            [0.63, 0.48, 500.0, 1.0], [0.0, 100.0, 255.0, 0.0], Some([0xff; 128]), false);
        assert_eq!(cache.lookup_with_guarded_tie(moved, true), Some(counts));
        assert!(cache.lookup_with_guarded_tie(moved, true).is_none());
        cache.store(key, counts);
        let mut too_far = moved; too_far.eye[0] = 0.3f32.to_bits();
        assert!(cache.lookup_with_guarded_tie(too_far, true).is_none());
        let mut invalid = moved; invalid.rows[0][0] = f32::NAN.to_bits();
        assert!(cache.lookup_with_guarded_tie(invalid, true).is_none());
        let mut mask = moved; mask.mask.as_mut().unwrap()[0] ^= 1;
        assert!(cache.lookup_with_guarded_tie(mask, true).is_none());
        let mut special = moved; special.short_far = true;
        assert!(cache.lookup_with_guarded_tie(special, true).is_none());
    }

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
        cache.motion_hold = false;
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
