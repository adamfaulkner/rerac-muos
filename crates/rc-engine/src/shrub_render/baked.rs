//! Spatial batches with static transforms and lighting baked into vertices.
//! Wind shear, per-instance distance/fade and fog remain dynamic.
use super::*;
use bevy::camera::primitives::Aabb;
use std::sync::Arc;

#[derive(Default)]
struct Batch {
    positions: Vec<[f32; 3]>, uvs: Vec<[f32; 2]>, info: Vec<u32>, meta: Vec<u32>,
    baked: Vec<[u32; 4]>, indices: Vec<u32>, culls: Vec<ShrubCull>, max_height: f32,
    groups: Vec<crate::world_indices::Group>,
}

#[derive(Component)]
pub(super) struct BatchCull { instances: Arc<[ShrubCull]>, variant: u8 }

pub(super) fn cull(
    cams: Query<&Transform, (With<Camera3d>, Without<crate::sky_render::SkyCamera>)>,
    mut batches: Query<(&BatchCull, &mut Visibility)>,
    gfx: Res<crate::graphics::GraphicsSettings>,
) {
    let Some(cam) = cams.iter().next() else { return };
    for (batch, mut visibility) in &mut batches {
        let show = batch.instances.iter().any(|instance| should_show(
            &ShrubCull { variant: batch.variant, ..*instance },
            cam.translation, *cam.forward(), gfx.detail.lod_scale()));
        visibility.set_if_neq(if show { Visibility::Inherited } else { Visibility::Hidden });
    }
}

