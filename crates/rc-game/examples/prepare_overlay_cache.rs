//! Populate portable lookup results without a window, GPU, audio device or console.
//! Usage: cargo run --release -p rc-game --example prepare_overlay_cache -- DATA CACHE LEVEL...
use std::{path::PathBuf, sync::Arc, time::Instant};
use rc_formats::level_overlay::LevelOverlay;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = std::env::args().skip(1);
    let root = PathBuf::from(args.next().ok_or("expected DATA CACHE LEVEL...")?);
    let cache = PathBuf::from(args.next().ok_or("expected CACHE LEVEL...")?);
    if !cache.is_absolute() { return Err("CACHE must be absolute".into()); }
    let levels = args.map(|s| s.parse::<u32>()).collect::<Result<Vec<_>, _>>()?;
    if levels.is_empty() || levels.iter().any(|&l| l > 18) { return Err("choose levels 0 through 18".into()); }
    // Single-threaded tool, before any library work; never change the data folder.
    unsafe { std::env::set_var("RC_RELOCATION_CACHE_DIR", &cache); }
    for level in levels {
        let start = Instant::now();
        let file = |l: u32, name: &str| root.join(format!("levels/{l:02}/{name}"));
        let overlay = std::fs::read(file(level, "overlay.bin"))?;
        let target = LevelOverlay::parse(&overlay)?;
        let reference = |l: u32| std::fs::read(file(l, "overlay.bin")).ok()
            .and_then(|b| LevelOverlay::parse(&b).ok()).map(Arc::new);
        let level01 = reference(1).ok_or("reference overlay 01 missing")?;
        let _ = rc_game::moby_update::classes::LevelPorts::from_overlays(&target, &reference, &[0x2bd100]);
        let _ = rc_game::follow_camera::level::CameraPorts::from_overlays(&target, &reference);
        let _ = rc_game::moby_update::creature::react::tables_from_overlays(&target, &level01, &reference);
        let gameplay = rc_formats::wad::decompress(&std::fs::read(file(level, "gameplay_ntsc.bin"))?)?;
        let _ = rc_game::water::world::LevelWaterData::load(&overlay, &target, &reference, &gameplay)?;
        drop(target); // Flush compact results; release temporary analysis indexes.
        println!("prepared level {level:02} in {:.3}s", start.elapsed().as_secs_f64());
    }
    Ok(())
}
