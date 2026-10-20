//! Low-memory spatial batches of pretransformed, prelit static props.
//! Use retail medium/far geometry where available. Dynamic point-light relighting
//! of these props is omitted; actors and gameplay keep their existing paths.

use super::*;

#[derive(Default)]
struct Batch {
    positions: Vec<[f32; 3]>, deltas: Vec<[f32; 3]>, uvs: Vec<[f32; 2]>,
    info: Vec<u32>, morph: Vec<u32>, meta: Vec<u32>, colors: Vec<[u32; 4]>,
    indices: Vec<u32>, instances: Vec<usize>,
    groups: Vec<crate::world_indices::Group>,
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
                        batch.deltas.push(model.transform_vector3(Vec3::from(deltas[source])).to_array());
                        batch.uvs.push(uvs[source]); batch.info.push(info[source]);
                        batch.morph.push(morph[source]); batch.meta.push(meta[source]);
                        batch.colors.push([
                            u32::from_le_bytes(palette[(info[source] & 63) as usize]),
                            u32::from_le_bytes(palette[(morph[source] & 63) as usize]),
                            u32::from_le_bytes(palette[((morph[source] >> 6) & 63) as usize]),
                            ii as u32,
                        ]);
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
        instances: instances.clone(), lods: lods.clone(), pass,
    })).collect();
    st.meshes = 0; st.vertices = 0; st.entities = 0;
    for (index, (cell, batch)) in batches.into_iter().enumerate() {
        if batch.indices.is_empty() { continue; }
        st.vertices += batch.positions.len();
        st.meshes += 1;
        let source_indices = batch.indices.clone();
        let mesh = meshes.add(Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, batch.positions)
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, batch.uvs)
            .with_inserted_attribute(ATTRIBUTE_TIE_INFO, VertexAttributeValues::Uint32(batch.info))
            .with_inserted_attribute(ATTRIBUTE_TIE_MORPH, VertexAttributeValues::Uint32(batch.morph))
            .with_inserted_attribute(ATTRIBUTE_TIE_DELTA, batch.deltas)
            .with_inserted_attribute(ATTRIBUTE_TIE_TEXTURE, VertexAttributeValues::Uint32(batch.meta))
            .with_inserted_attribute(ATTRIBUTE_TIE_BAKED, VertexAttributeValues::Uint32x4(batch.colors))
            .with_inserted_indices(Indices::U32(batch.indices)));
        let mut stream = Some(crate::world_indices::Source::new(&mesh, source_indices, batch.groups));
        let entities = material_handles.iter().map(|material| {
            let mut entity = commands.spawn((Mesh3d(mesh.clone()), MeshMaterial3d(material.clone()),
                NoFrustumCulling, WorldDrawOrder([WorldDrawOrder::TIE, index as u32, 0, 0, 0]),
                Name::new(format!("baked tie cell {},{}", cell.0, cell.1))));
            if let Some(stream) = stream.take() { entity.insert(stream); }
            if let Some(layer) = layer { entity.insert(layer.clone()); }
            st.entities += 1;
            entity.id()
        }).collect();
        state.add_baked_batch(batch.instances, entities);
    }
    st.draw_batches = st.entities; st.images = 1; st.blended_materials = material_handles.len();
    println!("handheld baked props alpha: low-alpha colour-only pass {split_alpha}; omitted pixels fail the retained depth-writing alpha test");
    println!("handheld baked props: {} spatial meshes, {} vertices, {} draws; retail medium/far geometry, baked static lighting, per-instance occlusion/LOD/fog retained; dynamic prop point lights omitted; prefer coarsest props {coarse}", st.meshes, st.vertices, st.draw_batches);
}

#[cfg(test)]
mod tests {
    use super::*;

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
