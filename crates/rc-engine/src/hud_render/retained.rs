//! Reuse an offscreen HUD image until its inputs change. The final window is
//! still rendered and presented every frame. Runs after asset events in Last.

use bevy::{asset::{AssetEvent, AssetId}, prelude::*};
use bevy::camera::RenderTarget;
use crate::determinism::PipelineStatus;

#[derive(Default)]
pub(crate) struct Decision {
    initialized: bool,
    was_ready: bool,
    target: Option<AssetId<Image>>,
}

impl Decision {
    pub(crate) fn render(&mut self, target: Option<AssetId<Image>>, ready: bool, changed: bool) -> bool {
        // Keep drawing while pipelines load and for their first ready frame:
        // an earlier attempt may not yet have produced the HUD's contents.
        let render = !self.initialized || !ready || !self.was_ready || changed || self.target != target;
        self.initialized = true;
        self.was_ready = ready;
        self.target = target;
        render
    }
}

#[derive(Component)]
pub(crate) struct Retained {
    meshes: Vec<AssetId<Mesh>>,
    decision: Decision,
}

impl Retained {
    pub(crate) fn new(meshes: Vec<AssetId<Mesh>>) -> Self { Self { meshes, decision: Decision::default() } }
}

pub(crate) fn synchronize(
    mut cameras: Query<(&mut Camera, &RenderTarget, &mut Retained)>,
    mut meshes: MessageReader<AssetEvent<Mesh>>,
    mut images: MessageReader<AssetEvent<Image>>,
    pipelines: Res<PipelineStatus>,
    mut changed_meshes: Local<Vec<AssetId<Mesh>>>,
    mut totals: Local<(u32, u32, u32)>,
) {
    changed_meshes.clear();
    for event in meshes.read() {
        let id = match event {
            AssetEvent::Added { id } | AssetEvent::Modified { id } | AssetEvent::Removed { id }
                | AssetEvent::Unused { id } | AssetEvent::LoadedWithDependencies { id } => *id,
        };
        changed_meshes.push(id);
    }
    // Conservative: streamed pictures and FX palette cuts can change a
    // shared atlas without changing any quad. Never miss those updates.
    let image_changed = images.read().count() != 0;
    let (known, waiting) = pipelines.get();
    let ready = known > 0 && waiting == 0;
    for (mut camera, target, mut retained) in &mut cameras {
        let changed = image_changed || retained.meshes.iter().any(|id| changed_meshes.contains(id));
        let target = match target { RenderTarget::Image(image) => Some(image.handle.id()), _ => None };
        let render = retained.decision.render(target, ready, changed);
        if camera.is_active != render { camera.is_active = render; }
        totals.1 += u32::from(render);
        totals.2 += u32::from(!render);
    }
    if crate::performance::enabled() {
        totals.0 += 1;
        if totals.0 == 60 {
            println!("retained HUD targets: {} rendered, {} reused over 60 frames; window rendering/presentation unchanged", totals.1, totals.2);
            *totals = (0, 0, 0);
        }
    } else { *totals = (0, 0, 0); }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Resource, Default)]
    struct Changes { meshes: Vec<AssetId<Mesh>>, image: Option<AssetId<Image>> }

    fn emit(mut changes: ResMut<Changes>, mut meshes: MessageWriter<AssetEvent<Mesh>>, mut images: MessageWriter<AssetEvent<Image>>) {
        for id in changes.meshes.drain(..) { meshes.write(AssetEvent::Modified { id }); }
        if let Some(id) = changes.image.take() { images.write(AssetEvent::Modified { id }); }
    }

    #[test]
    fn camera_reuse_reacts_to_same_frame_assets_targets_and_pipeline_readiness() {
        let mut app = App::new();
        app.add_plugins(MinimalPlugins)
            .add_message::<AssetEvent<Mesh>>().add_message::<AssetEvent<Image>>()
            .init_resource::<Changes>().init_resource::<Assets<Mesh>>().init_resource::<Assets<Image>>()
            .init_resource::<PipelineStatus>()
            .add_systems(Last, emit.in_set(bevy::asset::AssetEventSystems))
            .add_systems(Last, synchronize.after(bevy::asset::AssetEventSystems));
        app.world().resource::<PipelineStatus>().set_for_test(1, 0);
        let mut ids = Vec::new();
        let mut mesh_handles = Vec::new();
        let mut image_handles = Vec::new();
        for _ in 0..2 {
            let mesh = app.world_mut().resource_mut::<Assets<Mesh>>().add(Mesh::new(
                bevy::mesh::PrimitiveTopology::TriangleList, bevy::asset::RenderAssetUsages::default()));
            let image = app.world_mut().resource_mut::<Assets<Image>>().add(Image::default());
            ids.push(app.world_mut().spawn((Camera::default(), RenderTarget::Image(image.clone().into()), Retained::new(vec![mesh.id()]))).id());
            mesh_handles.push(mesh);
            image_handles.push(image);
        }
        let active = |app: &App| ids.iter().map(|id| app.world().entity(*id).get::<Camera>().unwrap().is_active).collect::<Vec<_>>();
        app.update(); assert_eq!(active(&app), [true, true], "first contents must render");
        app.update(); assert_eq!(active(&app), [false, false], "identical sources reuse their target");
        app.world_mut().resource_mut::<Changes>().meshes.push(mesh_handles[0].id());
        app.update(); assert_eq!(active(&app), [true, false], "Last asset event must affect this same extraction");
        app.update(); assert_eq!(active(&app), [false, false]);
        app.world_mut().resource_mut::<Changes>().image = Some(image_handles[0].id());
        app.update(); assert_eq!(active(&app), [true, true], "shared atlas/palette changes invalidate both layers");
        app.update(); assert_eq!(active(&app), [false, false]);
        let replacement = app.world_mut().resource_mut::<Assets<Image>>().add(Image::default());
        app.world_mut().entity_mut(ids[0]).insert(RenderTarget::Image(replacement.into()));
        app.update(); assert_eq!(active(&app), [true, false], "fresh target must be initialized even without a mesh event");
        app.world().resource::<PipelineStatus>().set_for_test(2, 1);
        app.update(); assert_eq!(active(&app), [true, true]);
        app.update(); assert_eq!(active(&app), [true, true], "pending pipelines never freeze an incomplete target");
        app.world().resource::<PipelineStatus>().set_for_test(2, 0);
        app.update(); assert_eq!(active(&app), [true, true], "first ready frame retries the rendering");
        app.update(); assert_eq!(active(&app), [false, false]);
        println!("retained HUD events: same-frame mesh/image updates, target replacement and pipeline readiness passed");
    }
}
