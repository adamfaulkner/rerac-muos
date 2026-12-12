//! **The runtime level change** (one path for every way the game changes level): the old level ends and the next one
//! is loaded in this process, exactly as the boot loads the first one. Spec: docs/plan/progression.md `## travel`.
//!
//! **API** (for the other lanes):
//! * `crate::travel_render::request_leave(dest)`: the game's `0x15f5c0 = dest; 0x15f570 = 1` (the level's main loop
//!   ends; `DoSpaceTransition` plays its cards / movies / flight and loads `dest` through this module; −1 = the front
//!   end). New Game (after the state reset to the template, level 0) and Load (after the restore) call it with the
//!   level to go to, Quit Game with −1 (`crate::media_render::request_level_exit` feeds it too).
//! * [`LevelChange::start_load`] / [`LevelChange::loaded`] / [`LevelChange::swap`]: the loader the transition drives
//!   (`read_file_entry_with_retry(level)` / `FUN_00257dc8` / the new overlay's `entry`). Every change goes through the
//!   transition (crate::travel_render) or the save-state restore below.
//!
//! **What a change does** ([`apply_switch`], an exclusive system at the end of the frame the transition asks for it):
//! 1. The new level was loaded on a worker thread ([`load_bundle`]: the level data, the loader's moby spawn pass with the
//!    ship of `0x13e056`, the fog zones), as the game's async loader runs behind the flight or a card.
//! 2. The old level's entities are despawned: every mesh, camera and UI root that is not [`KeepAcrossLevels`] (the main
//!    camera, the movie picture). The old level's state is dropped by each module's [`LevelUnload`] systems (the play
//!    state, the renderer's per-level resources: [`remove`] / [`reset`]).
//! 3. The level-wide resources are replaced: `Level`, `MobySpawn`, `FogState`, `GameFog`, `ClearColor`, the audio
//!    system's level data (`crate::audio_out::AudioOut::swap_level`); the current level ([`crate::level_load::level_index`])
//!    and the lumps the store keeps for the old one ([`rc_data::Lumps::forget_level`]).
//! 4. [`LevelGeneration`] + 1, then the level start runs again: [`LevelStartup`] / [`LevelPostStartup`] (the systems that
//!    ran at the boot's `Startup` / `PostStartup` for the level: the tfrags, ties, shrubs, mobys, sky, water,
//!    particles, HUD, shadows, occlusion), and on the next frame the lazy set-ups (`PreUpdate`: the gameplay set-up with
//!    the moby table, the load pass and `Game::new`, the menus, the attachments, the vendor and menu models) whose
//!    guards follow the generation.
//!
//! What the game keeps across a level change is the boot memory: the saved game (`Persistent`, the global chunks in
//! core memory and every level's chunks), the session (`Session`: re-initialised by the level start's hero init), the
//! ship index 0x13e056 ([`crate::level_load::set_ship`]), the options; this module keeps those and the app's own state
//! (the window, the settings, the menu mode, the movie player, the audio output).

use bevy::ecs::schedule::ScheduleLabel;
use bevy::prelude::*;
use std::path::PathBuf;
use std::sync::Mutex;
use std::thread::JoinHandle;

/// The level-start systems (run at the boot after `Startup`, and after each level change).
#[derive(ScheduleLabel, Clone, Debug, PartialEq, Eq, Hash)]
pub struct LevelStartup;

/// After [`LevelStartup`]'s commands (the boot's `PostStartup` systems of the level).
#[derive(ScheduleLabel, Clone, Debug, PartialEq, Eq, Hash)]
pub struct LevelPostStartup;

/// The old level's state dropped before the change (each module registers its own: [`remove`] / [`reset`]).
#[derive(ScheduleLabel, Clone, Debug, PartialEq, Eq, Hash)]
pub struct LevelUnload;

/// Frame-boundary lifecycle: flush all Update/PostUpdate entity writes before
/// retiring the outgoing world, then start/commit the destination load.
#[derive(SystemSet, Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub(crate) enum LevelEndFrame { Retire, Switch }

