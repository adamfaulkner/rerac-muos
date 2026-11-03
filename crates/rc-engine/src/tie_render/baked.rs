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

/// Existing medium/far fallback, optionally preferring the coarsest retail
/// mesh when it exists and has no more triangles. Gameplay/collision data and
/// the runtime culling/LOD record remain owned by their existing systems.
fn minimum_lod(triangles: [usize; 3], coarse: bool) -> u32 {
    let medium = if triangles[1] != 0 { 1 } else if triangles[2] != 0 { 2 } else { 0 };
    if coarse && triangles[2] != 0 && triangles[2] <= triangles[medium] { 2 }
    else { medium as u32 }
}

#[allow(clippy::too_many_arguments)]
pub(super) fn spawn(
    commands: &mut Commands, level: &LoadedLevel, parts: &HashMap<usize, Vec<Part>>,
    models: &[Mat4], meshes: &mut Assets<Mesh>, materials: &mut Assets<TieMaterial>,
    atlas: &crate::world_atlas::WorldAtlas, instances: &Handle<ShaderBuffer>,
    lods: &Handle<ShaderBuffer>, state: &mut crate::tie_lod::TieLodState,
    layer: Option<&bevy::camera::visibility::RenderLayers>, st: &mut Stats,
) {
    let mut batches: BTreeMap<(i32, i32), Batch> = BTreeMap::new();
    let spatial = std::env::var("RC_WORLD_SPATIAL").as_deref() == Ok("1");
    let coarse = std::env::var("RC_COARSE_WORLD_PROPS").as_deref() == Ok("1");
    let requested_fixed = std::env::var("RC_FIXED_BAKED_PROPS").as_deref() == Ok("1");
    let fixed = requested_fixed && level.ties.instances.len() <= crate::tie_lod::FIXED_LOD_BANK_CAPACITY;
    if fixed { state.enable_fixed_lod_bank(); }
    if requested_fixed && !fixed {
        println!("fixed baked props: {} instances exceed {} packed records; using morphing baked path",
            level.ties.instances.len(), crate::tie_lod::FIXED_LOD_BANK_CAPACITY);
    }
    for (ii, instance) in level.ties.instances.iter().enumerate() {
        let Some(class) = level.ties.class_of[ii] else { st.no_class += 1; continue };
        if instance.draw_distance == 0 { st.zero_distance += 1; continue; }
        st.placed += 1;
        let triangles = std::array::from_fn(|lod| parts[&class].iter().map(|part| part.triangles[lod]).sum());
        let minimum = minimum_lod(triangles, coarse);
        state.set_baked_min_lod(ii, minimum);
        let model = models[ii];
        let origin = model.w_axis;
        let cell = if spatial { ((origin.x / 64.0).floor() as i32, (origin.z / 64.0).floor() as i32) } else { (0, 0) };
        let batch = batches.entry(cell).or_default();
        batch.instances.push(ii);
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
            let mut remap = vec![u32::MAX; positions.len()];
            for triangle in indices.as_chunks::<3>().0 {
                let lod = (morph[triangle[0] as usize] >> 13) & 3;
                if lod < minimum { continue; }
                st.triangles[lod as usize] += 1;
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
    let passes = [GsPass::OpaqueTested { aref: gs_state::AREF_WORLD }, GsPass::ColorOnlyLowAlpha { aref: gs_state::AREF_WORLD }];
    let split_alpha = std::env::var("RC_WORLD_ALPHA_SPLIT").as_deref() == Ok("1");
    let material_handles: Vec<_> = passes.into_iter().take(if split_alpha { 2 } else { 1 }).map(|pass| materials.add(TieMaterial {
        texture: atlas.image.clone(), fog: crate::game_camera::fog_buffer(),
        params: TieParams { misc: Vec4::new(crate::game_camera::NEAR, 7.0, 0.0, 0.0) },
        instances: instances.clone(), lods: lods.clone(), fixed_lod_bank: state.fixed_lod_bank.clone(), pass,
    })).collect();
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
    let pair_edges = if spatial && crate::level_load::level_index() == 1 {
        KERWAN_PAIR_EDGES.iter().copied().filter(|&edge| eligible.get(edge) == Some(&true)).collect::<Vec<_>>()
    } else { Vec::new() };
    let mut entries = batches.into_iter().enumerate()
        .filter(|(_, (_, batch))| !batch.indices.is_empty()).peekable();
    let mut pair_count = 0;
    let mut nonempty_index = 0;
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
        st.vertices += batch.positions.len();
        st.meshes += 1;
        let source_indices = batch.indices.clone();
        let mut mesh = Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, batch.positions)
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, batch.uvs)
            .with_inserted_attribute(ATTRIBUTE_TIE_INFO, VertexAttributeValues::Uint32(batch.info))
            .with_inserted_attribute(ATTRIBUTE_TIE_TEXTURE, VertexAttributeValues::Uint32(batch.meta))
            .with_inserted_indices(Indices::U32(batch.indices));
        if fixed {
            mesh.insert_attribute(ATTRIBUTE_TIE_BAKED_FIXED, VertexAttributeValues::Uint32x2(batch.fixed_colors));
        } else {
            mesh.insert_attribute(ATTRIBUTE_TIE_MORPH, VertexAttributeValues::Uint32(batch.morph));
            mesh.insert_attribute(ATTRIBUTE_TIE_DELTA, batch.deltas);
            mesh.insert_attribute(ATTRIBUTE_TIE_BAKED, VertexAttributeValues::Uint32x4(batch.colors));
        }
        let mesh = meshes.add(mesh);
        let mut stream = Some(crate::world_indices::Source::new(&mesh, source_indices, batch.groups));
        let entities = material_handles.iter().map(|material| {
            let mut entity = commands.spawn((Mesh3d(mesh.clone()), MeshMaterial3d(material.clone()),
                NoFrustumCulling, WorldDrawOrder([WorldDrawOrder::TIE, index as u32, 0, 0, 0]),
                Name::new(name.clone())));
            if let Some(stream) = stream.take() { entity.insert(stream); }
            if let Some(layer) = layer { entity.insert(layer.clone()); }
            st.entities += 1;
            entity.id()
        }).collect();
        state.add_baked_batch(batch.instances, entities);
    }
    st.draw_batches = st.entities; st.images = 1; st.blended_materials = material_handles.len();
    println!("baked prop bounded pairs: {pair_count} pairs, largest original vertex/index/total bytes {}/{}/{}", limits.0, limits.1, limits.2);
    println!("handheld baked props alpha: low-alpha colour-only pass {split_alpha}; omitted pixels fail the retained depth-writing alpha test");
    println!("handheld baked props: {} spatial meshes, {} vertices, {} draws; retail medium/far geometry, baked static lighting, per-instance occlusion/LOD/fog retained; dynamic prop point lights omitted; prefer coarsest props {coarse}; fixed morph/color {fixed}", st.meshes, st.vertices, st.draw_batches);
}

#[cfg(test)]
mod tests {
    use super::*;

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
