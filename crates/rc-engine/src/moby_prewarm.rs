//! Opt-in prewarming for the additive moby pipeline during level loading.
//!
//! The proxy has private shader data and one zero-area triangle. It is not a
//! gameplay moby, does not consume RNG, and cannot produce colour or depth
//! fragments. It stays queued only until its own main-view pipeline is ready.

use bevy::asset::RenderAssetUsages;
use bevy::camera::visibility::NoFrustumCulling;
use bevy::mesh::{Indices, PrimitiveTopology, VertexAttributeValues};
use bevy::pbr::SpecializedMaterialPipelineCache;
use bevy::prelude::*;
use bevy::render::extract_resource::{ExtractResource, ExtractResourcePlugin};
use bevy::render::render_resource::{PipelineCache, VertexFormat};
use bevy::render::sync_world::MainEntity;
use bevy::render::view::{ExtractedView, Msaa, RetainedViewEntity};
use bevy::render::{Render, RenderApp, RenderSystems};
use bevy::shader::ShaderDefVal;
use std::sync::{Arc, atomic::{AtomicBool, Ordering}};

use crate::moby_render::{MobyMaterial, ATTRIBUTE_MOBY_SKIN, ATTRIBUTE_MOBY_VID};
use crate::render_data::ShaderBuffer;

#[derive(Resource, Clone, Default, ExtractResource)]
struct PrewarmRequest {
    proxy: Option<Entity>,
    view: Option<RetainedViewEntity>,
    ready: Arc<AtomicBool>,
}

#[derive(Component, Default)]
struct PrewarmProxy {
    frames: u32,
    finished: bool,
}

#[derive(Resource)]
pub(crate) struct FadePasses(pub(crate) Vec<crate::gs_state::GsPass>);

#[derive(Clone)]
struct FadeEntry {
    proxy: Entity,
    pass: crate::gs_state::GsPass,
    ready: Arc<AtomicBool>,
}

#[derive(Resource, Clone, Default, ExtractResource)]
struct FadeRequest {
    view: Option<RetainedViewEntity>,
    entries: Vec<FadeEntry>,
}

#[derive(Component)]
struct FadeProxy {
    pass: crate::gs_state::GsPass,
    ready: Arc<AtomicBool>,
    frames: u32,
    finished: bool,
}

fn static_actor_prewarm_level(level: u32) -> bool { matches!(level, 2 | 5 | 8 | 11 | 15 | 16) }