/// An entity a level change keeps (the main camera, the movie UI).
#[derive(Component, Clone, Copy, Debug, Default)]
pub struct KeepAcrossLevels;

/// The level generation: 0 at the boot, +1 per change. The lazy per-level set-ups re-run when it changes
/// (`Res<LevelGeneration>::is_changed`).
#[derive(Resource, Default, Debug, Clone, Copy, PartialEq, Eq, bevy::render::extract_resource::ExtractResource)]
pub struct LevelGeneration(pub u64);

pub(crate) fn light_title_boot(generation: u64) -> bool {
    generation == 0 && crate::saves::front_end_requested()
        && std::env::var("RC_TITLE_BOOT_LIGHT").as_deref() != Ok("0")
}

pub(crate) fn build_boot_world(generation: Res<LevelGeneration>) -> bool {
    !light_title_boot(generation.0)
}

/// A level's data as the loader leaves it (crate::main at the boot, [`LevelChange`] at a change).
pub struct LevelBundle {
    pub index: u32,
    pub level: crate::level_load::LoadedLevel,
    pub spawn: crate::moby_spawn::MobySpawn,
    pub fog: crate::fog_state::FogState,
}

/// Loads level `index` (its data, the loader's moby spawn pass, the fog zones): the one load path of the boot and of
/// every change.
pub fn load_bundle(root: &std::path::Path, index: u32, save: &rc_formats::moby_spawn::SpawnSave) -> anyhow::Result<LevelBundle> {
    let mut level = crate::level_load::load_level(root, index)?;
    if crate::disc_source::game(root) == crate::disc_source::Game::Rac2 {
        // Going Commando: no load-pass spawn rules (no mobys yet) and no fog zones (its section is not mapped yet).
        let spawn = crate::moby_spawn::MobySpawn { enabled: false, states: Vec::new(), ship: None };
        let data = crate::fog_state::FogLevelData { zones: Default::default(), mesh: level.collision.as_deref().cloned(), lights: Default::default() };
        let fog = crate::fog_state::FogState::new(data, &level.fog);
        return Ok(LevelBundle { index, level, spawn, fog });
    }
    let spawn = crate::moby_spawn::apply_load_pass(root, index, &mut level, save)?;
    let fog = crate::fog_state::FogState::new(crate::fog_state::load(root, index)?, &level.fog);
    Ok(LevelBundle { index, level, spawn, fog })
}

/// The loader of the next level.
#[derive(Resource, Default)]
pub struct LevelChange {
    load: Option<Load>,
    pending: Option<PendingLoad>,
    /// The swap was asked for: done at the end of the frame once the load is ready.
    swap: bool,
    restore: Option<crate::save_states::Restore>,
}

struct PendingLoad {
    index: u32,
    save: rc_formats::moby_spawn::SpawnSave,
    frames: u8,
}

struct Load {
    index: u32,
    thread: Mutex<Option<JoinHandle<anyhow::Result<LevelBundle>>>>,
    result: Option<anyhow::Result<LevelBundle>>,
}

/// Replay the handheld's retirement/delayed-load ordering on a local GLES
/// renderer. The diagnostic override is disabled whenever a save card is enabled.
pub(crate) fn handheld_lifecycle() -> bool {
    cfg!(all(feature = "vertex-data-textures", target_os = "linux", target_arch = "aarch64"))
        || (cfg!(feature = "vertex-data-textures")
            && std::env::var("RC_SAVE_DIR").as_deref() == Ok("0")
            && std::env::var("RERAC_TEST_HANDHELD_LIFECYCLE").as_deref() == Ok("1"))
}

impl LevelChange {
    pub(crate) fn start_restore(&mut self, restore: crate::save_states::Restore) -> bool {
        if self.load.is_some() || self.pending.is_some() { return false; }
        let index = restore.state.global.level as u32;
        self.start_load(index, crate::gameplay::level_spawn_save(Some(&restore.state), index));
        self.restore = Some(restore);
        true
    }

    pub(crate) fn restoring(&self) -> bool { self.restore.is_some() }

