//! Partial ECS storage accounting for `RC_RENDER_DIAG=1`.
//!
//! A component insertion can move every row to another table while the old
//! table retains capacity. Report that spare payload separately from live
//! component payload. These are layout/capacity counts, not allocator residency.

use bevy::prelude::*;

pub fn main_world(world: &mut World, mut updates: Local<u32>) {
    sample(world, "main", &mut updates);
}

pub fn render_world(world: &mut World, mut updates: Local<u32>) {
    sample(world, "render", &mut updates);
}

fn sample(world: &World, label: &str, updates: &mut u32) {
    *updates = updates.saturating_add(1);
    if ![1, 3, 16, 180].contains(updates) { return; }
    let mut seen = Vec::new();
    let (mut live, mut reserved, mut empty) = (0, 0, 0);
    let mut spare = Vec::new();
    for archetype in world.archetypes().iter() {
        let id = archetype.table_id();
        if seen.contains(&id) { continue; }
        seen.push(id);
        let table = &world.storages().tables[id];
        let rows = table.entity_count() as usize;
        let capacity = table.capacity();
        let stride: usize = archetype.table_components()
            .filter_map(|id| world.components().get_info(id))
            .map(|info| info.layout().size()).sum();
        let unused = capacity.saturating_sub(rows) * stride;
        live += rows * stride;
        reserved += capacity * stride;
        if rows == 0 { empty += unused; }
        if unused != 0 {
            spare.push((id, rows, capacity, unused));
        }
    }
    println!("ecs storage payload: {label} update {updates}, {} entities, {} tables, live bytes {live}, reserved bytes {reserved}, unused bytes {}, empty-table bytes {empty} (excludes ticks, headers, sparse sets, resources' heap data and allocator metadata/residency)",
        world.entity_count(), seen.len(), reserved - live);
    spare.sort_unstable_by_key(|row| std::cmp::Reverse(row.3));
    for (id, rows, capacity, bytes) in spare.into_iter().take(8) {
        println!("ecs unused row payload: {label} {id:?}, rows {rows}/{capacity}, bytes {bytes}");
    }
}