fn append_ordinary_tested_pass(passes: &mut Vec<crate::gs_state::GsPass>, pass: crate::gs_state::GsPass) {
    use crate::gs_state::GsPass;
    if matches!(pass, GsPass::OpaqueTested { aref: 0x60 } | GsPass::LateTested { aref: 0x60 }
        | GsPass::ColorOnlyLowAlpha { aref: 0x60 }) && !passes.contains(&pass) {
        passes.push(pass);
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum PrewarmMode { Off, Always, PlanetPerformance }

impl PrewarmMode {
    fn from_override(value: Option<&str>, preset: bool) -> Self {
        match value {
            Some("1") => Self::Always,
            Some(_) => Self::Off,
            None if preset => Self::PlanetPerformance,
            None => Self::Off,
        }
    }

    fn enabled(self, level: u32, translucent: bool) -> bool {
        match self {
            Self::Off => false,
            Self::Always => true,
            Self::PlanetPerformance if translucent => matches!(level, 11 | 15),
            Self::PlanetPerformance => matches!(level, 2 | 5 | 7 | 8 | 11 | 15 | 16),
        }
    }
}

#[derive(Clone, Copy, Debug)]
struct PrewarmPolicy { additive: PrewarmMode, fade: PrewarmMode, translucent: PrewarmMode }

impl PrewarmPolicy {
    fn from_values(preset: bool, additive: Option<&str>, fade: Option<&str>, translucent: Option<&str>) -> Self {
        Self { additive: PrewarmMode::from_override(additive, preset),
            fade: PrewarmMode::from_override(fade, preset),
            translucent: PrewarmMode::from_override(translucent, preset) }
    }

    fn additive(self, level: u32) -> bool { self.additive.enabled(level, false) }
    fn fade(self, level: u32) -> bool { self.additive(level) && self.fade.enabled(level, false) }
    fn translucent(self, level: u32) -> bool { self.fade(level) && self.translucent.enabled(level, true) }
}

fn policy() -> PrewarmPolicy {
    static POLICY: std::sync::LazyLock<PrewarmPolicy> = std::sync::LazyLock::new(|| {
        let preset = std::env::var("RC_TIE_MAX_DISTANCE").as_deref() == Ok("planet-performance");
        let additive = std::env::var("RC_MOBY_PREWARM").ok();
        let fade = std::env::var("RC_MOBY_FADE_PREWARM").ok();
        let translucent = std::env::var("RC_MOBY_TRANSLUCENT_PREWARM").ok();
        PrewarmPolicy::from_values(preset, additive.as_deref(), fade.as_deref(), translucent.as_deref())
    });
    *POLICY
}

fn ordinary_prewarm_enabled(level: u32, translucent: bool, preset: bool, value: Option<&str>) -> bool {
    level == 15 && translucent && PrewarmMode::from_override(value, preset) != PrewarmMode::Off
}

pub(crate) fn fade_prewarm_enabled(level: u32) -> bool { policy().fade(level) }

fn explosion_prewarm_from_values(preset: bool, value: Option<&str>) -> bool {
    match value { Some("1") => true, Some(_) => false, None => preset }
}

fn explosion_prewarm_enabled() -> bool {
    static ENABLED: std::sync::LazyLock<bool> = std::sync::LazyLock::new(||
        explosion_prewarm_from_values(
            std::env::var("RC_TIE_MAX_DISTANCE").as_deref() == Ok("planet-performance"),
            std::env::var("RC_MOBY_EXPLOSION_PREWARM").ok().as_deref()));
    *ENABLED
}

fn append_explosion_passes(passes: &mut Vec<crate::gs_state::GsPass>) {
    use crate::gs_state::GsPass;
    // Blarg's first flash previously compiled both variants on the render
    // thread (~1.9s on Mali). These common passes use the existing zero-area
    // proxies and exact main-view key; no actors or RNG draws are introduced.
    for pass in [GsPass::EffectTested { aref: 0x60 }, GsPass::EffectLowAlpha { aref: 0x60 }] {
        if !passes.contains(&pass) { passes.push(pass); }
    }
}


pub struct MobyPrewarmPlugin;

impl Plugin for MobyPrewarmPlugin {
    fn build(&self, app: &mut App) {
        let config = policy();
        if config.additive == PrewarmMode::Off && !explosion_prewarm_enabled() { return; }
        app.init_resource::<PrewarmRequest>()
            .add_plugins(ExtractResourcePlugin::<PrewarmRequest>::default())
            .add_systems(crate::level_switch::LevelPostStartup, spawn_proxy)
            .add_systems(crate::level_switch::LevelUnload, unload_proxy)
            .add_systems(Update, finish_proxy);
        app.sub_app_mut(RenderApp).add_systems(Render, observe_proxy_pipeline.in_set(RenderSystems::Cleanup));
        if config.fade != PrewarmMode::Off || explosion_prewarm_enabled() {
            app.init_resource::<FadeRequest>()
                .add_plugins(ExtractResourcePlugin::<FadeRequest>::default())
                .add_systems(crate::level_switch::LevelPostStartup, spawn_fade_proxies)
                .add_systems(crate::level_switch::LevelUnload, unload_fade_proxies)
                .add_systems(Update, finish_fade_proxies);
            app.sub_app_mut(RenderApp).add_systems(Render, observe_fade_pipelines.in_set(RenderSystems::Cleanup));
        }
    }
}

fn proxy_mesh() -> Mesh {
    Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
        .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, vec![[0.0f32; 3]; 3])
        .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, vec![[0.0f32; 2]; 3])
        .with_inserted_attribute(ATTRIBUTE_MOBY_SKIN, VertexAttributeValues::Uint32x4(vec![[0; 4]; 3]))
        .with_inserted_attribute(ATTRIBUTE_MOBY_VID, VertexAttributeValues::Uint32(vec![0; 3]))
        .with_inserted_indices(Indices::U32(vec![0, 1, 2]))
}

