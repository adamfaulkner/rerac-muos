//! Exact GPU words and same-allocation updates, independently of scene rasterization.

use super::*;
use std::{sync::{mpsc, Arc}, time::Duration};
use bevy::ecs::system::SystemState;
use bevy::render::renderer::WgpuWrapper;

#[test]
#[ignore = "requires actual native GLES 3.1+; run as a focused xtask test"]
fn mesh_vertex_reuse_preserves_updates_and_index_changes() {
    use bevy::mesh::{Indices, MeshVertexBufferLayouts, PrimitiveTopology};
    use bevy::render::mesh::{allocator::{allocate_and_free_meshes, ElementClass, MeshAllocationKey, MeshAllocator, MeshAllocatorSettings}, RenderMesh};
    use bevy::render::render_asset::ExtractedAssets;
    use bevy::render::renderer::RenderAdapter;

    let mut descriptor = wgpu::InstanceDescriptor::new_without_display_handle();
    descriptor.backends = wgpu::Backends::GL;
    descriptor.backend_options.gl.gles_minor_version = wgpu::Gles3MinorVersion::Version1;
    let instance = wgpu::Instance::new(descriptor);
    let adapter = bevy::tasks::block_on(instance.request_adapter(&Default::default())).unwrap();
    assert!(crate::render_compat::is_native_gles(&adapter.get_info().driver_info));
    let (device, queue) = bevy::tasks::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
        required_limits: adapter.limits(), ..Default::default()
    })).unwrap();
    let mut world = World::new();
    world.insert_resource(RenderAdapter(Arc::new(WgpuWrapper::new(adapter))));
    world.insert_resource(RenderDevice::from(device.clone()));
    world.insert_resource(RenderQueue(Arc::new(WgpuWrapper::new(queue.clone()))));
    let mut settings = MeshAllocatorSettings::default();
    settings.large_threshold = 0; // match the handheld's dedicated allocations
    world.insert_resource(settings);
    world.init_resource::<MeshVertexBufferLayouts>();
    world.init_resource::<MeshAllocator>();
    world.init_resource::<ExtractedAssets<RenderMesh>>();

    let shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
        label: Some("mesh reuse test"),
        source: wgpu::ShaderSource::Wgsl(r#"
            @vertex fn vs(@location(0) p: vec3<f32>) -> @builtin(position) vec4<f32> { return vec4(p, 1.0); }
            @fragment fn fs() -> @location(0) vec4<f32> { return vec4(1.0, 0.0, 0.0, 1.0); }
        "#.into()),
    });
    let pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
        label: Some("mesh reuse test"), layout: None,
        vertex: wgpu::VertexState { module: &shader, entry_point: Some("vs"), compilation_options: Default::default(),
            buffers: &[wgpu::VertexBufferLayout { array_stride: 12, step_mode: wgpu::VertexStepMode::Vertex,
                attributes: &[wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 0, shader_location: 0 }] }] },
        fragment: Some(wgpu::FragmentState { module: &shader, entry_point: Some("fs"), compilation_options: Default::default(),
            targets: &[Some(wgpu::ColorTargetState { format: wgpu::TextureFormat::Rgba8Unorm, blend: None, write_mask: wgpu::ColorWrites::ALL })] }),
        primitive: Default::default(), depth_stencil: None, multisample: Default::default(), multiview_mask: None, cache: None,
    });
    let target = device.create_texture(&wgpu::TextureDescriptor { label: None,
        size: wgpu::Extent3d { width: 1, height: 1, depth_or_array_layers: 1 }, mip_level_count: 1, sample_count: 1,
        dimension: wgpu::TextureDimension::D2, format: wgpu::TextureFormat::Rgba8Unorm,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC, view_formats: &[] });
    let view = target.create_view(&Default::default());
    let readback = device.create_buffer(&wgpu::BufferDescriptor { label: None, size: 256,
        usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ, mapped_at_creation: false });
    let mut assets = Assets::<Mesh>::default();
    let handle = assets.add(Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::default()));
    let id = handle.id();
    let previous = std::env::var_os("RC_MESH_REUSE_VERTEX");
    let previous_index = std::env::var_os("RC_MESH_REUSE_INDEX");
    std::env::set_var("RC_MESH_REUSE_VERTEX", "1");
    std::env::set_var("RC_MESH_REUSE_INDEX", "1");
    let allocator_system = world.register_system(allocate_and_free_meshes);
    let mut original_buffer = None;
    let mut previous_index_buffer = None;
    for (frame, (move_first, outside_indices, expected_red)) in
        [(false, false, true), (false, false, false), (false, false, true), (true, false, false), (false, true, false), (false, false, true)].into_iter().enumerate()
    {
        let shift = if move_first { 4.0 } else { 0.0 };
        let vertices = vec![[-1.0 + shift, -1.0, 0.0], [1.0 + shift, -1.0, 0.0], [shift, 1.0, 0.0],
                            [3.0, 3.0, 0.0], [4.0, 3.0, 0.0], [3.0, 4.0, 0.0]];
        let mut mesh = Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::default());
        mesh.insert_attribute(Mesh::ATTRIBUTE_POSITION, vertices);
        mesh.insert_indices(Indices::U32(if outside_indices { vec![3, 4, 5] } else { vec![0, 1, 2] }));
        let mut extracted = ExtractedAssets::<RenderMesh>::default();
        extracted.added.insert(id);
        if frame != 0 { extracted.modified.insert(id); }
        extracted.extracted.push((id, mesh));
        world.insert_resource(extracted);
        world.run_system(allocator_system).unwrap();
        let allocator = world.resource::<MeshAllocator>();
        let vertex = allocator.mesh_vertex_slice(&id).unwrap();
        let index = allocator.mesh_index_slice(&id).unwrap();
        let buffer_id = vertex.buffer.id();
        let index_id = index.buffer.id();
        if let Some(previous) = previous_index_buffer {
            if frame == 1 || frame == 3 { assert_eq!(index_id, previous, "unchanged indices were replaced"); }
            else { assert_ne!(index_id, previous, "changed indices reused their old buffer"); }
        }
        previous_index_buffer = Some(index_id);
        if let Some(original) = original_buffer { assert_eq!(buffer_id, original, "vertex buffer changed at frame {frame}"); }
        else { original_buffer = Some(buffer_id); }
        let mut encoder = device.create_command_encoder(&Default::default());
        {
            let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor { label: None,
                color_attachments: &[Some(wgpu::RenderPassColorAttachment { view: &view, depth_slice: None, resolve_target: None,
                    ops: wgpu::Operations { load: wgpu::LoadOp::Clear(wgpu::Color::BLACK), store: wgpu::StoreOp::Store } })],
                ..Default::default() });
            pass.set_pipeline(&pipeline);
            let vertex_buffer: &wgpu::Buffer = vertex.buffer;
            let index_buffer: &wgpu::Buffer = index.buffer;
            pass.set_vertex_buffer(0, vertex_buffer.slice(u64::from(vertex.range.start) * 12..));
            pass.set_index_buffer(index_buffer.slice(u64::from(index.range.start) * 4..), wgpu::IndexFormat::Uint32);
            pass.draw_indexed(0..3, 0, 0..1);
        }
        encoder.copy_texture_to_buffer(target.as_image_copy(), wgpu::TexelCopyBufferInfo {
            buffer: &readback, layout: wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(256), rows_per_image: None },
        }, wgpu::Extent3d { width: 1, height: 1, depth_or_array_layers: 1 });
        let submission = queue.submit([encoder.finish()]);
        let (send, receive) = mpsc::channel();
        readback.slice(..).map_async(wgpu::MapMode::Read, move |result| send.send(result).unwrap());
        device.poll(wgpu::PollType::Wait { submission_index: Some(submission), timeout: Some(Duration::from_secs(10)) }).unwrap();
        receive.recv_timeout(Duration::from_secs(10)).unwrap().unwrap();
        let bytes = readback.slice(..).get_mapped_range();
        assert_eq!(bytes[0] > 200, expected_red, "frame {frame}, pixel {:?}", &bytes[..4]);
        drop(bytes);
        readback.unmap();
        if frame == 0 {
            // The visibility system can compact indices in the same buffer. An
            // unchanged mesh must preserve these GPU contents rather than
            // replacing them with the original source data.
            let allocator = world.resource::<MeshAllocator>();
            let compacted = allocator.mesh_index_slice(&id).unwrap();
            queue.write_buffer(compacted.buffer, 0, bytemuck::cast_slice(&[3u32, 4, 5]));
        }
        if frame == 1 {
            // Simulate another system replacing the index allocation with a
            // smaller compacted buffer while source mesh indices stay the same.
            let render_device = world.resource::<RenderDevice>().clone();
            let render_queue = world.resource::<RenderQueue>().clone();
            let mut allocator = world.resource_mut::<MeshAllocator>();
            let key = MeshAllocationKey::new(id, ElementClass::Index);
            let layout = *allocator.slabs[&allocator.key_to_slab[&key]].element_layout();
            let mut stage = allocator.stage_allocation();
            stage.allocate_large(&key, layout);
            stage.commit(&render_device, &render_queue);
            allocator.copy_element_data(&key, 4, |mut target| target.copy_from_slice(&3u32.to_le_bytes()),
                &render_device, &render_queue);
            previous_index_buffer = Some(allocator.mesh_index_slice(&id).unwrap().buffer.id());
        }
    }
    // Resizing must fall back to a new allocation, and a subsequent empty
    // mesh must release it instead of preserving stale vertices.
    let mut resized = Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::default());
    resized.insert_attribute(Mesh::ATTRIBUTE_POSITION, vec![[0.0f32; 3]; 7]);
    let mut extracted = ExtractedAssets::<RenderMesh>::default();
    extracted.added.insert(id);
    extracted.modified.insert(id);
    extracted.extracted.push((id, resized));
    world.insert_resource(extracted);
    world.run_system(allocator_system).unwrap();
    let allocator = world.resource::<MeshAllocator>();
    let resized = allocator.mesh_vertex_slice(&id).unwrap();
    assert_ne!(Some(resized.buffer.id()), original_buffer, "resize reused an undersized buffer");
    assert_eq!(resized.range.end - resized.range.start, 7);
    let mut empty = Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::default());
    empty.insert_attribute(Mesh::ATTRIBUTE_POSITION, Vec::<[f32; 3]>::new());
    let mut extracted = ExtractedAssets::<RenderMesh>::default();
    extracted.added.insert(id);
    extracted.modified.insert(id);
    extracted.extracted.push((id, empty));
    world.insert_resource(extracted);
    world.run_system(allocator_system).unwrap();
    assert!(world.resource::<MeshAllocator>().mesh_vertex_slice(&id).is_none(), "empty mesh retained stale vertices");
    match previous { Some(value) => std::env::set_var("RC_MESH_REUSE_VERTEX", value), None => std::env::remove_var("RC_MESH_REUSE_VERTEX") }
    match previous_index { Some(value) => std::env::set_var("RC_MESH_REUSE_INDEX", value), None => std::env::remove_var("RC_MESH_REUSE_INDEX") }
}

