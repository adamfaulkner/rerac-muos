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

pub fn opaque_order_enabled() -> bool {
    static ENABLED: std::sync::LazyLock<bool> = std::sync::LazyLock::new(||
        std::env::var("RC_OPAQUE_GROUP_ORDER").as_deref() == Ok("1"));
    *ENABLED
}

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

#[derive(Clone)]
enum IndexStream {
    U16(Arc<[u16]>),
    U32(Arc<[u32]>),
}

impl IndexStream {
    fn len(&self) -> usize {
        match self { Self::U16(v) => v.len(), Self::U32(v) => v.len() }
    }

    fn is_empty(&self) -> bool { self.len() == 0 }

    fn same_storage(&self, other: &Self) -> bool {
        match (self, other) {
            (Self::U16(a), Self::U16(b)) => Arc::ptr_eq(a, b),
            (Self::U32(a), Self::U32(b)) => Arc::ptr_eq(a, b),
            _ => false,
        }
    }

    fn bytes(&self) -> &[u8] {
        match self { Self::U16(v) => bytemuck::cast_slice(v), Self::U32(v) => bytemuck::cast_slice(v) }
    }

    fn format(&self) -> bevy::render::render_resource::IndexFormat {
        use bevy::render::render_resource::IndexFormat;
        match self { Self::U16(_) => IndexFormat::Uint16, Self::U32(_) => IndexFormat::Uint32 }
    }

    fn select(&self, groups: &[Group], selected: &[bool], count: usize) -> Self {
        macro_rules! select {
            ($indices:expr, $variant:ident) => {{
                let mut result = Vec::with_capacity(count);
                for (group, &show) in groups.iter().zip(selected) {
                    if show { result.extend_from_slice(&$indices[group.range.clone()]); }
                }
                Self::$variant(result.into())
            }};
        }
        match self { Self::U16(v) => select!(v, U16), Self::U32(v) => select!(v, U32) }
    }

    fn select_order(&self, groups: &[Group], order: &[usize], count: usize) -> Self {
        macro_rules! select_order {
            ($indices:expr, $variant:ident) => {{
                let mut result = Vec::with_capacity(count);
                for &i in order { result.extend_from_slice(&$indices[groups[i].range.clone()]); }
                Self::$variant(result.into())
            }};
        }
        match self { Self::U16(v) => select_order!(v, U16), Self::U32(v) => select_order!(v, U32) }
    }

    #[cfg(test)]
    fn to_u32(&self) -> Vec<u32> {
        match self { Self::U16(v) => v.iter().map(|&x| u32::from(x)).collect(), Self::U32(v) => v.to_vec() }
    }
}

#[derive(Component)]
pub struct Source {
    mesh: AssetId<Mesh>, indices: IndexStream, groups: Vec<Group>,
    selected: Vec<bool>, published: IndexStream,
    inputs: Option<SelectionInputs>,
    dependencies: u8, relevant_keys: bool,
    owner: Option<AssetId<crate::render_data::ShaderBuffer>>,
    opaque_centres: Option<Vec<Vec3>>,
    opaque_order: Vec<usize>,
}

const DEP_TIE: u8 = 1;
const DEP_TERRAIN: u8 = 2;
const DEP_SHRUB: u8 = 4;

fn relevant_keys_policy(override_value: Option<&str>, planet_performance: bool) -> bool {
    match override_value {
        Some(value) => value == "1",
        None => planet_performance,
    }
}

/// Every input read by any selection predicate. Resource owner identity makes
/// a replacement invalidate even when its revision happens to repeat.
#[derive(Clone, Copy, PartialEq)]
struct SelectionInputs {
    eye: Vec3, forward: Vec3, scale: f32, planes: [Vec4; 6],
    ties: Option<(AssetId<crate::render_data::ShaderBuffer>, u64)>,
    terrain: Option<(AssetId<crate::render_data::ShaderBuffer>, u64)>,
}

impl Source {
    pub fn new(mesh: &Handle<Mesh>, indices: Vec<u32>, groups: Vec<Group>) -> Self {
        Self::with_indices(mesh, IndexStream::U32(indices.into()), groups)
    }

    pub fn new_u16(mesh: &Handle<Mesh>, indices: Vec<u16>, groups: Vec<Group>) -> Self {
        Self::with_indices(mesh, IndexStream::U16(indices.into()), groups)
    }