fn spawn_proxy(
    mut commands: Commands, mut request: ResMut<PrewarmRequest>,
    level: Res<crate::Level>,
    cameras: Query<Entity, (With<Camera3d>, With<crate::render_settings::WorldCamera>, With<crate::fly_cam::FlyCam>)>,
    mut meshes: ResMut<Assets<Mesh>>, mut materials: ResMut<Assets<MobyMaterial>>,
    mut buffers: ResMut<Assets<ShaderBuffer>>,
) {
    let level = level.0.particles.level;
    let config = policy();
    if std::env::var("RC_TIE_MAX_DISTANCE").as_deref() == Ok("planet-performance") {
        println!("moby prewarm: planet-performance level {level} additive={} fade={} translucent={}",
            config.additive(level), config.fade(level),
            static_actor_prewarm_level(level) && config.translucent(level));
    }
    if !config.additive(level) { return; }
    let (Ok(camera), Some(mut material)) = (cameras.single(), materials.iter().next().map(|(_, m)| m.clone())) else {
        println!("moby prewarm: skipped (main camera or material unavailable)");
        return;
    };
    let usage = RenderAssetUsages::RENDER_WORLD;
    material.instances = buffers.add(ShaderBuffer::new(&crate::moby_render::extra_record(&Mat4::IDENTITY, None, 0), usage));
    material.palette = buffers.add(ShaderBuffer::new(&crate::moby_anim::identity_palette(1), usage));
    material.lods = buffers.add(ShaderBuffer::new(&crate::moby_lod::default_lod_records(1), usage));
    material.cpu_colors = buffers.add(ShaderBuffer::new(&[0u8; 16], usage));
    material.pass = crate::gs_state::GsPass::AdditiveNoZ;
    material.order = None;
    let proxy = commands.spawn((
        Mesh3d(meshes.add(proxy_mesh())), MeshMaterial3d(materials.add(material)),
        Transform::IDENTITY, Visibility::Visible, NoFrustumCulling,
        crate::display_blend::DisplayEffect, PrewarmProxy::default(), Name::new("moby pipeline warmup"),
    )).id();
    request.proxy = Some(proxy);
    request.view = Some(RetainedViewEntity::new(MainEntity::from(camera), None, 0));
    // Each level gets its own flag; a late render result from the old level
    // cannot mark the new level's proxy ready.
    request.ready = Arc::new(AtomicBool::new(false));
    println!("moby prewarm: queued additive proxy");
}

fn finish_proxy(mut commands: Commands, mut request: ResMut<PrewarmRequest>, mut proxies: Query<(Entity, &mut PrewarmProxy)>) {
    for (entity, mut proxy) in &mut proxies {
        if proxy.finished { continue; }
        proxy.frames += 1;
        let ready = request.proxy == Some(entity) && request.ready.load(Ordering::Acquire);
        if !ready && proxy.frames < 600 { continue; }
        println!("moby prewarm: {} after {} frames", if ready { "ready" } else { "timed out" }, proxy.frames);
        commands.entity(entity).remove::<(Mesh3d, MeshMaterial3d<MobyMaterial>, crate::display_blend::DisplayEffect, crate::hidden_world::DormantMesh)>();
        proxy.finished = true;
        if request.proxy == Some(entity) { request.proxy = None; request.view = None; }
    }
}

fn unload_proxy(mut commands: Commands, mut request: ResMut<PrewarmRequest>, proxies: Query<Entity, With<PrewarmProxy>>) {
    request.proxy = None;
    request.view = None;
    for entity in &proxies { commands.entity(entity).despawn(); }
}