#[test]
#[ignore = "requires actual native GLES 3.1+; cargo xtask test-handheld vertex-data-gpu"]
fn retained_hud_float_target_preserves_updates_and_clears_exactly() {
    let mut descriptor = wgpu::InstanceDescriptor::new_without_display_handle();
    descriptor.backends = wgpu::Backends::GL;
    descriptor.backend_options.gl.gles_minor_version = wgpu::Gles3MinorVersion::Version1;
    let instance = wgpu::Instance::new(descriptor);
    let adapter = bevy::tasks::block_on(instance.request_adapter(&Default::default())).unwrap();
    assert!(crate::render_compat::is_native_gles(&adapter.get_info().driver_info));
    let mut limits = adapter.limits();
    limits.max_storage_buffers_per_shader_stage = 0;
    limits.max_dynamic_storage_buffers_per_pipeline_layout = 0;
    let (device, queue) = bevy::tasks::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
        required_limits: limits, ..Default::default()
    })).unwrap();
    let target = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("retained HUD target readback"), size: wgpu::Extent3d { width: 1, height: 1, depth_or_array_layers: 1 },
        mip_level_count: 1, sample_count: 1, dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Rgba16Float,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC, view_formats: &[],
    });
    let view = target.create_view(&Default::default());
    let buffer = device.create_buffer(&wgpu::BufferDescriptor { label: None, size: 256,
        usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ, mapped_at_creation: false });
    let red = [0, 60, 0, 0, 0, 0, 0, 60];
    let blue = [0, 0, 0, 0, 0, 60, 0, 60];
    let mut decision = crate::hud_render::retained::Decision::default();
    let steps = [
        (false, true, wgpu::Color::RED, red),
        (true, false, wgpu::Color::RED, red),
        (true, false, wgpu::Color::BLUE, red),
        (true, true, wgpu::Color::BLUE, blue),
        (true, false, wgpu::Color::RED, blue),
        (false, false, wgpu::Color::BLUE, blue),
        (true, false, wgpu::Color::TRANSPARENT, [0; 8]),
        (true, false, wgpu::Color::RED, [0; 8]),
    ];
    for (frame, (ready, changed, color, expected)) in steps.into_iter().enumerate() {
        let mut encoder = device.create_command_encoder(&Default::default());
        if decision.render(None, ready, changed) {
            let attachments = [Some(wgpu::RenderPassColorAttachment { view: &view, depth_slice: None, resolve_target: None,
                ops: wgpu::Operations { load: wgpu::LoadOp::Clear(color), store: wgpu::StoreOp::Store } })];
            let _pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor { color_attachments: &attachments, ..Default::default() });
        }
        encoder.copy_texture_to_buffer(target.as_image_copy(), wgpu::TexelCopyBufferInfo { buffer: &buffer,
            layout: wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(256), rows_per_image: Some(1) } }, target.size());
        let submission = queue.submit([encoder.finish()]);
        let (send, receive) = mpsc::channel();
        buffer.slice(..).map_async(wgpu::MapMode::Read, move |result| send.send(result).unwrap());
        device.poll(wgpu::PollType::Wait { submission_index: Some(submission), timeout: Some(Duration::from_secs(10)) }).unwrap();
        receive.recv_timeout(Duration::from_secs(10)).unwrap().unwrap();
        assert_eq!(&buffer.slice(..).get_mapped_range()[..8], expected, "retained HUD frame {frame}");
        buffer.unmap();
    }
    println!("retained HUD GPU: exact RGBA16Float preserve/update/clear across skipped renders and pipeline retry passed");
}