    fn with_indices(mesh: &Handle<Mesh>, indices: IndexStream, groups: Vec<Group>) -> Self {
        let selected = vec![false; groups.len()];
        let dependencies = groups.iter().fold(0, |bits, group| bits | match &group.selection {
            Selection::Tie { .. } => DEP_TIE, Selection::Tfrag { .. } => DEP_TERRAIN,
            Selection::Shrub { .. } => DEP_SHRUB,
        });
        static RELEVANT: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        let relevant_keys = *RELEVANT.get_or_init(|| {
            let override_value = std::env::var("RC_WORLD_INDEX_RELEVANT_KEYS").ok();
            let preset = std::env::var("RC_TIE_MAX_DISTANCE").as_deref() == Ok("planet-performance");
            let enabled = relevant_keys_policy(override_value.as_deref(), preset);
            if enabled { println!("experimental: static-world index selections use relevant dependencies"); }
            enabled
        });
        let published = match indices { IndexStream::U16(_) => IndexStream::U16(Arc::from([])), IndexStream::U32(_) => IndexStream::U32(Arc::from([])) };
        Self { mesh: mesh.id(), indices, groups, selected, published, inputs: None,
            dependencies, relevant_keys, owner: None, opaque_centres: None, opaque_order: Vec::new() }
    }

    /// Opt-in ordering only for streams whose entire draw is proven opaque.
    pub fn with_opaque_positions(mut self, positions: Option<&[[f32; 3]]>) -> Self {
        if let Some(positions) = positions {
            let index = |i: usize| match &self.indices {
                IndexStream::U16(v) => v[i] as usize, IndexStream::U32(v) => v[i] as usize,
            };
            self.opaque_centres = Some(self.groups.iter().map(|g| {
                let mut min = Vec3::splat(f32::INFINITY);
                let mut max = Vec3::splat(f32::NEG_INFINITY);
                for i in g.range.clone() {
                    let p = Vec3::from_array(positions[index(i)]);
                    min = min.min(p); max = max.max(p);
                }
                (min + max) * 0.5
            }).collect());
        }
        self
    }

    /// Bind a terrain or prop stream to the world state that created it.
    pub fn with_owner(mut self, owner: AssetId<crate::render_data::ShaderBuffer>) -> Self {
        self.owner = Some(owner);
        self
    }

    fn owns_active_state(&self, inputs: &SelectionInputs) -> bool {
        let matches = |active: Option<(AssetId<crate::render_data::ShaderBuffer>, u64)>|
            self.owner.is_some() && self.owner == active.map(|(owner, _)| owner);
        (self.dependencies & DEP_TIE == 0 || matches(inputs.ties))
            && (self.dependencies & DEP_TERRAIN == 0 || matches(inputs.terrain))
    }

    fn select_cached(&mut self, mut inputs: SelectionInputs, show: impl FnMut(&Selection) -> bool) -> bool {
        if self.relevant_keys {
            if self.dependencies & DEP_SHRUB == 0 && self.opaque_centres.is_none() {
                inputs.eye = Vec3::ZERO; inputs.forward = Vec3::ZERO;
                inputs.scale = 0.0; inputs.planes = [Vec4::ZERO; 6];
            }
            if self.dependencies & DEP_TIE == 0 { inputs.ties = None; }
            if self.dependencies & DEP_TERRAIN == 0 { inputs.terrain = None; }
        }
        if self.inputs == Some(inputs) { return false; }
        if let Some(centres) = &self.opaque_centres {
            let mut show = show;
            for (g, selected) in self.groups.iter().zip(&mut self.selected) { *selected = show(&g.selection); }
            let mut order: Vec<usize> = self.groups.iter().enumerate()
                .filter_map(|(i, _)| self.selected[i].then_some(i)).collect();
            // Stable ties retain packet order. Only group order changes, never
            // triangle winding, membership, vertices or alpha-mask draws.
            order.sort_by(|&a, &b| {
                let depth = |i: usize| (centres[i] - inputs.eye).dot(inputs.forward);
                depth(a).total_cmp(&depth(b))
            });
            if order != self.opaque_order {
                let count = order.iter().map(|&i| self.groups[i].range.len()).sum();
                self.published = self.indices.select_order(&self.groups, &order, count);
                self.opaque_order = order;
            }
        } else { self.select(show); }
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
        self.published = self.indices.select(&self.groups, &self.selected, count);
    }
}