fn spawn_fade_proxies(
    mut commands: Commands, mut request: ResMut<FadeRequest>, passes: Option<Res<FadePasses>>,
    level: Res<crate::Level>, occlusion: Option<Res<crate::moby_render::MobyOcclusion>>,
    cameras: Query<Entity, (With<Camera3d>, With<crate::render_settings::WorldCamera>, With<crate::fly_cam::FlyCam>)>,
    mut meshes: ResMut<Assets<Mesh>>, mut materials: ResMut<Assets<MobyMaterial>>,
    mut buffers: ResMut<Assets<ShaderBuffer>>,
) {
    use crate::gs_state::AlphaDiscard;
    let fade = policy().fade(level.0.particles.level);
    let explosions = explosion_prewarm_enabled();
    if !fade && !explosions { return; }
    let static_actor_level = static_actor_prewarm_level(level.0.particles.level);
    let translucent = (static_actor_level && policy().translucent(level.0.particles.level)) || explosions;
    let mut selected_passes = Vec::new();
    if fade {
        if static_actor_level {
            if let Some(occlusion) = occlusion {
                selected_passes = occlusion.built_fade_passes();
                if policy().translucent(level.0.particles.level) {
                    for pass in occlusion.built_translucent_prewarm_passes() {
                        if !selected_passes.contains(&pass) { selected_passes.push(pass); }
                    }
                }
            }
        } else if let Some(passes) = passes {
            selected_passes = passes.0.clone();
        }
    }
    let mut passes = selected_passes;
    if explosions {
        append_explosion_passes(&mut passes);
        println!("moby explosion prewarm: common AREF96 flash pair queued");
    }
    // Quartu's measured camera reveal needs the ordinary alpha-test variants
    // before the first frame. Use existing materials without creating actors.
    let ordinary = std::env::var("RC_MOBY_ORDINARY_PREWARM").ok();
    if ordinary_prewarm_enabled(level.0.particles.level, static_actor_level && policy().translucent(level.0.particles.level),
        std::env::var("RC_TIE_MAX_DISTANCE").as_deref() == Ok("planet-performance"), ordinary.as_deref()) {
        for (_, material) in materials.iter() {
            append_ordinary_tested_pass(&mut passes, material.pass);
        }
    }
    let (Ok(camera), Some(mut material)) = (cameras.single(), materials.iter().next().map(|(_, m)| m.clone())) else {
        println!("moby fade prewarm: skipped (main camera or material unavailable)");
        return;
    };
    passes.retain(|p| matches!(p.state().discard,
        AlphaDiscard::Below(8) | AlphaDiscard::AtOrAbove(8))
        || (translucent && matches!(p.state().discard,
            AlphaDiscard::Below(0x60) | AlphaDiscard::AtOrAbove(0x60))));
    if translucent {
        let count = passes.iter().filter(|pass| matches!(pass.state().discard,
            AlphaDiscard::Below(0x60) | AlphaDiscard::AtOrAbove(0x60))).count();
        println!("moby translucent prewarm: queued {count} AREF96 pass variants");
    }
    if passes.is_empty() { println!("moby fade prewarm: no matching fade passes"); return; }
    let usage = RenderAssetUsages::RENDER_WORLD;
    material.instances = buffers.add(ShaderBuffer::new(&crate::moby_render::extra_record(&Mat4::IDENTITY, None, 0), usage));
    material.palette = buffers.add(ShaderBuffer::new(&crate::moby_anim::identity_palette(1), usage));
    material.lods = buffers.add(ShaderBuffer::new(&crate::moby_lod::default_lod_records(1), usage));
    material.cpu_colors = buffers.add(ShaderBuffer::new(&[0u8; 16], usage));
    material.order = None;
    let mesh = meshes.add(proxy_mesh());
    request.entries.clear();
    request.view = Some(RetainedViewEntity::new(MainEntity::from(camera), None, 0));
    for pass in passes {
        let ready = Arc::new(AtomicBool::new(false));
        let mut selected = material.clone();
        selected.pass = pass;
        let mut entity = commands.spawn((Mesh3d(mesh.clone()), MeshMaterial3d(materials.add(selected)),
            Transform::IDENTITY, Visibility::Visible, NoFrustumCulling,
            FadeProxy { pass, ready: ready.clone(), frames: 0, finished: false }, Name::new("moby fade pipeline warmup")));
        if pass.state().display { entity.insert(crate::display_blend::DisplayEffect); }
        request.entries.push(FadeEntry { proxy: entity.id(), pass, ready });
    }
    println!("moby fade prewarm: queued {} pass variants", request.entries.len());
}

fn finish_fade_proxies(mut commands: Commands, mut request: ResMut<FadeRequest>, mut proxies: Query<(Entity, &mut FadeProxy)>) {
    for (entity, mut proxy) in &mut proxies {
        if proxy.finished { continue; }
        proxy.frames += 1;
        let ready = proxy.ready.load(Ordering::Acquire);
        if !ready && proxy.frames < 600 { continue; }
        println!("moby fade prewarm: {:?} {} after {} frames", proxy.pass, if ready { "ready" } else { "timed out" }, proxy.frames);
        commands.entity(entity).remove::<(Mesh3d, MeshMaterial3d<MobyMaterial>, crate::display_blend::DisplayEffect, crate::hidden_world::DormantMesh)>();
        proxy.finished = true;
        request.entries.retain(|entry| entry.proxy != entity);
    }
    if request.entries.is_empty() { request.view = None; }
}

