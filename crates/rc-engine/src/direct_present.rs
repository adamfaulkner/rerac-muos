//! Optional single-pass presentation experiment. The game frame and all
//! scene/menu cameras stay unchanged; only the final window copy differs.

use bevy::core_pipeline::FullscreenShader;
use bevy::ecs::schedule::ScheduleLabel;
use bevy::prelude::*;
use bevy::render::camera::ExtractedCamera;
use bevy::render::extract_resource::ExtractResourcePlugin;
use bevy::render::render_asset::RenderAssets;
use bevy::render::render_resource::binding_types::{sampler, texture_2d};
use bevy::render::render_resource::{
    BindGroup, BindGroupEntries, BindGroupLayoutDescriptor, BindGroupLayoutEntries, BlendState,
    CachedRenderPipelineId, ColorTargetState, ColorWrites, FragmentState, PipelineCache,
    RenderPassDescriptor, RenderPipelineDescriptor, SamplerBindingType, SamplerId, ShaderStages,
    TextureFormat, TextureSampleType, TextureViewId, VertexState,
};
use bevy::render::renderer::{RenderContext, RenderDevice, ViewQuery};
use bevy::render::texture::GpuImage;
use bevy::render::view::ViewTarget;
use bevy::render::{RenderApp, RenderStartup};
use std::collections::HashMap;

#[cfg(test)]
mod tests;

pub(crate) fn enabled() -> bool { std::env::var("RC_DIRECT_PRESENT").as_deref() == Ok("1") }

#[derive(ScheduleLabel, Clone, Debug, PartialEq, Eq, Hash)]
pub(crate) struct DirectPresent;

pub(crate) struct DirectPresentPlugin;
impl Plugin for DirectPresentPlugin {
    fn build(&self, app: &mut App) {
        app.add_plugins(ExtractResourcePlugin::<crate::display::GameFrame>::default());
        let Some(render) = app.get_sub_app_mut(RenderApp) else { return };
        render.add_systems(RenderStartup, init)
            .add_schedule(Schedule::new(DirectPresent))
            .add_systems(DirectPresent, draw);
        if std::env::var("RC_NATIVE_FRAME_ALIAS").as_deref() == Ok("1") {
            use bevy::render::view::{prepare_view_attachments, prepare_view_targets, ViewTargetImageAliases};
            render.init_resource::<ViewTargetImageAliases>()
                .add_systems(bevy::render::Render, nominate_native_frame
                    .in_set(bevy::render::RenderSystems::PrepareViews)
                    .after(prepare_view_attachments).before(prepare_view_targets));
            println!("native frame alias: requested for 640x480 GameFrame; incompatible camera groups retain output copies");
        }
    }
}

fn nominate_native_frame(
    frame: Res<crate::display::GameFrame>,
    images: Res<RenderAssets<GpuImage>>,
    mut aliases: ResMut<bevy::render::view::ViewTargetImageAliases>,
) {
    aliases.clear();
    if frame.size != UVec2::new(640, 480) { return; }
    let Some(image) = images.get(&frame.image) else { return; };
    aliases.insert(bevy::camera::NormalizedRenderTarget::Image(frame.image.clone().into()),
        bevy::render::texture::CachedTexture {
            texture: image.texture.clone(), default_view: image.texture_view.clone(),
        });
}

#[derive(Resource)]
struct PresentPipelines {
    layout: BindGroupLayoutDescriptor,
    vertex: VertexState,
    shader: Handle<Shader>,
    formats: HashMap<TextureFormat, CachedRenderPipelineId>,
}

fn init(mut commands: Commands, assets: Res<AssetServer>, fullscreen: Res<FullscreenShader>) {
    commands.insert_resource(PresentPipelines {
        layout: BindGroupLayoutDescriptor::new("direct present texture", &BindGroupLayoutEntries::sequential(
            ShaderStages::FRAGMENT, (texture_2d(TextureSampleType::Float { filterable: true }), sampler(SamplerBindingType::Filtering)))),
        vertex: fullscreen.to_vertex_state(),
        shader: assets.load("shaders/direct_present.wgsl"),
        formats: HashMap::new(),
    });
}

#[allow(clippy::too_many_arguments)]
fn draw(
    view: ViewQuery<(&ExtractedCamera, &ViewTarget)>,
    frame: Res<crate::display::GameFrame>,
    images: Res<RenderAssets<GpuImage>>,
    device: Res<RenderDevice>,
    cache: Res<PipelineCache>,
    mut pipelines: ResMut<PresentPipelines>,
    mut binding: Local<Option<(TextureViewId, SamplerId, BindGroup)>>,
    mut ctx: RenderContext,
) {
    let (camera, target) = view.into_inner();
    let (Some(format), Some(size)) = (target.out_texture_view_format(), camera.physical_target_size) else { return };
    let Some(image) = images.get(&frame.image) else { return };
    let id = if let Some(id) = pipelines.formats.get(&format) { *id } else {
        let id = cache.queue_render_pipeline(RenderPipelineDescriptor {
            label: Some("direct present".into()),
            layout: vec![pipelines.layout.clone()],
            vertex: pipelines.vertex.clone(),
            fragment: Some(FragmentState {
                shader: pipelines.shader.clone(),
                shader_defs: match std::env::var("RC_HANDHELD_BRIGHTNESS").as_deref() {
                    Ok("1") => vec!["RERAC_HANDHELD_BRIGHT".into()],
                    Ok("2") => vec!["RERAC_HANDHELD_BRIGHTER".into()],
                    _ => vec![],
                },
                // GameFrame is already fully composited. GS framebuffer alpha is
                // game data, not display opacity; blending it over black darkens the scene.
                targets: vec![Some(ColorTargetState { format, blend: Some(BlendState::REPLACE), write_mask: ColorWrites::ALL })],
                ..default()
            }),
            ..default()
        });
        pipelines.formats.insert(format, id);
        id
    };
    let key = (image.texture_view.id(), image.sampler.id());
    if binding.as_ref().is_none_or(|(view, sampler, _)| (*view, *sampler) != key) {
        let group = device.create_bind_group("direct present", &cache.get_bind_group_layout(&pipelines.layout),
            &BindGroupEntries::sequential((&image.texture_view, &image.sampler)));
        *binding = Some((key.0, key.1, group));
    }
    let Some(attachment) = target.out_texture_color_attachment(Some(LinearRgba::BLACK)) else { return };
    let attachments = [Some(attachment)];
    let mut pass = ctx.command_encoder().begin_render_pass(&RenderPassDescriptor {
        label: Some("direct present"), color_attachments: &attachments,
        depth_stencil_attachment: None, timestamp_writes: None, occlusion_query_set: None, multiview_mask: None,
    });
    if let Some(pipeline) = cache.get_render_pipeline(id) {
        let viewport = crate::display::fit(frame.size, Vec2::new(size.x as f32, size.y as f32));
        pass.set_viewport((size.x as f32 - viewport.x) * 0.5, (size.y as f32 - viewport.y) * 0.5, viewport.x, viewport.y, 0.0, 1.0);
        pass.set_pipeline(pipeline);
        pass.set_bind_group(0, &binding.as_ref().unwrap().2, &[]);
        pass.draw(0..3, 0..1);
    }
}
