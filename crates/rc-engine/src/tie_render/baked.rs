//! Low-memory spatial batches of pretransformed, prelit static props.
//! Use retail medium/far geometry where available. Dynamic point-light relighting
//! of these props is omitted; actors and gameplay keep their existing paths.

use super::*;

#[derive(Default)]
struct Batch {
    positions: Vec<[f32; 3]>, deltas: Vec<[f32; 3]>, uvs: Vec<[f32; 2]>,
    info: Vec<u32>, morph: Vec<u32>, meta: Vec<u32>, colors: Vec<[u32; 4]>, fixed_colors: Vec<[u32; 2]>,
    indices: Vec<u32>, instances: Vec<usize>,
    groups: Vec<crate::world_indices::Group>,
    #[cfg(all(target_os = "linux", feature = "vertex-data-textures"))]
    meshopt_eligible: Vec<bool>,
}

fn opaque_split_policy(option: Option<&str>) -> bool {
    // Exact opacity eligibility is material-based, not planet-specific.
    matches!(option, Some("1" | "auto"))
}

/// Fixed baked vertices use only their selected color slot. The atlas range
/// covers every source mip; unknown layers and any non-128 alpha stay tested.
fn exact_opaque_triangle(triangle: &[u32], info: &[u32], meta: &[u32], palette: &[[u8; 4]], layers: &[bool; 256]) -> bool {
    triangle.iter().all(|&index| {
        let i = index as usize;
        meta[i] & crate::world_atlas::ENABLED_BIT != 0
            && layers[(meta[i] & 255) as usize]
            && palette[(info[i] & 63) as usize][3] == 128
    })
}

/// Experimental opt-in screen. Groups are isolated before meshoptimizer moves
/// vertices, so updates cannot change another material or instance.
#[cfg(all(target_os = "linux", feature = "vertex-data-textures"))]
fn simplify_fixed_groups(batch: &mut Batch, coalesce: bool) -> HashSet<usize> {
    use crate::world_indices::{Group, Selection};
    let original = std::mem::take(&mut batch.indices);
    let groups = std::mem::take(&mut batch.groups);
    let mut output = Vec::with_capacity(original.len());
    let mut new_groups = Vec::new();
    let mut changed = false;
    let mut moved_instances = HashSet::new();
    for group in groups {
        let Selection::Tie { instance, lod } = group.selection else {
            let start = output.len();
            output.extend_from_slice(&original[group.range]);
            new_groups.push(Group { range: start..output.len(), selection: group.selection });
            continue;
        };
        let group_start = output.len();
        let mut start = group.range.start;
        while start < group.range.end {
            let key = |triangle: &[u32]| -> Option<(u32, u32)> {
                let first = triangle[0] as usize;
                let key = (batch.info[first] >> 20, batch.meta[first]);
                triangle.iter().all(|&index| {
                    let i = index as usize;
                    (batch.info[i] >> 20, batch.meta[i]) == key && batch.meshopt_eligible[i]
                        && batch.fixed_colors[i][0].to_le_bytes()[3] == 0x80
                }).then_some(key)
            };
            let group_key = key(&original[start..start + 3]);
            let mut end = start + 3;
            if let Some(key_value) = group_key {
                while end < group.range.end && key(&original[end..end + 3]) == Some(key_value) { end += 3; }
            }
            let source_indices = &original[start..end];
            let mut remap = HashMap::<u32, u32>::new();
            let mut source_vertices = Vec::new();
            let mut positions = Vec::new();
            let mut attrs = Vec::new();
            let local_indices = source_indices.iter().map(|&index| {
                *remap.entry(index).or_insert_with(|| {
                    let i = index as usize;
                    let id = positions.len() as u32;
                    source_vertices.push(index);
                    positions.push(batch.positions[i]);
                    let color = batch.fixed_colors[i][0].to_le_bytes();
                    attrs.push([batch.uvs[i][0], batch.uvs[i][1], color[0] as f32 / 255.0,
                        color[1] as f32 / 255.0, color[2] as f32 / 255.0]);
                    id
                })
            }).collect();
            let reduced = group_key.and_then(|_| crate::prop_simplify::simplify(local_indices, positions, attrs));
            let out_start = output.len();
            if let Some((indices, positions, attrs)) = reduced {
                let base = batch.positions.len() as u32;
                for (i, &source) in source_vertices.iter().enumerate() {
                    let source = source as usize;
                    batch.positions.push(positions[i]);
                    batch.uvs.push([attrs[i][0], attrs[i][1]]);
                    batch.info.push(batch.info[source]);
                    batch.meta.push(batch.meta[source]);
                    let color = [attrs[i][2], attrs[i][3], attrs[i][4]].map(|v| (v * 255.0).round().clamp(0.0, 255.0) as u8);
                    batch.fixed_colors.push([u32::from_le_bytes([color[0], color[1], color[2], 0x80]), batch.fixed_colors[source][1]]);
                }
                output.extend(indices.into_iter().map(|index| base + index));
                changed = true;
                moved_instances.insert(instance);
            } else {
                output.extend_from_slice(source_indices);
            }
            if !coalesce {
                new_groups.push(Group { range: out_start..output.len(), selection: Selection::Tie { instance, lod } });
            }
            start = end;
        }
        if coalesce {
            new_groups.push(Group { range: group_start..output.len(), selection: Selection::Tie { instance, lod } });
        }
    }
    if changed {
        let mut remap = vec![u32::MAX; batch.positions.len()];
        let mut positions = Vec::new(); let mut uvs = Vec::new(); let mut info = Vec::new();
        let mut meta = Vec::new(); let mut colors = Vec::new();
        for index in &mut output {
            let source = *index as usize;
            if remap[source] == u32::MAX {
                remap[source] = positions.len() as u32;
                positions.push(batch.positions[source]); uvs.push(batch.uvs[source]);
                info.push(batch.info[source]); meta.push(batch.meta[source]); colors.push(batch.fixed_colors[source]);
            }
            *index = remap[source];
        }
        batch.positions = positions; batch.uvs = uvs; batch.info = info; batch.meta = meta; batch.fixed_colors = colors;
        println!("experimental: simplified baked prop geometry");
    }
    batch.indices = output;
    batch.groups = new_groups;
    batch.meshopt_eligible.clear();
    moved_instances
}

