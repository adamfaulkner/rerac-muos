//! The game has its own lighting and shadows, and never spawns a Bevy light.
//! Bevy nevertheless allocates full-size shadow arrays every frame. GL cannot
//! reinterpret its one-cube/one-layer placeholders as array texture targets.
//!
//! Keep Bevy's exact mesh-view layouts and draw commands, with the actual view
//! and global uniforms and cached empty resources for unused PBR bindings. This
//! supplies the view uniforms used by the game's custom unlit materials.
//! Avoid StandardMaterial on Mali: even `unlit` compiles PBR shadow functions
//! requiring the unsupported GL_EXT_texture_shadow_lod extension.

use bevy::ecs::schedule::ScheduleCleanupPolicy;
use bevy::pbr::{MeshPipeline, MeshPipelineViewLayoutKey, MeshViewBindGroup, ViewLightEntities};
use bevy::prelude::*;
use bevy::render::camera::ExtractedCamera;
use bevy::render::globals::GlobalsBuffer;
use bevy::render::render_resource::*;
use bevy::render::renderer::RenderDevice;
use bevy::render::texture::FallbackImage;
use bevy::render::view::{ExtractedView, Msaa, ViewUniformOffset, ViewUniforms};
use bevy::render::{Render, RenderApp, RenderSystems};
use std::collections::HashMap;

pub(super) fn install(app: &mut App) {
    app.add_systems(PostUpdate, assert_game_lighting);
    // The invariant above rules out Bevy lights and shadow casters. Their two
    // mesh-visibility walks still scan the scene every frame, even though the
    // game supplies its own lighting and shadows.
    crate::performance::wrap_post_update_before_compat_cleanup(app);
    app.world_mut().schedule_scope(PostUpdate, |world, schedule| {
        for remove in [
            schedule.remove_systems_in_set(bevy::light::check_dir_light_mesh_visibility, world, ScheduleCleanupPolicy::RemoveSystemsOnly),
            schedule.remove_systems_in_set(bevy::light::check_point_light_mesh_visibility, world, ScheduleCleanupPolicy::RemoveSystemsOnly),
        ] { remove.expect("remove unused Bevy shadow visibility checks"); }
    });
    crate::performance::wrap_render_before_compat_cleanup(app);
    let render = app.sub_app_mut(RenderApp);
    render.world_mut().schedule_scope(Render, |world, schedule| {
        for remove in [
            schedule.remove_systems_in_set(bevy::pbr::prepare_lights, world, ScheduleCleanupPolicy::RemoveSystemsOnly),
            schedule.remove_systems_in_set(bevy::pbr::prepare_mesh_view_bind_groups, world, ScheduleCleanupPolicy::RemoveSystemsOnly),
            // ReRAC's 3D views have ClusterConfig::None and use the empty GL
            // mesh-view bindings below. Building per-view light-cluster buffers
            // still costs CPU and GPU uploads even though no Bevy lights exist.
            schedule.remove_systems_in_set(bevy::pbr::prepare_clusters_for_cpu_clustering, world, ScheduleCleanupPolicy::RemoveSystemsOnly),
        ] { remove.expect("replace unused Bevy GL lighting bindings"); }
    });
    render.init_resource::<EmptyBindings>()
        .add_systems(Render, empty_lights.in_set(RenderSystems::CreateViews))
        .add_systems(Render, prepare_view_bindings.in_set(RenderSystems::PrepareBindGroups));
}

fn assert_game_lighting(lights: Query<Entity, Or<(
    Or<(
    With<bevy::light::PointLight>, With<bevy::light::SpotLight>,
    With<bevy::light::DirectionalLight>, With<bevy::light::RectLight>,
    With<bevy::light::EnvironmentMapLight>, With<bevy::light::IrradianceVolume>,
    With<bevy::light::Atmosphere>,
    )>, Or<(
    With<bevy::pbr::DistanceFog>, With<bevy::pbr::ScreenSpaceAmbientOcclusion>,
    With<bevy::pbr::ScreenSpaceReflections>, With<bevy::pbr::contact_shadows::ContactShadows>,
    With<bevy::core_pipeline::prepass::DepthPrepass>,
    With<bevy::core_pipeline::prepass::NormalPrepass>,
    With<bevy::core_pipeline::prepass::MotionVectorPrepass>,
    With<bevy::core_pipeline::prepass::DeferredPrepass>,
    With<bevy::core_pipeline::oit::OrderIndependentTransparencySettings>,
    )>,
)>>, ambient: Query<(), With<bevy::light::AmbientLight>>, standard: Query<&MeshMaterial3d<StandardMaterial>>, materials: Res<Assets<StandardMaterial>>) {
    assert!(lights.is_empty(), "ReRAC GL view bindings require the game's own lighting and passes; Bevy PBR lights, probes, atmosphere, fog, prepasses and screen effects are unsupported");
    assert!(ambient.is_empty(), "ReRAC GL views do not use Bevy ambient-light overrides");
    assert!(standard.iter().all(|material| materials.get(&material.0).is_none_or(|material| material.unlit)),
        "ReRAC GL views support unlit StandardMaterial only; the game supplies its own lighting");
}