#[test]
#[ignore = "requires actual native GLES 3.1+; cargo xtask test-handheld vertex-data-gpu"]
fn integer_vertex_words_and_dynamic_updates_are_exact() { check_integer_updates(0); }

#[test]
#[ignore = "requires actual native GLES 3.1+; run as a focused xtask test"]
fn rotating_palette_slots_preserve_exact_gpu_words() { check_integer_updates(3); }

fn check_integer_updates(texture_slots: u8) {
    let mut descriptor = wgpu::InstanceDescriptor::new_without_display_handle();
    descriptor.backends = wgpu::Backends::GL;
    descriptor.backend_options.gl.gles_minor_version = wgpu::Gles3MinorVersion::Version1;
    let instance = wgpu::Instance::new(descriptor);
    let adapter = bevy::tasks::block_on(instance.request_adapter(&Default::default())).unwrap();
    let info = adapter.get_info();
    assert_eq!(info.backend, wgpu::Backend::Gl);
    assert!(crate::render_compat::is_native_gles(&info.driver_info), "{info:?}");
    println!("integer vertex readback adapter: {info:?}");
    let mut limits = adapter.limits();
    limits.max_storage_buffers_per_shader_stage = 0;
    limits.max_dynamic_storage_buffers_per_pipeline_layout = 0;
    limits.max_storage_textures_per_shader_stage = 0;
    let (device, queue) = bevy::tasks::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
        required_limits: limits, ..Default::default()
    })).unwrap();
    let mut world = World::new();
    world.insert_resource(RenderDevice::from(device.clone()));
    world.insert_resource(RenderQueue(Arc::new(WgpuWrapper::new(queue.clone()))));
    let mut params = SystemState::<<GpuVertexData as RenderAsset>::Param>::new(&mut world);
    let normal_words: Vec<_> = (0..512).map(|index| (index as f32 / 64.0 - 2.0).to_bits()).collect();
    let normal_bytes: Vec<_> = normal_words.iter().flat_map(|word| word.to_le_bytes()).collect();
    let normals = GpuVertexData::prepare_asset(crate::render_data::actor_normals(&normal_bytes),
        Handle::<ShaderBuffer>::default().id(), &mut params.get_mut(&mut world).unwrap(), None).unwrap();
    let GpuVertexData::Uniform { buffer: normal_buffer, byte_len: 2048 } = &normals else { panic!("Expected packed normal uniform") };


    let helpers = include_str!("../../assets/shaders/vertex_data.wgsl").lines()
        .filter(|line| !line.starts_with('#')).collect::<Vec<_>>().join("\n");
    let actor_helpers = include_str!("../../assets/shaders/actor_data.wgsl").lines()
        .filter(|line| !line.starts_with('#')).collect::<Vec<_>>().join("\n")
        .replace("#{MATERIAL_BIND_GROUP}", "0");
    let source = format!(r#"{helpers}
        {actor_helpers}
        @group(0) @binding(0) var words: texture_2d<u32>;
        struct FrameConstants {{ color: vec4<f32>, params: vec4<f32>, tex_mode: vec4<f32>, }}
        @group(0) @binding(1) var<uniform> constants: FrameConstants;
        struct Output {{ @builtin(position) position: vec4<f32>, @location(0) @interpolate(flat) bytes: vec4<u32>, }}
        @vertex fn vertex(@builtin(vertex_index) vertex: u32, @builtin(instance_index) index: u32) -> Output {{
            let corners = array<vec2<f32>, 6>(vec2(0.,0.),vec2(1.,0.),vec2(0.,1.),vec2(0.,1.),vec2(1.,0.),vec2(1.,1.));
            let corner = corners[vertex];
            let word = index + select(0u, 16u, index >= 4096u);
            var value = data_vec4u(words, word & ~3u)[word % 4u];
            if word < 16u {{ value = bitcast<u32>(data_mat4f(words, 0u)[word / 4u][word % 4u]); }}
            else if word < 32u {{ value = bitcast<u32>(data_f32(words, word)); }}
            else {{
                // Seven is coprime with the four-word texel size: exercise
                // every alignment, including reads crossing texels/rows.
                switch index % 11u {{
                    case 0u: {{ value = data_u32(words, word); }}
                    case 1u: {{ value = data_vec2u(words, word - 1u).y; }}
                    case 2u: {{ value = bitcast<u32>(data_vec2f(words, word - 1u).y); }}
                    case 3u: {{ value = bitcast<u32>(data_vec3f(words, word - 2u).z); }}
                    case 4u: {{ value = data_vec4u(words, word - 3u).w; }}
                    case 5u: {{ value = data_vec4u(words, word & ~3u)[word % 4u]; }}
                    case 6u: {{
                        let column = (index / 7u) % 4u;
                        let row = (index / 28u) % 4u;
                        value = bitcast<u32>(data_mat4f(words, word - column * 4u - row)[column][row]);
                    }}
                    case 7u: {{ value = data_record_vec4u(words, word & ~3u)[word % 4u]; }}
                    case 8u: {{ value = bitcast<u32>(data_record_vec4f(words, word & ~3u)[word % 4u]); }}
                    case 9u: {{ value = bitcast<u32>(data_record_mat4f(words, word & ~15u)[(word % 16u) / 4u][word % 4u]); }}
                    default: {{ value = data_record_vec4u(words, word - 3u).w; }}
                }}
            }}
            let count = u32(constants.color.w);
            if data_words(words) != count || data_u32(words, count) != 0u {{ value ^= 0xffffffffu; }}
            if data_u32(words, 0xffffffffu) != 0u
                || any(data_vec2u(words, 0xffffffffu) != vec2<u32>(0u))
                || any(bitcast<vec3<u32>>(data_vec3f(words, 0xffffffffu)) != vec3<u32>(0u))
                || any(data_vec4u(words, 0xffffffffu) != vec4<u32>(0u))
                || any(data_record_vec4u(words, 0xffffffffu) != vec4<u32>(0u))
                || any(bitcast<vec4<u32>>(data_mat4f(words, 0xffffffffu)[0]) != vec4<u32>(0u)) {{ value ^= 0xffffffffu; }}
            if any(data_record_vec4u(words, (count + 3u) & ~3u) != vec4<u32>(0u))
                || any(data_record_vec4u(words, 0xfffffffcu) != vec4<u32>(0u))
                || any(bitcast<vec4<u32>>(data_record_mat4f(words, 0xfffffffcu)[0]) != vec4<u32>(0u)) {{ value ^= 0xffffffffu; }}
            let tail = data_u32(words, count - 1u);
            if any(data_vec2u(words, count - 1u) != vec2<u32>(tail, 0u))
                || any(data_vec4u(words, count - 1u) != vec4<u32>(tail, 0u, 0u, 0u))
                || any(bitcast<vec3<u32>>(data_vec3f(words, count - 1u)) != vec3<u32>(tail, 0u, 0u))
                || any(bitcast<vec4<u32>>(data_mat4f(words, count - 1u)[3]) != vec4<u32>(0u)) {{ value ^= 0xffffffffu; }}
            if any(actor_normal(256u) != vec2<f32>(0.0))
                || any(actor_normal(0xffffffffu) != vec2<f32>(0.0)) {{ value ^= 0xffffffffu; }}
            var out: Output;
            value ^= bitcast<u32>(constants.color[index & 3u])
                ^ bitcast<u32>(constants.params[index & 3u])
                ^ bitcast<u32>(constants.tex_mode[index & 3u])
                ^ bitcast<u32>(actor_normal(index % 256u)[(index / 256u) % 2u]);
            out.position = vec4((f32(index % 128u) + corner.x) / 64. - 1., 1. - (f32(index / 128u) + corner.y) / 32., 0., 1.);
            out.bytes = vec4(value, value >> 8u, value >> 16u, value >> 24u) & vec4(255u);
            return out;
        }}
        @fragment fn fragment(input: Output) -> @location(0) vec4<u32> {{ return input.bytes; }}
        @fragment fn fragment_normalized(input: Output) -> @location(0) vec4<f32> {{ return vec4<f32>(input.bytes) / 255.; }}
    "#);
    let shader = device.create_shader_module(wgpu::ShaderModuleDescriptor { label: Some("exact integer vertex reads"), source: wgpu::ShaderSource::Wgsl(source.into()) });
    let layout = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor { label: None, entries: &[wgpu::BindGroupLayoutEntry {
        binding: 0, visibility: wgpu::ShaderStages::VERTEX, count: None,
        ty: wgpu::BindingType::Texture { sample_type: wgpu::TextureSampleType::Uint, view_dimension: wgpu::TextureViewDimension::D2, multisampled: false },
    }, uniform_layout_entry(1, ShaderStages::VERTEX), uniform_layout_entry(5, ShaderStages::VERTEX)] });
    let pipeline_layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor { label: None, bind_group_layouts: &[Some(&layout)], immediate_size: 0 });
    for (samples, defer_first_resolve) in [(1, false), (4, false), (4, true)] {
    let format = if samples == 1 { wgpu::TextureFormat::Rgba8Uint } else { wgpu::TextureFormat::Rgba8Unorm };
    let pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
        label: Some("exact vertex texture readback"), layout: Some(&pipeline_layout),
        vertex: wgpu::VertexState { module: &shader, entry_point: Some("vertex"), compilation_options: Default::default(), buffers: &[] },
        fragment: Some(wgpu::FragmentState { module: &shader, entry_point: Some(if samples == 1 { "fragment" } else { "fragment_normalized" }), compilation_options: Default::default(), targets: &[Some(wgpu::ColorTargetState { format, blend: None, write_mask: wgpu::ColorWrites::ALL })] }),
        primitive: Default::default(), depth_stencil: None, multisample: wgpu::MultisampleState { count: samples, ..Default::default() }, multiview_mask: None, cache: None,
    });
    // Keep the render target modest on handhelds while retaining 8,192
    // independent words and a source texture spanning multiple 2,048-wide rows.
    let extent = wgpu::Extent3d { width: 128, height: 64, depth_or_array_layers: 1 };
    let target = device.create_texture(&wgpu::TextureDescriptor { label: None, size: extent, mip_level_count: 1, sample_count: 1, dimension: wgpu::TextureDimension::D2, format, usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC, view_formats: &[] });
    let target_view = target.create_view(&Default::default());
    let multisampled = (samples > 1).then(|| device.create_texture(&wgpu::TextureDescriptor { label: Some("exact multisample resolve source"), size: extent, mip_level_count: 1, sample_count: samples, dimension: wgpu::TextureDimension::D2, format, usage: wgpu::TextureUsages::RENDER_ATTACHMENT, view_formats: &[] }));
    let multisampled_view = multisampled.as_ref().map(|texture| texture.create_view(&Default::default()));
    let readback = device.create_buffer(&wgpu::BufferDescriptor { label: None, size: 8192 * 4, usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ, mapped_at_creation: false });
    let mut previous: Option<GpuVertexData> = None;
    let mut previous_uniform: Option<GpuVertexData> = None;
    let sparse_before = SPARSE_REGIONS.load(Ordering::Relaxed);
    for (update, count) in [(0u32, 8208u32), (1, 8191), (2, 37),
        (3, 8208), (4, 8208), (5, 8208), (6, 8208), (7, 8192), (8, 8208), (9, 8208), (10, 8208), (11, 8208)] {
        let pattern = if update >= 3 { 3 } else { update };
        let mut values: Vec<_> = (0..count).map(|index| {
            if index < 32 { (index as f32 * 0.25 - 1.875 + pattern as f32).to_bits() }
            else { index.wrapping_mul(0x9e37_79b9).rotate_left(7) ^ pattern.wrapping_mul(0xa5a5_1234) }
        }).collect();
        // Point-light nibble lists travel in float-typed legacy records.
        // Check their subnormal bit patterns and signed zero without arithmetic.
        values[16..20].copy_from_slice(&[0x0000_ffff ^ pattern, 1 ^ pattern, 0x8000_0000, 0x8000_1234 ^ pattern]);
        if update == 4 || update == 9 { for at in [0, 8188, 8191, 8207] { values[at] ^= 0x8000_1234; } }
        let mut bytes: Vec<_> = values.iter().flat_map(|word| word.to_le_bytes()).collect();
        if update == 2 { bytes.extend_from_slice(&[0xa5, 0x5a, 0xcc]); }
        let usage = if update == 0 { RenderAssetUsages::RENDER_WORLD } else { RenderAssetUsages::default() };
        let mut asset = ShaderBuffer::new(&bytes, usage);
        asset.enable_sparse_texture_updates();
        asset.set_texture_slots(texture_slots);
        // Match Bevy's actual extraction dispatch: move render-only data,
        // clone assets retained by both the main and render worlds.
        let extracted = if usage == RenderAssetUsages::RENDER_WORLD {
            let extracted = GpuVertexData::take_gpu_data(&mut asset, previous.as_ref()).unwrap();
            assert!(asset.data.is_none(), "render-only uploads still move out");
            extracted
        } else {
            let extracted = asset.clone();
            assert_eq!(asset.source_bytes(), Some(bytes.as_slice()));
            // Main-world changes after extraction must not alter this frame's
            // frozen upload, even when byte allocations are being recycled.
            let mut changed = bytes.clone();
            changed[0] ^= 0xff;
            asset.set_streamed_bytes(&changed);
            assert_eq!(extracted.source_bytes(), Some(bytes.as_slice()));
            extracted
        };
        let prepared = GpuVertexData::prepare_asset(extracted, Handle::<ShaderBuffer>::default().id(), &mut params.get_mut(&mut world).unwrap(), previous.as_ref()).unwrap();
        let handle = Handle::<ShaderBuffer>::default();
        let mut render_assets = RenderAssets::<GpuVertexData>::default();
        render_assets.insert(handle.id(), prepared);
        let prepared = render_assets.get(handle.id()).unwrap();
        let GpuVertexData::Texture { texture, view, extent, .. } = prepared else { panic!("Expected texture") };
        let mut bindings = UnpreparedBindGroup { bindings: BindingResources(Vec::new()) };
        append_binding(&mut bindings, 0, &handle, &render_assets).unwrap();
        let OwnedBindingResource::TextureView(_, bound_view) = &bindings.bindings.0[0].1 else { panic!("texture binding") };
        assert_eq!(bound_view.id(), view.id(), "material helper must bind the selected slot");
        if let GpuVertexData::Texture { slots, cursor, .. } = &prepared {
            assert!(slots.len() <= usize::from(texture_slots.max(1)));
            if texture_slots > 1 && bytes.len().is_multiple_of(16) {
                assert_eq!(slots[*cursor].texture.id(), texture.id());
                assert_eq!(slots[*cursor].snapshot.as_ref().map(|s| s.0.as_slice()), Some(bytes.as_slice()));
            } else { assert!(slots.is_empty(), "ordinary updates must not allocate a slot vector"); }
        }
        assert_eq!(extent.width, if count == 37 { 16 } else { 2048 });
        assert_eq!(extent.height, if count == 37 { 1 } else { 2 });
        if let Some(GpuVertexData::Texture { texture: old, extent: old_extent, .. }) = &previous {
            if old_extent == extent && (texture_slots <= 1 || !bytes.len().is_multiple_of(16)) {
                assert_eq!(texture.id(), old.id(), "same-size updates must reuse the GPU allocation");
            } else if old_extent == extent {
                assert_ne!(texture.id(), old.id(), "rotating updates must bind a different slot at update {update}");
            } else {
                assert_ne!(texture.id(), old.id(), "resizing must replace the GPU allocation");
            }
        }
        // Same shared 3-vec4 layout as fog/filter constants. Check changed
        // contents, allocation reuse and resize independently of scene pixels.
        let mut constants: Vec<u32> = (0..if update == 2 { 16 } else { 12 })
            .map(|i| (i as f32 * 0.25 - 1.5 + update as f32).to_bits()).collect();
        // Independent logical word count, including the same-allocation
        // shrink: stale old payload beyond this count must read as zero.
        constants[3] = (count as f32).to_bits();
        let constant_bytes: Vec<_> = constants.iter().flat_map(|word| word.to_le_bytes()).collect();
        let mut uniform_source = ShaderBuffer::new(&constant_bytes, RenderAssetUsages::default());
        uniform_source.buffer_description.usage = BufferUsages::UNIFORM | BufferUsages::COPY_DST;
        let uniform = GpuVertexData::prepare_asset(uniform_source, Handle::<ShaderBuffer>::default().id(), &mut params.get_mut(&mut world).unwrap(), previous_uniform.as_ref()).unwrap();
        let GpuVertexData::Uniform { buffer, byte_len } = &uniform else { panic!("Expected uniform") };
        assert_eq!(*byte_len, constant_bytes.len());
        if let Some(GpuVertexData::Uniform { buffer: old, byte_len: old_len }) = &previous_uniform {
            assert_eq!(buffer.id() == old.id(), byte_len == old_len, "uniform allocation reuse must follow its byte length");
        }
        let group = device.create_bind_group(&wgpu::BindGroupDescriptor { label: None, layout: &layout, entries: &[
            wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::TextureView(bound_view) },
            wgpu::BindGroupEntry { binding: 1, resource: buffer.as_entire_binding() },
            wgpu::BindGroupEntry { binding: 5, resource: normal_buffer.as_entire_binding() },
        ] });
        let mut first_encoder = device.create_command_encoder(&Default::default());
        let mut encoder = device.create_command_encoder(&Default::default());
        for initial in [true, false] {
            // Reuse an attachment set in a second pass, preserving the half
            // not drawn again across a real command-buffer state reset.
            // This also exercises the native ES FBO cache and resolve path.
            let load = if initial { wgpu::LoadOp::Clear(wgpu::Color::TRANSPARENT) } else { wgpu::LoadOp::Load };
            let resolve_target = multisampled_view.as_ref().filter(|_| !initial || !defer_first_resolve).map(|_| &target_view);
            let attachments = [Some(wgpu::RenderPassColorAttachment { view: multisampled_view.as_ref().unwrap_or(&target_view), depth_slice: None, resolve_target, ops: wgpu::Operations { load, store: wgpu::StoreOp::Store } })];
            let commands = if initial { &mut first_encoder } else { &mut encoder };
            let mut pass = commands.begin_render_pass(&wgpu::RenderPassDescriptor { color_attachments: &attachments, ..Default::default() });
            pass.set_pipeline(&pipeline);
            pass.set_bind_group(0, &group, &[]);
            pass.draw(0..6, 0..if initial { 8192 } else { 4096 });
            // Leave nondefault raster state after single-sample drawing.
            // The next upload/draw boundary must preserve the full target.
            // The existing MSAA resolve path inherits the pass scissor, so
            // retain its full extent while checking exact 4x resolves too.
            if samples == 1 { pass.set_scissor_rect(0, 0, 1, 1); }
        }
        encoder.copy_texture_to_buffer(target.as_image_copy(), wgpu::TexelCopyBufferInfo { buffer: &readback, layout: wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(128 * 4), rows_per_image: Some(64) } }, target.size());
        if update == 0 { wgpu::hal::gles::request_draw_finish_profile(); }
        let empty_before = device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("empty before exact draw") });
        let mut markers_after = device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("markers after exact draw") });
        markers_after.push_debug_group("no rendering work");
        markers_after.insert_debug_marker("preserve debug markers without resetting GL state");
        markers_after.pop_debug_group();
        let submission = queue.submit([empty_before.finish(), first_encoder.finish(), encoder.finish(), markers_after.finish()]);
        let (sender, receiver) = mpsc::channel();
        readback.slice(..).map_async(wgpu::MapMode::Read, move |result| sender.send(result).unwrap());
        device.poll(wgpu::PollType::Wait { submission_index: Some(submission), timeout: Some(Duration::from_secs(10)) }).unwrap();
        receiver.recv_timeout(Duration::from_secs(10)).unwrap().unwrap();
        let expected: Vec<_> = (0..8192usize).flat_map(|index| {
            let value = values.get(index + if index >= 4096 { 16 } else { 0 }).copied().unwrap_or(0);
            (value ^ constants[index & 3] ^ constants[4 + (index & 3)] ^ constants[8 + (index & 3)]
                ^ normal_words[(index % 256) * 2 + ((index / 256) % 2)]).to_le_bytes()
        }).collect();
        let actual = readback.slice(..).get_mapped_range();
        assert_eq!(actual.len(), expected.len());
        let mismatch = actual.iter().zip(&expected).position(|(a, b)| a != b);
        assert_eq!(mismatch, None, "GPU bytes differ at {mismatch:?} on update {update}, {samples}x MSAA");
        drop(actual);
        readback.unmap();
        previous = render_assets.remove(handle.id());
        previous_uniform = Some(uniform);
    }
    assert!(SPARSE_REGIONS.load(Ordering::Relaxed) >= sparse_before + if texture_slots <= 1 { 4 } else { 1 }, "real partial row writes must execute");
    println!("integer vertex readback: 8192 exact words across rows, float/matrix decoding, length/bounds and same-allocation update passed twice; requested storage limit 0");
    println!("sparse palette GPU: partial row updates, restore, unchanged frame, same-extent shrink/grow headers and full resize are exact");
    println!("packed vertex reads: all vector/matrix alignments, texel/row crossings and partial-vector zero padding passed");
    println!("power-of-two vertex rows: exact large updates and small resized texture passed");
    println!("header-free scalar/vector reads: same-allocation shrink clears stale words; maximal addresses and partial tails return zero");
    println!("shared frame uniforms: exact three-vector decoding, updates, allocation reuse and resize passed");
    println!("actor normal uniform: all 256 packed pairs, both lanes and maximal-index zero bounds passed");
    println!("framebuffer reuse: second pass preserves untouched pixels with exact readback");
    }
    println!("framebuffer resolve: exact two-pass words with 1x integer, 4x normalized and deferred 4x resolves");
    println!("transfer reset boundary: dirty scissor, intervening uploads and mixed draw/readback preserve exact pixels");
}

