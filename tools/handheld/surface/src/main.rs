//! Windowed GL contract probe. This is a dev tool, never a game/package dependency.

use anyhow::{bail, ensure, Context, Result};
use bevy_tasks::block_on;
use serde::Serialize;
use std::{
    fs::OpenOptions,
    io::Write,
    path::{Path, PathBuf},
    sync::{mpsc, Arc, Mutex},
    time::{Duration, Instant},
};
use winit::{
    application::ApplicationHandler,
    dpi::PhysicalSize,
    event::WindowEvent,
    event_loop::{ActiveEventLoop, ControlFlow, EventLoop},
    raw_window_handle::{HasDisplayHandle, RawDisplayHandle},
    window::{Window, WindowId},
};

const SIZES: [(u32, u32); 3] = [(640, 480), (320, 240), (640, 480)];
const PRESENTS: u32 = 16;
const DEADLINE: Duration = Duration::from_secs(30);
const COLORS: [[u8; 4]; 4] = [
    [255, 0, 0, 255],
    [0, 255, 0, 255],
    [0, 0, 255, 255],
    [255; 4],
];

#[derive(Serialize)]
struct Stage {
    size: (u32, u32),
    presents: u32,
    exact_readback_pixels: u32,
}

#[derive(Serialize)]
struct Report {
    schema: u32,
    kind: &'static str,
    passed: bool,
    backend: String,
    window_system: &'static str,
    adapter: String,
    driver: String,
    driver_info: String,
    format: String,
    supported_formats: Vec<String>,
    supported_present_modes: Vec<String>,
    present_mode: &'static str,
    requested_storage_buffers: u32,
    stages: Vec<Stage>,
    scope: &'static str,
}

struct Gpu {
    // Safe create_surface retains the window; drop the surface before the instance.
    surface: wgpu::Surface<'static>,
    _instance: wgpu::Instance,
    device: wgpu::Device,
    queue: wgpu::Queue,
    window: Arc<Window>,
    config: wgpu::SurfaceConfiguration,
    pipeline: wgpu::RenderPipeline,
    read_pipeline: wgpu::RenderPipeline,
    group: wgpu::BindGroup,
    input: wgpu::Texture,
    errors: Arc<Mutex<Vec<String>>>,
    report: Report,
    stage: usize,
    stage_presents: u32,
    stage_checked: bool,
    readback_dir: PathBuf,
}

