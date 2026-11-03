//! Compact visible static-world indices without rebuilding immutable vertices.
//! The integer-texture GLES path uses direct indexed draws: update the existing
//! index allocation and prepared draw count before Bevy queues those draws.
//! Fresh dedicated indices avoid overwriting data used by queued GPU work.

use bevy::camera::{primitives::{Frustum, Sphere}, visibility::VisibilitySystems};
use bevy::prelude::*;
use bevy::render::{extract_resource::{ExtractResource, ExtractResourcePlugin},
    mesh::{allocator::{ElementClass, MeshAllocationKey, MeshAllocator}, RenderMesh, RenderMeshBufferInfo},
    render_asset::RenderAssets, renderer::{RenderDevice, RenderQueue}, Render, RenderApp, RenderSystems};
use std::{collections::{HashMap, HashSet}, ops::Range, sync::Arc};

pub struct WorldIndicesPlugin;
impl Plugin for WorldIndicesPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<VisibleIndices>()
            .add_plugins(ExtractResourcePlugin::<VisibleIndices>::default())
            .add_systems(PostUpdate, compact.after(VisibilitySystems::CheckVisibility)
                .after(crate::tfrag_lod::update_tfrag_modes));
        if let Some(render) = app.get_sub_app_mut(RenderApp) {
            render.add_systems(Render, upload.after(RenderSystems::PrepareAssets)
                .after(RenderSystems::PrepareMeshes).before(RenderSystems::Queue));
        }
    }
}

pub enum Selection {
    Tie { instance: usize, lod: u32 },
    Tfrag { fragment: usize, list: u32 },
    Shrub { cull: crate::shrub_render::ShrubCull, sphere: Sphere },
}
pub struct Group { pub range: Range<usize>, pub selection: Selection }

#[derive(Component)]
pub struct Source {
    mesh: AssetId<Mesh>, indices: Vec<u32>, groups: Vec<Group>,
    selected: Vec<bool>, published: Arc<[u32]>,
    inputs: Option<SelectionInputs>,
}

/// Every input read by the selection predicate. Reuse is exact: camera motion,
/// projection changes, detail changes and either LOD bank invalidate together.
#[derive(Clone, Copy, PartialEq)]
struct SelectionInputs {
    eye: Vec3, forward: Vec3, scale: f32, planes: [Vec4; 6],
    ties: Option<u64>, terrain: Option<u64>,
}

impl Source {
    pub fn new(mesh: &Handle<Mesh>, indices: Vec<u32>, groups: Vec<Group>) -> Self {
        let selected = vec![false; groups.len()];
        Self { mesh: mesh.id(), indices, groups, selected, published: Arc::from([]), inputs: None }
    }

    fn select_cached(&mut self, inputs: SelectionInputs, show: impl FnMut(&Selection) -> bool) -> bool {
        if self.inputs == Some(inputs) { return false; }
        self.select(show);
        self.inputs = Some(inputs);
        true
    }

    fn select(&mut self, mut show: impl FnMut(&Selection) -> bool) {
        let mut changed = false;
        for (group, selected) in self.groups.iter().zip(&mut self.selected) {
            let next = show(&group.selection);
            changed |= *selected != next;
            *selected = next;
        }
        if !changed { return; }
        let count = self.groups.iter().zip(&self.selected).filter(|(_, show)| **show)
            .map(|(group, _)| group.range.len()).sum();
        let mut indices = Vec::with_capacity(count);
        for (group, &show) in self.groups.iter().zip(&self.selected) {
            if show { indices.extend_from_slice(&self.indices[group.range.clone()]); }
        }
        self.published = indices.into();
    }
}

#[derive(Resource, Clone, Default, ExtractResource)]
struct VisibleIndices(HashMap<AssetId<Mesh>, Arc<[u32]>>);

#[derive(Default)]
struct Scratch {
    drawn: HashSet<AssetId<Mesh>>,
    live: HashSet<AssetId<Mesh>>,
    empty: Arc<[u32]>,
    frames: u32,
    reused: u64,
    evaluated: u64,
}

/// Preserve Bevy's resource change tick when a cached selection is unchanged;
/// extraction can then reuse its previous map instead of cloning it each frame.
fn publish_indices(visible: &mut ResMut<VisibleIndices>, mesh: AssetId<Mesh>, indices: &Arc<[u32]>) {
    if visible.0.get(&mesh).is_none_or(|old| !Arc::ptr_eq(old, indices)) {
        visible.0.insert(mesh, indices.clone());
    }
}