/// Pairing keeps both cells' vertices and draw-order indices intact. Source
/// groups retain each instance's independent visibility and LOD selection.
fn append_batch(a: &mut Batch, b: Batch) {
    let vertex_offset = u32::try_from(a.positions.len()).expect("baked prop vertex offset");
    let index_offset = a.indices.len();
    a.positions.extend(b.positions);
    a.deltas.extend(b.deltas);
    a.uvs.extend(b.uvs);
    a.info.extend(b.info);
    a.morph.extend(b.morph);
    a.meta.extend(b.meta);
    a.colors.extend(b.colors);
    a.fixed_colors.extend(b.fixed_colors);
    a.indices.extend(b.indices.into_iter().map(|index| index + vertex_offset));
    a.instances.extend(b.instances);
    a.groups.extend(b.groups.into_iter().map(|mut group| {
        group.range.start += index_offset;
        group.range.end += index_offset;
        group
    }));
}

fn pair_opaque_cells(
    batches: &mut BTreeMap<(i32, i32, bool), Batch>,
    allocation: impl Fn(&Batch) -> (usize, usize, usize),
    limits: (usize, usize, usize),
    narrow: bool,
) -> usize {
    let opaque: Vec<_> = batches
        .iter()
        .filter_map(|(cell, batch)| (cell.2 && !batch.indices.is_empty()).then_some(*cell))
        .collect();
    let mut pairs = 0;
    let mut pending = None;
    for right in opaque {
        let Some(left) = pending.replace(right) else { continue };
        let distance = u64::from(left.0.abs_diff(right.0)) + u64::from(left.1.abs_diff(right.1));
        let a = &batches[&left];
        let b = &batches[&right];
        let aa = allocation(a);
        let bb = allocation(b);
        // Keep the existing maximum allocation and do not promote two small
        // index buffers to U32 just to remove a draw.
        let preserves_index_width = !narrow || a.positions.len() + b.positions.len() <= 65_536
            || (a.positions.len() > 65_536 && b.positions.len() > 65_536);
        if distance == 1 && preserves_index_width
            && aa.0 + bb.0 <= limits.0 && aa.1 + bb.1 <= limits.1 && aa.2 + bb.2 <= limits.2
        {
            let right_batch = batches.remove(&right).expect("eligible opaque prop cell");
            append_batch(batches.get_mut(&left).expect("eligible opaque prop cell"), right_batch);
            pending = None;
            pairs += 1;
        }
    }
    pairs
}

/// Existing medium/far fallback, optionally preferring the coarsest retail
/// mesh when it exists and has no more triangles. Gameplay/collision data and
/// the runtime culling/LOD record remain owned by their existing systems.
fn minimum_lod(triangles: [usize; 3], coarse: bool) -> u32 {
    let medium = if triangles[1] != 0 { 1 } else if triangles[2] != 0 { 2 } else { 0 };
    if coarse && triangles[2] != 0 && triangles[2] <= triangles[medium] { 2 }
    else { medium as u32 }
}

pub(super) fn needs_original_mesh(level: u32, class: i32) -> bool {
    // Umbris's metal ladders flicker between bright and dark rungs on the
    // baked mesh. The original class mesh keeps their near LOD and draw order.
    // This class has no wind sway, so it can share the fixed baked LOD state.
    level == 7 && class == 1090 && crate::disc_source::current() == crate::disc_source::Game::Rac1
}

fn narrow_indices(indices: &[u32]) -> Option<Vec<u16>> {
    indices.iter().map(|&index| u16::try_from(index).ok()).collect()
}

