//! Return temporary loading/compiler allocations to the kernel on the
//! zero-storage Linux/glibc path. This runs in ordinary play as well as capture.

use bevy::prelude::*;
use bevy::render::extract_resource::ExtractResourcePlugin;
use bevy::render::render_resource::{CachedPipelineState, PipelineCache};
use bevy::render::renderer::RenderDevice;
use bevy::render::{Render, RenderApp, RenderSystems};

use crate::level_switch::LevelGeneration;

/// The experimental late-batch policy retains reclamation through the first
/// fully-ready batch of each level. Later startup assets may still arrive.
#[derive(Resource)]
struct PipelineReclaimPolicy {
    defer_late: bool,
    settled_generation: Option<u64>,
}

impl PipelineReclaimPolicy {
    fn defer(&self, generation: u64) -> bool {
        self.defer_late && self.settled_generation == Some(generation)
    }
}

/// Keep glibc's initial large-allocation threshold fixed for this constrained
/// renderer. Dynamic threshold growth otherwise puts later temporary buffers
/// into arenas, where smaller live objects can prevent returning their pages.
/// Called before loading data or starting Bevy/driver worker threads: mallopt
/// is an initialization operation. The setting applies only to this process.
pub fn configure_allocator() -> anyhow::Result<()> {
    const LARGE_ALLOCATION_BYTES: i32 = 128 * 1024;
    // Fixing the default initial threshold disables its dynamic growth. Large
    // freed mappings can then be returned without waiting for a loading trim.
    if unsafe { libc::mallopt(libc::M_MMAP_THRESHOLD, LARGE_ALLOCATION_BYTES) } != 1 {
        anyhow::bail!("cannot configure the constrained renderer's glibc mmap threshold");
    }
    if std::env::var("RC_RENDER_DIAG").is_ok_and(|value| value.trim() == "1") {
        println!("allocator mapping policy: fixed {LARGE_ALLOCATION_BYTES}-byte glibc mmap threshold before data load; arena count unchanged (allocation policy, not a memory budget)");
    }
    Ok(())
}

pub fn install(app: &mut App) {
    app.add_plugins(ExtractResourcePlugin::<LevelGeneration>::default());
    if let Some(render) = app.get_sub_app_mut(RenderApp) {
        render.insert_resource(PipelineReclaimPolicy {
            defer_late: std::env::var("RC_DEFER_LATE_PIPELINE_TRIMS").as_deref() == Ok("1"),
            settled_generation: None,
        });
        render.add_systems(Render, (
            before_pipeline_compilation.after(RenderSystems::Prepare).before(RenderSystems::Render),
            after_pipeline_preparation.in_set(RenderSystems::Cleanup),
        ));
    }
}

/// Mesh/texture preparation frees temporary CPU buffers before the synchronous
/// shader compiler needs its own working memory. Release those pages at the
/// boundary, including when shaders are still loading. A new level/batch may
/// need another pass; a steady frame or shader retry with the same count does
/// not. Waiting only for all pipelines to finish can miss this earlier peak.
fn before_pipeline_compilation(
    generation: Res<LevelGeneration>,
    cache: Res<PipelineCache>,
    device: Res<RenderDevice>,
    policy: Res<PipelineReclaimPolicy>,
    mut previous: Local<Option<(u64, usize)>>,
) {
    let storage_limit = device.limits().max_storage_buffers_per_shader_stage;
    if storage_limit != 0 { return; }
    let active = cache.pipelines().filter(|pipeline|
        !crate::determinism::disabled_sparse_placeholder(&pipeline.descriptor, storage_limit)).count();
    let batch = (generation.0, active);
    if active == 0 || *previous == Some(batch) { return; }
    *previous = Some(batch);
    if policy.defer(generation.0) {
        println!("heap reclaim: deferred late render preparation batch of {active} pipelines");
        return;
    }
    release_unused_pages("render preparation", generation.0);
}

/// Level startup reclaims before render assets and shaders are prepared. Their
/// preparation leaves a second temporary heap peak. Reclaim once each new
/// batch is ready, and again after a level change even if its pipelines were
/// cached. Skip steady frames and incomplete/failed real pipelines; exempt
/// only Bevy's disabled null sparse placeholder.
fn after_pipeline_preparation(
    generation: Res<LevelGeneration>,
    cache: Res<PipelineCache>,
    device: Res<RenderDevice>,
    mut policy: ResMut<PipelineReclaimPolicy>,
    mut previous: Local<Option<(u64, usize)>>,
) {
    let storage_limit = device.limits().max_storage_buffers_per_shader_stage;
    if storage_limit != 0 { return; }
    let mut active = 0;
    for pipeline in cache.pipelines() {
        if crate::determinism::disabled_sparse_placeholder(&pipeline.descriptor, storage_limit) { continue; }
        if !matches!(pipeline.state, CachedPipelineState::Ok(_)) { return; }
        active += 1;
    }
    let batch = (generation.0, active);
    if active == 0 || *previous == Some(batch) { return; }
    *previous = Some(batch);
    if policy.defer(generation.0) {
        println!("heap reclaim: deferred late ready batch of {active} pipelines");
        return;
    }
    release_unused_pages("render pipelines", generation.0);
    policy.settled_generation = Some(generation.0);
}

#[cfg(test)]
mod tests {
    use super::PipelineReclaimPolicy;

    #[test]
    fn late_deferral_keeps_initial_reclaim_and_resets_for_next_level() {
        let mut policy = PipelineReclaimPolicy { defer_late: true, settled_generation: None };
        assert!(!policy.defer(7));
        policy.settled_generation = Some(7);
        assert!(policy.defer(7));
        assert!(!policy.defer(8));
        policy.defer_late = false;
        assert!(!policy.defer(7));
    }
}

pub fn release_unused_pages(phase: &str, generation: u64) {
    let diagnostic = std::env::var("RC_RENDER_DIAG").is_ok_and(|value| value.trim() == "1");
    let resident_kib = || -> Option<u64> {
        std::fs::read_to_string("/proc/self/status").ok()?.lines()
            .find_map(|line| line.strip_prefix("VmRSS:")?.split_whitespace().next()?.parse().ok())
    };
    let before = diagnostic.then(|| (unsafe { libc::mallinfo2() }, resident_kib()));
    // malloc_trim releases only unused allocator pages and is thread-safe.
    let released = unsafe { libc::malloc_trim(0) };
    if let Some((before, rss_before)) = before {
        let after = unsafe { libc::mallinfo2() };
        println!("{phase} heap reclaim: generation {generation}, released unused pages {}, RSS KiB {:?} -> {:?}, arena bytes {} -> {}, free bytes {} -> {} (allocator observation, not full-stack/GPU memory)",
            released != 0, rss_before, resident_kib(), before.arena, after.arena, before.fordblks, after.fordblks);
    }
}