impl Gpu {
    fn new(event_loop: &ActiveEventLoop, readback_dir: PathBuf) -> Result<Self> {
        let window_system = match event_loop.display_handle()?.as_raw() {
            RawDisplayHandle::Xlib(_) | RawDisplayHandle::Xcb(_) => "X11",
            RawDisplayHandle::Wayland(_) => "Wayland",
            _ => bail!("Unsupported display system for the Linux GLES probe"),
        };
        let window = Arc::new(
            event_loop.create_window(
                Window::default_attributes()
                    .with_title("ReRAC GLES surface probe")
                    .with_decorations(false)
                    .with_inner_size(PhysicalSize::new(SIZES[0].0, SIZES[0].1)),
            )?,
        );
        // Same owned-display-aware instance setup as NativeRenderPlugin. No
        // environment variable claims a context type: inspect the actual adapter.
        let mut descriptor = wgpu::InstanceDescriptor::new_with_display_handle(Box::new(
            event_loop.owned_display_handle(),
        ));
        descriptor.backends = wgpu::Backends::GL;
        descriptor.flags = wgpu::InstanceFlags::DEBUG | wgpu::InstanceFlags::VALIDATION;
        descriptor.backend_options.gl.gles_minor_version = wgpu::Gles3MinorVersion::Version2;
        let instance = wgpu::Instance::new(descriptor);
        let adapter = block_on(instance.request_adapter(&Default::default()))?;
        let info = adapter.get_info();
        println!("surface probe adapter: {info:?}");
        ensure!(
            info.backend == wgpu::Backend::Gl && info.driver_info.starts_with("OpenGL ES 3.2"),
            "Actual GLES 3.2 is required: {info:?}"
        );
        let surface = instance.create_surface(window.clone())?;
        let capabilities = surface.get_capabilities(&adapter);
        ensure!(
            capabilities
                .present_modes
                .contains(&wgpu::PresentMode::Fifo),
            "FIFO missing: {:?}",
            capabilities.present_modes
        );
        let format = [
            wgpu::TextureFormat::Bgra8UnormSrgb,
            wgpu::TextureFormat::Rgba8UnormSrgb,
        ]
        .into_iter()
        .find(|format| capabilities.formats.contains(format))
        .context("No supported sRGB surface format")?;
        let mut limits = adapter.limits();
        limits.max_storage_buffers_per_shader_stage = 0;
        limits.max_dynamic_storage_buffers_per_pipeline_layout = 0;
        limits.max_storage_textures_per_shader_stage = 0;
        let (device, queue) = block_on(adapter.request_device(&wgpu::DeviceDescriptor {
            label: Some("handheld surface probe, zero storage"),
            required_limits: limits,
            ..Default::default()
        }))?;
        let errors = Arc::new(Mutex::new(Vec::new()));
        let uncaptured = errors.clone();
        device.on_uncaptured_error(Arc::new(move |error| {
            uncaptured.lock().unwrap().push(format!("{error}"))
        }));
        let lost = errors.clone();
        device.set_device_lost_callback(move |reason, message| {
            lost.lock()
                .unwrap()
                .push(format!("Device lost {reason:?}: {message}"))
        });
        let shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("checker upload and surface blit"),
            source: wgpu::ShaderSource::Wgsl(include_str!("checker.wgsl").into()),
        });
        let layout = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: None,
            entries: &[wgpu::BindGroupLayoutEntry {
                binding: 0,
                visibility: wgpu::ShaderStages::FRAGMENT,
                ty: wgpu::BindingType::Texture {
                    sample_type: wgpu::TextureSampleType::Uint,
                    view_dimension: wgpu::TextureViewDimension::D2,
                    multisampled: false,
                },
                count: None,
            }],
        });
        let pipeline_layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: None,
            bind_group_layouts: &[Some(&layout)],
            immediate_size: 0,
        });
        let pipeline = |format| {
            device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
                label: Some("surface checker"),
                layout: Some(&pipeline_layout),
                vertex: wgpu::VertexState {
                    module: &shader,
                    entry_point: Some("vertex"),
                    compilation_options: Default::default(),
                    buffers: &[],
                },
                fragment: Some(wgpu::FragmentState {
                    module: &shader,
                    entry_point: Some("fragment"),
                    compilation_options: Default::default(),
                    targets: &[Some(wgpu::ColorTargetState {
                        format,
                        blend: None,
                        write_mask: wgpu::ColorWrites::ALL,
                    })],
                }),
                primitive: Default::default(),
                depth_stencil: None,
                multisample: Default::default(),
                multiview_mask: None,
                cache: None,
            })
        };
        let surface_pipeline = pipeline(format);
        let read_pipeline = pipeline(wgpu::TextureFormat::Rgba8Unorm);
        let input = device.create_texture(&wgpu::TextureDescriptor {
            label: Some("offset and padded-row upload"),
            size: wgpu::Extent3d {
                width: 2,
                height: 2,
                depth_or_array_layers: 1,
            },
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: wgpu::TextureFormat::Rgba8Uint,
            usage: wgpu::TextureUsages::COPY_DST | wgpu::TextureUsages::TEXTURE_BINDING,
            view_formats: &[],
        });
        let group = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: None,
            layout: &layout,
            entries: &[wgpu::BindGroupEntry {
                binding: 0,
                resource: wgpu::BindingResource::TextureView(
                    &input.create_view(&Default::default()),
                ),
            }],
        });
        let config = wgpu::SurfaceConfiguration {
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT,
            format,
            width: SIZES[0].0,
            height: SIZES[0].1,
            present_mode: wgpu::PresentMode::Fifo,
            desired_maximum_frame_latency: 2,
            alpha_mode: *capabilities
                .alpha_modes
                .first()
                .context("No surface alpha mode")?,
            view_formats: vec![],
        };
        let report = Report { schema: 1, kind: "rerac-winit-wgpu-surface-probe", passed: false,
            backend: format!("{:?}", info.backend), window_system, adapter: info.name, driver: info.driver, driver_info: info.driver_info,
            format: format!("{format:?}"), supported_formats: capabilities.formats.iter().map(|f| format!("{f:?}")).collect(),
            supported_present_modes: capabilities.present_modes.iter().map(|m| format!("{m:?}")).collect(),
            present_mode: "Fifo", requested_storage_buffers: device.limits().max_storage_buffers_per_shader_stage, stages: vec![],
            scope: "Actual winit window and owned-display patched wgpu; acquire/submit/present calls, physical window resize, exact offscreen upload/readback; not proof of physical scanout, Bevy materials, input, audio or performance",
        };
        surface.configure(&device, &config);
        Ok(Self {
            surface,
            _instance: instance,
            device,
            queue,
            window,
            config,
            pipeline: surface_pipeline,
            read_pipeline,
            group,
            input,
            errors,
            report,
            stage: 0,
            stage_presents: 0,
            stage_checked: false,
            readback_dir,
        })
    }

    fn configure(&mut self, size: PhysicalSize<u32>) {
        println!("surface resize observed: {size:?}");
        if size.width == 0 || size.height == 0 {
            return;
        }
        self.config.width = size.width;
        self.config.height = size.height;
        self.surface.configure(&self.device, &self.config);
    }

    fn render_to(
        &self,
        encoder: &mut wgpu::CommandEncoder,
        view: &wgpu::TextureView,
        pipeline: &wgpu::RenderPipeline,
    ) {
        let attachments = [Some(wgpu::RenderPassColorAttachment {
            view,
            depth_slice: None,
            resolve_target: None,
            ops: wgpu::Operations {
                load: wgpu::LoadOp::Clear(wgpu::Color::BLACK),
                store: wgpu::StoreOp::Store,
            },
        })];
        let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            color_attachments: &attachments,
            ..Default::default()
        });
        pass.set_pipeline(pipeline);
        pass.set_bind_group(0, &self.group, &[]);
        pass.draw(0..3, 0..1);
    }

    fn check_upload(&self) -> Result<()> {
        let mut data = [0xcdu8; 24];
        for index in 0..4 {
            let offset = 4 + (index / 2) * 12 + (index % 2) * 4;
            data[offset..offset + 4].copy_from_slice(&COLORS[(index + self.stage) % 4]);
        }
        self.queue.write_texture(
            self.input.as_image_copy(),
            &data,
            wgpu::TexelCopyBufferLayout {
                offset: 4,
                bytes_per_row: Some(12),
                rows_per_image: Some(2),
            },
            wgpu::Extent3d {
                width: 2,
                height: 2,
                depth_or_array_layers: 1,
            },
        );
        let extent = wgpu::Extent3d {
            width: 64,
            height: 64,
            depth_or_array_layers: 1,
        };
        let target = self.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("exact checker readback"),
            size: extent,
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: wgpu::TextureFormat::Rgba8Unorm,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC,
            view_formats: &[],
        });
        let readback = self.device.create_buffer(&wgpu::BufferDescriptor {
            label: None,
            size: 64 * 256,
            usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });
        let mut encoder = self.device.create_command_encoder(&Default::default());
        self.render_to(
            &mut encoder,
            &target.create_view(&Default::default()),
            &self.read_pipeline,
        );
        encoder.copy_texture_to_buffer(
            target.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &readback,
                layout: wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(256),
                    rows_per_image: Some(64),
                },
            },
            extent,
        );
        let submission = self.queue.submit([encoder.finish()]);
        let (send, receive) = mpsc::channel();
        readback
            .slice(..)
            .map_async(wgpu::MapMode::Read, move |result| {
                let _ = send.send(result);
            });
        self.device.poll(wgpu::PollType::Wait {
            submission_index: Some(submission),
            timeout: Some(Duration::from_secs(5)),
        })?;
        receive.recv_timeout(Duration::from_secs(5))??;
        let pixels = readback.slice(..).get_mapped_range();
        let path = self
            .readback_dir
            .join(format!("surface-readback-{}.rgba", self.stage));
        OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(path)?
            .write_all(&pixels)?;
        for y in 0..64 {
            for x in 0..64 {
                let index = (y / 32) * 2 + x / 32;
                ensure!(
                    pixels[(y * 64 + x) * 4..(y * 64 + x + 1) * 4]
                        == COLORS[(index + self.stage) % 4],
                    "Upload/readback mismatch at stage {}, ({x},{y})",
                    self.stage
                );
            }
        }
        drop(pixels);
        readback.unmap();
        Ok(())
    }

    fn draw(&mut self) -> Result<bool> {
        if self.stage == SIZES.len() {
            return Ok(true);
        }
        let size = self.window.inner_size();
        if (size.width, size.height) != SIZES[self.stage] {
            return Ok(false);
        }
        if (self.config.width, self.config.height) != SIZES[self.stage] {
            self.configure(size);
        }
        if !self.stage_checked {
            self.check_upload()?;
            self.stage_checked = true;
        }
        let frame = match self.surface.get_current_texture() {
            wgpu::CurrentSurfaceTexture::Success(frame) => frame,
            other => bail!("Surface acquire failed: {other:?}"),
        };
        let mut encoder = self.device.create_command_encoder(&Default::default());
        self.render_to(
            &mut encoder,
            &frame.texture.create_view(&Default::default()),
            &self.pipeline,
        );
        self.queue.submit([encoder.finish()]);
        self.window.pre_present_notify();
        frame.present();
        self.stage_presents += 1;
        self.device.poll(wgpu::PollType::Poll)?;
        let errors = self.errors.lock().unwrap();
        ensure!(errors.is_empty(), "GPU errors: {errors:?}");
        drop(errors);
        if self.stage_presents == PRESENTS {
            self.report.stages.push(Stage {
                size: SIZES[self.stage],
                presents: self.stage_presents,
                exact_readback_pixels: 4096,
            });
            println!(
                "surface stage {}: {:?}, {} FIFO presents, 4096 exact readback pixels",
                self.stage, SIZES[self.stage], self.stage_presents
            );
            self.stage += 1;
            if self.stage == SIZES.len() {
                self.device.poll(wgpu::PollType::Wait {
                    submission_index: None,
                    timeout: Some(Duration::from_secs(5)),
                })?;
                ensure!(
                    self.errors.lock().unwrap().is_empty(),
                    "GPU error before teardown"
                );
                self.report.passed = true;
                return Ok(true);
            }
            self.stage_presents = 0;
            self.stage_checked = false;
            let next = SIZES[self.stage];
            let immediate = self
                .window
                .request_inner_size(PhysicalSize::new(next.0, next.1));
            println!("surface resize requested: {next:?}, synchronous result {immediate:?}");
            if let Some(size) = immediate {
                self.configure(size);
            }
        }
        Ok(false)
    }
}

