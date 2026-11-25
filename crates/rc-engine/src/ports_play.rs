//! The fixed play settings shared by the native Ports entry and the scene suites.

use std::ffi::OsStr;
use crate::handheld_suite::{self, Instrumentation};

const PORT_CARD: &str = "/mnt/sdcard/rerac/port/memcard";
pub(crate) const RENDER_HEIGHT: u16 = 480;

const SETTINGS: &[(&str, &str)] = &[
    ("RC_SETTINGS_FILE", "0"),
    ("RC_SETTINGS_PAGE", "0"),
    ("RC_WINDOW_SIZE", "640x480"),
    ("RC_ASPECT", "4:3"),
    ("RC_FULLSCREEN", "1"),
    ("RC_GFX_ANTI_ALIASING", "4x"),
    ("RC_GFX_DETAIL", "far"),
    ("RC_GFX_HUD", "original"),
    ("RC_GFX_TEXTURES", "smooth"),
    ("RC_SHADOWS", "0"),
    ("RC_CACHE", "0"),
    ("RC_THREADS", "1"),
    ("RC_AUDIO", "1"),
    ("RC_AUDIO_ASYNC", "1"),
    ("RC_DIRECT_PRESENT", "1"),
    ("RC_HANDHELD_BRIGHTNESS", "2"),
    ("RC_PIPELINE_SYNC", "1"),
    ("RC_NOVSYNC", "1"),
    ("RC_FRAME_CAP", "0"),
    ("RC_STABLE_MASK", "1"),
    ("RC_SWAY", "1"),
    ("RC_NO_SHRUBS", "1"),
    ("RC_MOBY_METAL", "0"),
    ("RC_FAST_EFFECTS", "1"),
    ("RC_SIMPLE_SEA", "1"),
    ("RC_DISABLE_GIZMOS", "1"),
    ("RC_TRIM_UNUSED_POSTPROCESS", "1"),
    ("RC_SKIP_HIDDEN_HERO_PALETTE", "1"),
    ("RC_SKY_BATCH", "1"),
    ("RC_MOBY_PREFETCH", "1"),
    ("RC_THREE_TICK_BUDGET", "1"),
    ("RC_TIE_MAX_DISTANCE", "planet-performance"),
    ("RC_PLANET_PERFORMANCE_POLICY", "1:392188:392188:392164"),
    ("RC_SPATIAL_MOBY_PALETTE", "1"),
    ("RC_EXPERIMENTAL_PROP_SIMPLIFY", "auto"),
    ("WGPU_BACKEND", "gl"),
];

fn retains_variable(name: &str, suite: bool) -> bool {
    if !name.starts_with("RC_") && !name.starts_with("WGPU_") { return true; }
    if matches!(name, "RC_DATA_DIR" | "RC_EXTRACTED" | "RC_SAVE_DIR" |
        "RC_HANDHELD_EXIT_CHORD" | "RC_PROP_SIMPLIFY_LIBRARY" | "WGPU_GLES_USE_GLOBAL_EGL") {
        return true;
    }
    suite && (matches!(name, "RC_LEVEL" | "RC_FRONTEND" | "RC_SCENE" | "RC_PLAY_SCRIPT" |
        "RC_PERF_REPORT" | "RC_CAPTURE_WINDOW")
        || (!cfg!(target_arch = "aarch64") && name == "WGPU_GLES_PROGRAM_CACHE_DIR"))
}

fn uses_ports_preset(suite: bool, on_arm_linux: bool, save_dir: Option<&OsStr>) -> bool {
    suite || (on_arm_linux && save_dir == Some(OsStr::new(PORT_CARD)))
}

pub(crate) fn active() -> bool {
    uses_ports_preset(handheld_suite::requested(), cfg!(all(target_arch = "aarch64", target_os = "linux")),
                      std::env::var_os("RC_SAVE_DIR").as_deref())
}

/// Call before reading settings or starting any game or renderer threads.
pub(crate) fn configure() -> bool {
    if !active() { return false; }
    let suite = handheld_suite::requested();
    for (name, _) in std::env::vars_os() {
        if !retains_variable(&name.to_string_lossy(), suite) { std::env::remove_var(name); }
    }
    for (name, value) in SETTINGS { std::env::set_var(name, value); }
    if let Some(instrumentation) = handheld_suite::instrumentation() {
        if instrumentation != Instrumentation::Production { std::env::set_var("WGPU_GLES_TIMINGS", "1"); }
        if instrumentation == Instrumentation::Full {
            std::env::set_var("WGPU_GLES_COMMAND_TIMINGS", "1");
            std::env::set_var("RC_CPU_DIAGNOSTICS", "1");
            std::env::set_var("RC_WHOLE_SYSTEM_TIMINGS", "1");
        }
    }
    let settings = SETTINGS.iter().map(|(name, value)| format!("{name}={value}")).collect::<Vec<_>>();
    println!("Ports play preset: {}", settings.join(", "));
    true
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn both_ports_play_and_isolated_suites_select_the_preset() {
        assert!(uses_ports_preset(false, true, Some(OsStr::new(PORT_CARD))));
        assert!(uses_ports_preset(true, false, Some(OsStr::new("0"))));
        assert!(uses_ports_preset(true, true, Some(OsStr::new("0"))));
        assert!(!uses_ports_preset(false, false, Some(OsStr::new(PORT_CARD))));
        for path in [None, Some(OsStr::new("0")), Some(OsStr::new("/tmp/test-card"))] {
            assert!(!uses_ports_preset(false, true, path));
        }
    }

    #[test]
    fn suite_transport_cannot_override_the_preset() {
        for name in ["RC_RESOLUTION", "RC_MSAA_SWITCH", "RC_AUDIO_LINEAR", "RC_WATER",
                     "RC_TFRAG_FIXED_LOD1", "WGPU_GLES_FRAMEBUFFER_CACHE"] {
            assert!(!retains_variable(name, true), "{name}");
        }
        assert!(retains_variable("RC_PLAY_SCRIPT", true));
        assert!(!retains_variable("RC_WHOLE_SYSTEM_TIMINGS", true));
        assert!(!retains_variable("RC_PLAY_SCRIPT", false));
        assert!(!retains_variable("RC_WHOLE_SYSTEM_TIMINGS", false));
    }
}