    /// `read_file_entry_with_retry(level)` and the async loader: level `index` loads on a worker thread.
    pub fn start_load(&mut self, index: u32, save: rc_formats::moby_spawn::SpawnSave) {
        if self.load.as_ref().is_some_and(|l| l.index == index)
            || self.pending.as_ref().is_some_and(|l| l.index == index) { return; }
        if handheld_lifecycle() {
            // Allow the blanked title's deferred despawns and render assets to
            // retire before allocating the next level on the worker thread.
            self.load = None;
            self.pending = Some(PendingLoad { index, save, frames: 3 });
            self.swap = false;
            return;
        }
        self.launch(index, save);
    }

    fn launch(&mut self, index: u32, save: rc_formats::moby_spawn::SpawnSave) {
        crate::level_load::level_change_started();
        let root: PathBuf = crate::level_load::extracted_root();
        let t = std::thread::Builder::new().name(format!("level {index:02} load")).spawn(move || load_bundle(&root, index, &save));
        let (thread, result) = match t {
            Ok(h) => (Some(h), None),
            Err(e) => (None, Some(Err(anyhow::anyhow!("cannot start the level loader thread: {e}")))),
        };
        println!("level switch: loading level {index:02} in the background");
        self.load = Some(Load { index, thread: Mutex::new(thread), result });
        self.swap = false;
    }

    /// `FUN_00257dc8`: the load is done (or failed: the failure is reported at the swap).
    pub fn loaded(&mut self) -> bool {
        let Some(l) = self.load.as_mut() else { return false };
        if l.result.is_some() { return true; }
        let mut g = l.thread.lock().unwrap_or_else(|e| e.into_inner());
        if g.as_ref().is_some_and(|h| h.is_finished()) {
            let h = g.take().unwrap();
            drop(g);
            l.result = Some(h.join().unwrap_or_else(|_| Err(anyhow::anyhow!("the level loader thread panicked"))));
            return true;
        }
        false
    }

    /// The new overlay's `entry`: swap at the end of this frame (the load must be done).
    pub fn swap(&mut self) { self.swap = true; }
}

/// [`LevelUnload`]: remove resource `T` (the lazy set-up re-creates it).
pub fn remove<T: Resource>(mut commands: Commands) { commands.remove_resource::<T>(); }

/// [`LevelUnload`]: `T` back to its default (a per-frame or per-level cache built at the plugin's `build`).
pub fn reset<T: Resource + Default>(mut commands: Commands) { commands.insert_resource(T::default()); }

pub struct LevelSwitchPlugin;

impl Plugin for LevelSwitchPlugin {
    fn build(&self, app: &mut App) {
        app.init_schedule(LevelStartup)
            .init_schedule(LevelPostStartup)
            .init_schedule(LevelUnload)
            .init_resource::<LevelGeneration>()
            .init_resource::<LevelChange>()
            .add_systems(PostStartup, run_level_startup)
            .configure_sets(Last, (LevelEndFrame::Retire, LevelEndFrame::Switch).chain())
            .add_systems(Last, launch_pending.before(apply_switch).in_set(LevelEndFrame::Switch))
            .add_systems(Last, apply_switch.in_set(LevelEndFrame::Switch));
        #[cfg(all(feature = "vertex-data-textures", target_os = "linux", target_env = "gnu"))]
        {
            app.add_systems(Last, reclaim_loading_heap.before(apply_switch));
            crate::heap_reclaim::install(app);
        }
    }
}

fn launch_pending(mut change: ResMut<LevelChange>) {
    let Some(pending) = change.pending.as_mut() else { return };
    if pending.frames > 0 {
        pending.frames -= 1;
        return;
    }
    let pending = change.pending.take().unwrap();
    #[cfg(all(feature = "vertex-data-textures", target_os = "linux", target_env = "gnu"))]
    {
        rc_data::global().forget_unused(&crate::level_load::extracted_root());
        crate::heap_reclaim::release_unused_pages("before next level", 0);
    }
    change.launch(pending.index, pending.save);
}