fn remove_stale_indices(visible: &mut ResMut<VisibleIndices>, live: &HashSet<AssetId<Mesh>>) {
    // Every live mesh has already been inserted or found above, so the map is
    // a superset of live and equal lengths prove there is nothing to remove.
    if visible.0.len() != live.len() { visible.0.retain(|mesh, _| live.contains(mesh)); }
}

fn compact(
    cams: Query<(&Transform, &Frustum), (With<Camera3d>, Without<crate::sky_render::SkyCamera>)>,
    (ties, terrain): (Option<Res<crate::tie_lod::TieLodState>>, Option<Res<crate::tfrag_lod::TfragLodState>>),
    gfx: Res<crate::graphics::GraphicsSettings>,
    all_meshes: Query<(&Mesh3d, &ViewVisibility)>,
    mut sources: Query<&mut Source>, mut visible: ResMut<VisibleIndices>,
    mut scratch: Local<Scratch>,
) {
    let _system_time = crate::performance::system_scope("world_indices.compact");
    let Some((camera, frustum)) = cams.iter().next() else {
        if !visible.0.is_empty() { visible.0.clear(); }
        return;
    };
    // A mesh can be shared by multiple GS passes/entities. Skip its per-group
    // work only when NONE of those entities passed ANY camera's visibility.
    // Keep the source selection/indices cached so reappearance restores them
    // even when the per-group choices themselves have not changed.
    scratch.drawn.clear();
    scratch.drawn.extend(all_meshes.iter().filter(|(_, visibility)| visibility.get()).map(|(mesh, _)| mesh.id()));
    let (eye, forward, scale) = (camera.translation, *camera.forward(), gfx.detail.lod_scale());
    let inputs = SelectionInputs { eye, forward, scale,
        planes: frustum.half_spaces.map(|plane| plane.normal_d()),
        ties: ties.as_ref().map(|state| state.draw_revision()),
        terrain: terrain.as_ref().map(|state| state.draw_revision()),
    };
    scratch.live.clear();
    for mut source in &mut sources {
        scratch.live.insert(source.mesh);
        if !scratch.drawn.contains(&source.mesh) {
            publish_indices(&mut visible, source.mesh, &scratch.empty);
            continue;
        }
        let evaluated = source.select_cached(inputs, |selection| match selection {
            Selection::Tie { instance, lod } => ties.as_ref().is_some_and(|ties| ties.drawn_lod(*instance) == *lod),
            Selection::Tfrag { fragment, list } => terrain.as_ref().is_some_and(|terrain| terrain.drawn_list(*fragment) == Some(*list)),
            Selection::Shrub { cull, sphere } => crate::shrub_render::should_show(cull,
                eye, forward, scale) && frustum.intersects_sphere(sphere, true),
        });
        if evaluated { scratch.evaluated += 1; } else { scratch.reused += 1; }
        publish_indices(&mut visible, source.mesh, &source.published);
    }
    remove_stale_indices(&mut visible, &scratch.live);
    if crate::performance::enabled() {
        scratch.frames += 1;
        if scratch.frames.is_multiple_of(60) {
            let source_count: usize = sources.iter().map(|source| source.indices.len()).sum();
            let visible_count: usize = visible.0.values().map(|indices| indices.len()).sum();
            println!("visible world indices: {visible_count}/{source_count} before GS passes, {} batches; immutable vertex buffers; {} evaluated/{} reused selection decisions", visible.0.len(), scratch.evaluated, scratch.reused);
            scratch.evaluated = 0;
            scratch.reused = 0;
        }
    }
}

type UploadCache = HashMap<AssetId<Mesh>, (Arc<[u32]>, bevy::render::render_resource::BufferId, u32)>;