fn empty_lights(mut commands: Commands, views: Query<Entity, (With<Camera3d>, With<ExtractedView>)>) {
    for view in &views { commands.entity(view).insert(ViewLightEntities { lights: Vec::new() }); }
}

enum EmptyBinding {
    Buffer(Buffer),
    Texture(TextureView),
    Sampler(Sampler),
}

impl EmptyBinding {
    fn resource(&self) -> BindingResource<'_> {
        match self {
            Self::Buffer(buffer) => buffer.as_entire_binding(),
            Self::Texture(view) => BindingResource::TextureView(view),
            Self::Sampler(sampler) => BindingResource::Sampler(sampler),
        }
    }
}

#[derive(Resource, Default)]
struct EmptyBindings {
    resources: HashMap<BindGroupLayoutDescriptor, Vec<(u32, EmptyBinding)>>,
    views: Vec<CachedViewEntry>,
    created: u64,
    reused: u64,
    frames: u32,
}

#[derive(PartialEq, Eq)]
struct ViewBindingsKey {
    main: BindGroupLayoutDescriptor,
    array: BindGroupLayoutDescriptor,
    empty: BindGroupLayoutDescriptor,
    view: (wgpu::Buffer, u64, Option<BufferSize>),
    globals: (wgpu::Buffer, u64, Option<BufferSize>),
}

#[derive(Clone)]
struct CachedViewBindings { main: BindGroup, binding_array: BindGroup, empty: BindGroup }

struct CachedViewEntry { key: ViewBindingsKey, groups: CachedViewBindings, used: bool }

fn buffer_key(resource: &BindingResource<'_>) -> (wgpu::Buffer, u64, Option<BufferSize>) {
    let BindingResource::Buffer(binding) = resource else { panic!("view/global uniforms must be buffer bindings") };
    (binding.buffer.clone(), binding.offset, binding.size)
}

fn make_empty(device: &RenderDevice, fallback: &FallbackImage, entry: &BindGroupLayoutEntry) -> EmptyBinding {
    assert!(entry.count.is_none(), "ReRAC GL views do not use bindless PBR resources");
    match entry.ty {
        BindingType::Buffer { ty, min_binding_size, .. } => {
            let size = min_binding_size.map_or(16, |size| size.get()).max(16).next_multiple_of(16);
            // WebGPU buffers are initialized to zero, including unused lighting
            // counts. Every dynamic dummy uniform uses offset zero.
            EmptyBinding::Buffer(device.create_buffer(&BufferDescriptor {
                label: Some("GL unused PBR buffer"), size,
                usage: if ty == BufferBindingType::Uniform { BufferUsages::UNIFORM } else { BufferUsages::STORAGE },
                mapped_at_creation: false,
            }))
        }
        BindingType::Texture { sample_type: TextureSampleType::Depth, view_dimension, multisampled } => {
            assert!(!multisampled, "ReRAC GL views have no depth prepass");
            let layers = match view_dimension { TextureViewDimension::CubeArray => 12, TextureViewDimension::Cube => 6, TextureViewDimension::D2Array => 2, _ => 1 };
            let texture = device.create_texture(&TextureDescriptor {
                label: Some("GL unused PBR shadow array"),
                size: Extent3d { width: 1, height: 1, depth_or_array_layers: layers },
                dimension: TextureDimension::D2, format: TextureFormat::Depth32Float,
                mip_level_count: 1, sample_count: 1,
                usage: TextureUsages::TEXTURE_BINDING, view_formats: &[],
            });
            EmptyBinding::Texture(texture.create_view(&TextureViewDescriptor { dimension: Some(view_dimension), ..default() }))
        }
        BindingType::Texture { view_dimension, multisampled, .. } => {
            assert!(!multisampled, "ReRAC GL views have no texture prepass");
            EmptyBinding::Texture(fallback.get(view_dimension).texture_view.clone())
        }
        BindingType::Sampler(kind) => EmptyBinding::Sampler(device.create_sampler(&SamplerDescriptor {
            label: Some("GL unused PBR sampler"),
            compare: (kind == SamplerBindingType::Comparison).then_some(CompareFunction::GreaterEqual),
            mag_filter: if kind == SamplerBindingType::Filtering { FilterMode::Linear } else { FilterMode::Nearest },
            min_filter: if kind == SamplerBindingType::Filtering { FilterMode::Linear } else { FilterMode::Nearest },
            ..default()
        })),
        _ => panic!("unsupported ReRAC GL mesh-view binding: {:?}", entry.ty),
    }
}

