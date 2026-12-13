//! Offline cache population: queue dynamic pass variants without spawning actors
//! or changing the displayed scene. Normal gameplay only uses the disk cache.
use bevy::prelude::*;
use bevy::render::{Render, RenderApp, RenderSystems};
use bevy::render::render_resource::{PipelineCache, PipelineDescriptor, RenderPipelineDescriptor};
use std::collections::HashSet;
use bevy::shader::ShaderDefVal;

pub struct ShaderCachePlugin;
impl Plugin for ShaderCachePlugin {
    fn build(&self, app: &mut App) {
        if std::env::var("RC_SHADER_CACHE_SWEEP").as_deref() != Ok("1") { return; }
        assert_eq!(std::env::var("RC_SAVE_DIR").as_deref(), Ok("0"), "Cache population requires disabled saves");
        app.add_systems(Update, (
            inventory::<crate::moby_render::MobyMaterial>, inventory::<crate::moby_render::MobyMetalMaterial>,
            inventory::<crate::tfrag_render::TfragMaterial>, inventory::<crate::tie_render::TieMaterial>,
            inventory::<crate::shrub_render::ShrubMaterial>, inventory::<crate::particle_render::ParticleMaterial>,
            inventory::<crate::fx_draw::FxPrimMaterial>, inventory::<crate::sky_render::SkyMaterial>,
            inventory::<crate::shrub_billboard::BillboardMaterial>,
        ).run_if(bevy::ecs::schedule::common_conditions::run_once));
        app.sub_app_mut(RenderApp).add_systems(Render, sweep.in_set(RenderSystems::Cleanup));
    }
}
fn def_name(def: &ShaderDefVal) -> &str {
    match def { ShaderDefVal::Bool(n, _) | ShaderDefVal::Int(n, _) | ShaderDefVal::UInt(n, _) => n }
}
fn variants(base: &RenderPipelineDescriptor, path: &str) -> Vec<RenderPipelineDescriptor> {
    use crate::gs_state::GsPass;
    let mut out = Vec::new();
    if path.ends_with("/moby.wgsl") || path.ends_with("/moby_metal.wgsl") {
        let mut passes = vec![GsPass::Opaque, GsPass::BlendNoZ, GsPass::AdditiveNoZ, GsPass::EffectMix, GsPass::LateOpaque, GsPass::EffectOpaque];
        for aref in [8, 96] {
            passes.extend([GsPass::OpaqueTested { aref }, GsPass::ColorOnlyLowAlpha { aref }, GsPass::LateTested { aref }, GsPass::EffectLowAlpha { aref }, GsPass::EffectTested { aref }]);
        }
        for pass in passes {
            let mut d = base.clone();
            if let Some(f) = &mut d.fragment {
                f.shader_defs.retain(|v| !matches!(def_name(v), "GS_AREF" | "GS_ATEST_PASS" | "GS_ATEST_FAIL" | "DISPLAY_BLEND_ADD" | "DISPLAY_BLEND_MIX"));
            }
            pass.specialize(&mut d);
            out.push(d);
        }
    } else if path.ends_with("/fx_prim.wgsl") || path.ends_with("/hud.wgsl") {
        let name = if path.ends_with("/fx_prim.wgsl") { "FX_OPAQUE" } else { "HUD_ADD" };
        for enabled in [false, true] {
            let mut d = base.clone();
            if let Some(f) = &mut d.fragment {
                f.shader_defs.retain(|v| def_name(v) != name);
                if enabled { f.shader_defs.push(name.into()); }
            }
            out.push(d);
        }
    }
    out
}
fn sweep(cache: Res<PipelineCache>, server: Res<AssetServer>, mut seen: Local<usize>, mut keys: Local<HashSet<String>>, mut reported: Local<usize>) {
    let mut queued = Vec::new();
    for pipeline in cache.pipelines().skip(*seen) {
        *seen += 1;
        let PipelineDescriptor::RenderPipelineDescriptor(base) = &pipeline.descriptor else { continue; };
        if base.label.as_deref() == Some("offline shader cache sweep") { continue; }
        let Some(path) = server.get_path(base.vertex.shader.id()) else { continue; };
        for mut descriptor in variants(base, &path.to_string()) {
            descriptor.label = Some("offline shader cache sweep".into());
            if keys.insert(format!("{descriptor:?}")) { queued.push(descriptor); }
        }
    }
    if !queued.is_empty() { println!("shader cache sweep: queued {} dynamic variants", queued.len()); }
    let pending = !queued.is_empty();
    for descriptor in queued { cache.queue_render_pipeline(descriptor); }
    let count = cache.pipelines().count();
    if !pending && count != *reported && cache.pipelines().all(|p| matches!(p.state, bevy::render::render_resource::CachedPipelineState::Ok(_))) {
        println!("shader cache sweep: all {count} pipelines ready");
        *reported = count;
    }
}

