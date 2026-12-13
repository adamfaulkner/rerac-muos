//! **Full-screen tints from class draw callbacks** (G-REN-030): `rc_game::moby_update::classes::draw_callbacks::
//! screen_tints` (Hoven's turret 1267's red screen, Quartu / the Fleet's alarm 408, Giant Clank's beam flash) as one
//! full-screen GS-blend pass on the main camera ([`crate::gs_post`]): each tint in order, `Cv = ((A − B)·As >> 7) + D` on
//! the display bytes with A / B / D from the low byte of its ALPHA_1 (0x44: Cs, Cd, Cd; 0x42: 0, Cs, Cd),
//! `assets/shaders/screen_tint.wgsl`.
//!
//! By default, retain the pre-coverage implementation: run only for actual tints and tint the complete 3-D image.
//! This can tint actors/effects as well as the world during alarms/flashes. Accurate world-only tinting requires
//! alpha blending on every world draw plus an unconditional full-screen pass to restore frame alpha; that path
//! adds blending and full-screen bandwidth costs even when no tint is active.
//!
//! `RC_WORLD_TINT_MODE=coverage` opts into that path; `copy` disables world coverage but retains the idle copy
//! to isolate its cost. The default `legacy` disables both costs. Mode is frozen at startup because the world
//! blend state is part of specialized pipelines. All modes preserve actual tint callbacks and HUD ordering.

use bevy::core_pipeline::fullscreen_material::FullscreenMaterial;
use bevy::ecs::schedule::ScheduleConfigs;
use bevy::ecs::system::BoxedSystem;
use bevy::prelude::*;
use bevy::render::extract_component::ExtractComponent;
use bevy::render::render_resource::ShaderType;
use bevy::shader::ShaderRef;

use crate::fly_cam::FlyCam;

/// Startup-only tint policy; never change after material pipelines are specialized.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum TintMode { Legacy, Copy, Coverage }

impl TintMode {
    fn parse(value: Option<&str>) -> Self {
        match value { Some("coverage") => Self::Coverage, Some("copy") => Self::Copy, _ => Self::Legacy }
    }
}

pub(crate) fn mode() -> TintMode {
    static MODE: std::sync::OnceLock<TintMode> = std::sync::OnceLock::new();
    *MODE.get_or_init(|| TintMode::parse(std::env::var("RC_WORLD_TINT_MODE").ok().as_deref()))
}

/// The frame's tints (at most four; GS RGBA bytes, A = 0x80 → 1.0) and their ALPHA_1 low bytes.
#[derive(Component, ExtractComponent, Clone, Copy, Debug, Default, PartialEq, ShaderType)]
pub struct ScreenTint {
    pub rgba: [UVec4; 4],
    pub alpha: UVec4,
    pub count: UVec4,
}

impl FullscreenMaterial for ScreenTint {
    fn fragment_shader() -> ShaderRef { "shaders/screen_tint.wgsl".into() }

    /// After the 3-D passes, before the HUD.
    fn schedule_configs(system: ScheduleConfigs<BoxedSystem>) -> ScheduleConfigs<BoxedSystem> {
        system.after(bevy::core_pipeline::Core3dSystems::PostProcess).before(bevy::ui_render::ui_pass)
    }
}

pub struct ScreenTintPlugin;

impl Plugin for ScreenTintPlugin {
    fn build(&self, app: &mut App) {
        println!("screen tint: {:?} (startup policy)", mode());
        app.add_plugins(crate::gs_post::GsPostPlugin::<ScreenTint>::default()).add_systems(PostUpdate, update);
    }
}

fn update(mut commands: Commands, play: Option<Res<crate::gameplay::Play>>, cams: Query<(Entity, Option<&ScreenTint>), With<FlyCam>>) {
    let Some((entity, have)) = cams.iter().next() else { return };
    let tints = play.as_deref().map(|p| rc_game::moby_update::classes::draw_callbacks::screen_tints(&p.game.mobys, &p.svc, p.game.counter)).unwrap_or_default();
    // `RC_SCREEN_TINT=<rgba hex>:<ALPHA_1 low byte hex>` (dev only): one more tint every frame, to check the pass on
    // any level (e.g. `ffffff00:42` with alpha 0xff is Giant Clank's beam flash).
    let forced = std::env::var("RC_SCREEN_TINT").ok().and_then(|v| {
        let (c, a) = v.split_once(':')?;
        Some(rc_game::moby_update::classes::draw_callbacks::ScreenTint { rgba: u32::from_str_radix(c, 16).ok()?, alpha: u8::from_str_radix(a, 16).ok()? })
    });
    let tints: Vec<_> = tints.into_iter().chain(forced).collect();
    match (settings(&tints, mode()), have) {
        (Some(want), Some(have)) if want == *have => {}
        (Some(want), _) => { commands.entity(entity).insert(want); }
        (None, Some(_)) => { commands.entity(entity).remove::<ScreenTint>(); }
        (None, None) => {}
    }
}

fn settings(tints: &[rc_game::moby_update::classes::draw_callbacks::ScreenTint], mode: TintMode) -> Option<ScreenTint> {
    // Coverage needs alpha restoration even without a tint. Copy retains that pass for diagnosis only.
    if tints.is_empty() && mode == TintMode::Legacy { return None; }
    let mut want = ScreenTint::default();
    for (k, s) in tints.iter().take(4).enumerate() {
        want.rgba[k] = UVec4::new(s.rgba & 0xff, (s.rgba >> 8) & 0xff, (s.rgba >> 16) & 0xff, s.rgba >> 24);
        want.alpha[k] = s.alpha as u32;
    }
    want.count.x = tints.len().min(4) as u32;
    want.count.y = u32::from(mode == TintMode::Coverage);
    Some(want)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn idle_pass_is_absent_by_default_but_required_for_coverage() {
        assert_eq!(TintMode::parse(None), TintMode::Legacy);
        assert_eq!(settings(&[], TintMode::Legacy), None);
        assert_eq!(settings(&[], TintMode::Coverage).unwrap().count, UVec4::new(0, 1, 0, 0));
        assert_eq!(settings(&[], TintMode::Copy).unwrap().count, UVec4::ZERO);
    }

    #[test]
    fn active_tints_survive_legacy_mode_and_keep_four_tint_limit() {
        let tint = rc_game::moby_update::classes::draw_callbacks::ScreenTint { rgba: 0x80402010, alpha: 0x44 };
        let tints = vec![tint; 5];
        for mode in [TintMode::Legacy, TintMode::Copy, TintMode::Coverage] {
            let want = settings(&tints, mode).unwrap();
            assert_eq!(want.count.x, 4);
            assert_eq!(want.count.y, u32::from(mode == TintMode::Coverage));
            assert_eq!(want.rgba, [UVec4::new(0x10, 0x20, 0x40, 0x80); 4]);
            assert_eq!(want.alpha, UVec4::splat(0x44));
        }
    }
}
