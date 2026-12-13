//! Renderer tuning read before Bevy starts its threads. Ports play embeds the
//! profile in the executable. Lab builds can use the frozen asset and explicit
//! developer overrides.

use anyhow::{bail, ensure, Context, Result};

/// An immutable per-session policy supplied by the selected runtime release.
/// Values are level bitmasks; feature overrides still take precedence.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct PlanetPolicy { pub lod1: u32, pub terrain_u16: u32, pub prop_u16: u32 }

impl PlanetPolicy {
    pub(crate) fn parse(value: &str) -> Result<Self> {
        let fields: Vec<_> = value.split(':').collect();
        ensure!(fields.len() == 4 && fields[0] == "1", "Unsupported planet policy schema");
        let parse = |field: &str| -> Result<u32> {
            ensure!(!field.is_empty() && field.bytes().all(|c| c.is_ascii_digit()), "Invalid planet policy mask");
            let mask: u32 = field.parse().context("Invalid planet policy mask")?;
            ensure!(mask <= 0x7ffff, "Planet policy mask exceeds valid levels");
            Ok(mask)
        };
        let result = Self { lod1: parse(fields[1])?, terrain_u16: parse(fields[2])?, prop_u16: parse(fields[3])? };
        ensure!(result.terrain_u16 & !result.lod1 == 0, "Terrain U16 policy requires LOD1");
        Ok(result)
    }

    pub(crate) fn includes(mask: u32, level: u32) -> bool {
        level < 19 && mask & (1 << level) != 0
    }
}

#[cfg(feature = "vertex-data-textures")]
static PLANET_POLICY: std::sync::OnceLock<Option<PlanetPolicy>> = std::sync::OnceLock::new();

#[cfg(feature = "vertex-data-textures")]
pub(crate) fn planet_policy() -> Option<PlanetPolicy> {
    PLANET_POLICY.get().copied().flatten()
}

const OPTIONS: [(&str, &str); 37] = [
    ("framebuffer_cache", "WGPU_GLES_FRAMEBUFFER_CACHE"),
    ("skip_empty_command_buffers", "WGPU_GLES_SKIP_EMPTY"),
    ("split_world_alpha", "RC_WORLD_ALPHA_SPLIT"),
    ("spatial_batches", "RC_WORLD_SPATIAL"),
    ("fresh_world_indices", "RC_WORLD_INDEX_FRESH"),
    ("shared_mesh_slabs", "RC_MESH_SLAB_SHARED"),
    ("cpu_staging", "WGPU_GLES_CPU_STAGING"),
    ("skip_transfer_resets", "WGPU_GLES_SKIP_TRANSFER_RESETS"),
    ("reuse_framebuffer_state", "WGPU_GLES_FRAMEBUFFER_REUSE"),
    ("split_actor_alpha", "RC_ACTOR_ALPHA_SPLIT"),
    ("detailed_gl_timings", "WGPU_GLES_COMMAND_TIMINGS"),
    ("cpu_billboard_cull", "RC_BILLBOARD_CPU_CULL"),
    ("single_thread_gl", "RC_GL_SINGLE_THREAD"),
    ("single_thread_main", "RC_MAIN_SINGLE_THREAD"),
    ("actor_texture_arrays", "RC_ACTOR_TEXTURE_ARRAYS"),
    ("parallel_poses", "RC_PARALLEL_POSES"),
    ("sparse_palette_uploads", "RC_SPARSE_PALETTE_UPLOADS"),
    ("sparse_actor_uploads", "RC_SPARSE_ACTOR_UPLOADS"),
    ("matrix_rotation_cache", "RC_MATRIX_ROTATION_CACHE"),
    ("cache_world_lods", "RC_CACHE_WORLD_LODS"),
    ("continuous_updates", "RC_HANDHELD_CONTINUOUS"),
    ("whole_system_timings", "RC_WHOLE_SYSTEM_TIMINGS"),
    ("cpu_diagnostics", "RC_CPU_DIAGNOSTICS"),
    ("coarse_actor_fades", "RC_COARSE_ACTOR_FADES"),
    ("coarse_world_props", "RC_COARSE_WORLD_PROPS"),
    ("fixed_baked_props", "RC_FIXED_BAKED_PROPS"),
    ("reduced_world_detail", "RC_HANDHELD_REDUCED_DETAIL"),
    ("minimal_world_detail", "RC_HANDHELD_MINIMAL_DETAIL"),
    ("fixed_baked_terrain_lod1", "RC_TFRAG_FIXED_LOD1"),
    ("half_emitter_density", "RC_HALF_EMITTER_DENSITY"),
    ("half_rate_sea_animation", "RC_HALF_RATE_SEA_ANIMATION"),
    ("native_frame_alias", "RC_NATIVE_FRAME_ALIAS"),
    ("opaque_terrain_split", "RC_TFRAG_OPAQUE_SPLIT"),
    ("opaque_prop_split", "RC_TIE_OPAQUE_SPLIT"),
    ("skip_empty_hud_static", "RC_HUD_SKIP_EMPTY_STATIC"),
    ("early_black_hud", "RC_HUD_EARLY_BLACK"),
    ("reduce_child_sparks", "RC_REDUCE_CHILD_SPARKS"),
];