struct Probe {
    started: Instant,
    gpu: Option<Gpu>,
    error: Option<String>,
    readback_dir: PathBuf,
}

impl Probe {
    fn fail(&mut self, event_loop: &ActiveEventLoop, error: impl std::fmt::Display) {
        self.error = Some(error.to_string());
        event_loop.exit();
    }
}

impl ApplicationHandler for Probe {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.gpu.is_some() {
            return;
        }
        match Gpu::new(event_loop, self.readback_dir.clone()) {
            Ok(gpu) => self.gpu = Some(gpu),
            Err(error) => self.fail(event_loop, error),
        }
    }

    fn window_event(&mut self, event_loop: &ActiveEventLoop, id: WindowId, event: WindowEvent) {
        let Some(gpu) = self.gpu.as_mut().filter(|gpu| gpu.window.id() == id) else {
            return;
        };
        match event {
            WindowEvent::Resized(size) => gpu.configure(size),
            WindowEvent::RedrawRequested => match gpu.draw() {
                Ok(true) => event_loop.exit(),
                Ok(false) => (),
                Err(error) => self.fail(event_loop, error),
            },
            WindowEvent::CloseRequested => {
                self.fail(event_loop, "Window closed before all stages completed")
            }
            _ => (),
        }
    }

    fn about_to_wait(&mut self, event_loop: &ActiveEventLoop) {
        if self.started.elapsed() > DEADLINE {
            let detail = self.gpu.as_ref().map(|gpu| {
                format!(
                    "stage {}, presents {}, actual {:?}, expected {:?}",
                    gpu.stage,
                    gpu.stage_presents,
                    gpu.window.inner_size(),
                    SIZES.get(gpu.stage)
                )
            });
            self.fail(
                event_loop,
                format!("Surface/resize deadline exceeded: {detail:?}"),
            );
            return;
        }
        event_loop.set_control_flow(ControlFlow::WaitUntil(
            Instant::now() + Duration::from_millis(100),
        ));
        if let Some(gpu) = &self.gpu {
            gpu.window.request_redraw();
        }
    }
}