/// Split one fixed batch between whole instances, preserving vertex, triangle,
/// group and instance order. Return the original batch when two U16 meshes
/// cannot represent it without duplicating or changing any vertices.
fn split_fixed_u16(mut batch: Batch) -> Result<(Batch, Batch), Batch> {
    use crate::world_indices::Selection;
    if batch.positions.len() <= 65_536 || batch.positions.len() > 131_072
        || !batch.deltas.is_empty() || !batch.morph.is_empty() || !batch.colors.is_empty() {
        return Err(batch);
    }
    #[cfg(all(target_os = "linux", feature = "vertex-data-textures"))]
    if !batch.meshopt_eligible.is_empty() { return Err(batch); }
    let mut suffix_min = vec![u32::MAX; batch.groups.len() + 1];
    let mut end = batch.indices.len();
    for (i, group) in batch.groups.iter().enumerate().rev() {
        if group.range.end != end || group.range.start >= group.range.end
            || !matches!(group.selection, Selection::Tie { .. }) { return Err(batch); }
        let min = *batch.indices[group.range.clone()].iter().min().unwrap();
        suffix_min[i] = suffix_min[i + 1].min(min);
        end = group.range.start;
    }
    if end != 0 { return Err(batch); }
    let mut prefix_max = 0u32;
    let mut boundary = None;
    for (i, group) in batch.groups.iter().enumerate() {
        let Selection::Tie { instance, .. } = group.selection else { unreachable!() };
        prefix_max = prefix_max.max(*batch.indices[group.range.clone()].iter().max().unwrap());
        let Some(next) = batch.groups.get(i + 1) else { break };
        let Selection::Tie { instance: next_instance, .. } = next.selection else { unreachable!() };
        if next_instance < instance { return Err(batch); }
        let cut = suffix_min[i + 1] as usize;
        if next_instance != instance && prefix_max < suffix_min[i + 1]
            && cut <= 65_536 && batch.positions.len().saturating_sub(cut) <= 65_536 {
            boundary = Some((i + 1, group.range.end, cut, next_instance));
            break;
        }
    }
    let Some((group_cut, index_cut, vertex_cut, first_right)) = boundary else { return Err(batch) };
    if vertex_cut > batch.positions.len() { return Err(batch); }
    let mut right = Batch {
        positions: batch.positions.split_off(vertex_cut),
        uvs: batch.uvs.split_off(vertex_cut),
        info: batch.info.split_off(vertex_cut),
        meta: batch.meta.split_off(vertex_cut),
        fixed_colors: batch.fixed_colors.split_off(vertex_cut),
        indices: batch.indices.split_off(index_cut),
        groups: batch.groups.split_off(group_cut),
        ..Default::default()
    };
    for index in &mut right.indices { *index -= vertex_cut as u32; }
    for group in &mut right.groups { group.range.start -= index_cut; group.range.end -= index_cut; }
    let instance_cut = batch.instances.partition_point(|&instance| instance < first_right);
    right.instances = batch.instances.split_off(instance_cut);
    Ok((batch, right))
}

fn narrow_indices_policy(level: u32, override_value: Option<&str>, planet_performance: bool) -> bool {
    narrow_indices_with_policy(level, override_value, planet_performance, crate::handheld_profile::planet_policy())
}

fn narrow_indices_with_policy(level: u32, override_value: Option<&str>, planet_performance: bool,
    policy: Option<crate::handheld_profile::PlanetPolicy>) -> bool {
    match override_value {
        Some(value) => value == "1",
        None => planet_performance && policy.map_or(matches!(level, 2 | 5 | 6 | 7 | 8 | 9 | 11 | 12 | 13 | 15 | 16 | 18),
            |p| crate::handheld_profile::PlanetPolicy::includes(p.prop_u16, level)),
    }
}

fn simplify_policy(level: u32, option: Option<&str>) -> bool {
    match option {
        Some("1") => matches!(level, 6 | 9 | 15 | 16),
        Some("auto") => matches!(level, 9 | 15 | 16),
        _ => false,
    }
}