#[cfg(feature = "vertex-data-textures")]
fn default_profile_value(variable: &str, enabled: bool, planet_policy: bool) -> &'static str {
    if variable == "RC_TIE_OPAQUE_SPLIT" && enabled { "auto" }
    else if matches!(variable, "RC_TFRAG_FIXED_LOD1" | "RC_WORLD_INDEX_FRESH" | "RC_PARALLEL_POSES") && !enabled && planet_policy { "auto" }
    else if enabled { "1" } else { "0" }
}

fn parse(text: &str) -> Result<[bool; OPTIONS.len()]> {
    let mut values = [None; OPTIONS.len()];
    let mut schema = false;
    for line in text.lines() {
        let line = line.split('#').next().unwrap_or_default().trim();
        if line.is_empty() { continue; }
        let (key, value) = line.split_once('=').context("Renderer profile expects key = value")?;
        let (key, value) = (key.trim(), value.trim());
        if key == "schema" {
            ensure!(!schema && value == "27", "Expected one renderer profile schema = 27");
            schema = true;
            continue;
        }
        let index = OPTIONS.iter().position(|option| option.0 == key)
            .with_context(|| format!("Unknown renderer profile key {key}"))?;
        ensure!(values[index].is_none(), "Duplicate renderer profile key {key}");
        values[index] = Some(match value {
            "true" => true,
            "false" => false,
            _ => bail!("Renderer profile {key} expects true or false"),
        });
    }
    ensure!(schema, "Renderer profile schema is missing");
    let mut result = [false; OPTIONS.len()];
    for (index, value) in values.into_iter().enumerate() {
        result[index] = value.with_context(|| format!("Renderer profile key {} is missing", OPTIONS[index].0))?;
    }
    Ok(result)
}

#[cfg(feature = "vertex-data-textures")]
pub fn configure(assets: &std::path::Path, ports_play: bool) -> Result<()> {
    let policy = match std::env::var("RC_PLANET_PERFORMANCE_POLICY") {
        Ok(value) => {
            ensure!(std::env::var("RC_TIE_MAX_DISTANCE").as_deref() == Ok("planet-performance"),
                "Planet performance policy requires the planet preset");
            let policy = PlanetPolicy::parse(&value)?;
            println!("planet performance policy: 1:{}:{}:{}", policy.lod1, policy.terrain_u16, policy.prop_u16);
            Some(policy)
        }
        Err(std::env::VarError::NotPresent) => None,
        Err(_) => bail!("Invalid planet performance policy encoding"),
    };
    PLANET_POLICY.set(policy).map_err(|_| anyhow::anyhow!("Planet policy already initialized"))?;
    let (text, source) = if ports_play {
        (include_str!("../assets/handheld-render.cfg").into(), "compiled Ports profile".into())
    } else {
        let path = assets.join("handheld-render.cfg");
        let text = std::fs::read_to_string(&path)
            .with_context(|| format!("Cannot read handheld renderer profile {}", path.display()))?;
        (text, path.display().to_string())
    };
    let values = parse(&text).with_context(|| format!("Invalid renderer profile {source}"))?;
    let mut effective = Vec::new();
    for ((key, variable), enabled) in OPTIONS.into_iter().zip(values) {
        // Preserve explicit developer overrides. The owned handheld launcher
        // starts with a clean environment; the frozen profile pins its values.
        if std::env::var_os(variable).is_none() {
            let planet_policy = std::env::var("RC_TIE_MAX_DISTANCE").as_deref() == Ok("planet-performance");
            std::env::set_var(variable, default_profile_value(variable, enabled, planet_policy));
        }
        effective.push(format!("{key}={}", std::env::var(variable).unwrap_or_else(|_| "<non-UTF8>".into())));
    }
    println!("handheld renderer profile: {}; {source}", effective.join(", "));
    Ok(())
}

/// Keep existing game/visibility schedule dependencies while avoiding worker
/// dispatch for small systems. Renderer, assets and I/O keep their own policy.
pub(crate) fn serial_main_schedules(app: &mut bevy::prelude::App) -> usize {
    use bevy::ecs::schedule::{Schedules, SingleThreadedExecutor};
    let world = app.world_mut();
    let mut labels = world.resource::<bevy::app::MainScheduleOrder>().labels.clone();
    labels.extend(world.resource::<bevy::app::FixedMainScheduleOrder>().labels.iter().copied());
    let mut schedules = world.resource_mut::<Schedules>();
    let mut count = 0;
    for label in labels {
        if let Some(schedule) = schedules.get_mut(label) {
            schedule.set_executor(SingleThreadedExecutor::new());
            count += 1;
        }
    }
    count
}

