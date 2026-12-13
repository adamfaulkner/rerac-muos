//! Alpha-tested GS fragments blend while writing depth, so opaque bin IDs are
//! not a valid visual ordering key. Keep batch order independent of shader
//! compilation and storage-buffer versus uniform-buffer mesh preparation.
//!
//! This orders whole bins by their first scene entity, retaining instancing and
//! every draw's blend/depth state. It does not reproduce PS2 packet order across
//! interleaved bins. The default NoIndirectDrawing path has no multidraw bins;
//! RC_INDIRECT=1 retains Bevy's GPU instance ordering. RC_STABLE_MASK=0 restores
//! Bevy's resource-ID order for diagnosis; RC_MASK_TRACE=1 logs frame 180.

use bevy::core_pipeline::core_3d::AlphaMask3d;
use bevy::prelude::*;
use bevy::render::batching::sort_binned_render_phase;
use bevy::render::render_phase::ViewBinnedRenderPhases;
use bevy::render::render_resource::PipelineCache;
use bevy::render::{Extract, ExtractSchedule, Render, RenderApp, RenderSystems};
use crate::determinism::FrameNumber;

#[derive(Resource)]
struct Settings { stable: bool, trace: bool }

pub fn install(app: &mut App) {
    let enabled = |name| std::env::var(name).as_deref() == Ok("1");
    let settings = Settings { stable: std::env::var("RC_STABLE_MASK").as_deref() != Ok("0"), trace: enabled("RC_MASK_TRACE") };
    if !settings.stable && !settings.trace { return; }
    let trace = settings.trace;
    let Some(render_app) = app.get_sub_app_mut(RenderApp) else { return; };
    render_app.insert_resource(settings)
        .add_systems(Render, order_bins.after(sort_binned_render_phase::<AlphaMask3d>).in_set(RenderSystems::PhaseSort));
    if trace {
        render_app.add_systems(ExtractSchedule, extract_frame)
            .add_systems(Render, trace_bins.after(order_bins).in_set(RenderSystems::PhaseSort));
    }
}

fn extract_frame(mut commands: Commands, frame: Extract<Res<FrameNumber>>) {
    commands.insert_resource(**frame);
}

fn order_bins(
    mut phases: ResMut<ViewBinnedRenderPhases<AlphaMask3d>>, settings: Res<Settings>,
) {
    if !settings.stable { return; }
    for phase in phases.values_mut() {
        // Cache the minimum once per bin, not once per comparator. This
        // changes neither batching membership nor per-draw pipeline state.
        phase.batchable_meshes.sort_by_cached_key(|_, bin| bin.entities().keys().min().copied());
        phase.unbatchable_meshes.sort_by_cached_key(|_, bin| bin.entities.keys().min().copied());
        phase.non_mesh_items.sort_by_cached_key(|_, bin| bin.entities.keys().min().copied());
    }
}

fn trace_bins(
    phases: Res<ViewBinnedRenderPhases<AlphaMask3d>>, settings: Res<Settings>,
    frame: Res<FrameNumber>, cache: Res<PipelineCache>,
) {
    if frame.0 != 180 { return; }
    for (view, phase) in phases.iter() {
        info!("mask order view {view:?}: {} multidraw, {} batchable, {} unbatchable, stable {}", phase.multidrawable_meshes.len(), phase.batchable_meshes.len(), phase.unbatchable_meshes.len(), settings.stable);
        for (index, ((key, bin_key), bin)) in phase.batchable_meshes.iter().enumerate() {
            let descriptor = cache.get_render_pipeline_descriptor(key.pipeline);
            let entities: Vec<_> = bin.entities().keys().map(|entity| entity.to_bits()).collect();
            info!("mask bin {index}: shader {:?}, defs {:?}, mesh {:?}, entities {entities:?}", descriptor.vertex.shader.path(), descriptor.vertex.shader_defs, bin_key.asset_id);
        }
    }
}
