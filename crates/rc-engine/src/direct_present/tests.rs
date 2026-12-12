use super::*;
use bevy::camera::{CameraMainTextureUsages, CameraOutputMode, ClearColorConfig, NormalizedRenderTarget};
use bevy::render::renderer::{RenderQueue, WgpuWrapper};
use bevy::render::texture::{CachedTexture, OutputColorAttachment, TextureCache};
use bevy::render::view::{prepare_view_targets, ExtractedView, RetainedViewEntity, ViewTargetAttachments, ViewTargetImageAliases};
use std::{sync::{mpsc, Arc}, time::Duration};

#[test]
#[ignore = "focused native GLES target-alias readback; run through xtask"]
fn native_frame_alias_preserves_load_flip_and_capture() {
    let mut descriptor = wgpu::InstanceDescriptor::new_without_display_handle();
    descriptor.backends = wgpu::Backends::GL;
    descriptor.backend_options.gl.gles_minor_version = wgpu::Gles3MinorVersion::Version1;
    let instance = wgpu::Instance::new(descriptor);
    let adapter = bevy::tasks::block_on(instance.request_adapter(&Default::default())).unwrap();
    assert!(crate::render_compat::is_native_gles(&adapter.get_info().driver_info));
    let (device, queue) = bevy::tasks::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
        required_limits: adapter.limits(), ..default()
    })).unwrap();
    let render_device = RenderDevice::from(device.clone());
    // Match the production sRGB target. Plain UNORM asks Bevy for alternate
    // sRGB views, which the native GLES adapter intentionally does not support.
    let format = TextureFormat::Rgba8UnormSrgb;
    let size = wgpu::Extent3d { width: 8, height: 8, depth_or_array_layers: 1 };
    let usage = wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING
        | wgpu::TextureUsages::COPY_SRC | wgpu::TextureUsages::COPY_DST;
    let make_texture = || {
        let texture = render_device.create_texture(&wgpu::TextureDescriptor {
            label: None, size, mip_level_count: 1, sample_count: 1,
            dimension: wgpu::TextureDimension::D2, format, usage, view_formats: &[],
        });
        let default_view = texture.create_view(&default());
        CachedTexture { texture, default_view }
    };
    let image = make_texture();
    let capture = make_texture();
    let mut images = Assets::<Image>::default();
    let handle = images.add(Image::new_target_texture(8, 8, format, None));
    let target = NormalizedRenderTarget::Image(handle.into());
    let mut world = World::new();
    world.insert_resource(render_device.clone());
    world.insert_resource(RenderQueue(Arc::new(WgpuWrapper::new(queue.clone()))));
    world.init_resource::<TextureCache>();
    world.init_resource::<ClearColor>();
    world.init_resource::<ViewTargetAttachments>();
    world.init_resource::<ViewTargetImageAliases>();
    world.resource_mut::<ViewTargetImageAliases>().insert(target.clone(), image.clone());
    let replace = CameraOutputMode::Write { blend_state: Some(BlendState::REPLACE), clear_color: ClearColorConfig::None };
    let camera = world.spawn((ExtractedCamera {
        target: Some(target.clone()), physical_viewport_size: Some(UVec2::splat(8)),
        physical_target_size: Some(UVec2::splat(8)), viewport: None, schedule: DirectPresent.intern(),
        order: 0, output_mode: replace, msaa_writeback: default(), clear_color: ClearColorConfig::None,
        sorted_camera_index_for_target: 0, exposure: 1.0, hdr: false, compositing_space: None,
    }, ExtractedView {
        retained_view_entity: RetainedViewEntity::new(Entity::PLACEHOLDER.into(), None, 0),
        clip_from_view: Mat4::IDENTITY, world_from_view: GlobalTransform::IDENTITY,
        clip_from_world: None, target_format: format, viewport: UVec4::new(0, 0, 8, 8),
        color_grading: default(), invert_culling: false,
    }, CameraMainTextureUsages(usage), Msaa::Off)).id();
    let prepare = world.register_system(prepare_view_targets);
    let buffer = device.create_buffer(&wgpu::BufferDescriptor {
        label: None, size: 8 * 256, usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
        mapped_at_creation: false,
    });
    let clear = |texture: &bevy::render::render_resource::Texture, color| {
        let view = texture.create_view(&default());
        let mut encoder = device.create_command_encoder(&default());
        {
            let _pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &view, depth_slice: None, resolve_target: None,
                    ops: wgpu::Operations { load: wgpu::LoadOp::Clear(color), store: wgpu::StoreOp::Store },
                })], ..default()
            });
        }
        queue.submit([encoder.finish()]);
    };
    let read = |texture: &bevy::render::render_resource::Texture, expected: [u8; 4]| {
        let mut encoder = device.create_command_encoder(&default());
        encoder.copy_texture_to_buffer(texture.as_image_copy(), wgpu::TexelCopyBufferInfo {
            buffer: &buffer, layout: wgpu::TexelCopyBufferLayout {
                offset: 0, bytes_per_row: Some(256), rows_per_image: Some(8),
            },
        }, size);
        let submission = queue.submit([encoder.finish()]);
        let (send, receive) = mpsc::channel();
        buffer.slice(..).map_async(wgpu::MapMode::Read, move |result| send.send(result).unwrap());
        device.poll(wgpu::PollType::Wait { submission_index: Some(submission), timeout: Some(Duration::from_secs(10)) }).unwrap();
        receive.recv_timeout(Duration::from_secs(10)).unwrap().unwrap();
        {
            let bytes = buffer.slice(..).get_mapped_range();
            for row in 0..8 { for col in 0..8 {
                assert_eq!(&bytes[row * 256 + col * 4..row * 256 + col * 4 + 4], &expected);
            }}
        }
        buffer.unmap();
    };
    clear(&image.texture, wgpu::Color::RED);
    for frame in 0..5 {
        world.resource_mut::<TextureCache>().update();
        world.get_mut::<ExtractedCamera>(camera).unwrap().output_mode = if frame == 1 {
            CameraOutputMode::Write { blend_state: Some(BlendState::ALPHA_BLENDING), clear_color: ClearColorConfig::None }
        } else { replace };
        let output = if frame == 4 { &capture } else { &image };
        world.resource_mut::<ViewTargetAttachments>().insert(target.clone(),
            OutputColorAttachment::new(output.default_view.clone(), format));
        world.run_system(prepare).unwrap();
        let view = world.get::<ViewTarget>(camera).unwrap();
        if frame < 3 {
            read(view.main_texture(), if frame == 2 { [0, 255, 0, 255] } else { [255, 0, 0, 255] });
            assert_eq!(view.main_texture_view().id() == image.default_view.id(), frame != 1);
            if frame != 1 {
                assert!(view.out_texture_color_attachment(None).is_none());
                assert!(view.needs_present());
            }
            if frame == 1 {
                // Make fallback contents differ from GameFrame, so the return
                // transition cannot pass merely by finding the old red image.
                clear(view.main_texture(), wgpu::Color::GREEN);
            }
        }
        if frame == 3 {
            let write = view.post_process_write();
            clear(write.destination_texture, wgpu::Color::BLUE);
            assert_ne!(view.main_texture_view().id(), image.default_view.id());
            assert!(view.out_texture_color_attachment(None).is_some());
        }
        if frame == 4 {
            // The screenshot override must not replace A or reset the B atomic.
            assert_eq!(view.main_texture_other_view().id(), image.default_view.id());
            read(view.main_texture(), [0, 0, 255, 255]);
            assert!(view.out_texture_color_attachment(None).is_some());
            let mut encoder = device.create_command_encoder(&default());
            encoder.copy_texture_to_texture(view.main_texture().as_image_copy(), capture.texture.as_image_copy(), size);
            queue.submit([encoder.finish()]);
            read(&capture.texture, [0, 0, 255, 255]);
        }
    }
}