#[allow(clippy::too_many_arguments)]
pub(super) fn spawn(
    commands: &mut Commands, level: &LoadedLevel, parts: &HashMap<usize, Vec<Part>>,
    models: &[Mat4], meshes: &mut Assets<Mesh>, materials: &mut Assets<TieMaterial>,
    atlas: &crate::world_atlas::WorldAtlas, instances: &Handle<ShaderBuffer>,
    lods: &Handle<ShaderBuffer>, state: &mut crate::tie_lod::TieLodState,
    layer: Option<&bevy::camera::visibility::RenderLayers>, st: &mut Stats,
) {
    let mut batches: BTreeMap<(i32, i32, bool), Batch> = BTreeMap::new();
    let spatial = std::env::var("RC_WORLD_SPATIAL").as_deref() == Ok("1");
    let coarse = std::env::var("RC_COARSE_WORLD_PROPS").as_deref() == Ok("1");
    let requested_fixed = std::env::var("RC_FIXED_BAKED_PROPS").as_deref() == Ok("1");
    let fixed = requested_fixed && level.ties.instances.len() <= crate::tie_lod::FIXED_LOD_BANK_CAPACITY;
    #[cfg(all(target_os = "linux", feature = "vertex-data-textures"))]
    let meshopt_screen = fixed && simplify_policy(level.particles.level,
        std::env::var("RC_EXPERIMENTAL_PROP_SIMPLIFY").ok().as_deref());
    let planet_performance = std::env::var("RC_TIE_MAX_DISTANCE").as_deref() == Ok("planet-performance");
    let narrow = fixed && narrow_indices_policy(level.particles.level,
        std::env::var("RC_FIXED_PROP_U16_INDICES").ok().as_deref(),
        planet_performance);
    let opaque_split = fixed && opaque_split_policy(std::env::var("RC_TIE_OPAQUE_SPLIT").ok().as_deref());
    let mut opaque_layers = [false; 256];
    for entry in atlas.entries.values() {
        opaque_layers[(entry.bits & 255) as usize] = entry.alpha == AlphaRange::OPAQUE;
    }
    let mut opacity_triangles = [0usize; 2];
    if fixed { state.enable_fixed_lod_bank(); }
    if requested_fixed && !fixed {
        println!("fixed baked props: {} instances exceed {} packed records; using morphing baked path",
            level.ties.instances.len(), crate::tie_lod::FIXED_LOD_BANK_CAPACITY);
    }
    for (ii, instance) in level.ties.instances.iter().enumerate() {
        if needs_original_mesh(level.particles.level, instance.o_class) { continue; }
        let Some(class) = level.ties.class_of[ii] else { st.no_class += 1; continue };
        if instance.draw_distance == 0 { st.zero_distance += 1; continue; }
        st.placed += 1;
        let triangles = std::array::from_fn(|lod| parts[&class].iter().map(|part| part.triangles[lod]).sum());
        let minimum = minimum_lod(triangles, coarse);
        state.set_baked_min_lod(ii, minimum);
        let model = models[ii];
        let origin = model.w_axis;
        let cell = if spatial { ((origin.x / 64.0).floor() as i32, (origin.z / 64.0).floor() as i32) } else { (0, 0) };
        let palette = &level.ties.colors[ii];
        for part in &parts[&class] {
            let mesh = meshes.get(&part.mesh).unwrap();
            let Some(VertexAttributeValues::Float32x3(positions)) = mesh.attribute(Mesh::ATTRIBUTE_POSITION) else { unreachable!() };
            let Some(VertexAttributeValues::Float32x3(deltas)) = mesh.attribute(ATTRIBUTE_TIE_DELTA) else { unreachable!() };
            let Some(VertexAttributeValues::Float32x2(uvs)) = mesh.attribute(Mesh::ATTRIBUTE_UV_0) else { unreachable!() };
            let Some(VertexAttributeValues::Uint32(info)) = mesh.attribute(ATTRIBUTE_TIE_INFO) else { unreachable!() };
            let Some(VertexAttributeValues::Uint32(morph)) = mesh.attribute(ATTRIBUTE_TIE_MORPH) else { unreachable!() };
            let Some(VertexAttributeValues::Uint32(meta)) = mesh.attribute(ATTRIBUTE_TIE_TEXTURE) else { unreachable!() };
            let Some(Indices::U32(indices)) = mesh.indices() else { unreachable!() };
            let mut remaps = [vec![u32::MAX; positions.len()], vec![u32::MAX; positions.len()]];
            for triangle in indices.as_chunks::<3>().0 {
                let lod = (morph[triangle[0] as usize] >> 13) & 3;
                if lod < minimum { continue; }
                st.triangles[lod as usize] += 1;
                let opaque = opaque_split && exact_opaque_triangle(triangle, info, meta, palette, &opaque_layers);
                opacity_triangles[usize::from(opaque)] += 1;
                let batch = batches.entry((cell.0, cell.1, opaque)).or_default();
                if batch.instances.last() != Some(&ii) { batch.instances.push(ii); }
                let remap = &mut remaps[usize::from(opaque)];
                let start = batch.indices.len();
                if let Some(group) = batch.groups.last_mut().filter(|group| matches!(
                    group.selection, crate::world_indices::Selection::Tie { instance, lod: prior_lod }
                    if instance == ii && prior_lod == lod)) {
                    group.range.end += 3;
                } else {
                    batch.groups.push(crate::world_indices::Group { range: start..start + 3,
                        selection: crate::world_indices::Selection::Tie { instance: ii, lod } });
                }
                for &source in triangle {
                    let source = source as usize;
                    let mut target = remap[source];
                    if target == u32::MAX {
                        target = batch.positions.len() as u32;
                        remap[source] = target;
                        batch.positions.push(model.transform_point3(Vec3::from(positions[source])).to_array());
                        batch.uvs.push(uvs[source]); batch.info.push(info[source]);
                        batch.meta.push(meta[source]);
                        #[cfg(all(target_os = "linux", feature = "vertex-data-textures"))]
                        if meshopt_screen { batch.meshopt_eligible.push(part.atlas_alpha.is_some_and(|alpha| alpha.max <= 0x80)); }
                        let color = u32::from_le_bytes(palette[(info[source] & 63) as usize]);
                        if fixed {
                            assert!(ii <= u32::MAX as usize >> 2, "baked prop instance tag overflow");
                            batch.fixed_colors.push([color, ((ii as u32) << 2) | ((morph[source] >> 13) & 3)]);
                        } else {
                            batch.deltas.push(model.transform_vector3(Vec3::from(deltas[source])).to_array());
                            batch.morph.push(morph[source]);
                            batch.colors.push([
                                color,
                                u32::from_le_bytes(palette[(morph[source] & 63) as usize]),
                                u32::from_le_bytes(palette[((morph[source] >> 6) & 63) as usize]),
                                ii as u32,
                            ]);
                        }
                    }
                    batch.indices.push(target);
                }
            }
        }
    }
    #[cfg(all(target_os = "linux", feature = "vertex-data-textures"))]
    if meshopt_screen {
        let coalesce = std::env::var("RC_PROP_SIMPLIFY_SPLIT_GROUPS").as_deref() != Ok("1");
        let mut moved = HashSet::new();
        for batch in batches.values_mut() { moved.extend(simplify_fixed_groups(batch, coalesce)); }
        for instance in moved { state.expand_for_prop_simplifier(instance); }
    }
    let passes = [GsPass::OpaqueTested { aref: gs_state::AREF_WORLD }, GsPass::ColorOnlyLowAlpha { aref: gs_state::AREF_WORLD }];
    let split_alpha = std::env::var("RC_WORLD_ALPHA_SPLIT").as_deref() == Ok("1");
    let material_handles: Vec<_> = passes.into_iter().take(if split_alpha { 2 } else { 1 }).map(|pass| materials.add(TieMaterial {
        texture: atlas.image.clone(), fog: crate::game_camera::fog_buffer(),
        params: TieParams { misc: Vec4::new(crate::game_camera::NEAR, 7.0, 0.0, 0.0) },
        instances: instances.clone(), lods: lods.clone(), fixed_lod_bank: state.fixed_lod_bank.clone(), pass, original_textures: false,
    })).collect();
    let opaque_material = opaque_split.then(|| materials.add(TieMaterial {
        texture: atlas.image.clone(), fog: crate::game_camera::fog_buffer(),
        params: TieParams { misc: Vec4::new(crate::game_camera::NEAR, 7.0, 0.0, 0.0) },
        instances: instances.clone(), lods: lods.clone(), fixed_lod_bank: state.fixed_lod_bank.clone(),
        pass: GsPass::Opaque, original_textures: false,
    }));
    st.meshes = 0; st.vertices = 0; st.entities = 0;
    // Six neighboring cell pairs are co-visible throughout the Kerwan sample.
    // Keep the source order and never exceed the largest existing allocation;
    // source groups still cull every original instance independently.
    let nonempty: Vec<_> = batches.iter().enumerate()
        .filter_map(|(index, (cell, batch))| (!batch.indices.is_empty()).then_some((index, cell, batch))).collect();
    let vertex_stride = if fixed { 36 } else { 60 };
    let allocation = |batch: &Batch| {
        let vertex = batch.positions.len() * vertex_stride;
        let index = batch.indices.len() * 4;
        (vertex, index, vertex + index)
    };
    let limits = nonempty.iter().fold((0, 0, 0), |max, (_, _, batch)| {
        let size = allocation(batch);
        (max.0.max(size.0), max.1.max(size.1), max.2.max(size.2))
    });
    let eligible: Vec<_> = nonempty.windows(2).map(|pair| {
        let ((a_order, a_cell, a), (b_order, b_cell, b)) = (pair[0], pair[1]);
        let x = (a_cell.0 - b_cell.0).unsigned_abs();
        let z = (a_cell.1 - b_cell.1).unsigned_abs();
        let aa = allocation(a);
        let bb = allocation(b);
        b_order == a_order + 1 && x + z == 1 && aa.0 + bb.0 <= limits.0 && aa.1 + bb.1 <= limits.1
            && aa.2 + bb.2 <= limits.2
    }).collect();
    // This exact six-edge set was stable across three independent 60-frame
    // windows. Revalidate every edge against the loaded geometry before use.
    const KERWAN_PAIR_EDGES: [usize; 6] = [9, 11, 17, 19, 24, 26];
    let pair_edges = if !opaque_split && spatial && crate::level_load::level_index() == 1 {
        KERWAN_PAIR_EDGES.iter().copied().filter(|&edge| eligible.get(edge) == Some(&true)).collect::<Vec<_>>()
    } else { Vec::new() };
    if opaque_split && spatial && planet_performance {
        let pairs = pair_opaque_cells(&mut batches, allocation, limits, narrow);
        if crate::performance::enabled() {
            println!("baked props: merged {pairs} pairs of neighboring opaque cells");
        }
    }
    let mut entries = batches.into_iter().enumerate()
        .filter(|(_, (_, batch))| !batch.indices.is_empty()).peekable();
    let mut pair_count = 0;
    let mut nonempty_index = 0;
    let mut narrow_used = false;
    let mut split_used = false;
    let split_policy = match std::env::var("RC_EXPERIMENTAL_PROP_SPLIT_U16").ok().as_deref() {
        Some("1") => true,
        None => std::env::var("RC_TIE_MAX_DISTANCE").as_deref() == Ok("planet-performance"),
        _ => false,
    };
    while let Some((index, (cell, mut batch))) = entries.next() {
        let mut name = format!("baked tie cell {},{}", cell.0, cell.1);
        if pair_edges.contains(&nonempty_index) {
            let (_, (other_cell, other_batch)) = entries.next().expect("eligible baked prop pair");
            append_batch(&mut batch, other_batch);
            name = format!("baked tie cells {},{} and {},{}", cell.0, cell.1, other_cell.0, other_cell.1);
            pair_count += 1;
            nonempty_index += 1;
        }
        nonempty_index += 1;
        let try_split = !split_used && narrow && !split_alpha && level.particles.level == 15
            && batch.positions.len() * vertex_stride == limits.0
            && split_policy;
        let chunks = if try_split {
            match split_fixed_u16(batch) {
                Ok((left, right)) => {
                    println!("experimental: split oversized fixed prop batch into U16 meshes of {} and {} vertices", left.positions.len(), right.positions.len());
                    split_used = true;
                    vec![left, right]
                }
                Err(original) => {
                    println!("experimental: oversized fixed prop batch cannot split at a safe instance boundary");
                    vec![original]
                }
            }
        } else { vec![batch] };
        for (chunk, batch) in chunks.into_iter().enumerate() {
        st.vertices += batch.positions.len();
        st.meshes += 1;
        let source_u16 = narrow.then(|| narrow_indices(&batch.indices)).flatten();
        let mesh_indices = if let Some(indices) = &source_u16 {
            narrow_used = true;
            let mut padded = indices.clone();
            if padded.len() % 2 != 0 { padded.push(0); }
            Indices::U16(padded)
        } else { Indices::U32(batch.indices.clone()) };
        let opaque_positions = (cell.2 && crate::world_indices::opaque_order_enabled())
            .then(|| batch.positions.clone());
        let mut mesh = Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, batch.positions)
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, batch.uvs)
            .with_inserted_attribute(ATTRIBUTE_TIE_INFO, VertexAttributeValues::Uint32(batch.info))
            .with_inserted_attribute(ATTRIBUTE_TIE_TEXTURE, VertexAttributeValues::Uint32(batch.meta))
            .with_inserted_indices(mesh_indices);
        if fixed {
            mesh.insert_attribute(ATTRIBUTE_TIE_BAKED_FIXED, VertexAttributeValues::Uint32x2(batch.fixed_colors));
        } else {
            mesh.insert_attribute(ATTRIBUTE_TIE_MORPH, VertexAttributeValues::Uint32(batch.morph));
            mesh.insert_attribute(ATTRIBUTE_TIE_DELTA, batch.deltas);
            mesh.insert_attribute(ATTRIBUTE_TIE_BAKED, VertexAttributeValues::Uint32x4(batch.colors));
        }
        let mesh = meshes.add(mesh);
        let mut stream = Some((if let Some(indices) = source_u16 {
            crate::world_indices::Source::new_u16(&mesh, indices, batch.groups)
        } else { crate::world_indices::Source::new(&mesh, batch.indices, batch.groups) }).with_owner(lods.id()).with_opaque_positions(opaque_positions.as_deref()));
        let handles = if cell.2 { std::slice::from_ref(opaque_material.as_ref().unwrap()) } else { material_handles.as_slice() };
        let entities = handles.iter().map(|material| {
            let mut entity = commands.spawn((Mesh3d(mesh.clone()), MeshMaterial3d(material.clone()),
                NoFrustumCulling, WorldDrawOrder([WorldDrawOrder::TIE, index as u32, chunk as u32, 0, 0]),
                Name::new(name.clone())));
            if let Some(stream) = stream.take() { entity.insert(stream); }
            if let Some(layer) = layer { entity.insert(layer.clone()); }
            st.entities += 1;
            entity.id()
        }).collect();
        state.add_baked_batch(batch.instances, entities);
        }
    }
    st.draw_batches = st.entities; st.images = 1; st.blended_materials = material_handles.len();
    if opaque_split { println!("baked prop opacity: {} opaque / {} mixed triangles across all LODs", opacity_triangles[1], opacity_triangles[0]); }
    println!("baked prop bounded pairs: {pair_count} pairs, largest original vertex/index/total bytes {}/{}/{}", limits.0, limits.1, limits.2);
    if narrow_used { println!("experimental: fixed baked prop u16 indices enabled; oversized batches fall back to u32"); }
    println!("handheld baked props alpha: low-alpha colour-only pass {split_alpha}; omitted pixels fail the retained depth-writing alpha test");
    println!("handheld baked props: {} spatial meshes, {} vertices, {} draws; retail medium/far geometry, baked static lighting, per-instance occlusion/LOD/fog retained; dynamic prop point lights omitted; prefer coarsest props {coarse}; fixed morph/color {fixed}", st.meshes, st.vertices, st.draw_batches);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn local_graphics_tests_screen_lod_cannot_improve_coarse_policy() {
        // Exhaustively cover missing, cheaper, equal and more expensive LODs.
        // The production minimum already chooses the cheapest available medium/far.
        for a in 0..8 { for b in 0..8 { for c in 0..8 {
            let counts = [a,b,c];
            let current = minimum_lod(counts, true) as usize;
            assert!((current+1..3).all(|lod| counts[lod] == 0 || counts[lod] >= counts[current]));
        }}}
    }

    #[test]
    fn opaque_prop_auto_policy_is_global_with_explicit_opt_out() {
        assert!(opaque_split_policy(Some("auto")));
        assert!(opaque_split_policy(Some("1")));
        assert!(!opaque_split_policy(Some("0")));
        assert!(!opaque_split_policy(None));
        assert!(!opaque_split_policy(Some("unknown")));
    }

    #[test]
    fn opaque_props_require_every_texture_and_color_to_be_exact() {
        let mut layers = [false; 256]; layers[3] = true;
        let mut palette = [[0, 0, 0, 128]; 64];
        let info = [0, 1, 2];
        let mut meta = [crate::world_atlas::ENABLED_BIT | 3; 3];
        assert!(exact_opaque_triangle(&[0, 1, 2], &info, &meta, &palette, &layers));
        for alpha in [0, 96, 127, 129, 255] {
            palette[1][3] = alpha;
            assert!(!exact_opaque_triangle(&[0, 1, 2], &info, &meta, &palette, &layers));
        }
        palette[1][3] = 128;
        meta[2] = crate::world_atlas::ENABLED_BIT | 4;
        assert!(!exact_opaque_triangle(&[0, 1, 2], &info, &meta, &palette, &layers));
        meta[2] = 3;
        assert!(!exact_opaque_triangle(&[0, 1, 2], &info, &meta, &palette, &layers));
    }

    #[test]
    fn split_fixed_u16_preserves_instance_groups_and_vertices() {
        use crate::world_indices::{Group, Selection};
        let mut batch = Batch::default();
        batch.positions = (0..70_000).map(|i| [i as f32, 0.0, 0.0]).collect();
        batch.uvs = vec![[0.0; 2]; 70_000];
        batch.info = (0..70_000).collect();
        batch.meta = vec![7; 70_000];
        batch.fixed_colors = vec![[9, 10]; 70_000];
        batch.indices = vec![0, 1, 2, 40_000, 40_001, 40_002];
        batch.groups = vec![
            Group { range: 0..3, selection: Selection::Tie { instance: 2, lod: 1 } },
            Group { range: 3..6, selection: Selection::Tie { instance: 4, lod: 2 } },
        ];
        batch.instances = vec![2, 4];
        let (left, right) = split_fixed_u16(batch).ok().unwrap();
        assert_eq!((left.positions.len(), right.positions.len()), (40_000, 30_000));
        assert_eq!(left.indices, [0, 1, 2]);
        assert_eq!(right.indices, [0, 1, 2]);
        assert_eq!(right.positions[0], [40_000.0, 0.0, 0.0]);
        assert_eq!(right.info[0], 40_000);
        assert_eq!(left.instances, [2]);
        assert_eq!(right.instances, [4]);
        assert_eq!(right.groups[0].range, 0..3);
        assert!(matches!(right.groups[0].selection, Selection::Tie { instance: 4, lod: 2 }));
    }

    #[test]
    fn split_fixed_u16_keeps_original_when_one_instance_spans_limit() {
        use crate::world_indices::{Group, Selection};
        let mut batch = Batch::default();
        batch.positions = vec![[0.0; 3]; 70_000];
        batch.indices = vec![0, 1, 2, 69_997, 69_998, 69_999];
        batch.groups = vec![
            Group { range: 0..3, selection: Selection::Tie { instance: 2, lod: 1 } },
            Group { range: 3..6, selection: Selection::Tie { instance: 2, lod: 2 } },
        ];
        let original = split_fixed_u16(batch).err().unwrap();
        assert_eq!(original.positions.len(), 70_000);
        assert_eq!(original.indices, [0, 1, 2, 69_997, 69_998, 69_999]);
    }

    #[cfg(all(target_os = "linux", feature = "vertex-data-textures"))]
    #[test]
    fn simplifier_keeps_original_selection_groups_when_materials_split() {
        use crate::world_indices::{Group, Selection};
        let original = (0..9).collect::<Vec<u32>>();
        let make_batch = || Batch {
            positions: vec![[0.0, 0.0, 0.0]; 9],
            uvs: vec![[0.0, 0.0]; 9], info: vec![0; 9],
            meta: vec![0, 0, 0, 1, 1, 1, 1, 1, 1],
            fixed_colors: vec![[0x80112233, 1]; 9],
            meshopt_eligible: vec![true; 9], indices: original.clone(),
            groups: vec![
                Group { range: 0..6, selection: Selection::Tie { instance: 0, lod: 1 } },
                Group { range: 6..9, selection: Selection::Tie { instance: 1, lod: 1 } },
            ],
            ..Default::default()
        };
        let mut batch = make_batch();
        let mut split = make_batch();
        let moved = simplify_fixed_groups(&mut batch, true);
        assert!(simplify_fixed_groups(&mut split, false).is_empty());
        assert!(moved.is_empty());
        assert_eq!(batch.indices, original);
        assert_eq!(batch.indices, split.indices);
        assert_eq!(batch.groups.len(), 2);
        assert_eq!(split.groups.len(), 3);
        assert_eq!(batch.groups[0].range, 0..6);
        assert!(matches!(&batch.groups[0].selection, Selection::Tie { instance: 0, lod: 1 }));
        assert_eq!(batch.groups[1].range, 6..9);
        assert!(matches!(&batch.groups[1].selection, Selection::Tie { instance: 1, lod: 1 }));
    }

    #[test]
    fn narrow_prop_indices_fall_back_above_u16_range() {
        assert_eq!(narrow_indices(&[0, 42, 65535]), Some(vec![0, 42, 65535]));
        assert_eq!(narrow_indices(&[0, 65536, 1]), None);
    }

    #[test]
    fn narrow_prop_preset_is_scoped_and_respects_overrides() {
        assert!(narrow_indices_policy(6, None, true));
        for level in [2, 5, 7, 8, 9, 12, 13, 18] { assert!(narrow_indices_policy(level, None, true)); }
        assert!(!narrow_indices_policy(3, None, true));
        assert!(narrow_indices_policy(11, None, true));
        assert!(!narrow_indices_policy(11, Some("0"), true));
        assert!(narrow_indices_policy(15, None, true));
        assert!(narrow_indices_policy(16, None, true));
        assert!(!narrow_indices_policy(15, Some("0"), true));
        assert!(!narrow_indices_policy(6, Some("0"), true));
        assert!(!narrow_indices_policy(15, None, false));
        assert!(!narrow_indices_policy(10, None, true));
        assert!(!narrow_indices_policy(16, None, false));
        assert!(!narrow_indices_policy(16, Some("0"), true));
        assert!(narrow_indices_policy(8, Some("1"), false));
        assert!(!narrow_indices_policy(16, Some("other"), true));
        let policy = crate::handheld_profile::PlanetPolicy { lod1: 0, terrain_u16: 0, prop_u16: 1 << 10 };
        assert!(narrow_indices_with_policy(10, None, true, Some(policy)));
        assert!(!narrow_indices_with_policy(8, None, true, Some(policy)));
        assert!(!narrow_indices_with_policy(10, Some("0"), true, Some(policy)));
        assert!(narrow_indices_with_policy(8, Some("1"), true, Some(policy)));
        assert!(!narrow_indices_with_policy(10, None, false, Some(policy)));
        for level in [9, 15, 16] { assert!(simplify_policy(level, Some("auto"))); }
        assert!(simplify_policy(6, Some("1")));
        assert!(!simplify_policy(6, Some("auto")));
        assert!(!simplify_policy(5, Some("auto")));
        assert!(!simplify_policy(9, Some("0")));
        assert!(!simplify_policy(9, None));
    }

    #[test]
    fn paired_prop_batch_keeps_each_cells_indices_and_selection_range() {
        let make = |instance, indices: Vec<u32>| Batch {
            positions: vec![[instance as f32, 0.0, 0.0]; 3],
            uvs: vec![[0.0, 0.0]; 3],
            info: vec![instance as u32; 3],
            meta: vec![0; 3],
            fixed_colors: vec![[0, instance as u32]; 3],
            groups: vec![crate::world_indices::Group { range: 0..indices.len(),
                selection: crate::world_indices::Selection::Tie { instance, lod: 1 } }],
            indices, instances: vec![instance],
            ..Default::default()
        };
        let mut a = make(4, vec![0, 1, 2]);
        append_batch(&mut a, make(7, vec![2, 1, 0]));
        assert_eq!(a.indices, [0, 1, 2, 5, 4, 3]);
        assert_eq!(a.instances, [4, 7]);
        assert_eq!(a.groups[0].range, 0..3);
        assert_eq!(a.groups[1].range, 3..6);
        assert_eq!(a.positions.len(), 6);
        assert_eq!(a.fixed_colors.len(), 6);
        assert!(matches!(&a.groups[1].selection,
            crate::world_indices::Selection::Tie { instance: 7, lod: 1 }));
    }

    #[test]
    fn opaque_cell_pairing_preserves_materials_and_allocation_limits() {
        let batch = |vertices| Batch {
            positions: vec![[0.0; 3]; vertices],
            indices: vec![0, 1, 2],
            ..Default::default()
        };
        let mut batches = BTreeMap::from([
            ((0, 0, true), batch(3)),
            ((0, 1, false), batch(3)),
            ((0, 1, true), batch(3)),
            ((0, 2, true), batch(3)),
            ((0, 3, true), batch(6)),
            ((2, 3, true), batch(3)),
        ]);
        let allocation = |batch: &Batch| {
            let vertices = batch.positions.len();
            let indices = batch.indices.len();
            (vertices, indices, vertices + indices)
        };
        assert_eq!(pair_opaque_cells(&mut batches, allocation, (6, 6, 12), true), 1);
        assert_eq!(batches[&(0, 0, true)].indices, [0, 1, 2, 3, 4, 5]);
        assert!(!batches.contains_key(&(0, 1, true)));
        assert_eq!(batches[&(0, 1, false)].indices, [0, 1, 2]);
        assert_eq!(batches.len(), 5);

        let mut batches = BTreeMap::from([
            ((0, 0, true), batch(32_768)),
            ((0, 1, true), batch(32_769)),
        ]);
        assert_eq!(pair_opaque_cells(&mut batches, allocation, (70_000, 6, 70_006), true), 0);
    }

    #[test]
    fn coarse_prop_lod_preserves_nonempty_fallbacks_and_never_increases_triangles() {
        for counts in [[0,0,0], [10,0,0], [10,5,0], [10,0,3], [10,5,3], [10,3,5]] {
            let original = minimum_lod(counts, false) as usize;
            let coarse = minimum_lod(counts, true) as usize;
            assert!(coarse >= original && counts[coarse] <= counts[original]);
            assert_eq!(counts[coarse] == 0, counts.iter().all(|count| *count == 0));
        }
        assert_eq!(minimum_lod([10,5,3], false), 1);
        assert_eq!(minimum_lod([10,5,3], true), 2);
        assert_eq!(minimum_lod([10,3,5], true), 1);
    }

    #[test]
    fn coarse_prop_lod_reduces_real_veldin_geometry_without_empty_classes() {
        if std::env::var_os("RC_EXTRACTED").is_none() {
            eprintln!("skipped: requires RC_EXTRACTED fixture data");
            return;
        }
        let root = crate::level_load::extracted_root();
        let index = crate::disc_source::level_file(&root, 0, "core_index.bin").unwrap();
        let data = crate::disc_source::level_file(&root, 0, "core_data.bin").unwrap();
        let data = rc_formats::wad::decompress(&data).unwrap();
        let core = rc_formats::level::parse_level_core(&index, data.len()).unwrap();
        let classes = tie::parse_level_ties(&core, &data).unwrap();
        let mut meshes = Assets::<Mesh>::default();
        let (mut original_total, mut coarse_total, mut reduced) = (0, 0, 0);
        for class in &classes {
            let mut untextured = 0;
            let parts = build_parts(class, &mut meshes, &mut untextured, None);
            let counts = std::array::from_fn(|lod| parts.iter().map(|part| part.triangles[lod]).sum());
            if counts.iter().all(|count| *count == 0) { continue; }
            let original = minimum_lod(counts, false) as usize;
            let coarse = minimum_lod(counts, true) as usize;
            assert!(counts[coarse] > 0 && counts[coarse] <= counts[original], "class {}", class.o_class);
            let original_resident: usize = counts[original..].iter().sum();
            let coarse_resident: usize = counts[coarse..].iter().sum();
            assert!(coarse_resident <= original_resident);
            original_total += original_resident;
            coarse_total += coarse_resident;
            reduced += usize::from(coarse_resident < original_resident);
        }
        assert!(reduced > 0 && coarse_total < original_total);
        println!("coarse prop fixture: {reduced} Veldin classes reduced, resident triangles {original_total} -> {coarse_total}; every selected class retains nonempty geometry");
    }
}