#[derive(Clone, PartialEq, Eq, Hash)]
struct SlabTestLayout;

impl bevy::render::slab_allocator::SlabItemLayout for SlabTestLayout {
    fn size(&self) -> u64 { 4 }
    fn elements_per_slot(&self) -> u32 { 1 }
    fn buffer_usages(&self) -> wgpu::BufferUsages { wgpu::BufferUsages::VERTEX | wgpu::BufferUsages::COPY_SRC }
}

struct SlabTestItem;

impl bevy::render::slab_allocator::SlabItem for SlabTestItem {
    type Key = u32;
    type Layout = SlabTestLayout;
    fn label() -> std::borrow::Cow<'static, str> { "bounded bookkeeping test".into() }
}

#[test]
#[ignore = "requires actual native GLES 3.1+; cargo xtask test-handheld vertex-data-gpu"]
fn slab_node_capacity_spills_without_losing_gpu_data() {
    use bevy::render::slab_allocator::{SlabAllocator, SlabAllocatorSettings};
    assert_eq!(SlabAllocatorSettings::default().max_allocation_nodes, 131_072);
    let mut descriptor = wgpu::InstanceDescriptor::new_without_display_handle();
    descriptor.backends = wgpu::Backends::GL;
    descriptor.backend_options.gl.gles_minor_version = wgpu::Gles3MinorVersion::Version1;
    let instance = wgpu::Instance::new(descriptor);
    let adapter = bevy::tasks::block_on(instance.request_adapter(&Default::default())).unwrap();
    let info = adapter.get_info();
    assert_eq!(info.backend, wgpu::Backend::Gl);
    assert!(crate::render_compat::is_native_gles(&info.driver_info), "{info:?}");
    println!("slab metadata adapter: {info:?}");
    let mut limits = adapter.limits();
    limits.max_storage_buffers_per_shader_stage = 0;
    limits.max_dynamic_storage_buffers_per_pipeline_layout = 0;
    limits.max_storage_textures_per_shader_stage = 0;
    let (device, queue) = bevy::tasks::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
        required_limits: limits, ..Default::default()
    })).unwrap();
    let render_device = RenderDevice::from(device.clone());
    let render_queue = RenderQueue(Arc::new(WgpuWrapper::new(queue.clone())));
    // All 64 payloads fit in one 1-KiB slab. Eight metadata nodes force a
    // spill because bookkeeping fills first, independently of the byte limit.
    for dedicated in [false, true] {
    let settings = SlabAllocatorSettings {
        min_slab_size: 1024, max_slab_size: 1024, large_threshold: 4096,
        max_allocation_nodes: 8, ..Default::default()
    };
    let settings = SlabAllocatorSettings { large_threshold: if dedicated { 0 } else { 4096 }, ..settings };
    let mut allocator = SlabAllocator::<SlabTestItem>::new();
    let readback = device.create_buffer(&wgpu::BufferDescriptor {
        label: None, size: 64 * 16, usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
        mapped_at_creation: false,
    });
    for round in 0..3u32 {
        if round > 0 {
            let mut stage = allocator.stage_deallocation();
            for key in (0..64).step_by(2) { stage.free(&key); }
            stage.commit();
        }
        let mut stage = allocator.stage_allocation();
        for key in 0..64 { stage.allocate(&key, 16, SlabTestLayout, &settings); }
        stage.commit(&render_device, &render_queue);
        assert_eq!(allocator.key_to_slab.len(), 64);
        assert!(allocator.slab_count() > 1, "metadata exhaustion/dedicated mode must produce multiple buffers");
        let mut expected = Vec::new();
        for key in 0..64u32 {
            let mut bytes: Vec<_> = [key, !key, key ^ 0xa5a5_1234, round].into_iter().flat_map(u32::to_le_bytes).collect();
            expected.extend_from_slice(&bytes);
            if dedicated && round == 1 { bytes.extend_from_within(..); }
            allocator.copy_element_data(&key, bytes.len(), |mut target| target.copy_from_slice(&bytes), &render_device, &render_queue);
        }
        let mut encoder = device.create_command_encoder(&Default::default());
        for key in 0..64u32 {
            let slab = allocator.key_to_slab[&key];
            let allocation = allocator.slab_allocation_slice(&key, slab).unwrap();
            assert_eq!(allocation.range.end - allocation.range.start, if dedicated && round == 1 { 8 } else { 4 });
            encoder.copy_buffer_to_buffer(allocation.buffer, u64::from(allocation.range.start) * 4, &readback, u64::from(key) * 16, 16);
        }
        let submission = queue.submit([encoder.finish()]);
        let (sender, receiver) = mpsc::channel();
        readback.slice(..).map_async(wgpu::MapMode::Read, move |result| sender.send(result).unwrap());
        device.poll(wgpu::PollType::Wait { submission_index: Some(submission), timeout: Some(Duration::from_secs(10)) }).unwrap();
        receiver.recv_timeout(Duration::from_secs(10)).unwrap().unwrap();
        assert_eq!(&*readback.slice(..).get_mapped_range(), expected, "lost or misplaced GPU allocation in round {round}");
        readback.unmap();
    }
    let mut stage = allocator.stage_deallocation();
    for key in 0..64 { stage.free(&key); }
    stage.commit();
    assert!(allocator.key_to_slab.is_empty());
    assert_eq!(allocator.slab_count(), 0);
    }
    println!("slab node capacity: overflow spill, three patterned GPU readbacks and full free passed; default 131072 nodes");
    println!("dedicated buffers: replacement with grow/shrink, three patterned GPU readbacks and full free passed");
}