/// The zero-storage GLES path runs on memory-constrained Linux devices. Parsing
/// and preparing a level leaves temporary allocations in glibc's arenas even
/// after their Rust owners are gone. At the first completed main-world update
/// of each level, evict source lumps with no remaining consumers and return
/// unused pages to the kernel. Live Arcs remain cached. Later scene requests
/// reload evicted source data normally; do not evict it on every frame.
#[cfg(all(feature = "vertex-data-textures", target_os = "linux", target_env = "gnu"))]
fn reclaim_loading_heap(
    generation: Res<LevelGeneration>,
    device: Res<bevy::render::renderer::RenderDevice>,
    mut previous: Local<Option<u64>>,
) {
    if device.limits().max_storage_buffers_per_shader_stage != 0 || *previous == Some(generation.0) { return; }
    *previous = Some(generation.0);
    let (entries, bytes) = rc_data::global().forget_unused(&crate::level_load::extracted_root());
    if std::env::var("RC_RENDER_DIAG").is_ok_and(|value| value.trim() == "1") {
        println!("level lump reclaim: generation {}, released {entries} unused entries / {bytes} payload bytes (not RSS); live consumers retained", generation.0);
    }
    crate::heap_reclaim::release_unused_pages("level", generation.0);
}

/// The boot's level start: [`LevelStartup`] then [`LevelPostStartup`] (after the app's `Startup`: the main camera).
fn run_level_startup(world: &mut World) {
    world.run_schedule(LevelStartup);
    world.run_schedule(LevelPostStartup);
}

/// The swap (module docs).
fn apply_switch(world: &mut World) {
    if world.resource::<LevelChange>().restoring() {
        let mut change = world.resource_mut::<LevelChange>();
        if !change.loaded() { return; }
        change.swap();
    }
    let due = world.get_resource::<LevelChange>().is_some_and(|c| c.swap && c.load.as_ref().is_some_and(|l| l.result.is_some()));
    if !due { return; }
    let (load, restore) = {
        let mut change = world.resource_mut::<LevelChange>();
        change.swap = false;
        (change.load.take().unwrap(), change.restore.take())
    };
    let bundle = match load.result.unwrap() {
        Ok(b) => b,
        Err(e) => {
            // The game has no failure path (the disc read retries forever): the port stays on the old level.
            eprintln!("level switch: level {:02} not loaded ({e:#}); staying on level {:02}", load.index, crate::level_load::level_index());
            if restore.is_some() {
                world.resource_mut::<crate::save_states::Controls>().notice("Could not load save state");
            }
            return;
        }
    };
    let t0 = std::time::Instant::now();
    let old = crate::level_load::level_index();
    world.run_schedule(LevelUnload);
    despawn_level_entities(world);
    let LevelBundle { index, mut level, spawn, fog } = bundle;
    crate::level_load::set_level_index(index);
    rc_data::global().forget_level(&crate::level_load::extracted_root(), old);
    if let Some(data) = level.audio.take() {
        if let Some(mut out) = world.get_resource_mut::<crate::audio_out::AudioOut>() { out.swap_level(data); }
    }
    let bg = level.background;
    world.insert_resource(crate::game_camera::GameFog::new(level.fog, rc_game::fog_zones::PARTICLE_FAR12));
    world.insert_resource(ClearColor(Color::srgb_u8(bg[0], bg[1], bg[2])));
    world.insert_resource(fog);
    world.insert_resource(spawn);
    world.insert_resource(crate::Level(level));
    if let Some(restore) = restore {
        world.insert_resource(crate::gameplay::Persistent(restore.state));
        world.insert_resource(crate::gameplay::Session(restore.session));
        world.insert_resource(restore.pose);
        world.resource_mut::<crate::save_states::Controls>().notice(format!("Loaded state {}", restore.slot + 1));
    }
    #[cfg(all(feature = "vertex-data-textures", target_os = "linux", target_arch = "aarch64", target_env = "gnu"))]
    {
        // Replacing Level and running LevelUnload just dropped the outgoing
        // planet's remaining CPU data. Release its now-unused source lumps and
        // allocator pages before destination meshes and textures are built.
        rc_data::global().forget_unused(&crate::level_load::extracted_root());
        crate::heap_reclaim::release_unused_pages("between levels", world.resource::<LevelGeneration>().0);
    }
    world.resource_mut::<LevelGeneration>().0 += 1;
    world.run_schedule(LevelStartup);
    world.run_schedule(LevelPostStartup);
    println!("level switch: level {old:02} → {index:02} in {:.1} ms (generation {})", t0.elapsed().as_secs_f64() * 1e3, world.resource::<LevelGeneration>().0);
}

