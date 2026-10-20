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
    assert!(schedule.systems().is_err(), "Whole-system timing must be installed before schedule initialization");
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

pub(super) fn install(app: &mut App) {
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
    if let Some(render) = app.get_sub_app_mut(bevy::render::RenderApp) {
        let mut schedules = render.world_mut().resource_mut::<Schedules>();
        if let Some(schedule) = schedules.get_mut(bevy::render::ExtractSchedule) {
            count += wrap(schedule, "Extract");
        }
    }
    println!("performance whole-system timings: {count} wrapped systems; parameter/body and deferred times are separate; diagnostic overhead present");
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

}
