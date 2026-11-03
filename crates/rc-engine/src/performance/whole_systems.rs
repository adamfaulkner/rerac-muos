//! Optional inclusive timings of parameter fetch, system body and deferred work.
//! Installed before schedule initialization; conditions/access/order stay intact.

use bevy::prelude::*;
use bevy::ecs::{
    change_detection::{CheckChangeTicks, Tick},
    query::FilteredAccessSet,
    schedule::{InternedSystemSet, Schedule, ScheduleLabel, Schedules, SystemWithAccess},
    system::{IntoSystem, RunSystemError, System, SystemIn, SystemStateFlags},
    world::{unsafe_world_cell::UnsafeWorldCell, DeferredWorld},
};
use bevy::utils::prelude::DebugName;
use std::any::TypeId;

struct MeasuredSystem {
    inner: SystemWithAccess,
    body: &'static str,
    deferred: &'static str,
    queued: &'static str,
}

impl System for MeasuredSystem {
    type In = ();
    type Out = ();

    fn name(&self) -> DebugName { self.inner.name() }
    fn system_type(&self) -> TypeId { self.inner.system_type() }
    fn flags(&self) -> SystemStateFlags { self.inner.flags() }

    unsafe fn run_unsafe(&mut self, input: SystemIn<'_, Self>, world: UnsafeWorldCell) -> Result<(), RunSystemError> {
        let _time = super::system_scope(self.body);
        // SAFETY: the executor validates the unchanged inner system's access;
        // this wrapper only forwards that same input and world.
        unsafe { self.inner.run_unsafe(input, world) }
    }

    fn apply_deferred(&mut self, world: &mut World) {
        let _time = super::system_scope(self.deferred);
        self.inner.apply_deferred(world);
    }

    fn queue_deferred(&mut self, world: DeferredWorld) {
        let _time = super::system_scope(self.queued);
        self.inner.queue_deferred(world);
    }

    fn initialize(&mut self, world: &mut World) -> FilteredAccessSet { self.inner.initialize(world) }
    fn check_change_tick(&mut self, check: CheckChangeTicks) { self.inner.check_change_tick(check); }
    fn default_system_sets(&self) -> Vec<InternedSystemSet> { self.inner.default_system_sets() }
    fn get_last_run(&self) -> Tick { self.inner.get_last_run() }
    fn set_last_run(&mut self, tick: Tick) { self.inner.set_last_run(tick); }
}

fn wrap(schedule: &mut Schedule, label: &str) -> usize {
    let systems: Vec<_> = schedule.graph().systems.iter()
        .map(|(key, system, _)| (key, system.name().to_string())).collect();
    for (key, name) in &systems {
        let node = schedule.graph_mut().systems.get_mut(*key).unwrap();
        let placeholder = SystemWithAccess::new(Box::new(IntoSystem::into_system(|| {})));
        let inner = std::mem::replace(node, placeholder);
        // A bounded set of process-lived diagnostic labels, allocated once at
        // startup, keeps the hot-path timing API free of string allocation.
        let body = Box::leak(format!("whole.{label}.{key:?}.{name}").into_boxed_str());
        let deferred = Box::leak(format!("whole.{label}.{key:?}.{name}.deferred").into_boxed_str());
        let queued = Box::leak(format!("whole.{label}.{key:?}.{name}.queued").into_boxed_str());
        *node = SystemWithAccess::new(Box::new(MeasuredSystem { inner, body, deferred, queued }));
    }
    systems.len()
}

/// The lighting compatibility cleanup initializes PostUpdate. Wrap its
/// original systems first; install_main will wrap any later pending systems.
pub(super) fn install_post_update_before_compat_cleanup(app: &mut App) {
    let mut schedules = app.world_mut().resource_mut::<Schedules>();
    let schedule = schedules.get_mut(PostUpdate).expect("PostUpdate schedule exists");
    let count = wrap(schedule, "PostUpdate");
    assert!(count > 0, "whole-system PostUpdate trace must wrap the initial schedule before compatibility cleanup initializes it");
    println!("performance whole-system timings: {count} initial PostUpdate systems wrapped before compatibility cleanup");
}

/// Must run immediately before the compatibility removal first initializes
/// Render. Replacing an already initialized SystemWithAccess would discard its
/// cached access; pending systems added later are wrapped in install_render.
pub(super) fn install_render_before_compat_cleanup(app: &mut App) {
    let Some(render) = app.get_sub_app_mut(bevy::render::RenderApp) else { return };
    let mut schedules = render.world_mut().resource_mut::<Schedules>();
    let schedule = schedules.get_mut(bevy::render::Render).expect("Render schedule exists");
    let count = wrap(schedule, "Render");
    assert!(count > 100, "whole-system Render trace must wrap the initial schedule before compatibility cleanup initializes it");
    println!("performance whole-system timings: {count} initial Render systems wrapped before compatibility cleanup");
}