/// Despawns every mesh (including suspended ones), camera and UI root of the old level.
/// Kept entities and descendants of [`KeepAcrossLevels`] are preserved.
fn despawn_level_entities(world: &mut World) {
    let mut q = world.query_filtered::<Entity, (Or<(With<Mesh3d>, With<crate::hidden_world::DormantMesh>, With<Mesh2d>, With<Camera>, With<Node>)>, Without<KeepAcrossLevels>)>();
    let candidates: Vec<Entity> = q.iter(world).collect();
    let mut gone = 0usize;
    for e in candidates {
        // A child of a kept entity stays with it.
        let mut cur = e;
        let mut kept = false;
        while let Some(p) = world.get::<ChildOf>(cur).map(|c| c.parent()) {
            if world.get::<KeepAcrossLevels>(p).is_some() {
                kept = true;
                break;
            }
            cur = p;
        }
        if kept { continue; }
        if world.get_entity(e).is_ok() && world.despawn(e) { gone += 1; }
    }
    println!("level switch: {gone} entities of the old level despawned");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn retirement_follows_deferred_frame_writes_and_precedes_destination_spawn() {
        #[derive(Component)]
        struct Outgoing;
        #[derive(Component)]
        struct Updated;
        #[derive(Component)]
        struct Destination;
        fn write(mut commands: Commands, entities: Query<Entity, With<Outgoing>>) {
            for entity in &entities { commands.entity(entity).insert(Updated); }
        }
        fn retire(mut commands: Commands, entities: Query<(Entity, Has<Updated>), With<Outgoing>>) {
            for (entity, updated) in &entities {
                assert!(updated, "frame writes must be applied before retirement");
                commands.entity(entity).despawn();
            }
        }
        fn switch(mut commands: Commands, outgoing: Query<Entity, With<Outgoing>>) {
            assert!(outgoing.is_empty(), "retirement commands must apply before the swap");
            commands.spawn(Destination);
        }
        let mut app = App::new();
        let old = app.world_mut().spawn(Outgoing).id();
        app.configure_sets(Last, (LevelEndFrame::Retire, LevelEndFrame::Switch).chain())
            .add_systems(PostUpdate, write)
            .add_systems(Last, retire.in_set(LevelEndFrame::Retire))
            .add_systems(Last, switch.in_set(LevelEndFrame::Switch));
        app.update();
        assert!(app.world().get_entity(old).is_err());
        assert_eq!(app.world_mut().query_filtered::<Entity, With<Destination>>().iter(app.world()).count(), 1);
    }

    #[test]
    fn dormant_meshes_unload_with_their_level_and_keep_rules_still_apply() {
        use crate::hidden_world::DormantMesh;
        let mut world = World::new();
        let old = world.spawn(Mesh3d::default()).id();
        let sleeping = world.spawn(DormantMesh(Mesh3d::default())).id();
        let kept = world.spawn((DormantMesh(Mesh3d::default()), KeepAcrossLevels)).id();
        let parent = world.spawn(KeepAcrossLevels).id();
        let child = world.spawn((DormantMesh(Mesh3d::default()), ChildOf(parent))).id();
        despawn_level_entities(&mut world);
        assert!(world.get_entity(old).is_err());
        assert!(world.get_entity(sleeping).is_err());
        for entity in [kept, parent, child] { assert!(world.get_entity(entity).is_ok()); }
    }
}