#[cfg(feature = "vertex-data-textures")]
pub fn configure_main_schedules(app: &mut bevy::prelude::App) {
    if std::env::var("RC_HANDHELD_CONTINUOUS").as_deref() == Ok("1") {
        continuous_window_updates(app);
    }
    if std::env::var("RC_MAIN_SINGLE_THREAD").as_deref() == Ok("1") {
        let count = serial_main_schedules(app);
        bevy::log::info!("handheld main schedules: {count} serial executors; fixed game ticks unchanged");
    }
}

pub(crate) fn continuous_window_updates(app: &mut bevy::prelude::App) {
    app.insert_resource(bevy::winit::WinitSettings::continuous());
    bevy::log::info!("handheld window updates: continuous regardless of compositor focus");
}

#[cfg(test)]
mod tests {
    use super::*;
    const PROFILE: &str = include_str!("../assets/handheld-render.cfg");
    const VALID: &str = "schema = 27\nframebuffer_cache = false\nskip_empty_command_buffers = true\nsplit_world_alpha = false\nspatial_batches = false\nfresh_world_indices = false\nshared_mesh_slabs = false\ncpu_staging = true\nskip_transfer_resets = false\nreuse_framebuffer_state = true\nsplit_actor_alpha = false\ndetailed_gl_timings = true\ncpu_billboard_cull = true\nsingle_thread_gl = true\nsingle_thread_main = true\nactor_texture_arrays = false\nparallel_poses = false\nsparse_palette_uploads = false\nsparse_actor_uploads = false\nmatrix_rotation_cache = false\ncache_world_lods = false\ncontinuous_updates = false\nwhole_system_timings = false\ncpu_diagnostics = false\ncoarse_actor_fades = false\ncoarse_world_props = false\nfixed_baked_props = false\nreduced_world_detail = false\nminimal_world_detail = false\nfixed_baked_terrain_lod1 = false\nhalf_emitter_density = false\nhalf_rate_sea_animation = false\nnative_frame_alias = true\nopaque_terrain_split = true\nopaque_prop_split = true\nskip_empty_hud_static = true\nearly_black_hud = true\nreduce_child_sparks = false\n";

    #[test]
    fn planet_policy_rejects_invalid_masks_and_resolves_each_level() {
        let policy = PlanetPolicy::parse("1:260:256:128").unwrap();
        assert!(PlanetPolicy::includes(policy.lod1, 2));
        assert!(PlanetPolicy::includes(policy.terrain_u16, 8));
        assert!(!PlanetPolicy::includes(policy.terrain_u16, 7));
        assert!(!PlanetPolicy::includes(policy.lod1, 19));
        assert_eq!(PlanetPolicy::parse("1:0:0:0").unwrap().lod1, 0);
        for invalid in ["", "2:0:0:0", "1:0:0", "1:0:0:0:0", "1:-1:0:0",
                        "1:524288:0:0", "1:0:1:0", "1:+1:0:0"] {
            assert!(PlanetPolicy::parse(invalid).is_err(), "{invalid}");
        }
    }

    #[cfg(feature = "vertex-data-textures")]
    #[test]
    fn planet_preset_uses_auto_only_for_default_medium_terrain() {
        assert_eq!(default_profile_value("RC_TFRAG_FIXED_LOD1", false, true), "auto");
        assert_eq!(default_profile_value("RC_TFRAG_FIXED_LOD1", false, false), "0");
        assert_eq!(default_profile_value("RC_TFRAG_FIXED_LOD1", true, true), "1");
        assert_eq!(default_profile_value("RC_WORLD_INDEX_FRESH", false, true), "auto");
        assert_eq!(default_profile_value("RC_WORLD_INDEX_FRESH", false, false), "0");
        assert_eq!(default_profile_value("RC_PARALLEL_POSES", false, true), "auto");
        assert_eq!(default_profile_value("RC_PARALLEL_POSES", false, false), "0");
        assert_eq!(default_profile_value("RC_WORLD_SPATIAL", false, true), "0");
        assert_eq!(default_profile_value("RC_TIE_OPAQUE_SPLIT", true, true), "auto");
        assert_eq!(default_profile_value("RC_TIE_OPAQUE_SPLIT", false, true), "0");
    }

    #[test]
    fn candidate_profile_is_complete_and_has_only_renderer_switches() {
        let values = parse(PROFILE).unwrap();
        assert_eq!(values.len(), OPTIONS.len());
        let changed = VALID.replace("spatial_batches = false", "spatial_batches = true");
        assert!(parse(&changed).unwrap()[3]);
    }

    #[test]
    fn malformed_profiles_fail_before_app_initialization() {
        for extra in ["unknown = true", "framebuffer_cache = true", "schema = 27"] {
            assert!(parse(&format!("{VALID}\n{extra}\n")).is_err());
        }
        assert!(parse(&VALID.replace("schema = 27", "schema = 99")).is_err());
        assert!(parse(&VALID.replace("cpu_staging = true", "cpu_staging = perhaps")).is_err());
        assert!(parse(&VALID.replace("cpu_staging = true", "")).is_err());
    }
}