pub(super) fn install_main(app: &mut App) {
    let mut schedules = app.world_mut().resource_mut::<Schedules>();
    let mut count = 0;
    for (label, name) in [(First.intern(), "First"), (PreUpdate.intern(), "PreUpdate"),
        (FixedFirst.intern(), "FixedFirst"), (FixedPreUpdate.intern(), "FixedPreUpdate"),
        (FixedUpdate.intern(), "FixedUpdate"), (FixedPostUpdate.intern(), "FixedPostUpdate"),
        (FixedLast.intern(), "FixedLast"), (Update.intern(), "Update"),
        (PostUpdate.intern(), "PostUpdate"), (Last.intern(), "Last")]
    {
        if let Some(schedule) = schedules.get_mut(label) { count += wrap(schedule, name); }
    }
    println!("performance whole-system timings: {count} main systems wrapped; diagnostic overhead present");
}

pub(super) fn install_render(app: &mut App) {
    let mut schedules = app.world_mut().resource_mut::<Schedules>();
    let extract_count = schedules.get_mut(bevy::render::ExtractSchedule)
        .map(|schedule| wrap(schedule, "Extract")).unwrap_or_default();
    let render_count = schedules.get_mut(bevy::render::Render)
        .map(|schedule| wrap(schedule, "Render")).unwrap_or_default();
    println!("performance whole-system timings: {extract_count} Extract and {render_count} later Render systems wrapped after render plugins finish; parameter/body and deferred times are separate");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Resource, Default)]
    struct Counts { created: usize, observed: Vec<usize> }
    #[derive(Resource)]
    struct Enabled(bool);
    #[derive(Component)]
    struct Item;

    fn create(mut commands: Commands, mut counts: ResMut<Counts>) {
        commands.spawn(Item);
        counts.created += 1;
    }
    fn observe(items: Query<&Item>, mut counts: ResMut<Counts>) { counts.observed.push(items.iter().count()); }
    fn enabled(go: Res<Enabled>) -> bool { go.0 }

    fn run(measured: bool) -> (usize, Vec<usize>) {
        let mut app = App::new();
        app.init_resource::<Counts>().insert_resource(Enabled(true))
            .add_systems(Update, (create.run_if(enabled), observe).chain());
        if measured {
            let mut schedules = app.world_mut().resource_mut::<Schedules>();
            assert_eq!(wrap(schedules.get_mut(Update).unwrap(), "test"), 2);
        }
        for go in [true, false, true] {
            app.world_mut().resource_mut::<Enabled>().0 = go;
            app.update();
        }
        let counts = app.world().resource::<Counts>();
        (counts.created, counts.observed.clone())
    }

    #[test]
    fn handheld_whole_system_clock_preserves_access_conditions_and_deferred_commands() {
        assert_eq!(run(false), (2, vec![1, 1, 2]));
        assert_eq!(run(true), run(false));
    }

    #[test]
    fn post_update_timing_survives_early_cleanup_and_late_systems() {
        use bevy::ecs::schedule::ScheduleCleanupPolicy;
        #[derive(Resource, Default)]
        struct Late(usize);
        fn late(mut value: ResMut<Late>) { value.0 += 1; }
        fn removed() { panic!("cleanup must remove this system"); }
        fn exercise(measured: bool) -> (usize, Vec<usize>, usize) {
            let mut app = App::new();
            app.init_resource::<Counts>().init_resource::<Late>().insert_resource(Enabled(true))
                .add_systems(PostUpdate, (create.run_if(enabled), observe).chain())
                .add_systems(PostUpdate, removed);
            if measured { install_post_update_before_compat_cleanup(&mut app); }
            app.world_mut().schedule_scope(PostUpdate, |world, schedule| {
                schedule.remove_systems_in_set(removed, world, ScheduleCleanupPolicy::RemoveSystemsOnly).unwrap();
            });
            app.add_systems(PostUpdate, late);
            if measured { install_main(&mut app); }
            for go in [true, false, true] {
                app.world_mut().resource_mut::<Enabled>().0 = go;
                app.update();
            }
            let counts = app.world().resource::<Counts>();
            (counts.created, counts.observed.clone(), app.world().resource::<Late>().0)
        }
        assert_eq!(exercise(false), (2, vec![1, 1, 2], 3));
        assert_eq!(exercise(true), exercise(false));
    }

}