#[allow(clippy::too_many_arguments)]
pub(super) fn spawn(
    commands: &mut Commands, level: &LoadedLevel, parts: &HashMap<usize, Vec<Part>>,
    models: &[Mat4], culls: &[ShrubCull], meshes: &mut Assets<Mesh>,
    materials: &mut Assets<ShrubMaterial>, atlas: &crate::world_atlas::WorldAtlas,
    instances: &Handle<ShaderBuffer>, sway: &mut ShrubSway,
    layer: Option<&bevy::camera::visibility::RenderLayers>, st: &mut Stats,
) {
    let shrubs = &level.shrubs;
    let mut batches: BTreeMap<(i32, i32), Batch> = BTreeMap::new();
    let spatial = std::env::var("RC_WORLD_SPATIAL").as_deref() == Ok("1");
    for (ii, instance) in shrubs.instances.iter().enumerate() {
        let Some(ci) = shrubs.class_of[ii] else { st.no_class += 1; continue };
        let class = &shrubs.classes[ci];
        let Some(class_parts) = parts.get(&ci) else { st.skipped_class += 1; continue; };
        if let Some(f) = billboard_f(class) {
            if f == 0.0 { st.billboard_only += 1; continue; }
            st.billboard_mesh += 1;
        }
        let mode = (class.class.header.mode_bits & 6) >> 1;
        if mode != 0 {
            st.sway += 1;
            let t = instance.matrix[3];
            sway.instances.push((ii as u32, mode, [t[0], t[1], t[2]]));
        }
        st.placed += 1;
        let model = models[ii];
        let origin = model.w_axis;
        let cell = if spatial { ((origin.x / 64.0).floor() as i32, (origin.z / 64.0).floor() as i32) } else { (0, 0) };
        let batch = batches.entry(cell).or_default();
        batch.culls.push(culls[ii]);
        let instance_start = batch.indices.len();
        for part in class_parts {
            let mesh = meshes.get(&part.mesh).unwrap();
            let Some(VertexAttributeValues::Float32x3(positions)) = mesh.attribute(Mesh::ATTRIBUTE_POSITION) else { unreachable!() };
            let Some(VertexAttributeValues::Float32x2(uvs)) = mesh.attribute(Mesh::ATTRIBUTE_UV_0) else { unreachable!() };
            let Some(VertexAttributeValues::Uint32(info)) = mesh.attribute(ATTRIBUTE_SHRUB_INFO) else { unreachable!() };
            let Some(VertexAttributeValues::Uint32(meta)) = mesh.attribute(ATTRIBUTE_SHRUB_TEXTURE) else { unreachable!() };
            let Some(Indices::U32(indices)) = mesh.indices() else { unreachable!() };
            let start = batch.positions.len() as u32;
            for (vertex, &position) in positions.iter().enumerate() {
                let offset = model.transform_vector3(Vec3::from(position));
                batch.positions.push((offset + origin.truncate()).to_array());
                batch.uvs.push(uvs[vertex]); batch.info.push(info[vertex]); batch.meta.push(meta[vertex]);
                batch.max_height = batch.max_height.max(offset.y.abs());
                batch.baked.push([u32::from_le_bytes(shrubs.palettes[ii][(info[vertex] as usize & 0xfff) % 24]),
                    ii as u32, offset.y.to_bits(), 0]);
            }
            batch.indices.extend(indices.iter().map(|index| start + index));
            st.triangles += part.triangles;
        }
        let sphere = instance_centre(&class.class, instance);
        batch.groups.push(crate::world_indices::Group { range: instance_start..batch.indices.len(),
            selection: crate::world_indices::Selection::Shrub { cull: culls[ii],
                sphere: bevy::camera::primitives::Sphere {
                    center: game_to_bevy([sphere[0], sphere[1], sphere[2]]).into(),
                    radius: sphere[3] + batch.max_height * 0.2 + CULL_MARGIN,
                } } });
    }
    // One distance/fade list permits both GS passes to share the compact index
    // stream. Use the fading list's lower alpha threshold for all foliage.
    let variant = 0u8;
    let aref = gs_state::AREF_SHRUB_FADING;
    let split_alpha = std::env::var("RC_WORLD_ALPHA_SPLIT").as_deref() == Ok("1");
    let material_handles: Vec<_> = [
        GsPass::OpaqueTested { aref }, GsPass::ColorOnlyLowAlpha { aref },
    ].into_iter().take(if split_alpha { 2 } else { 1 }).map(|pass| (variant, materials.add(ShrubMaterial {
        texture: atlas.image.clone(), fog: crate::game_camera::fog_buffer(),
        params: ShrubParams { misc: Vec4::new(variant as f32, 7.0, crate::game_camera::NEAR, 0.0) },
        instances: instances.clone(), sway: sway.buffer.clone(), pass,
    }))).collect();
    st.meshes = 0; st.entities = 0;
    for (index, (cell, batch)) in batches.into_iter().enumerate() {
        if batch.indices.is_empty() { continue; }
        let mut min = Vec3::splat(f32::INFINITY);
        let mut max = Vec3::splat(f32::NEG_INFINITY);
        for &position in &batch.positions { min = min.min(Vec3::from(position)); max = max.max(Vec3::from(position)); }
        // Retail sway is around 0.1 of transformed height. Keep twice that
        // displacement plus the CPU culling margin inside the chunk's bounds.
        let margin = Vec3::new(batch.max_height * 0.2 + CULL_MARGIN, CULL_MARGIN, batch.max_height * 0.2 + CULL_MARGIN);
        let bounds = Aabb::from_min_max(min - margin, max + margin);
        let culls: Arc<[ShrubCull]> = batch.culls.into();
        let source_indices = batch.indices.clone();
        let mesh = meshes.add(Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, batch.positions)
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, batch.uvs)
            .with_inserted_attribute(ATTRIBUTE_SHRUB_INFO, VertexAttributeValues::Uint32(batch.info))
            .with_inserted_attribute(ATTRIBUTE_SHRUB_TEXTURE, VertexAttributeValues::Uint32(batch.meta))
            .with_inserted_attribute(ATTRIBUTE_SHRUB_BAKED, VertexAttributeValues::Uint32x4(batch.baked))
            .with_inserted_indices(Indices::U32(batch.indices)));
        let mut stream = Some(crate::world_indices::Source::new(&mesh, source_indices, batch.groups));
        st.meshes += 1;
        for (variant, material) in &material_handles {
            let mut entity = commands.spawn((Mesh3d(mesh.clone()), MeshMaterial3d(material.clone()), bounds,
                BatchCull { instances: culls.clone(), variant: *variant }, Visibility::Hidden,
                WorldDrawOrder([WorldDrawOrder::SHRUB, *variant as u32, index as u32, 0, 0]),
                Name::new(format!("baked shrub cell {},{} list {variant}", cell.0, cell.1))));
            if let Some(stream) = stream.take() { entity.insert(stream); }
            if let Some(layer) = layer { entity.insert(layer.clone()); }
            st.entities += 1;
            if *variant == 2 { st.fade_twins += 1; }
        }
    }
    st.images = 1; st.blended_materials = material_handles.len(); st.draw_batches = st.entities;
    println!("handheld baked shrubs alpha: low-alpha colour-only pass {split_alpha}; retained alpha threshold {aref}");
    println!("handheld baked shrubs: {} spatial meshes, {} draws; baked transforms/static colors, per-instance wind/fade/fog retained; dynamic shrub point lights omitted", st.meshes, st.draw_batches);
}