fn run() -> Result<()> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if args == ["--version-json"] {
        println!(
            "{}",
            serde_json::json!({"kind": "rerac-winit-wgpu-surface-probe", "version": env!("CARGO_PKG_VERSION")})
        );
        return Ok(());
    }
    ensure!(
        (args.len() == 2 || (args.len() == 3 && args[2] == "--x11")) && args[0] == "--report",
        "Usage: rerac-surface-probe --report NEW_JSON_PATH [--x11] | --version-json"
    );
    let report_path = PathBuf::from(&args[1]);
    // Reserve output before opening a window; never overwrite earlier evidence.
    let mut output = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&report_path)?;
    let readback_dir = report_path
        .parent()
        .filter(|path| !path.as_os_str().is_empty())
        .unwrap_or(Path::new("."))
        .to_owned();
    let mut builder = EventLoop::builder();
    if args.len() == 3 {
        #[cfg(target_os = "linux")]
        {
            use winit::platform::x11::EventLoopBuilderExtX11;
            builder.with_x11();
        }
        #[cfg(not(target_os = "linux"))]
        bail!("--x11 requires Linux");
    }
    let event_loop = builder.build()?;
    let mut probe = Probe {
        started: Instant::now(),
        gpu: None,
        error: None,
        readback_dir,
    };
    event_loop.run_app(&mut probe)?;
    if let Some(error) = probe.error.take() {
        bail!("{error}");
    }
    let gpu = probe.gpu.as_ref().context("No GPU state")?;
    ensure!(
        gpu.report.passed && gpu.report.stages.len() == 3,
        "Incomplete surface probe"
    );
    serde_json::to_writer_pretty(&mut output, &gpu.report)?;
    drop(probe); // Surface/context teardown before the final success marker.
    println!("surface probe passed: three exact upload/readback stages, 48 FIFO presents and two physical window resizes; clean teardown");
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("surface probe error: {error:#}");
        std::process::exit(1);
    }
}