#[derive(Resource, Clone, Default, ExtractResource)]
struct VisibleIndices(HashMap<AssetId<Mesh>, IndexStream>, bool);

fn fresh_index_policy(option: Option<&str>, level: u32) -> bool {
    match option {
        Some("1") => true,
        Some("auto") => matches!(level, 2 | 3 | 6 | 12 | 13 | 15 | 16 | 18),
        _ => false,
    }
}

fn set_fresh_policy(visible: &mut ResMut<VisibleIndices>, fresh: bool) {
    if visible.1 != fresh { visible.1 = fresh; }
}

#[derive(Default)]
struct Scratch {
    drawn: HashSet<AssetId<Mesh>>,
    live: HashSet<AssetId<Mesh>>,
    empty: Arc<[u32]>,
    frames: u32,
    reused: u64,
    evaluated: u64,
    last_auto_policy: Option<(u32, bool)>,
}

/// Preserve Bevy's resource change tick when a cached selection is unchanged;
/// extraction can then reuse its previous map instead of cloning it each frame.
fn publish_indices(visible: &mut ResMut<VisibleIndices>, mesh: AssetId<Mesh>, indices: &IndexStream) {
    if visible.0.get(&mesh).is_none_or(|old| !old.same_storage(indices)) {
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
    let option = std::env::var("RC_WORLD_INDEX_FRESH").ok();
    let level = crate::level_load::level_index();
    let fresh = fresh_index_policy(option.as_deref(), level);
    set_fresh_policy(&mut visible, fresh);
    if option.as_deref() == Some("auto") && scratch.last_auto_policy != Some((level, fresh)) {
        println!("experimental: planet world-index allocation level {level} fresh={fresh}");
        scratch.last_auto_policy = Some((level, fresh));
    }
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
        ties: ties.as_ref().map(|state| (state.buffer.id(), state.draw_revision())),
        terrain: terrain.as_ref().map(|state| (state.modes.id(), state.draw_revision())),
    };
    scratch.live.clear();
    for mut source in &mut sources {
        scratch.live.insert(source.mesh);
        // During the front-end transition, title and level meshes briefly
        // coexist while the active LOD resources are replaced. Instance
        // indices only belong to the state that created each stream.
        if !scratch.drawn.contains(&source.mesh) || !source.owns_active_state(&inputs) {
            publish_indices(&mut visible, source.mesh, &IndexStream::U32(scratch.empty.clone()));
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

type UploadCache = HashMap<AssetId<Mesh>, (IndexStream, bevy::render::render_resource::BufferId, u32)>;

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
                if let RenderMeshBufferInfo::Indexed { count, .. } = &mut mesh.buffer_info {
                    *count = 0;
                }
            }
            continue;
        }
        let (Some(slice), Some(mesh)) = (allocator.mesh_index_slice(id), meshes.get_mut(*id)) else { continue };
        let RenderMeshBufferInfo::Indexed { count, index_format } = &mut mesh.buffer_info else { continue };
        assert_eq!(*index_format, indices.format());
        *count = indices.len() as u32;
        let buffer = slice.buffer.id();
        if uploaded.get(id).is_some_and(|(prior, prior_buffer, offset)|
            prior.same_storage(indices) && *prior_buffer == buffer && *offset == slice.range.start) { continue; }
        if !indices.is_empty() {
            if !visible.1 {
                let padded_count = if matches!(indices, IndexStream::U16(_)) { indices.len().next_multiple_of(2) } else { indices.len() };
                assert!(padded_count <= (slice.range.end - slice.range.start) as usize);
                let bytes = indices.bytes();
                let offset = u64::from(slice.range.start) * if *index_format == bevy::render::render_resource::IndexFormat::Uint16 { 2 } else { 4 };
                if bytes.len().is_multiple_of(4) {
                    queue.write_buffer(slice.buffer, offset, bytes);
                } else {
                    let size = (bytes.len() as u64).next_multiple_of(4);
                    let mut target = queue.write_buffer_with(slice.buffer, offset, std::num::NonZeroU64::new(size).unwrap()).unwrap();
                    target.slice(..bytes.len()).copy_from_slice(bytes);
                    target.slice(bytes.len()..).copy_from_slice(&[0, 0]);
                }
            } else {
                let key = MeshAllocationKey::new(*id, ElementClass::Index);
                let layout = *allocator.slabs[&allocator.key_to_slab[&key]].element_layout();
                let mut stage = allocator.stage_allocation();
                stage.allocate_large(&key, layout); // retires the old index allocation
                stage.commit(&device, &queue);
                let bytes = indices.bytes();
                let size = bytes.len().next_multiple_of(4);
                allocator.copy_element_data(&key, size, |mut target| {
                    target.slice(..bytes.len()).copy_from_slice(bytes);
                    if size != bytes.len() { target.slice(bytes.len()..).copy_from_slice(&[0, 0]); }
                }, &device, &queue);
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
    fn fresh_index_policy_resolves_per_level_and_stays_with_snapshot() {
        assert!(fresh_index_policy(Some("auto"), 15));
        assert!(fresh_index_policy(Some("auto"), 16));
        assert!(fresh_index_policy(Some("auto"), 6));
        for level in [2, 3, 12, 13, 18] { assert!(fresh_index_policy(Some("auto"), level)); }
        for level in [5, 9, 11] { assert!(!fresh_index_policy(Some("auto"), level)); }
        assert!(!fresh_index_policy(Some("auto"), 4));
        assert!(!fresh_index_policy(Some("0"), 15));
        assert!(fresh_index_policy(Some("1"), 4));
        assert!(!fresh_index_policy(None, 15));
        let mut current = VisibleIndices::default();
        current.1 = fresh_index_policy(Some("auto"), 15);
        let extracted_old_frame = current.clone();
        current.1 = fresh_index_policy(Some("auto"), 4);
        assert!(extracted_old_frame.1, "old extracted frame keeps its own allocation policy");
        assert!(!current.1, "new level uses its own allocation policy");
    }

    #[test]
    fn fresh_index_policy_marks_resource_only_when_mode_changes() {
        #[derive(Resource, Default)]
        struct Step(usize);
        #[derive(Resource, Default)]
        struct Observed(Vec<(bool, bool)>);
        fn select_policy(mut visible: ResMut<VisibleIndices>, mut step: ResMut<Step>) {
            set_fresh_policy(&mut visible, matches!(step.0, 2 | 3));
            step.0 += 1;
        }
        fn observe(visible: Res<VisibleIndices>, mut result: ResMut<Observed>) {
            result.0.push((visible.is_changed(), visible.1));
        }
        let mut app = App::new();
        app.init_resource::<VisibleIndices>().init_resource::<Step>().init_resource::<Observed>()
            .add_systems(Update, (select_policy, observe).chain());
        for _ in 0..5 { app.update(); }
        assert_eq!(app.world().resource::<Observed>().0,
            vec![(true, false), (false, false), (true, true), (false, true), (true, false)]);
    }

    #[test]
    fn relevant_keys_policy_respects_preset_and_explicit_overrides() {
        assert!(!relevant_keys_policy(None, false));
        assert!(relevant_keys_policy(None, true));
        assert!(relevant_keys_policy(Some("1"), false));
        assert!(!relevant_keys_policy(Some("0"), true));
        assert!(!relevant_keys_policy(Some("invalid"), true));
    }

    #[test]
    fn publication_tracks_changed_selections_and_removed_meshes() {
        #[derive(Resource)]
        struct Sequence { step: usize, first: IndexStream, second: IndexStream }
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
            let data = visible.0.values().next().map_or_else(Vec::new, IndexStream::to_u32);
            observed.0.push((visible.is_changed(), data));
        }
        let mut app = App::new();
        app.init_resource::<VisibleIndices>().init_resource::<Observed>()
            .insert_resource(Sequence { step: 0, first: IndexStream::U32(Arc::from([1, 2, 3])), second: IndexStream::U32(Arc::from([4, 5])) })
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
        let owner = Handle::<crate::render_data::ShaderBuffer>::default().id();
        SelectionInputs { eye: Vec3::ZERO, forward: Vec3::Z, scale: 1.0,
            planes: [Vec4::ONE; 6], ties: Some((owner, 0)), terrain: Some((owner, 0)) }
    }

    #[test]
    fn title_and_level_streams_only_use_their_own_lod_state() {
        use bevy::asset::RenderAssetUsages;
        let mut buffers = Assets::<crate::render_data::ShaderBuffer>::default();
        let old = buffers.add(crate::render_data::ShaderBuffer::new(&[0; 16], RenderAssetUsages::default())).id();
        let title = buffers.add(crate::render_data::ShaderBuffer::new(&[0; 16], RenderAssetUsages::default())).id();
        let tie = |owner| Source::new(&Handle::<Mesh>::default(), vec![0, 1, 2],
            vec![Group { range: 0..3, selection: Selection::Tie { instance: 322, lod: 0 } }]).with_owner(owner);
        let terrain = |owner| Source::new(&Handle::<Mesh>::default(), vec![0, 1, 2],
            vec![Group { range: 0..3, selection: Selection::Tfrag { fragment: 0, list: 0 } }]).with_owner(owner);
        let old_tie = tie(old);
        let new_tie = tie(title);
        let old_terrain = terrain(old);
        let mut active = inputs();
        active.ties = Some((old, 1)); active.terrain = Some((old, 1));
        assert!(old_tie.owns_active_state(&active));
        assert!(!new_tie.owns_active_state(&active));
        active.ties = Some((title, 0)); active.terrain = Some((title, 0));
        assert!(!old_tie.owns_active_state(&active));
        assert!(new_tie.owns_active_state(&active));
        assert!(!old_terrain.owns_active_state(&active));
        active.terrain = None;
        assert!(!old_terrain.owns_active_state(&active));
    }

    #[test]
    fn u16_selection_preserves_order_and_logical_odd_counts() {
        let groups = || (0..3).map(|instance| Group { range: instance * 3..instance * 3 + 3,
            selection: Selection::Tie { instance, lod: 1 } }).collect();
        let values = vec![65535u16, 3, 6, 4, 1, 5, 8, 2, 7];
        let mut narrow = Source::new_u16(&Handle::<Mesh>::default(), values.clone(), groups());
        let mut wide = Source::new(&Handle::<Mesh>::default(), values.iter().map(|&v| u32::from(v)).collect(), groups());
        for mask in [0u32, 1, 7, 2, 2, 5, 0, 4] {
            for source in [&mut narrow, &mut wide] {
                source.select_cached(SelectionInputs { ties: Some((inputs().ties.unwrap().0, u64::from(mask))), ..inputs() }, |selection| match selection {
                    Selection::Tie { instance, .. } => mask & (1 << instance) != 0,
                    _ => unreachable!(),
                });
            }
            assert_eq!(narrow.published.to_u32(), wide.published.to_u32());
            assert_eq!(narrow.published.bytes().len(), narrow.published.len() * 2);
            assert_eq!(wide.published.bytes().len(), wide.published.len() * 4);
        }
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
            let evaluated = source.select_cached(SelectionInputs { ties: Some((inputs().ties.unwrap().0, u64::from(mask))), ..inputs() }, |selection| match selection {
                Selection::Tie { instance, .. } => { calls += 1; mask & (1 << instance) != 0 },
                _ => unreachable!(),
            });
            assert_eq!(calls, if evaluated { 32 } else { 0 });
            let reference: Vec<_> = original.as_chunks::<3>().0.iter().enumerate()
                .filter(|(group, _)| mask & (1 << group) != 0)
                .flat_map(|(_, indices)| indices.iter().copied()).collect();
            assert_eq!(source.published.to_u32(), reference, "frame {frame}");
            assert_eq!(source.selected.as_ptr(), selection_allocation);
            if mask == previous_mask { assert!(source.published.same_storage(&previous_stream)); }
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
        source.relevant_keys = false;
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
            SelectionInputs { ties: Some((base.ties.unwrap().0, 1)), ..base },
            SelectionInputs { terrain: None, ..base },
            SelectionInputs { terrain: Some((base.terrain.unwrap().0, 1)), ..base }]);
        for (frame, key) in cases.into_iter().enumerate() {
            let mask = if frame % 2 == 0 { 0b101 } else { 0b010 };
            assert!(source.select_cached(key, |selection| match selection {
                Selection::Tie { instance, .. } => mask & (1 << instance) != 0,
                _ => unreachable!(),
            }));
            let expected = if mask == 0b101 { vec![0, 1, 2, 6, 7, 8] } else { vec![3, 4, 5] };
            assert_eq!(source.published.to_u32(), expected);
            let published = source.published.clone();
            assert!(!source.select_cached(key, |_| panic!("unchanged inputs must reuse selection")));
            assert!(source.published.same_storage(&published));
        }
        // A replacement source must evaluate even when its inputs equal the
        // previous source's key. Cached decisions belong to their own groups.
        let mut replacement = make();
        assert!(replacement.select_cached(base, |_| true));
        assert_eq!(replacement.published.to_u32(), indices);
        println!("world index decision cache: exact streams, all camera/frustum/detail/LOD invalidations and replacement sources passed");
    }

    #[test]
    fn relevant_selection_keys_reuse_only_when_all_consumed_inputs_match() {
        use bevy::asset::RenderAssetUsages;
        let mut buffers = Assets::<crate::render_data::ShaderBuffer>::default();
        let other = buffers.add(crate::render_data::ShaderBuffer::new(&[0; 16], RenderAssetUsages::default())).id();
        let make = |groups| {
            let mut source = Source::new(&Handle::<Mesh>::default(), vec![1, 2, 3, 4, 5, 6], groups);
            source.relevant_keys = true;
            source
        };
        let tie = || Group { range: 0..3, selection: Selection::Tie { instance: 0, lod: 1 } };
        let terrain = || Group { range: 3..6, selection: Selection::Tfrag { fragment: 0, list: 1 } };
        let base = inputs();
        let mut moved = base; moved.eye.x += 1.0; moved.forward.y += 0.5; moved.scale = 0.5; moved.planes[0].x += 1.0;
        let mut changed_tie = base; changed_tie.ties = Some((base.ties.unwrap().0, 1));
        let mut changed_terrain = base; changed_terrain.terrain = Some((base.terrain.unwrap().0, 1));
        let mut replaced_tie = base; replaced_tie.ties = Some((other, 0));
        let mut tie_source = make(vec![tie()]);
        assert!(tie_source.select_cached(base, |_| true));
        assert!(!tie_source.select_cached(moved, |_| panic!("camera alone does not affect tie selections")));
        assert!(!tie_source.select_cached(changed_terrain, |_| panic!("terrain does not affect tie selections")));
        assert!(tie_source.select_cached(changed_tie, |_| false));
        assert!(tie_source.select_cached(replaced_tie, |_| true), "owner replacement must invalidate");
        let mut mixed = make(vec![tie(), terrain()]);
        assert!(mixed.select_cached(base, |_| true));
        assert!(!mixed.select_cached(moved, |_| panic!("camera alone does not affect mixed tie/terrain selections")));
        assert!(mixed.select_cached(changed_terrain, |_| false));
        // Exercise the shrub dependency directly; its predicate consumes the
        // camera even though tie/terrain-only sources do not.
        let mut shrub_key = make(vec![]);
        shrub_key.dependencies = DEP_SHRUB;
        assert!(shrub_key.select_cached(base, |_| true));
        assert!(shrub_key.select_cached(moved, |_| true));
        let mut moved_with_tie_change = moved; moved_with_tie_change.ties = changed_tie.ties;
        assert!(!shrub_key.select_cached(moved_with_tie_change, |_| panic!("shrub keys ignore tie revisions")));
    }
}