#[allow(clippy::too_many_arguments)]
fn prepare_view_bindings(
    mut commands: Commands,
    device: Res<RenderDevice>,
    cache: Res<PipelineCache>,
    pipeline: Res<MeshPipeline>,
    uniforms: Res<ViewUniforms>,
    globals: Res<GlobalsBuffer>,
    fallback: Res<FallbackImage>,
    mut empty: ResMut<EmptyBindings>,
    views: Query<(Entity, &ViewUniformOffset, &Msaa, Option<&ExtractedCamera>), With<Camera3d>>,
) {
    let _system_time = crate::performance::system_scope("render_compat.prepare_view_bindings");
    let (Some(view), Some(globals)) = (uniforms.uniforms.binding(), globals.buffer.binding()) else { return };
    for entry in &mut empty.views { entry.used = false; }
    for (entity, offset, msaa, camera) in &views {
        let mut key = MeshPipelineViewLayoutKey::from(*msaa);
        if camera.is_none_or(|camera| !camera.hdr) { key |= MeshPipelineViewLayoutKey::TONEMAP_IN_SHADER; }
        let layout = pipeline.view_layouts.get_view_layout(key);
        let binding_key = ViewBindingsKey {
            main: layout.main_layout.clone(), array: layout.binding_array_layout.clone(), empty: layout.empty_layout.clone(),
            view: buffer_key(&view), globals: buffer_key(&globals),
        };
        // The dynamic view offset is supplied separately for each draw. Views
        // using the same layouts and backing buffers can share these groups;
        // a resize/reallocation or binding-range change creates a fresh group.
        let cached = empty.views.iter_mut().find(|entry| entry.key == binding_key).map(|entry| {
            entry.used = true;
            entry.groups.clone()
        });
        let groups = if let Some(groups) = cached {
            empty.reused += 1;
            groups
        } else {
            let dummies = empty.resources.entry(layout.main_layout.clone()).or_insert_with(|| {
                layout.main_layout.entries.iter().filter(|entry| ![0, 11].contains(&entry.binding))
                    .map(|entry| (entry.binding, make_empty(&device, &fallback, entry))).collect()
            });
            let entries: Vec<_> = layout.main_layout.entries.iter().map(|entry| BindGroupEntry {
                binding: entry.binding,
                resource: match entry.binding {
                    0 => view.clone(), 11 => globals.clone(),
                    binding => dummies.iter().find(|(slot, _)| *slot == binding).unwrap().1.resource(),
                },
            }).collect();
            let main = device.create_bind_group("GL PS2 mesh view", &cache.get_bind_group_layout(&layout.main_layout), &entries);
            // Environment maps / irradiance probes are never spawned by the game.
            assert!(layout.binding_array_layout.entries.is_empty());
            let binding_array = device.create_bind_group("GL empty view array", &cache.get_bind_group_layout(&layout.binding_array_layout), &[]);
            let unused = device.create_bind_group("GL empty view", &cache.get_bind_group_layout(&layout.empty_layout), &[]);
            let groups = CachedViewBindings { main, binding_array, empty: unused };
            empty.views.push(CachedViewEntry { key: binding_key, groups: groups.clone(), used: true });
            empty.created += 1;
            groups
        };
        let main_offsets = layout.main_layout.entries.iter().filter_map(|entry| match entry.ty {
            BindingType::Buffer { has_dynamic_offset: true, .. } => Some(if entry.binding == 0 { offset.offset } else { 0 }),
            _ => None,
        }).collect();
        commands.entity(entity).insert(MeshViewBindGroup {
            main: groups.main, main_offsets, binding_array: groups.binding_array, empty: groups.empty,
        });
    }
    // Keep only keys used by current views. Old backing buffers/layouts are
    // released when views disappear or a uniform buffer is replaced.
    empty.views.retain(|entry| entry.used);
    empty.frames += 1;
    if empty.frames == 60 {
        if crate::performance::enabled() {
            println!("GL mesh view binding cache: {} group sets created, {} reused over 60 frames; {} live keys", empty.created, empty.reused, empty.views.len());
        }
        (empty.created, empty.reused, empty.frames) = (0, 0, 0);
    }
}