fn unload_fade_proxies(mut commands: Commands, mut request: ResMut<FadeRequest>, proxies: Query<Entity, With<FadeProxy>>) {
    request.entries.clear();
    request.view = None;
    commands.remove_resource::<FadePasses>();
    for entity in &proxies { commands.entity(entity).despawn(); }
}

fn observe_fade_pipelines(
    request: Option<Res<FadeRequest>>, pipelines: Res<PipelineCache>,
    materials: Res<SpecializedMaterialPipelineCache>, server: Res<AssetServer>,
    views: Query<(&ExtractedView, &Msaa, &bevy::render::view::ViewTarget)>,
) {
    use crate::gs_state::AlphaDiscard;
    let Some(request) = request else { return };
    let Some(view) = request.view else { return };
    let Some((_, msaa, view_target)) = views.iter().find(|(candidate, _, _)| candidate.retained_view_entity == view) else { return };
    let Some(materials) = materials.get(&view) else { return };
    for entry in &request.entries {
        if entry.ready.load(Ordering::Acquire) { continue; }
        let Some(id) = materials.get(&MainEntity::from(entry.proxy)).copied() else { continue };
        if pipelines.get_render_pipeline(id).is_none() { continue; }
        let d = pipelines.get_render_pipeline_descriptor(id);
        let Some(fragment) = d.fragment.as_ref() else { continue };
        let state = entry.pass.state();
        let (test, aref) = match state.discard {
            AlphaDiscard::Below(a) => ("GS_ATEST_PASS", a),
            AlphaDiscard::AtOrAbove(a) => ("GS_ATEST_FAIL", a),
            AlphaDiscard::None => continue,
        };
        let shader = server.get_path(d.vertex.shader.id()).is_some_and(|path| path.to_string() == "shaders/moby.wgsl");
        let defined = fragment.shader_defs.iter().any(|d| matches!(d, ShaderDefVal::Bool(name, true) if name == test))
            && fragment.shader_defs.iter().any(|d| matches!(d, ShaderDefVal::UInt(name, value) if name == "GS_AREF" && *value == u32::from(aref)));
        let mix = fragment.shader_defs.iter().any(|d| matches!(d, ShaderDefVal::Bool(name, true) if name == "DISPLAY_BLEND_MIX"));
        let add = fragment.shader_defs.iter().any(|d| matches!(d, ShaderDefVal::Bool(name, true) if name == "DISPLAY_BLEND_ADD"));
        let blend_mode = if state.display { if state.additive { add && !mix } else { mix && !add } } else { !mix && !add };
        let depth = d.depth_stencil.as_ref().is_some_and(|s|
            s.depth_write_enabled == Some(state.depth_write) && s.depth_compare == Some(state.depth_compare));
        let target = if state.display && std::env::var("RC_FAST_EFFECTS").as_deref() != Ok("1") {
            crate::display_blend::EFFECT_FORMAT
        } else { view_target.main_texture_format() };
        let expected_blend = if state.display { crate::display_blend::PREMULTIPLIED } else { crate::gs_state::GS_BLEND };
        let format = fragment.targets.first().and_then(|t| t.as_ref()).is_some_and(|t|
            t.format == target && t.blend == Some(expected_blend));
        let layout = d.vertex.buffers.len() == 1 && d.vertex.buffers[0].array_stride == 40
            && d.vertex.buffers[0].attributes.iter().map(|a| (a.shader_location, a.format, a.offset)).eq([
                (0, VertexFormat::Float32x3, 0), (1, VertexFormat::Float32x2, 12),
                (2, VertexFormat::Uint32x4, 20), (3, VertexFormat::Uint32, 36),
            ]);
        if shader && defined && blend_mode && depth && format && layout && d.multisample.count == msaa.samples() {
            entry.ready.store(true, Ordering::Release);
            println!("moby fade prewarm: exact main-view {:?} pipeline ready", entry.pass);
        }
    }
}

