//! Reject whole billboard draws only when every instance is outside the
//! shader's alpha interval or every matching camera's conservative bounds.

use bevy::camera::{primitives::{Frustum, Sphere}, visibility::{RenderLayers, VisibilitySystems}};
use bevy::prelude::*;
use std::sync::Arc;

const MARGIN: f32 = 2.0;

pub(super) struct Rule {
    pub centre: Vec3,
    pub distance: f32,
    pub fade: f32,
    pub bounds: Sphere,
}

#[derive(Component)]
pub(super) struct Batch {
    pub rules: Arc<[Rule]>,
    pub variant: u8,
}

pub(super) fn enabled() -> bool {
    std::env::var("RC_BILLBOARD_CPU_CULL").as_deref() != Ok("0")
}

pub(super) fn install(app: &mut App) {
    app.add_systems(PostUpdate, cull
        .after(VisibilitySystems::UpdateFrusta)
        .before(VisibilitySystems::VisibilityPropagate));
}

fn possible(z: f32, d: f32, f: f32, variant: u8, scale: f32) -> bool {
    if ![z, d, f, scale].iter().all(|v| v.is_finite()) { return true; }
    if z > d + MARGIN { return false; }
    let f = if f != 0.0 && scale > 1.0 {
        let scaled = f * scale;
        if scaled >= d - 24.0 { return false; }
        scaled.trunc()
    } else { f };
    if variant < 2 {
        // Both halves of pass 1 require exactly 128 billboard alpha.
        z <= d - 16.0 + MARGIN && (f == 0.0 || z >= f + 8.0 - MARGIN)
    } else {
        // Pass 2 covers either end of the cross-fade, with slack around
        // the fixed-point boundaries. The shader keeps the exact decision.
        (f != 0.0 && z >= f - MARGIN && z <= f + 8.0 + MARGIN)
            || z >= d - 16.0 - MARGIN
    }
}

#[allow(clippy::type_complexity)]
fn cull(
    cameras: Query<(&Camera, &GlobalTransform, Option<&Frustum>, Option<&RenderLayers>)>,
    gfx: Res<crate::graphics::GraphicsSettings>,
    mut batches: Query<(&Batch, Option<&RenderLayers>, &mut Visibility)>,
) {
    let _system_time = crate::performance::system_scope("shrub_billboard.cpu_cull.cull");
    if batches.is_empty() { return; }
    let views: Vec<_> = cameras.iter().filter(|(camera, ..)| camera.is_active)
        .map(|(_, transform, frustum, layers)|
            (layers.cloned().unwrap_or_default(), transform.affine().inverse(), frustum)).collect();
    let default_layers = RenderLayers::default();
    let scale = gfx.detail.lod_scale();
    for (batch, layers, mut visibility) in &mut batches {
        let show = views.iter().any(|(view_layers, view, frustum)| {
            view_layers.intersects(layers.unwrap_or(&default_layers)) && batch.rules.iter().any(|rule| {
                possible(-view.transform_point3(rule.centre).z, rule.distance, rule.fade, batch.variant, scale)
                    && frustum.is_none_or(|frustum| frustum.intersects_sphere(&rule.bounds, true))
            })
        });
        visibility.set_if_neq(if show { Visibility::Inherited } else { Visibility::Hidden });
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn handheld_billboard_ranges_keep_every_retail_alpha_sample() {
        for f in [0u8, 1, 12, 56, 255] {
            for d in [f32::from(f) + 24.0, f32::from(f) + 80.0, 512.0] {
                for scale in [1.0, 2.0, 4.0, 1000.0] {
                    let scaled = if f == 0 { 0.0 } else { f32::from(f) * scale };
                    if f != 0 && scale > 1.0 && scaled >= d - 24.0 { continue; }
                    assert!(scaled <= 255.0);
                    for step in -256..=(d as i32 * 16) {
                        let z = step as f32 / 16.0;
                        let alpha = rc_formats::shrub::shrub_fade(z, d, Some(scaled as u8)).billboard.unwrap_or(0);
                        for variant in 0..3 {
                            let draws = if variant < 2 { alpha == 128 } else { alpha > 0 && alpha < 128 };
                            assert!(!draws || possible(z, d, f32::from(f), variant, scale),
                                "rejected alpha {alpha}, z={z}, d={d}, f={f}, scale={scale}, variant={variant}");
                        }
                    }
                }
            }
        }
        assert!(!possible(100.0, 80.0, 24.0, 0, 1.0));
        assert!(!possible(4.0, 80.0, 24.0, 0, 1.0));
        assert!(!possible(48.0, 80.0, 24.0, 2, 1.0));
        assert!(possible(f32::NAN, 80.0, 24.0, 0, 1.0));
    }

    #[test]
    fn handheld_billboard_visibility_uses_all_active_matching_cameras() {
        let mut app = App::new();
        app.init_resource::<crate::graphics::GraphicsSettings>().add_systems(Update, cull);
        let rules: Arc<[Rule]> = vec![Rule { centre: Vec3::new(0.0, 0.0, -40.0), distance: 80.0,
            fade: 24.0, bounds: Sphere { center: Vec3::new(0.0, 0.0, -40.0).into(), radius: 8.0 } }].into();
        let batch = app.world_mut().spawn((Batch { rules, variant: 0 }, RenderLayers::layer(2), Visibility::Hidden)).id();
        let irrelevant = app.world_mut().spawn((Camera::default(), GlobalTransform::default(), RenderLayers::layer(1))).id();
        app.update();
        assert_eq!(app.world().get::<Visibility>(batch), Some(&Visibility::Hidden));
        let matching = app.world_mut().spawn((Camera::default(), GlobalTransform::default(), RenderLayers::layer(2))).id();
        app.update();
        assert_eq!(app.world().get::<Visibility>(batch), Some(&Visibility::Inherited));
        app.world_mut().get_mut::<Camera>(matching).unwrap().is_active = false;
        app.update();
        assert_eq!(app.world().get::<Visibility>(batch), Some(&Visibility::Hidden));
        app.world_mut().entity_mut(irrelevant).insert(RenderLayers::layer(2));
        app.update();
        assert_eq!(app.world().get::<Visibility>(batch), Some(&Visibility::Inherited));
    }
}