fn upload(
    visible: Res<VisibleIndices>, mut allocator: ResMut<MeshAllocator>,
    mut meshes: ResMut<RenderAssets<RenderMesh>>, device: Res<RenderDevice>, queue: Res<RenderQueue>,
    mut uploaded: Local<UploadCache>,
) {
    uploaded.retain(|mesh, _| visible.0.contains_key(mesh));
    for (id, indices) in &visible.0 {
        if indices.is_empty() {
            // A rebuilt RenderMesh can restore its full source count while the
            // selection stays empty, so clear it every frame. Forget the prior
            // upload even if the mesh is absent: a later reveal must upload.
            uploaded.remove(id);
            if let Some(mesh) = meshes.get_mut(*id) {
                if let RenderMeshBufferInfo::Indexed { count, index_format } = &mut mesh.buffer_info {
                    assert_eq!(*index_format, bevy::render::render_resource::IndexFormat::Uint32);
                    *count = 0;
                }
            }
            continue;
        }
        let (Some(slice), Some(mesh)) = (allocator.mesh_index_slice(id), meshes.get_mut(*id)) else { continue };
        let RenderMeshBufferInfo::Indexed { count, index_format } = &mut mesh.buffer_info else { continue };
        assert_eq!(*index_format, bevy::render::render_resource::IndexFormat::Uint32);
        *count = indices.len() as u32;
        let buffer = slice.buffer.id();
        if uploaded.get(id).is_some_and(|(prior, prior_buffer, offset)|
            Arc::ptr_eq(prior, indices) && *prior_buffer == buffer && *offset == slice.range.start) { continue; }
        if !indices.is_empty() {
            if std::env::var("RC_WORLD_INDEX_FRESH").as_deref() != Ok("1") {
                assert!(indices.len() <= (slice.range.end - slice.range.start) as usize);
                queue.write_buffer(slice.buffer, u64::from(slice.range.start) * 4, bytemuck::cast_slice(indices));
            } else {
                let key = MeshAllocationKey::new(*id, ElementClass::Index);
                let layout = *allocator.slabs[&allocator.key_to_slab[&key]].element_layout();
                let mut stage = allocator.stage_allocation();
                stage.allocate_large(&key, layout); // retires the old index allocation
                stage.commit(&device, &queue);
                let bytes = bytemuck::cast_slice(indices);
                allocator.copy_element_data(&key, bytes.len(), |mut target| target.copy_from_slice(bytes), &device, &queue);
            }
        }
        let slice = allocator.mesh_index_slice(id).expect("World index allocation disappeared");
        uploaded.insert(*id, (indices.clone(), slice.buffer.id(), slice.range.start));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn publication_tracks_changed_selections_and_removed_meshes() {
        #[derive(Resource)]
        struct Sequence { step: usize, first: Arc<[u32]>, second: Arc<[u32]> }
        #[derive(Resource, Default)]
        struct Observed(Vec<(bool, Vec<u32>)>);
        fn publish(mut visible: ResMut<VisibleIndices>, mut sequence: ResMut<Sequence>) {
            let mesh = Handle::<Mesh>::default().id();
            match sequence.step {
                0 | 1 => publish_indices(&mut visible, mesh, &sequence.first),
                2 | 3 => publish_indices(&mut visible, mesh, &sequence.second),
                4 | 5 => remove_stale_indices(&mut visible, &HashSet::new()),
                6 => publish_indices(&mut visible, mesh, &sequence.first),
                7 | 8 => if !visible.0.is_empty() { visible.0.clear(); },
                _ => unreachable!(),
            }
            sequence.step += 1;
        }
        fn observe(visible: Res<VisibleIndices>, mut observed: ResMut<Observed>) {
            let data = visible.0.values().next().map_or_else(Vec::new, |indices| indices.to_vec());
            observed.0.push((visible.is_changed(), data));
        }
        let mut app = App::new();
        app.init_resource::<VisibleIndices>().init_resource::<Observed>()
            .insert_resource(Sequence { step: 0, first: Arc::from([1, 2, 3]), second: Arc::from([4, 5]) })
            .add_systems(Update, (publish, observe).chain());
        for _ in 0..9 { app.update(); }
        assert_eq!(app.world().resource::<Observed>().0, vec![
            (true, vec![1, 2, 3]), (false, vec![1, 2, 3]),
            (true, vec![4, 5]), (false, vec![4, 5]),
            (true, vec![]), (false, vec![]),
            (true, vec![1, 2, 3]), (true, vec![]), (false, vec![]),
        ]);
    }

    fn inputs() -> SelectionInputs {
        SelectionInputs { eye: Vec3::ZERO, forward: Vec3::Z, scale: 1.0,
            planes: [Vec4::ONE; 6], ties: Some(0), terrain: Some(0) }
    }

    #[test]
    fn selection_preserves_exact_stream_and_reuses_unchanged_storage() {
        let original: Vec<u32> = (0..96).map(|index| (index * 37) % 101).collect();
        let groups = (0..32).map(|instance| Group { range: instance * 3..instance * 3 + 3,
            selection: Selection::Tie { instance, lod: 1 } }).collect();
        let mut source = Source::new(&Handle::<Mesh>::default(), original.clone(), groups);
        let selection_allocation = source.selected.as_ptr();
        let mut previous_mask = 0;
        let mut previous_stream = source.published.clone();
        for frame in 0u32..1200 {
            // Empty, full, changing and unchanged selections, with index
            // values deliberately unrelated to either groups or array order.
            let mask = match frame % 8 {
                0 => 0, 1 | 2 => u32::MAX, 3 | 4 => 0x5555_5555,
                5 | 6 => frame.wrapping_mul(0x9e37_79b9), _ => 1 << (frame % 32),
            };
            let mut calls = 0;
            let evaluated = source.select_cached(SelectionInputs { ties: Some(u64::from(mask)), ..inputs() }, |selection| match selection {
                Selection::Tie { instance, .. } => { calls += 1; mask & (1 << instance) != 0 },
                _ => unreachable!(),
            });
            assert_eq!(calls, if evaluated { 32 } else { 0 });
            let reference: Vec<_> = original.as_chunks::<3>().0.iter().enumerate()
                .filter(|(group, _)| mask & (1 << group) != 0)
                .flat_map(|(_, indices)| indices.iter().copied()).collect();
            assert_eq!(&*source.published, reference, "frame {frame}");
            assert_eq!(source.selected.as_ptr(), selection_allocation);
            if mask == previous_mask { assert!(Arc::ptr_eq(&source.published, &previous_stream)); }
            previous_mask = mask;
            previous_stream = source.published.clone();
        }
        println!("world index selection: exact streams over 1200 changing/unchanged/empty/full frames; selection and unchanged index storage reused");
    }

    #[test]
    fn cached_selection_invalidates_all_view_and_lod_inputs() {
        let indices: Vec<u32> = (0..9).collect();
        let make = || Source::new(&Handle::<Mesh>::default(), indices.clone(),
            (0..3).map(|instance| Group { range: instance * 3..instance * 3 + 3,
                selection: Selection::Tie { instance, lod: 0 } }).collect());
        let mut source = make();
        let base = inputs();
        let mut cases = vec![base];
        for axis in 0..3 {
            let mut key = base; key.eye[axis] += 1.0; cases.push(key);
            let mut key = base; key.forward[axis] += 1.0; cases.push(key);
        }
        let mut key = base; key.scale = 0.5; cases.push(key);
        for plane in 0..6 {
            for axis in 0..4 {
                let mut key = base; key.planes[plane][axis] += 1.0; cases.push(key);
            }
        }
        cases.extend([SelectionInputs { ties: None, ..base },
            SelectionInputs { ties: Some(1), ..base },
            SelectionInputs { terrain: None, ..base },
            SelectionInputs { terrain: Some(1), ..base }]);
        for (frame, key) in cases.into_iter().enumerate() {
            let mask = if frame % 2 == 0 { 0b101 } else { 0b010 };
            assert!(source.select_cached(key, |selection| match selection {
                Selection::Tie { instance, .. } => mask & (1 << instance) != 0,
                _ => unreachable!(),
            }));
            let expected = if mask == 0b101 { vec![0, 1, 2, 6, 7, 8] } else { vec![3, 4, 5] };
            assert_eq!(&*source.published, expected);
            let published = source.published.clone();
            assert!(!source.select_cached(key, |_| panic!("unchanged inputs must reuse selection")));
            assert!(Arc::ptr_eq(&source.published, &published));
        }
        // A replacement source must evaluate even when its inputs equal the
        // previous source's key. Cached decisions belong to their own groups.
        let mut replacement = make();
        assert!(replacement.select_cached(base, |_| true));
        assert_eq!(&*replacement.published, indices);
        println!("world index decision cache: exact streams, all camera/frustum/detail/LOD invalidations and replacement sources passed");
    }
}