/// Called before Bevy starts worker threads. Ports and its handheld suites
/// share the managed SD2 caches.
pub fn configure(_fixed_ports_play: bool) {
    #[cfg(all(target_arch = "aarch64", target_os = "linux"))]
    {
        let save_dir = std::env::var("RC_SAVE_DIR").unwrap_or_default();
        let (card, base) = match save_dir.as_str() {
            "/mnt/mmc/rerac/player/memcard" => ("/mnt/mmc", "/mnt/mmc/rerac/player/cache"),
            "/mnt/sdcard/rerac/player/memcard" => ("/mnt/sdcard", "/mnt/sdcard/rerac/player/cache"),
            _ => ("/mnt/sdcard", "/mnt/sdcard/rerac/cache"),
        };
        if !(_fixed_ports_play || (!save_dir.is_empty() && save_dir != "0")) {
            return;
        }
        if !std::fs::read_to_string("/proc/mounts").is_ok_and(|text| text.lines().any(|line| {
            let fields: Vec<_> = line.split_whitespace().collect();
            fields.get(1) == Some(&card) && fields.get(3).is_some_and(|v| v.split(',').any(|v| v == "rw"))
        }))
        {
            return;
        }
        for (key, directory) in [
            ("WGPU_GLES_PROGRAM_CACHE_DIR", "gl-programs-v1"),
            ("RC_RELOCATION_CACHE_DIR", "overlay-queries-v1"),
        ] {
            if std::env::var_os(key).is_none() {
                // Called once before worker threads. Explicit overrides win.
                unsafe { std::env::set_var(key, std::path::Path::new(base).join(directory)); }
            }
        }
    }
}

#[derive(Component)]
struct CacheProxy;
fn inventory<M: bevy::pbr::Material>(
    mut commands: Commands, materials: Res<Assets<M>>, mut meshes: ResMut<Assets<Mesh>>,
    entities: Query<(&MeshMaterial3d<M>, Option<&Mesh3d>, Option<&crate::hidden_world::DormantMesh>, Option<&bevy::mesh::MeshTag>, Has<crate::display_blend::DisplayEffect>), Without<CacheProxy>>,
) where <M as bevy::render::render_resource::AsBindGroup>::Data: Eq + std::hash::Hash {
    use bevy::mesh::{Indices, PrimitiveTopology, VertexAttributeValues as V};
    use bevy::asset::RenderAssetUsages;
    let mut seen = HashSet::new();
    let mut proxies = Vec::new();
    for (handle, active, dormant, tag, effect) in &entities {
        let Some(material) = materials.get(&handle.0) else { continue; };
        let Some(mesh) = active.or_else(|| dormant.map(|d| &d.0)).and_then(|m| meshes.get(&m.0)) else { continue; };
        if mesh.primitive_topology() != PrimitiveTopology::TriangleList { continue; }
        let Ok(attributes) = mesh.try_attributes() else { continue; };
        let signature = attributes.map(|(a, _)| format!("{a:?}")).collect::<Vec<_>>().join(";");
        if !seen.insert((material.bind_group_data(), signature, effect)) { continue; }
        let mut proxy = Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD);
        let mut valid = true;
        for (attribute, values) in mesh.try_attributes().unwrap() {
            macro_rules! first { ($($v:ident),*) => { match values { $(V::$v(v) => v.first().map(|a| V::$v(vec![*a; 3])),)* _ => None } }; }
            let first = first!(Float32, Sint32, Uint32, Float32x2, Float32x3, Float32x4,
                Sint32x2, Sint32x3, Sint32x4, Uint32x2, Uint32x3, Uint32x4,
                Sint16x2, Sint16x4, Uint16x2, Uint16x4, Snorm16x2, Snorm16x4,
                Unorm16x2, Unorm16x4, Sint8x2, Sint8x4, Uint8x2, Uint8x4,
                Snorm8x2, Snorm8x4, Unorm8x2, Unorm8x4);
            if let Some(first) = first { proxy.insert_attribute(attribute.clone(), first); }
            else { valid = false; break; }
        }
        if !valid { println!("shader cache inventory: unsupported/empty vertex format {}", std::any::type_name::<M>()); continue; }
        proxy.insert_indices(Indices::U32(vec![0, 0, 0]));
        proxies.push((proxy, handle.0.clone(), tag.map(|t| t.0), effect));
    }
    println!("shader cache inventory: {} {} variants", std::any::type_name::<M>(), proxies.len());
    for (mesh, material, tag, effect) in proxies {
        let mut entity = commands.spawn((CacheProxy, Mesh3d(meshes.add(mesh)), MeshMaterial3d::<M>(material), Transform::IDENTITY, Visibility::Visible, bevy::camera::visibility::NoFrustumCulling));
        if let Some(tag) = tag { entity.insert(bevy::mesh::MeshTag(tag)); }
        if effect { entity.insert(crate::display_blend::DisplayEffect); }
    }
}