fn observe_proxy_pipeline(
    request: Option<Res<PrewarmRequest>>, pipelines: Res<PipelineCache>,
    materials: Res<SpecializedMaterialPipelineCache>, server: Res<AssetServer>,
    views: Query<(&ExtractedView, &Msaa, &bevy::render::view::ViewTarget)>,
) {
    let Some(request) = request else { return };
    let (Some(proxy), Some(view)) = (request.proxy, request.view) else { return };
    if request.ready.load(Ordering::Acquire) { return; }
    let Some((_, msaa, view_target)) = views.iter().find(|(candidate, _, _)| candidate.retained_view_entity == view) else { return };
    let Some(id) = materials.get(&view).and_then(|m| m.get(&MainEntity::from(proxy))).copied() else { return };
    if pipelines.get_render_pipeline(id).is_none() { return; }
    let d = pipelines.get_render_pipeline_descriptor(id);
    let Some(fragment) = d.fragment.as_ref() else { return };
    let path = server.get_path(d.vertex.shader.id()).map(|p| p.to_string());
    let add = fragment.shader_defs.iter().any(|d| matches!(d, ShaderDefVal::Bool(name, true) if name == "DISPLAY_BLEND_ADD"));
    let aref = fragment.shader_defs.iter().any(|d| matches!(d, ShaderDefVal::UInt(name, 0) if name == "GS_AREF"));
    let discard = fragment.shader_defs.iter().any(|d| matches!(d, ShaderDefVal::Bool(name, true) if name == "GS_ATEST_PASS" || name == "GS_ATEST_FAIL"));
    let depth = d.depth_stencil.as_ref().and_then(|s| s.depth_write_enabled) == Some(false);
    let target_format = if std::env::var("RC_FAST_EFFECTS").as_deref() == Ok("1") {
        view_target.main_texture_format()
    } else { crate::display_blend::EFFECT_FORMAT };
    let target = fragment.targets.first().and_then(|t| t.as_ref()).is_some_and(|t|
        t.format == target_format && t.blend == Some(crate::display_blend::PREMULTIPLIED));
    let layout = d.vertex.buffers.len() == 1 && d.vertex.buffers[0].array_stride == 40
        && d.vertex.buffers[0].attributes.iter().map(|a| (a.shader_location, a.format, a.offset)).eq([
            (0, VertexFormat::Float32x3, 0), (1, VertexFormat::Float32x2, 12),
            (2, VertexFormat::Uint32x4, 20), (3, VertexFormat::Uint32, 36),
        ]);
    if path.as_deref() == Some("shaders/moby.wgsl") && add && aref && !discard && depth && target && layout && d.multisample.count == msaa.samples() {
        request.ready.store(true, Ordering::Release);
        println!("moby prewarm: exact main-view additive pipeline {id:?} ready");
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn explosion_prewarm_is_preset_scoped_and_deduplicates_only_flash_pair() {
        use crate::gs_state::GsPass;
        assert!(explosion_prewarm_from_values(true, None));
        assert!(!explosion_prewarm_from_values(false, None));
        assert!(!explosion_prewarm_from_values(true, Some("0")));
        assert!(explosion_prewarm_from_values(false, Some("1")));
        let mut passes = vec![GsPass::EffectTested { aref: 0x60 }, GsPass::AdditiveNoZ];
        append_explosion_passes(&mut passes);
        append_explosion_passes(&mut passes);
        assert_eq!(passes, [GsPass::EffectTested { aref: 0x60 }, GsPass::AdditiveNoZ, GsPass::EffectLowAlpha { aref: 0x60 }]);
    }

    #[test]
    fn ordinary_prewarm_only_collects_distinct_built_world_alpha_passes() {
        use crate::gs_state::GsPass;
        let mut passes = vec![GsPass::EffectTested { aref: 0x60 }];
        for pass in [GsPass::OpaqueTested { aref: 0x60 }, GsPass::LateTested { aref: 0x60 },
            GsPass::ColorOnlyLowAlpha { aref: 0x60 }, GsPass::LateTested { aref: 0x60 },
            GsPass::Opaque, GsPass::OpaqueTested { aref: 8 }, GsPass::AdditiveNoZ] {
            append_ordinary_tested_pass(&mut passes, pass);
        }
        assert_eq!(passes, [GsPass::EffectTested { aref: 0x60 }, GsPass::OpaqueTested { aref: 0x60 },
            GsPass::LateTested { aref: 0x60 }, GsPass::ColorOnlyLowAlpha { aref: 0x60 }]);
    }

    #[test]
    fn planet_performance_prewarm_resolves_levels_and_overrides() {
        let normal = PrewarmPolicy::from_values(false, None, None, None);
        assert!(!normal.additive(11));
        let preset = PrewarmPolicy::from_values(true, None, None, None);
        for level in 0..19 {
            assert_eq!(preset.additive(level), matches!(level, 2 | 5 | 7 | 8 | 11 | 15 | 16));
            assert_eq!(preset.fade(level), matches!(level, 2 | 5 | 7 | 8 | 11 | 15 | 16));
            assert_eq!(preset.translucent(level), matches!(level, 11 | 15));
        }
        let no_additive = PrewarmPolicy::from_values(true, Some("0"), None, None);
        assert!(!no_additive.additive(11) && !no_additive.fade(11) && !no_additive.translucent(11));
        let no_fade = PrewarmPolicy::from_values(true, None, Some("0"), None);
        assert!(no_fade.additive(11) && !no_fade.fade(11) && !no_fade.translucent(11));
        let no_translucent = PrewarmPolicy::from_values(true, None, None, Some("0"));
        assert!(no_translucent.fade(11) && !no_translucent.translucent(11));
        let explicit = PrewarmPolicy::from_values(false, Some("1"), Some("1"), Some("1"));
        assert!(explicit.additive(16) && explicit.fade(16) && explicit.translucent(16));
        assert!(explicit.additive(2) && explicit.fade(2));
        assert!(explicit.additive(8) && explicit.fade(8));
        assert!(explicit.additive(15) && explicit.fade(15));
        assert!(ordinary_prewarm_enabled(15, true, true, None));
        assert!(!ordinary_prewarm_enabled(11, true, true, None));
        assert!(!ordinary_prewarm_enabled(15, false, true, None));
        assert!(!ordinary_prewarm_enabled(15, true, true, Some("0")));
        assert!(!ordinary_prewarm_enabled(15, true, false, None));
        assert!(ordinary_prewarm_enabled(15, true, false, Some("1")));
    }

    #[test]
    fn static_actor_prewarm_covers_rilgar_and_other_supported_levels() {
        assert!(static_actor_prewarm_level(2));
        assert!(static_actor_prewarm_level(8));
        assert!(static_actor_prewarm_level(11));
        assert!(static_actor_prewarm_level(16));
        assert!(static_actor_prewarm_level(15));
        assert!(!static_actor_prewarm_level(7));
        assert!(static_actor_prewarm_level(5));
    }

    #[test]
    fn fade_proxy_waits_for_its_pipeline_and_is_removed_on_unload() {
        let mut app = App::new();
        app.init_resource::<FadeRequest>().add_systems(Update, finish_fade_proxies);
        let ready = Arc::new(AtomicBool::new(false));
        let pass = crate::gs_state::GsPass::OpaqueTested { aref: 8 };
        let entity = app.world_mut().spawn((FadeProxy { pass, ready: ready.clone(), frames: 0, finished: false },
            Mesh3d::default(), MeshMaterial3d::<MobyMaterial>::default())).id();
        app.world_mut().resource_mut::<FadeRequest>().entries.push(FadeEntry { proxy: entity, pass, ready: ready.clone() });
        app.update();
        assert!(app.world().get::<Mesh3d>(entity).is_some());
        assert_eq!(app.world().resource::<FadeRequest>().entries.len(), 1);
        ready.store(true, Ordering::Release);
        app.update();
        assert!(app.world().get::<Mesh3d>(entity).is_none());
        assert!(app.world().get::<FadeProxy>(entity).unwrap().finished);
        assert!(app.world().resource::<FadeRequest>().entries.is_empty());
        app.add_systems(Update, unload_fade_proxies);
        app.update();
        assert!(app.world().get_entity(entity).is_err());
    }

    #[test]
    fn fade_proxies_finish_independently_and_timeout_does_not_claim_readiness() {
        let mut app = App::new();
        app.init_resource::<FadeRequest>().add_systems(Update, finish_fade_proxies);
        let pass = crate::gs_state::GsPass::OpaqueTested { aref: 8 };
        let first = Arc::new(AtomicBool::new(false));
        let second = Arc::new(AtomicBool::new(false));
        for ready in [&first, &second] {
            let entity = app.world_mut().spawn((FadeProxy { pass, ready: ready.clone(), frames: 0, finished: false },
                Mesh3d::default(), MeshMaterial3d::<MobyMaterial>::default())).id();
            app.world_mut().resource_mut::<FadeRequest>().entries.push(FadeEntry { proxy: entity, pass, ready: ready.clone() });
        }
        first.store(true, Ordering::Release);
        app.update();
        assert_eq!(app.world().resource::<FadeRequest>().entries.len(), 1);
        assert!(!second.load(Ordering::Acquire));
        let remaining = app.world().resource::<FadeRequest>().entries[0].proxy;
        app.world_mut().get_mut::<FadeProxy>(remaining).unwrap().frames = 599;
        app.update();
        assert!(app.world().resource::<FadeRequest>().entries.is_empty());
        assert!(!second.load(Ordering::Acquire));
        // A late result from the prior level cannot mark a new proxy ready.
        let new_level = Arc::new(AtomicBool::new(false));
        let entity = app.world_mut().spawn((FadeProxy { pass, ready: new_level.clone(), frames: 0, finished: false },
            Mesh3d::default(), MeshMaterial3d::<MobyMaterial>::default())).id();
        app.world_mut().resource_mut::<FadeRequest>().entries.push(FadeEntry { proxy: entity, pass, ready: new_level.clone() });
        first.store(true, Ordering::Release);
        app.update();
        assert!(app.world().get::<Mesh3d>(entity).is_some());
        assert_eq!(app.world().resource::<FadeRequest>().entries.len(), 1);
    }

    #[test]
    fn proxy_geometry_is_nonempty_and_has_no_triangle_area() {
        let mesh = proxy_mesh();
        let Some(VertexAttributeValues::Float32x3(positions)) = mesh.attribute(Mesh::ATTRIBUTE_POSITION) else { panic!("positions missing") };
        assert_eq!(positions.len(), 3);
        assert!(positions.iter().all(|p| *p == positions[0]));
        assert!(matches!(mesh.indices(), Some(Indices::U32(indices)) if indices == &[0, 1, 2]));
        assert!(matches!(mesh.attribute(ATTRIBUTE_MOBY_SKIN), Some(VertexAttributeValues::Uint32x4(values)) if values.iter().all(|v| *v == [0; 4])));
        assert!(matches!(mesh.attribute(ATTRIBUTE_MOBY_VID), Some(VertexAttributeValues::Uint32(values)) if values.iter().all(|v| *v == 0)));
    }

    #[test]
    fn proxy_waits_for_ready_and_keeps_entity_until_level_unload() {
        let mut app = App::new();
        app.init_resource::<PrewarmRequest>().add_systems(Update, finish_proxy);
        let entity = app.world_mut().spawn((PrewarmProxy::default(), Mesh3d::default(),
            MeshMaterial3d::<MobyMaterial>::default(), crate::display_blend::DisplayEffect)).id();
        app.world_mut().resource_mut::<PrewarmRequest>().proxy = Some(entity);
        app.update();
        assert!(app.world().get::<Mesh3d>(entity).is_some(), "must not retire before its exact pipeline is ready");
        app.world().resource::<PrewarmRequest>().ready.store(true, Ordering::Release);
        app.update();
        assert!(app.world().get::<Mesh3d>(entity).is_none());
        assert!(app.world().get::<MeshMaterial3d<MobyMaterial>>(entity).is_none());
        assert!(app.world().get::<PrewarmProxy>(entity).is_some(), "reserve the entity ID until unload");
        assert!(app.world().resource::<PrewarmRequest>().proxy.is_none());
        app.add_systems(Update, unload_proxy);
        app.update();
        assert!(app.world().get_entity(entity).is_err());
    }

    #[test]
    fn proxy_timeout_removes_draw_without_claiming_readiness() {
        let mut app = App::new();
        app.init_resource::<PrewarmRequest>().add_systems(Update, finish_proxy);
        let entity = app.world_mut().spawn((PrewarmProxy { frames: 599, finished: false }, Mesh3d::default(),
            MeshMaterial3d::<MobyMaterial>::default(), crate::display_blend::DisplayEffect)).id();
        app.world_mut().resource_mut::<PrewarmRequest>().proxy = Some(entity);
        app.update();
        assert!(app.world().get::<Mesh3d>(entity).is_none());
        assert!(!app.world().resource::<PrewarmRequest>().ready.load(Ordering::Acquire));
        assert!(app.world().get::<PrewarmProxy>(entity).unwrap().finished);
    }
}