#[cfg(test)]
mod local_graphics_tests {
    use super::*;
    #[test]
    fn opaque_order_tracks_camera_and_visibility_for_both_index_widths() {
        for narrow in [false, true] {
            let groups = (0..2).map(|i| Group { range: i*3..i*3+3, selection: Selection::Tie { instance: i, lod: 0 } }).collect();
            let h = Handle::<Mesh>::default();
            let mut source = if narrow { Source::new_u16(&h, vec![0,1,2,3,4,5], groups) }
                else { Source::new(&h, vec![0,1,2,3,4,5], groups) }.with_opaque_positions(Some(&[
                    [0.,0.,10.], [1.,0.,10.], [0.,1.,10.], [0.,0.,2.], [1.,0.,2.], [0.,1.,2.]]));
            source.relevant_keys = true;
            let mut input = SelectionInputs { eye: Vec3::ZERO, forward: Vec3::Z, scale: 1., planes: [Vec4::ZERO;6], ties: None, terrain: None };
            source.select_cached(input, |_| true);
            assert_eq!(source.published.to_u32(), vec![3,4,5,0,1,2]);
            input.forward = -Vec3::Z;
            source.select_cached(input, |_| true);
            assert_eq!(source.published.to_u32(), vec![0,1,2,3,4,5]);
            input.eye.x = 1.;
            source.select_cached(input, |g| matches!(g, Selection::Tie { instance: 1, .. }));
            assert_eq!(source.published.to_u32(), vec![3,4,5]);
            input.eye.x = 2.; source.select_cached(input, |_| false);
            assert!(source.published.is_empty());
        }
    }
}
