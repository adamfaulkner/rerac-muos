//! Explicit native-GLES upload/readback regression; requires an actual ES adapter.

use std::time::Duration;

fn read(device: &wgpu::Device, buffer: &wgpu::Buffer) -> Vec<u8> {
    let (tx, rx) = std::sync::mpsc::channel();
    buffer.slice(..).map_async(wgpu::MapMode::Read, move |result| tx.send(result).unwrap());
    device.poll(wgpu::PollType::Wait {
        submission_index: None, timeout: Some(Duration::from_secs(10)),
    }).unwrap();
    rx.recv_timeout(Duration::from_secs(10)).unwrap().unwrap();
    let bytes = buffer.slice(..).get_mapped_range().to_vec();
    buffer.unmap();
    bytes
}

#[test]
#[ignore = "requires native OpenGL ES 3.2; run through xtask on the GPU devcontainer"]
fn native_gles_upload_ranges() {
    let mut desc = wgpu::InstanceDescriptor::new_without_display_handle();
    desc.backends = wgpu::Backends::GL;
    desc.flags = wgpu::InstanceFlags::DEBUG | wgpu::InstanceFlags::VALIDATION;
    desc.backend_options.gl.gles_minor_version = wgpu::Gles3MinorVersion::Version2;
    let instance = wgpu::Instance::new(desc);
    let adapter = bevy::tasks::block_on(instance.request_adapter(&Default::default())).unwrap();
    let info = adapter.get_info();
    assert_eq!(info.backend, wgpu::Backend::Gl);
    assert!(info.driver_info.starts_with("OpenGL ES 3.2"), "{info:?}");
    println!("upload regression adapter: {info:?}");
    let (device, queue) = bevy::tasks::block_on(adapter.request_device(&Default::default())).unwrap();

    let buffer = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("offset-write destination"), size: 64,
        usage: wgpu::BufferUsages::STORAGE | wgpu::BufferUsages::COPY_SRC | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    let readback = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("offset-write readback"), size: 64,
        usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    let mut expected = vec![0x39; 64];
    queue.write_buffer(&buffer, 0, &expected);
    let first: Vec<u8> = (0..16).collect();
    queue.write_buffer(&buffer, 8, &first);
    expected[8..24].copy_from_slice(&first);
    queue.write_buffer(&buffer, 32, &[0xab; 12]);
    expected[32..44].fill(0xab);

    let texture = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("offset texture upload"),
        size: wgpu::Extent3d { width: 3, height: 2, depth_or_array_layers: 2 },
        mip_level_count: 1, sample_count: 1, dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Rgba8Unorm,
        usage: wgpu::TextureUsages::COPY_DST | wgpu::TextureUsages::COPY_SRC | wgpu::TextureUsages::TEXTURE_BINDING,
        view_formats: &[],
    });
    let texture_data: Vec<u8> = (0..28).collect();
    let region = wgpu::TexelCopyTextureInfo {
        texture: &texture, mip_level: 0,
        origin: wgpu::Origin3d { x: 0, y: 0, z: 1 }, aspect: wgpu::TextureAspect::All,
    };
    queue.write_texture(region, &texture_data, wgpu::TexelCopyBufferLayout {
        offset: 4, bytes_per_row: Some(12), rows_per_image: Some(2),
    }, wgpu::Extent3d { width: 3, height: 2, depth_or_array_layers: 1 });
    let texture_readback = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("texture upload readback"), size: 512,
        usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    // Exercise the actual mapped staging -> texture command, independently of
    // Queue::write_texture's upload implementation. Include a nonzero offset
    // and padded rows, and target the other array layer.
    let staging = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("mapped texture staging"), size: 768,
        usage: wgpu::BufferUsages::MAP_WRITE | wgpu::BufferUsages::COPY_SRC,
        mapped_at_creation: true,
    });
    let staged_pixels: Vec<u8> = (96..120).collect();
    let mut staged_data = vec![0xcc; 768];
    staged_data[256..268].copy_from_slice(&staged_pixels[..12]);
    staged_data[512..524].copy_from_slice(&staged_pixels[12..]);
    staging.slice(..).get_mapped_range_mut().copy_from_slice(&staged_data);
    staging.unmap();
    let staged_readback = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("mapped texture copy readback"), size: 512,
        usage: wgpu::BufferUsages::MAP_READ | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    let layer_zero = wgpu::TexelCopyTextureInfo { origin: wgpu::Origin3d::ZERO, ..region };

    let mut encoder = device.create_command_encoder(&Default::default());
    encoder.copy_buffer_to_texture(wgpu::TexelCopyBufferInfo {
        buffer: &staging,
        layout: wgpu::TexelCopyBufferLayout { offset: 256, bytes_per_row: Some(256), rows_per_image: Some(2) },
    }, layer_zero, wgpu::Extent3d { width: 3, height: 2, depth_or_array_layers: 1 });
    encoder.copy_buffer_to_buffer(&buffer, 0, &readback, 0, 64);
    encoder.copy_texture_to_buffer(region, wgpu::TexelCopyBufferInfo {
        buffer: &texture_readback,
        layout: wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(256), rows_per_image: Some(2) },
    }, wgpu::Extent3d { width: 3, height: 2, depth_or_array_layers: 1 });
    encoder.copy_texture_to_buffer(layer_zero, wgpu::TexelCopyBufferInfo {
        buffer: &staged_readback,
        layout: wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(256), rows_per_image: Some(2) },
    }, wgpu::Extent3d { width: 3, height: 2, depth_or_array_layers: 1 });
    queue.submit([encoder.finish()]);
    assert_eq!(read(&device, &readback), expected);
    let pixels = read(&device, &texture_readback);
    assert_eq!(&pixels[..12], &texture_data[4..16]);
    assert_eq!(&pixels[256..268], &texture_data[16..28]);
    let staged = read(&device, &staged_readback);
    assert_eq!(&staged[..12], &staged_pixels[..12]);
    assert_eq!(&staged[256..268], &staged_pixels[12..]);

    // Reuse the same destination buffer after the first submit and readback. This
    // catches whole-buffer overwrites and stale staging contents across frames.
    queue.write_buffer(&buffer, 4, &[0x5c; 8]);
    expected[4..12].fill(0x5c);
    let mut encoder = device.create_command_encoder(&Default::default());
    encoder.copy_buffer_to_buffer(&buffer, 0, &readback, 0, 64);
    queue.submit([encoder.finish()]);
    assert_eq!(read(&device, &readback), expected);
}
