use alloc::sync::Arc;
use alloc::vec;
use core::sync::atomic::Ordering;

use arrayvec::ArrayVec;
use glow::HasContext;

use super::{conv::is_layered_target, lock, Command as C, PrivateCapabilities};

const DEBUG_ID: u32 = 0;

#[cfg(all(gles_with_std, not(target_arch = "wasm32")))]
fn skip_empty_reset(gl: &glow::Context, commands: &[C]) -> bool {
    static ENABLED: std::sync::LazyLock<bool> = std::sync::LazyLock::new(|| std::env::var("WGPU_GLES_SKIP_EMPTY").as_deref() != Ok("0"));
    gl.version().is_embedded && *ENABLED && commands.iter().all(|command|
        matches!(command, C::InsertDebugMarker(_) | C::PushDebugGroup(_) | C::PopDebugGroup))
}

// Uploads and memory barriers bind their own resources and never inspect
// program, framebuffer or raster state. Every draw, image clear, texture readback,
// query or mixed command buffer still establishes the encoder's default state.
#[cfg(all(gles_with_std, not(target_arch = "wasm32")))]
fn skip_transfer_reset(gl: &glow::Context, commands: &[C]) -> bool {
    static ENABLED: std::sync::LazyLock<bool> = std::sync::LazyLock::new(||
        std::env::var("WGPU_GLES_SKIP_TRANSFER_RESETS").as_deref() == Ok("1"));
    if !gl.version().is_embedded || !*ENABLED { return false; }
    let has_work = commands.iter().any(|command| matches!(command,
        C::ClearBuffer { .. } | C::CopyBufferToBuffer { .. } | C::CopyBufferToTexture { .. }
        | C::BufferBarrier(..) | C::TextureBarrier(..)));
    let independent = has_work && commands.iter().all(|command| matches!(command,
        C::ClearBuffer { .. } | C::CopyBufferToBuffer { .. } | C::CopyBufferToTexture { .. }
        | C::BufferBarrier(..) | C::TextureBarrier(..)
        | C::InsertDebugMarker(_) | C::PushDebugGroup(_) | C::PopDebugGroup));
    if independent {
        static REPORTED: std::sync::Once = std::sync::Once::new();
        REPORTED.call_once(|| std::eprintln!("GLES transfer-only command buffer: skipped graphics reset; draw and mixed buffers still reset"));
    }
    independent
}

// Native ES drivers can serialize when an in-flight framebuffer's attachments
// are mutated. Keep attachment sets immutable within a submit. The cache owns
// no objects beyond that submit, so texture destruction/GL name reuse cannot
// leave stale entries or retain level textures indefinitely.
#[cfg(all(gles_with_std, not(target_arch = "wasm32")))]
mod framebuffer_cache {
    use super::{C, super::{Queue, TextureInner}};
    use glow::HasContext;
    use std::{ops::Range, sync::LazyLock, time::Instant, vec::Vec};

    #[derive(PartialEq)]
    enum Image { Texture(glow::Texture, u32), Renderbuffer(glow::Renderbuffer) }
    #[derive(PartialEq)]
    struct Attachment {
        point: u32, image: Image, mips: Range<u32>, layers: Range<u32>,
        format: wgt::TextureFormat, aspects: crate::FormatAspects,
        depth_slice: Option<u32>, samples: u32,
    }
    struct Entry { attachments: Vec<Attachment>, framebuffer: glow::Framebuffer }
    pub(super) struct Cache<'a> {
        gl: &'a glow::Context, queue: &'a Queue, entries: Vec<Entry>, hits: u64,
        original: Option<Vec<Attachment>>, full_cache: bool,
        pub(super) reuse_bindings: bool,
    }
    static ENABLED: LazyLock<bool> = LazyLock::new(|| std::env::var("WGPU_GLES_FRAMEBUFFER_CACHE").as_deref() == Ok("1"));
    static REUSE: LazyLock<bool> = LazyLock::new(|| std::env::var("WGPU_GLES_FRAMEBUFFER_REUSE").as_deref() == Ok("1"));
    static TIMINGS: LazyLock<bool> = LazyLock::new(|| std::env::var_os("WGPU_GLES_TIMINGS").is_some());
    static TOTAL: LazyLock<parking_lot::Mutex<(Instant, u64, u64)>> =
        LazyLock::new(|| parking_lot::Mutex::new((Instant::now(), 0, 0)));

    impl<'a> Cache<'a> {
        pub(super) fn new(gl: &'a glow::Context, queue: &'a Queue) -> Option<Self> {
            (gl.version().is_embedded && (*ENABLED || *REUSE)).then(|| Self {
                gl, queue, entries: Vec::new(), hits: 0, original: None,
                full_cache: *ENABLED, reuse_bindings: *REUSE,
            })
        }

        pub(super) fn select(&mut self, following: &[C]) -> Option<glow::Framebuffer> {
            let mut attachments = Vec::new();
            let mut count = 0;
            for command in following {
                let C::BindAttachment { attachment, view, depth_slice, sample_count } = command else { break };
                let image = match view.inner {
                    TextureInner::Texture { raw, target } => Image::Texture(raw, target),
                    TextureInner::Renderbuffer { raw } => Image::Renderbuffer(raw),
                    _ => { self.original = None; return None; },
                };
                attachments.push(Attachment { point: *attachment, image, mips: view.mip_levels.clone(),
                    layers: view.array_layers.clone(), format: view.format, aspects: view.aspects,
                    depth_slice: *depth_slice, samples: *sample_count });
                count += 1;
            }
            if attachments.is_empty() { self.original = None; return None; }
            if !self.full_cache {
                // Keep the original FBO: equal descriptors need no attachment
                // changes, and this mode creates no extra GPU objects.
                if self.original.as_ref() == Some(&attachments) {
                    self.hits += 1;
                    return Some(self.queue.draw_fbo);
                }
                self.original = Some(attachments);
                return None;
            }
            if let Some(entry) = self.entries.iter().find(|entry| entry.attachments == attachments) {
                self.hits += 1;
                return Some(entry.framebuffer);
            }
            // A bounded per-submit cache; oversized graphs use the original path.
            if self.entries.len() >= 64 { return None; }
            let framebuffer = unsafe { profile_gl!(self.gl.create_framebuffer()) }.ok()?;
            unsafe { profile_gl!(self.gl.bind_framebuffer(glow::DRAW_FRAMEBUFFER, Some(framebuffer))) };
            for command in &following[..count] {
                if let C::BindAttachment { attachment, view, depth_slice, sample_count } = command {
                    unsafe { self.queue.set_attachment(self.gl, glow::DRAW_FRAMEBUFFER, *attachment, view, *depth_slice, *sample_count) };
                }
            }
            self.entries.push(Entry { attachments, framebuffer });
            Some(framebuffer)
        }
    }

    impl Drop for Cache<'_> {
        fn drop(&mut self) {
            for entry in &self.entries { unsafe { profile_gl!(self.gl.delete_framebuffer(entry.framebuffer)) }; }
            if !*TIMINGS || (self.entries.is_empty() && self.hits == 0) { return; }
            let mut total = TOTAL.lock();
            total.1 += self.hits;
            total.2 += self.entries.len() as u64;
            let seconds = total.0.elapsed().as_secs_f64();
            if seconds >= 5.0 {
                log::info!(target: "wgpu_hal::gles::egl", "GLES framebuffer attachment reuse: {:.3}s, {} reused sets, {} new framebuffers; extra objects released at submit end", seconds, total.1, total.2);
                *total = (Instant::now(), 0, 0);
            }
        }
    }
}

/// Request synchronized draw diagnostics on the next submit containing draws.
/// Call only after a normal performance window: glFinish changes scheduling.
#[cfg(gles_with_std)]
pub fn request_draw_finish_profile() { draw_finish_timings::request(); }

#[cfg(gles_with_std)]
mod draw_finish_timings {
    use super::C;
    use glow::HasContext;
    use std::{collections::BTreeMap, string::String, sync::atomic::{AtomicBool, Ordering}, time::Instant};
    static REQUESTED: AtomicBool = AtomicBool::new(false);

    pub(super) fn request() { REQUESTED.store(true, Ordering::Release); }

    #[derive(Default)]
    struct Row { draws: u64, elements: u64, call_ms: f64, wait_ms: f64 }

    #[derive(Default)]
    pub(super) struct Sample {
        active: bool, program: Option<glow::Program>, stride: u32,
        rows: BTreeMap<String, Row>, initial_ms: f64,
        pending: Option<(String, u64, Instant)>,
    }

    impl Sample {
        pub(super) fn new() -> Option<Self> { REQUESTED.load(Ordering::Acquire).then(Self::default) }

        pub(super) fn reset_state(&mut self) { self.program = None; self.stride = 0; }

        pub(super) fn before(&mut self, gl: &glow::Context, command: &C, debug: bool) {
            match command {
                C::SetProgram(program) => self.program = Some(*program),
                C::SetVertexAttribute { buffer_desc, .. } | C::SetVertexBuffer { buffer_desc, .. } => self.stride = buffer_desc.stride,
                _ => (),
            }
            let elements = match command {
                C::Draw { vertex_count, instance_count, .. } => u64::from(*vertex_count) * u64::from(*instance_count),
                C::DrawIndexed { index_count, instance_count, .. } => u64::from(*index_count) * u64::from(*instance_count),
                _ => return,
            };
            if !self.active {
                if !REQUESTED.swap(false, Ordering::AcqRel) { return; }
                self.active = true;
                log::info!(target: "wgpu_hal::gles::egl", "GLES blocking draw profile begin: after normal FPS window; glFinish serializes draws, not GPU timestamps");
                let start = Instant::now();
                unsafe { profile_gl!(gl.finish()) };
                self.initial_ms = start.elapsed().as_secs_f64() * 1000.0;
            }
            let mut label = String::new();
            #[cfg(not(target_arch = "wasm32"))]
            if debug {
                if let Some(program) = self.program { label = unsafe { gl.get_object_label(glow::PROGRAM, program.0.get()) }; }
            }
            let key = std::format!("program={:?} stride={} label={label:?}", self.program, self.stride);
            self.pending = Some((key, elements, Instant::now()));
        }

        pub(super) fn after(&mut self, gl: &glow::Context) {
            let Some((key, elements, start)) = self.pending.take() else { return };
            let issued = Instant::now();
            unsafe { profile_gl!(gl.finish()) };
            let row = self.rows.entry(key).or_default();
            row.draws += 1;
            row.elements += elements;
            row.call_ms += issued.duration_since(start).as_secs_f64() * 1000.0;
            row.wait_ms += issued.elapsed().as_secs_f64() * 1000.0;
        }

        pub(super) fn finish(self) {
            if !self.active { return; }
            for (key, row) in self.rows {
                log::info!(target: "wgpu_hal::gles::egl", "GLES blocking draw profile: {key}; {} draws, {} elements, call {:.3}ms, completion wait {:.3}ms",
                    row.draws, row.elements, row.call_ms, row.wait_ms);
            }
            log::info!(target: "wgpu_hal::gles::egl", "GLES blocking draw profile end: initial prior-work wait {:.3}ms; diagnostic frame excluded from normal FPS", self.initial_ms);
        }
    }
}

// Opt-in native diagnostics share the existing WGPU_GLES_TIMINGS switch. They
// time CPU-side GL calls (including driver waits), never GPU execution time.
#[cfg(gles_with_std)]
mod cpu_timings {
    use super::C;
    use std::{sync::LazyLock, time::{Duration, Instant}};

    const NAMES: [&str; 28] = ["draw", "buffer_upload_clear", "texture_upload", "texture_copy_resolve", "bind_buffer", "bind_texture_sampler", "program", "vertex_index", "framebuffer_clear", "other_state", "context_lock", "fence_flush", "context_release", "buffer_host_uniform", "buffer_host_index", "buffer_host_other", "buffer_gpu_copy", "buffer_clear", "buffer_readback", "framebuffer_reset", "framebuffer_attach", "framebuffer_clear_ops", "framebuffer_cache_cleanup", "empty_command_buffer", "command_buffer_reset", "framebuffer_invalidate", "framebuffer_draw_buffers", "transfer_command_buffer"];
    static ENABLED: LazyLock<bool> = LazyLock::new(|| std::env::var_os("WGPU_GLES_TIMINGS").is_some()
        && std::env::var("WGPU_GLES_COMMAND_TIMINGS").as_deref() != Ok("0"));
    static TOTAL: LazyLock<parking_lot::Mutex<Total>> = LazyLock::new(|| parking_lot::Mutex::new(Total {
        since: Instant::now(), calls: [0; NAMES.len()], time: [Duration::ZERO; NAMES.len()], bytes: [0; NAMES.len()], submits: 0, buffers: 0, instances: 0, indices: 0,
    }));

    struct Total {
        since: Instant,
        calls: [u64; NAMES.len()],
        time: [Duration; NAMES.len()],
        bytes: [u64; NAMES.len()],
        submits: u64,
        buffers: u64,
        instances: u64,
        indices: u64,
    }

    pub(super) struct Sample {
        calls: [u64; NAMES.len()],
        time: [Duration; NAMES.len()],
        bytes: [u64; NAMES.len()],
        buffers: u64,
        instances: u64,
        indices: u64,
    }

    impl Sample {
        pub(super) fn new(buffers: usize) -> Option<Self> {
            (*ENABLED).then_some(Self { calls: [0; NAMES.len()], time: [Duration::ZERO; NAMES.len()], bytes: [0; NAMES.len()], buffers: buffers as u64, instances: 0, indices: 0 })
        }

        pub(super) fn record(&mut self, kind: usize, elapsed: Duration) {
            self.calls[kind] += 1;
            self.time[kind] += elapsed;
        }

        pub(super) fn command(&mut self, command: &C, elapsed: Duration) {
            let kind = match command {
                C::Draw { vertex_count, instance_count, .. } => {
                    self.instances += u64::from(*instance_count);
                    self.indices += u64::from(*vertex_count) * u64::from(*instance_count);
                    0
                }
                C::DrawIndexed { index_count, instance_count, .. } => {
                    self.instances += u64::from(*instance_count);
                    self.indices += u64::from(*index_count) * u64::from(*instance_count);
                    0
                }
                C::DrawIndirect { .. } | C::DrawIndexedIndirect { .. } => 0,
                C::CopyBufferToBuffer { .. } | C::ClearBuffer { .. } => 1,
                C::CopyBufferToTexture { .. } => 2,
                C::CopyTextureToTexture { .. } | C::CopyTextureToBuffer { .. } | C::ResolveAttachment { .. } => 3,
                C::BindBuffer { .. } => 4,
                C::BindTexture { .. } | C::BindSampler(..) => 5,
                C::SetProgram(..) => 6,
                C::SetVertexAttribute { .. } | C::UnsetVertexAttribute(..) | C::SetVertexBuffer { .. } | C::SetIndexBuffer(..) => 7,
                C::ResetFramebuffer { .. } | C::BindAttachment { .. } | C::InvalidateAttachments(..) | C::SetDrawColorBuffers(..)
                | C::ClearColorF { .. } | C::ClearColorU(..) | C::ClearColorI(..) | C::ClearDepth(..) | C::ClearStencil(..) | C::ClearDepthAndStencil(..) => 8,
                _ => 9,
            };
            self.record(kind, elapsed);
            match command {
                C::ResetFramebuffer { .. } => self.record(19, elapsed),
                C::BindAttachment { .. } => self.record(20, elapsed),
                C::ClearColorF { .. } | C::ClearColorU(..) | C::ClearColorI(..) | C::ClearDepth(..)
                | C::ClearStencil(..) | C::ClearDepthAndStencil(..) => self.record(21, elapsed),
                C::InvalidateAttachments(..) => self.record(25, elapsed),
                C::SetDrawColorBuffers(..) => self.record(26, elapsed),
                _ => (),
            }
            let detail = match command {
                C::ClearBuffer { range, .. } => Some((17, range.end - range.start)),
                C::CopyBufferToBuffer { src, dst, dst_target, copy, .. } => {
                    let detail = match (src.raw.is_some(), dst.raw.is_some()) {
                        (false, true) if *dst_target == glow::UNIFORM_BUFFER => 13,
                        (false, true) if *dst_target == glow::ELEMENT_ARRAY_BUFFER => 14,
                        (false, true) => 15,
                        (true, true) => 16,
                        _ => 18,
                    };
                    Some((detail, copy.size.get()))
                }
                _ => None,
            };
            if let Some((detail, bytes)) = detail {
                self.record(detail, elapsed);
                self.bytes[detail] += bytes;
                self.bytes[1] += bytes;
            }
        }

        pub(super) fn finish(self) {
            let mut total = TOTAL.lock();
            total.submits += 1;
            total.buffers += self.buffers;
            total.instances += self.instances;
            total.indices += self.indices;
            for i in 0..NAMES.len() {
                total.calls[i] += self.calls[i];
                total.time[i] += self.time[i];
                total.bytes[i] += self.bytes[i];
            }
            let seconds = total.since.elapsed().as_secs_f64();
            if seconds < 5.0 { return; }
            let parts: std::vec::Vec<_> = NAMES.iter().enumerate().map(|(i, name)|
                std::format!("{name}={}calls/{:.3}ms/{}B", total.calls[i], total.time[i].as_secs_f64() * 1000.0, total.bytes[i])).collect();
            log::info!(target: "wgpu_hal::gles::egl", "GLES command CPU timing: {:.3}s, {} submits, {} buffers, {} draws, {} instances, {} vertex/index elements; {}",
                seconds, total.submits, total.buffers, total.calls[0], total.instances, total.indices, parts.join(", "));
            total.since = Instant::now();
            total.calls.fill(0);
            total.time.fill(Duration::ZERO);
            total.bytes.fill(0);
            total.submits = 0;
            total.buffers = 0;
            total.instances = 0;
            total.indices = 0;
        }
    }
}

fn extract_marker<'a>(data: &'a [u8], range: &core::ops::Range<u32>) -> &'a str {
    core::str::from_utf8(&data[range.start as usize..range.end as usize]).unwrap()
}

fn to_debug_str(s: &str) -> &str {
    // The spec mentions that if the length given to debug functions is negative,
    // the implementation will access the ptr and look for a null that terminates
    // the string but some implementations will try to access the ptr even if the
    // length is 0.
    if s.is_empty() {
        "<empty>"
    } else {
        s
    }
}

fn get_2d_target(target: u32, array_layer: u32) -> u32 {
    const CUBEMAP_FACES: [u32; 6] = [
        glow::TEXTURE_CUBE_MAP_POSITIVE_X,
        glow::TEXTURE_CUBE_MAP_NEGATIVE_X,
        glow::TEXTURE_CUBE_MAP_POSITIVE_Y,
        glow::TEXTURE_CUBE_MAP_NEGATIVE_Y,
        glow::TEXTURE_CUBE_MAP_POSITIVE_Z,
        glow::TEXTURE_CUBE_MAP_NEGATIVE_Z,
    ];

    match target {
        glow::TEXTURE_2D | glow::TEXTURE_2D_MULTISAMPLE => target,
        glow::TEXTURE_CUBE_MAP => CUBEMAP_FACES[array_layer as usize],
        _ => unreachable!(),
    }
}

fn get_z_offset(target: u32, base: &crate::TextureCopyBase) -> u32 {
    match target {
        glow::TEXTURE_2D_ARRAY | glow::TEXTURE_CUBE_MAP_ARRAY => base.array_layer,
        glow::TEXTURE_3D => base.origin.z,
        _ => unreachable!(),
    }
}

impl super::Queue {
    /// Performs a manual shader clear, used as a workaround for a clearing bug on mesa
    unsafe fn perform_shader_clear(&self, gl: &glow::Context, draw_buffer: u32, color: [f32; 4]) {
        let shader_clear = self
            .shader_clear_program
            .as_ref()
            .expect("shader_clear_program should always be set if the workaround is enabled");
        unsafe { profile_gl!(gl.use_program(Some(shader_clear.program))) };
        unsafe {
            profile_gl!(gl.uniform_4_f32(
                Some(&shader_clear.color_uniform_location),
                color[0],
                color[1],
                color[2],
                color[3],
            ))
        };
        unsafe { profile_gl!(gl.disable(glow::DEPTH_TEST)) };
        unsafe { profile_gl!(gl.disable(glow::STENCIL_TEST)) };
        unsafe { profile_gl!(gl.disable(glow::SCISSOR_TEST)) };
        unsafe { profile_gl!(gl.disable(glow::BLEND)) };
        unsafe { profile_gl!(gl.disable(glow::CULL_FACE)) };
        unsafe { profile_gl!(gl.draw_buffers(&[glow::COLOR_ATTACHMENT0 + draw_buffer])) };
        unsafe { profile_gl!(gl.draw_arrays(glow::TRIANGLES, 0, 3)) };

        let draw_buffer_count = self.draw_buffer_count.load(Ordering::Relaxed);
        if draw_buffer_count != 0 {
            // Reset the draw buffers to what they were before the clear
            let indices = (0..draw_buffer_count as u32)
                .map(|i| glow::COLOR_ATTACHMENT0 + i)
                .collect::<ArrayVec<_, { crate::MAX_COLOR_ATTACHMENTS }>>();
            unsafe { profile_gl!(gl.draw_buffers(&indices)) };
        }
    }

    unsafe fn reset_state(&self, gl: &glow::Context, keep_draw_framebuffer: bool) {
        unsafe { profile_gl!(gl.use_program(None)) };
        // Render passes bind their draw target in ResetFramebuffer; blits bind
        // both targets explicitly. Keep DRAW to avoid ending the previous tile
        // job merely for a command-buffer boundary. READ still resets here.
        unsafe { profile_gl!(gl.bind_framebuffer(if keep_draw_framebuffer { glow::READ_FRAMEBUFFER } else { glow::FRAMEBUFFER }, None)) };
        unsafe { profile_gl!(gl.disable(glow::DEPTH_TEST)) };
        unsafe { profile_gl!(gl.disable(glow::STENCIL_TEST)) };
        unsafe { profile_gl!(gl.disable(glow::SCISSOR_TEST)) };
        unsafe { profile_gl!(gl.disable(glow::BLEND)) };
        unsafe { profile_gl!(gl.disable(glow::CULL_FACE)) };
        unsafe { profile_gl!(gl.disable(glow::POLYGON_OFFSET_FILL)) };
        unsafe { profile_gl!(gl.disable(glow::SAMPLE_ALPHA_TO_COVERAGE)) };
        if self.features.contains(wgt::Features::DEPTH_CLIP_CONTROL) {
            unsafe { profile_gl!(gl.disable(glow::DEPTH_CLAMP)) };
        }

        unsafe { profile_gl!(gl.bind_buffer(glow::ELEMENT_ARRAY_BUFFER, None)) };
        let mut current_index_buffer = self.current_index_buffer.lock();
        *current_index_buffer = None;
    }

    unsafe fn set_attachment(
        &self,
        gl: &glow::Context,
        fbo_target: u32,
        attachment: u32,
        view: &super::TextureView,
        depth_slice: Option<u32>,
        sample_count: u32,
    ) {
        match view.inner {
            super::TextureInner::Renderbuffer { raw } => {
                unsafe {
                    profile_gl!(gl.framebuffer_renderbuffer(
                        fbo_target,
                        attachment,
                        glow::RENDERBUFFER,
                        Some(raw),
                    ))
                };
            }
            super::TextureInner::DefaultRenderbuffer => panic!("Unexpected default RBO"),
            super::TextureInner::Texture { raw, target } => {
                let num_layers = view.array_layers.end - view.array_layers.start;
                if num_layers > 1 {
                    #[cfg(webgl)]
                    unsafe {
                        profile_gl!(gl.framebuffer_texture_multiview_ovr(
                            fbo_target,
                            attachment,
                            Some(raw),
                            view.mip_levels.start as i32,
                            view.array_layers.start as i32,
                            num_layers as i32,
                        ))
                    };
                } else if is_layered_target(target) {
                    let layer = if target == glow::TEXTURE_3D {
                        depth_slice.unwrap() as i32
                    } else {
                        view.array_layers.start as i32
                    };
                    unsafe {
                        profile_gl!(gl.framebuffer_texture_layer(
                            fbo_target,
                            attachment,
                            Some(raw),
                            view.mip_levels.start as i32,
                            layer,
                        ))
                    };
                } else {
                    unsafe {
                        assert_eq!(view.mip_levels.len(), 1);
                        if sample_count != 1 && target != glow::TEXTURE_2D_MULTISAMPLE {
                            profile_gl!(gl.framebuffer_texture_2d_multisample(
                                fbo_target,
                                attachment,
                                get_2d_target(target, view.array_layers.start),
                                Some(raw),
                                view.mip_levels.start as i32,
                                sample_count as i32,
                            ))
                        } else {
                            profile_gl!(gl.framebuffer_texture_2d(
                                fbo_target,
                                attachment,
                                get_2d_target(target, view.array_layers.start),
                                Some(raw),
                                view.mip_levels.start as i32,
                            ))
                        }
                    };
                }
            }
            #[cfg(webgl)]
            super::TextureInner::ExternalFramebuffer { ref inner } => unsafe {
                profile_gl!(gl.bind_external_framebuffer(glow::FRAMEBUFFER, inner));
            },
            #[cfg(native)]
            super::TextureInner::ExternalNativeFramebuffer { ref inner } => unsafe {
                profile_gl!(gl.bind_framebuffer(glow::FRAMEBUFFER, Some(*inner)));
            },
        }
    }

    unsafe fn process(
        &self,
        gl: &glow::Context,
        command: &C,
        #[cfg_attr(target_arch = "wasm32", allow(unused))] data_bytes: &[u8],
        queries: &[glow::Query],
        pass_framebuffer: (glow::Framebuffer, bool),
    ) {
        let (draw_fbo, immutable_attachments) = pass_framebuffer;
        match *command {
            C::Draw {
                topology,
                first_vertex,
                vertex_count,
                instance_count,
                first_instance,
                ref first_instance_location,
            } => {
                let supports_full_instancing = self
                    .shared
                    .private_caps
                    .contains(PrivateCapabilities::FULLY_FEATURED_INSTANCING);

                if supports_full_instancing {
                    unsafe {
                        profile_gl!(gl.draw_arrays_instanced_base_instance(
                            topology,
                            first_vertex as i32,
                            vertex_count as i32,
                            instance_count as i32,
                            first_instance,
                        ))
                    }
                } else {
                    unsafe {
                        profile_gl!(gl.uniform_1_u32(first_instance_location.as_ref(), first_instance));
                    }

                    // Don't use `gl.draw_arrays` for `instance_count == 1`.
                    // Angle has a bug where it doesn't consider the instance divisor when `DYNAMIC_DRAW` is used in `draw_arrays`.
                    // See https://github.com/gfx-rs/wgpu/issues/3578
                    unsafe {
                        profile_gl!(gl.draw_arrays_instanced(
                            topology,
                            first_vertex as i32,
                            vertex_count as i32,
                            instance_count as i32,
                        ))
                    }
                };
            }
            C::DrawIndexed {
                topology,
                index_type,
                index_count,
                index_offset,
                base_vertex,
                first_instance,
                instance_count,
                ref first_instance_location,
            } => {
                let supports_full_instancing = self
                    .shared
                    .private_caps
                    .contains(PrivateCapabilities::FULLY_FEATURED_INSTANCING);

                if supports_full_instancing {
                    unsafe {
                        profile_gl!(gl.draw_elements_instanced_base_vertex_base_instance(
                            topology,
                            index_count as i32,
                            index_type,
                            index_offset as i32,
                            instance_count as i32,
                            base_vertex,
                            first_instance,
                        ))
                    }
                } else {
                    unsafe { profile_gl!(gl.uniform_1_u32(first_instance_location.as_ref(), first_instance)) };

                    if base_vertex == 0 {
                        unsafe {
                            // Don't use `gl.draw_elements`/`gl.draw_elements_base_vertex` for `instance_count == 1`.
                            // Angle has a bug where it doesn't consider the instance divisor when `DYNAMIC_DRAW` is used in `gl.draw_elements`/`gl.draw_elements_base_vertex`.
                            // See https://github.com/gfx-rs/wgpu/issues/3578
                            profile_gl!(gl.draw_elements_instanced(
                                topology,
                                index_count as i32,
                                index_type,
                                index_offset as i32,
                                instance_count as i32,
                            ))
                        }
                    } else {
                        // If we've gotten here, wgpu-core has already validated that this function exists via the DownlevelFlags::BASE_VERTEX feature.
                        unsafe {
                            profile_gl!(gl.draw_elements_instanced_base_vertex(
                                topology,
                                index_count as _,
                                index_type,
                                index_offset as i32,
                                instance_count as i32,
                                base_vertex,
                            ))
                        }
                    }
                }
            }
            C::DrawIndirect {
                topology,
                indirect_buf,
                indirect_offset,
                ref first_instance_location,
            } => {
                unsafe { profile_gl!(gl.uniform_1_u32(first_instance_location.as_ref(), 0)) };

                unsafe { profile_gl!(gl.bind_buffer(glow::DRAW_INDIRECT_BUFFER, Some(indirect_buf))) };
                unsafe { profile_gl!(gl.draw_arrays_indirect_offset(topology, indirect_offset as i32)) };
            }
            C::DrawIndexedIndirect {
                topology,
                index_type,
                indirect_buf,
                indirect_offset,
                ref first_instance_location,
            } => {
                unsafe { profile_gl!(gl.uniform_1_u32(first_instance_location.as_ref(), 0)) };

                unsafe { profile_gl!(gl.bind_buffer(glow::DRAW_INDIRECT_BUFFER, Some(indirect_buf))) };
                unsafe {
                    profile_gl!(gl.draw_elements_indirect_offset(topology, index_type, indirect_offset as i32))
                };
            }
            C::Dispatch(group_counts) => {
                unsafe { profile_gl!(gl.dispatch_compute(group_counts[0], group_counts[1], group_counts[2])) };
            }
            C::DispatchIndirect {
                indirect_buf,
                indirect_offset,
            } => {
                unsafe { profile_gl!(gl.bind_buffer(glow::DISPATCH_INDIRECT_BUFFER, Some(indirect_buf))) };
                unsafe { profile_gl!(gl.dispatch_compute_indirect(indirect_offset as i32)) };
            }
            C::ClearBuffer {
                ref dst,
                dst_target,
                ref range,
            } => match dst.raw {
                Some(buffer) => {
                    // When `INDEX_BUFFER_ROLE_CHANGE` isn't available, we can't copy into the
                    // index buffer from the zero buffer. This would fail in Chrome with the
                    // following message:
                    //
                    // > Cannot copy into an element buffer destination from a non-element buffer
                    // > source
                    //
                    // Instead, we'll upload zeroes into the buffer.
                    let can_use_zero_buffer = self
                        .shared
                        .private_caps
                        .contains(PrivateCapabilities::INDEX_BUFFER_ROLE_CHANGE)
                        || dst_target != glow::ELEMENT_ARRAY_BUFFER;

                    if can_use_zero_buffer {
                        unsafe { profile_gl!(gl.bind_buffer(glow::COPY_READ_BUFFER, Some(self.zero_buffer))) };
                        unsafe { profile_gl!(gl.bind_buffer(dst_target, Some(buffer))) };
                        let mut dst_offset = range.start;
                        while dst_offset < range.end {
                            let size = (range.end - dst_offset).min(super::ZERO_BUFFER_SIZE as u64);
                            unsafe {
                                profile_gl!(gl.copy_buffer_sub_data(
                                    glow::COPY_READ_BUFFER,
                                    dst_target,
                                    0,
                                    dst_offset as i32,
                                    size as i32,
                                ))
                            };
                            dst_offset += size;
                        }
                    } else {
                        unsafe { profile_gl!(gl.bind_buffer(dst_target, Some(buffer))) };
                        let zeroes = vec![0u8; (range.end - range.start) as usize];
                        unsafe {
                            profile_gl!(gl.buffer_sub_data_u8_slice(dst_target, range.start as i32, &zeroes))
                        };
                    }
                }
                None => {
                    lock(dst.data.as_ref().unwrap()).as_mut_slice()
                        [range.start as usize..range.end as usize]
                        .fill(0);
                }
            },
            C::CopyBufferToBuffer {
                ref src,
                src_target,
                ref dst,
                dst_target,
                copy,
            } => {
                let copy_src_target = glow::COPY_READ_BUFFER;
                let is_index_buffer_only_element_dst = !self
                    .shared
                    .private_caps
                    .contains(PrivateCapabilities::INDEX_BUFFER_ROLE_CHANGE)
                    && dst_target == glow::ELEMENT_ARRAY_BUFFER
                    || src_target == glow::ELEMENT_ARRAY_BUFFER;

                // WebGL not allowed to copy data from other targets to element buffer and can't copy element data to other buffers
                let copy_dst_target = if is_index_buffer_only_element_dst {
                    glow::ELEMENT_ARRAY_BUFFER
                } else {
                    glow::COPY_WRITE_BUFFER
                };
                let size = copy.size.get() as usize;
                match (src.raw, dst.raw) {
                    (Some(ref src), Some(ref dst)) => {
                        unsafe { profile_gl!(gl.bind_buffer(copy_src_target, Some(*src))) };
                        unsafe { profile_gl!(gl.bind_buffer(copy_dst_target, Some(*dst))) };
                        unsafe {
                            profile_gl!(gl.copy_buffer_sub_data(
                                copy_src_target,
                                copy_dst_target,
                                copy.src_offset as _,
                                copy.dst_offset as _,
                                copy.size.get() as _,
                            ))
                        };
                    }
                    (Some(src), None) => {
                        let mut data = lock(dst.data.as_ref().unwrap());
                        let dst_data = &mut data.as_mut_slice()
                            [copy.dst_offset as usize..copy.dst_offset as usize + size];

                        unsafe { profile_gl!(gl.bind_buffer(copy_src_target, Some(src))) };
                        unsafe {
                            self.shared.get_buffer_sub_data(
                                gl,
                                copy_src_target,
                                copy.src_offset as i32,
                                dst_data,
                            )
                        };
                    }
                    (None, Some(dst)) => {
                        let data = lock(src.data.as_ref().unwrap());
                        let src_data = &data.as_slice()
                            [copy.src_offset as usize..copy.src_offset as usize + size];
                        unsafe { profile_gl!(gl.bind_buffer(copy_dst_target, Some(dst))) };
                        unsafe {
                            profile_gl!(gl.buffer_sub_data_u8_slice(
                                copy_dst_target,
                                copy.dst_offset as i32,
                                src_data,
                            ))
                        };
                    }
                    (None, None) => {
                        todo!()
                    }
                }
                unsafe { profile_gl!(gl.bind_buffer(copy_src_target, None)) };
                if is_index_buffer_only_element_dst {
                    unsafe {
                        profile_gl!(gl.bind_buffer(
                            glow::ELEMENT_ARRAY_BUFFER,
                            *self.current_index_buffer.lock(),
                        ))
                    };
                } else {
                    unsafe { profile_gl!(gl.bind_buffer(copy_dst_target, None)) };
                }
            }
            #[cfg(webgl)]
            C::CopyExternalImageToTexture {
                ref src,
                dst,
                dst_target,
                dst_format,
                dst_premultiplication,
                ref copy,
            } => {
                const UNPACK_FLIP_Y_WEBGL: u32 =
                    web_sys::WebGl2RenderingContext::UNPACK_FLIP_Y_WEBGL;
                const UNPACK_PREMULTIPLY_ALPHA_WEBGL: u32 =
                    web_sys::WebGl2RenderingContext::UNPACK_PREMULTIPLY_ALPHA_WEBGL;

                unsafe {
                    if src.flip_y {
                        profile_gl!(gl.pixel_store_bool(UNPACK_FLIP_Y_WEBGL, true));
                    }
                    if dst_premultiplication {
                        profile_gl!(gl.pixel_store_bool(UNPACK_PREMULTIPLY_ALPHA_WEBGL, true));
                    }
                }

                unsafe { profile_gl!(gl.bind_texture(dst_target, Some(dst))) };
                let format_desc = self.shared.describe_texture_format(dst_format);
                if is_layered_target(dst_target) {
                    let z_offset = get_z_offset(dst_target, &copy.dst_base);

                    match src.source {
                        wgt::ExternalImageSource::ImageBitmap(ref b) => unsafe {
                            profile_gl!(gl.tex_sub_image_3d_with_image_bitmap(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                z_offset as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                copy.size.depth as i32,
                                format_desc.external,
                                format_desc.data_type,
                                b,
                            ));
                        },
                        wgt::ExternalImageSource::HTMLImageElement(ref i) => unsafe {
                            profile_gl!(gl.tex_sub_image_3d_with_html_image_element(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                z_offset as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                copy.size.depth as i32,
                                format_desc.external,
                                format_desc.data_type,
                                i,
                            ));
                        },
                        wgt::ExternalImageSource::HTMLVideoElement(ref v) => unsafe {
                            profile_gl!(gl.tex_sub_image_3d_with_html_video_element(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                z_offset as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                copy.size.depth as i32,
                                format_desc.external,
                                format_desc.data_type,
                                v,
                            ));
                        },
                        #[cfg(web_sys_unstable_apis)]
                        wgt::ExternalImageSource::VideoFrame(ref v) => unsafe {
                            profile_gl!(gl.tex_sub_image_3d_with_video_frame(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                z_offset as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                copy.size.depth as i32,
                                format_desc.external,
                                format_desc.data_type,
                                v,
                            ))
                        },
                        wgt::ExternalImageSource::ImageData(ref i) => unsafe {
                            profile_gl!(gl.tex_sub_image_3d_with_image_data(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                z_offset as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                copy.size.depth as i32,
                                format_desc.external,
                                format_desc.data_type,
                                i,
                            ));
                        },
                        wgt::ExternalImageSource::HTMLCanvasElement(ref c) => unsafe {
                            profile_gl!(gl.tex_sub_image_3d_with_html_canvas_element(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                z_offset as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                copy.size.depth as i32,
                                format_desc.external,
                                format_desc.data_type,
                                c,
                            ));
                        },
                        wgt::ExternalImageSource::OffscreenCanvas(_) => unreachable!(),
                    }
                } else {
                    let dst_target = get_2d_target(dst_target, copy.dst_base.array_layer);

                    match src.source {
                        wgt::ExternalImageSource::ImageBitmap(ref b) => unsafe {
                            profile_gl!(gl.tex_sub_image_2d_with_image_bitmap_and_width_and_height(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                format_desc.external,
                                format_desc.data_type,
                                b,
                            ));
                        },
                        wgt::ExternalImageSource::HTMLImageElement(ref i) => unsafe {
                            profile_gl!(gl.tex_sub_image_2d_with_html_image_and_width_and_height(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                format_desc.external,
                                format_desc.data_type,
                                i,
                            ))
                        },
                        wgt::ExternalImageSource::HTMLVideoElement(ref v) => unsafe {
                            profile_gl!(gl.tex_sub_image_2d_with_html_video_and_width_and_height(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                format_desc.external,
                                format_desc.data_type,
                                v,
                            ))
                        },
                        #[cfg(web_sys_unstable_apis)]
                        wgt::ExternalImageSource::VideoFrame(ref v) => unsafe {
                            profile_gl!(gl.tex_sub_image_2d_with_video_frame_and_width_and_height(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                format_desc.external,
                                format_desc.data_type,
                                v,
                            ))
                        },
                        wgt::ExternalImageSource::ImageData(ref i) => unsafe {
                            profile_gl!(gl.tex_sub_image_2d_with_image_data_and_width_and_height(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                format_desc.external,
                                format_desc.data_type,
                                i,
                            ));
                        },
                        wgt::ExternalImageSource::HTMLCanvasElement(ref c) => unsafe {
                            profile_gl!(gl.tex_sub_image_2d_with_html_canvas_and_width_and_height(
                                dst_target,
                                copy.dst_base.mip_level as i32,
                                copy.dst_base.origin.x as i32,
                                copy.dst_base.origin.y as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                format_desc.external,
                                format_desc.data_type,
                                c,
                            ))
                        },
                        wgt::ExternalImageSource::OffscreenCanvas(_) => unreachable!(),
                    }
                }

                unsafe {
                    if src.flip_y {
                        profile_gl!(gl.pixel_store_bool(UNPACK_FLIP_Y_WEBGL, false));
                    }
                    if dst_premultiplication {
                        profile_gl!(gl.pixel_store_bool(UNPACK_PREMULTIPLY_ALPHA_WEBGL, false));
                    }
                }
            }
            C::CopyTextureToTexture {
                src,
                src_target,
                dst,
                dst_target,
                ref copy,
            } => {
                //TODO: handle 3D copies
                unsafe { profile_gl!(gl.bind_framebuffer(glow::READ_FRAMEBUFFER, Some(self.copy_fbo))) };
                if is_layered_target(src_target) {
                    //TODO: handle GLES without framebuffer_texture_3d
                    unsafe {
                        profile_gl!(gl.framebuffer_texture_layer(
                            glow::READ_FRAMEBUFFER,
                            glow::COLOR_ATTACHMENT0,
                            Some(src),
                            copy.src_base.mip_level as i32,
                            copy.src_base.array_layer as i32,
                        ))
                    };
                } else {
                    unsafe {
                        profile_gl!(gl.framebuffer_texture_2d(
                            glow::READ_FRAMEBUFFER,
                            glow::COLOR_ATTACHMENT0,
                            src_target,
                            Some(src),
                            copy.src_base.mip_level as i32,
                        ))
                    };
                }

                unsafe { profile_gl!(gl.bind_texture(dst_target, Some(dst))) };
                if is_layered_target(dst_target) {
                    unsafe {
                        profile_gl!(gl.copy_tex_sub_image_3d(
                            dst_target,
                            copy.dst_base.mip_level as i32,
                            copy.dst_base.origin.x as i32,
                            copy.dst_base.origin.y as i32,
                            get_z_offset(dst_target, &copy.dst_base) as i32,
                            copy.src_base.origin.x as i32,
                            copy.src_base.origin.y as i32,
                            copy.size.width as i32,
                            copy.size.height as i32,
                        ))
                    };
                } else {
                    unsafe {
                        profile_gl!(gl.copy_tex_sub_image_2d(
                            get_2d_target(dst_target, copy.dst_base.array_layer),
                            copy.dst_base.mip_level as i32,
                            copy.dst_base.origin.x as i32,
                            copy.dst_base.origin.y as i32,
                            copy.src_base.origin.x as i32,
                            copy.src_base.origin.y as i32,
                            copy.size.width as i32,
                            copy.size.height as i32,
                        ))
                    };
                }
            }
            C::CopyBufferToTexture {
                ref src,
                src_target: _,
                dst,
                dst_target,
                dst_format,
                ref copy,
            } => {
                let (block_width, block_height) = dst_format.block_dimensions();
                let block_size = dst_format.block_copy_size(None).unwrap();
                let format_desc = self.shared.describe_texture_format(dst_format);
                let row_texels = copy
                    .buffer_layout
                    .bytes_per_row
                    .map_or(0, |bpr| block_width * bpr / block_size);
                let column_texels = copy
                    .buffer_layout
                    .rows_per_image
                    .map_or(0, |rpi| block_height * rpi);

                unsafe { profile_gl!(gl.bind_texture(dst_target, Some(dst))) };
                unsafe { profile_gl!(gl.pixel_store_i32(glow::UNPACK_ROW_LENGTH, row_texels as i32)) };
                unsafe { profile_gl!(gl.pixel_store_i32(glow::UNPACK_IMAGE_HEIGHT, column_texels as i32)) };
                let mut unbind_unpack_buffer = false;
                if !dst_format.is_compressed() {
                    let buffer_data;
                    let unpack_data = match src.raw {
                        Some(buffer) => {
                            unsafe { profile_gl!(gl.bind_buffer(glow::PIXEL_UNPACK_BUFFER, Some(buffer))) };
                            unbind_unpack_buffer = true;
                            glow::PixelUnpackData::BufferOffset(copy.buffer_layout.offset as u32)
                        }
                        None => {
                            buffer_data = lock(src.data.as_ref().unwrap());
                            let src_data =
                                &buffer_data.as_slice()[copy.buffer_layout.offset as usize..];
                            glow::PixelUnpackData::Slice(Some(src_data))
                        }
                    };
                    if is_layered_target(dst_target) {
                        unsafe {
                            profile_gl!(gl.tex_sub_image_3d(
                                dst_target,
                                copy.texture_base.mip_level as i32,
                                copy.texture_base.origin.x as i32,
                                copy.texture_base.origin.y as i32,
                                get_z_offset(dst_target, &copy.texture_base) as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                copy.size.depth as i32,
                                format_desc.external,
                                format_desc.data_type,
                                unpack_data,
                            ))
                        };
                    } else {
                        unsafe {
                            profile_gl!(gl.tex_sub_image_2d(
                                get_2d_target(dst_target, copy.texture_base.array_layer),
                                copy.texture_base.mip_level as i32,
                                copy.texture_base.origin.x as i32,
                                copy.texture_base.origin.y as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                format_desc.external,
                                format_desc.data_type,
                                unpack_data,
                            ))
                        };
                    }
                } else {
                    let bytes_per_row = copy
                        .buffer_layout
                        .bytes_per_row
                        .unwrap_or(copy.size.width * block_size);
                    let minimum_rows_per_image = copy.size.height.div_ceil(block_height);
                    let rows_per_image = copy
                        .buffer_layout
                        .rows_per_image
                        .unwrap_or(minimum_rows_per_image);

                    let bytes_per_image = bytes_per_row * rows_per_image;
                    let minimum_bytes_per_image = bytes_per_row * minimum_rows_per_image;
                    let bytes_in_upload =
                        (bytes_per_image * (copy.size.depth - 1)) + minimum_bytes_per_image;
                    let offset = copy.buffer_layout.offset as u32;

                    let buffer_data;
                    let unpack_data = match src.raw {
                        Some(buffer) => {
                            unsafe { profile_gl!(gl.bind_buffer(glow::PIXEL_UNPACK_BUFFER, Some(buffer))) };
                            unbind_unpack_buffer = true;
                            glow::CompressedPixelUnpackData::BufferRange(
                                offset..offset + bytes_in_upload,
                            )
                        }
                        None => {
                            buffer_data = lock(src.data.as_ref().unwrap());
                            let src_data = &buffer_data.as_slice()
                                [(offset as usize)..(offset + bytes_in_upload) as usize];
                            glow::CompressedPixelUnpackData::Slice(src_data)
                        }
                    };

                    if is_layered_target(dst_target) {
                        unsafe {
                            profile_gl!(gl.compressed_tex_sub_image_3d(
                                dst_target,
                                copy.texture_base.mip_level as i32,
                                copy.texture_base.origin.x as i32,
                                copy.texture_base.origin.y as i32,
                                get_z_offset(dst_target, &copy.texture_base) as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                copy.size.depth as i32,
                                format_desc.internal,
                                unpack_data,
                            ))
                        };
                    } else {
                        unsafe {
                            profile_gl!(gl.compressed_tex_sub_image_2d(
                                get_2d_target(dst_target, copy.texture_base.array_layer),
                                copy.texture_base.mip_level as i32,
                                copy.texture_base.origin.x as i32,
                                copy.texture_base.origin.y as i32,
                                copy.size.width as i32,
                                copy.size.height as i32,
                                format_desc.internal,
                                unpack_data,
                            ))
                        };
                    }
                }
                if unbind_unpack_buffer {
                    unsafe { profile_gl!(gl.bind_buffer(glow::PIXEL_UNPACK_BUFFER, None)) };
                }
            }
            C::CopyTextureToBuffer {
                src,
                src_target,
                src_format,
                ref dst,
                dst_target: _,
                ref copy,
            } => {
                let block_size = src_format.block_copy_size(None).unwrap();
                if src_format.is_compressed() {
                    log::error!("Not implemented yet: compressed texture copy to buffer");
                    return;
                }
                if src_target == glow::TEXTURE_CUBE_MAP
                    || src_target == glow::TEXTURE_CUBE_MAP_ARRAY
                {
                    log::error!("Not implemented yet: cubemap texture copy to buffer");
                    return;
                }
                let format_desc = self.shared.describe_texture_format(src_format);
                let row_texels = copy
                    .buffer_layout
                    .bytes_per_row
                    .map_or(copy.size.width, |bpr| bpr / block_size);
                let column_texels = copy
                    .buffer_layout
                    .rows_per_image
                    .unwrap_or(copy.size.height);

                unsafe { profile_gl!(gl.bind_framebuffer(glow::READ_FRAMEBUFFER, Some(self.copy_fbo))) };

                let read_pixels = |offset| {
                    let mut buffer_data;
                    let unpack_data = match dst.raw {
                        Some(buffer) => {
                            unsafe { profile_gl!(gl.pixel_store_i32(glow::PACK_ROW_LENGTH, row_texels as i32)) };
                            unsafe { profile_gl!(gl.bind_buffer(glow::PIXEL_PACK_BUFFER, Some(buffer))) };
                            glow::PixelPackData::BufferOffset(offset as u32)
                        }
                        None => {
                            buffer_data = lock(dst.data.as_ref().unwrap());
                            let dst_data = &mut buffer_data.as_mut_slice()[offset as usize..];
                            glow::PixelPackData::Slice(Some(dst_data))
                        }
                    };
                    unsafe {
                        profile_gl!(gl.read_pixels(
                            copy.texture_base.origin.x as i32,
                            copy.texture_base.origin.y as i32,
                            copy.size.width as i32,
                            copy.size.height as i32,
                            format_desc.external,
                            format_desc.data_type,
                            unpack_data,
                        ))
                    };
                };

                match src_target {
                    glow::TEXTURE_2D => {
                        unsafe {
                            profile_gl!(gl.framebuffer_texture_2d(
                                glow::READ_FRAMEBUFFER,
                                glow::COLOR_ATTACHMENT0,
                                src_target,
                                Some(src),
                                copy.texture_base.mip_level as i32,
                            ))
                        };
                        read_pixels(copy.buffer_layout.offset);
                    }
                    glow::TEXTURE_2D_ARRAY => {
                        unsafe {
                            profile_gl!(gl.framebuffer_texture_layer(
                                glow::READ_FRAMEBUFFER,
                                glow::COLOR_ATTACHMENT0,
                                Some(src),
                                copy.texture_base.mip_level as i32,
                                copy.texture_base.array_layer as i32,
                            ))
                        };
                        read_pixels(copy.buffer_layout.offset);
                    }
                    glow::TEXTURE_3D => {
                        for z in copy.texture_base.origin.z..copy.size.depth {
                            unsafe {
                                profile_gl!(gl.framebuffer_texture_layer(
                                    glow::READ_FRAMEBUFFER,
                                    glow::COLOR_ATTACHMENT0,
                                    Some(src),
                                    copy.texture_base.mip_level as i32,
                                    z as i32,
                                ))
                            };
                            let offset = copy.buffer_layout.offset
                                + (z * block_size * row_texels * column_texels) as u64;
                            read_pixels(offset);
                        }
                    }
                    glow::TEXTURE_CUBE_MAP | glow::TEXTURE_CUBE_MAP_ARRAY => unimplemented!(),
                    _ => unreachable!(),
                }
            }
            C::SetIndexBuffer(buffer) => {
                unsafe { profile_gl!(gl.bind_buffer(glow::ELEMENT_ARRAY_BUFFER, Some(buffer))) };
                let mut current_index_buffer = self.current_index_buffer.lock();
                *current_index_buffer = Some(buffer);
            }
            C::BeginQuery(query, target) => {
                unsafe { profile_gl!(gl.begin_query(target, query)) };
            }
            C::EndQuery(target) => {
                unsafe { profile_gl!(gl.end_query(target)) };
            }
            C::TimestampQuery(query) => {
                unsafe { profile_gl!(gl.query_counter(query, glow::TIMESTAMP)) };
            }
            C::CopyQueryResults {
                ref query_range,
                ref dst,
                dst_target,
                dst_offset,
            } => {
                if self
                    .shared
                    .private_caps
                    .contains(PrivateCapabilities::QUERY_BUFFERS)
                    && dst.raw.is_some()
                {
                    unsafe {
                        // We're assuming that the only relevant queries are 8 byte timestamps or
                        // occlusion tests.
                        let query_size = 8;

                        let query_range_size = query_size * query_range.len();

                        let buffer = profile_gl!(gl.create_buffer()).ok();
                        profile_gl!(gl.bind_buffer(glow::QUERY_BUFFER, buffer));
                        profile_gl!(gl.buffer_data_size(
                            glow::QUERY_BUFFER,
                            query_range_size as _,
                            glow::STREAM_COPY,
                        ));

                        for (i, &query) in queries
                            [query_range.start as usize..query_range.end as usize]
                            .iter()
                            .enumerate()
                        {
                            profile_gl!(gl.get_query_parameter_u64_with_offset(
                                query,
                                glow::QUERY_RESULT,
                                query_size * i,
                            ))
                        }
                        profile_gl!(gl.bind_buffer(dst_target, dst.raw));
                        profile_gl!(gl.copy_buffer_sub_data(
                            glow::QUERY_BUFFER,
                            dst_target,
                            0,
                            dst_offset as _,
                            query_range_size as _,
                        ));
                        if let Some(buffer) = buffer {
                            profile_gl!(gl.delete_buffer(buffer))
                        }
                    }
                } else {
                    let mut temp_query_results = self.temp_query_results.lock();
                    temp_query_results.clear();
                    for &query in
                        queries[query_range.start as usize..query_range.end as usize].iter()
                    {
                        let mut result: u64 = 0;
                        unsafe {
                            if self
                                .shared
                                .private_caps
                                .contains(PrivateCapabilities::QUERY_64BIT)
                            {
                                let result: *mut u64 = &mut result;
                                profile_gl!(gl.get_query_parameter_u64_with_offset(
                                    query,
                                    glow::QUERY_RESULT,
                                    result as usize,
                                ))
                            } else {
                                result =
                                    profile_gl!(gl.get_query_parameter_u32(query, glow::QUERY_RESULT)) as u64;
                            }
                        };
                        temp_query_results.push(result);
                    }
                    let query_data = bytemuck::cast_slice(&temp_query_results);
                    match dst.raw {
                        Some(buffer) => {
                            unsafe { profile_gl!(gl.bind_buffer(dst_target, Some(buffer))) };
                            unsafe {
                                profile_gl!(gl.buffer_sub_data_u8_slice(
                                    dst_target,
                                    dst_offset as i32,
                                    query_data,
                                ))
                            };
                        }
                        None => {
                            let data = &mut lock(dst.data.as_ref().unwrap());
                            let len = query_data.len().min(data.len());
                            data[..len].copy_from_slice(&query_data[..len]);
                        }
                    }
                }
            }
            C::ResetFramebuffer { is_default } => {
                if is_default {
                    unsafe { profile_gl!(gl.bind_framebuffer(glow::DRAW_FRAMEBUFFER, None)) };
                } else {
                    unsafe { profile_gl!(gl.bind_framebuffer(glow::DRAW_FRAMEBUFFER, Some(draw_fbo))) };
                    if !immutable_attachments {
                        unsafe {
                            profile_gl!(gl.framebuffer_texture_2d(
                                glow::DRAW_FRAMEBUFFER,
                                glow::DEPTH_STENCIL_ATTACHMENT,
                                glow::TEXTURE_2D,
                                None,
                                0,
                            ))
                        };
                        for i in 0..self.shared.limits.max_color_attachments {
                            let target = glow::COLOR_ATTACHMENT0 + i;
                            unsafe {
                                profile_gl!(gl.framebuffer_texture_2d(
                                    glow::DRAW_FRAMEBUFFER,
                                    target,
                                    glow::TEXTURE_2D,
                                    None,
                                    0,
                                ))
                            };
                        }
                    }
                }
                unsafe { profile_gl!(gl.color_mask(true, true, true, true)) };
                unsafe { profile_gl!(gl.depth_mask(true)) };
                unsafe { profile_gl!(gl.stencil_mask(!0)) };
                unsafe { profile_gl!(gl.disable(glow::DEPTH_TEST)) };
                unsafe { profile_gl!(gl.disable(glow::STENCIL_TEST)) };
                unsafe { profile_gl!(gl.disable(glow::SCISSOR_TEST)) };
            }
            C::BindAttachment {
                attachment,
                ref view,
                depth_slice,
                sample_count,
            } => {
                if !immutable_attachments {
                    unsafe {
                        self.set_attachment(gl, glow::DRAW_FRAMEBUFFER, attachment, view, depth_slice, sample_count)
                    };
                }
            }
            C::ResolveAttachment {
                attachment,
                ref dst,
                ref size,
            } => {
                unsafe { profile_gl!(gl.bind_framebuffer(glow::READ_FRAMEBUFFER, Some(draw_fbo))) };
                unsafe { profile_gl!(gl.read_buffer(attachment)) };
                unsafe { profile_gl!(gl.bind_framebuffer(glow::DRAW_FRAMEBUFFER, Some(self.copy_fbo))) };
                unsafe {
                    self.set_attachment(
                        gl,
                        glow::DRAW_FRAMEBUFFER,
                        glow::COLOR_ATTACHMENT0,
                        dst,
                        None,
                        1,
                    )
                };
                unsafe {
                    profile_gl!(gl.blit_framebuffer(
                        0,
                        0,
                        size.width as i32,
                        size.height as i32,
                        0,
                        0,
                        size.width as i32,
                        size.height as i32,
                        glow::COLOR_BUFFER_BIT,
                        glow::NEAREST,
                    ))
                };
                unsafe { profile_gl!(gl.bind_framebuffer(glow::READ_FRAMEBUFFER, None)) };
                unsafe { profile_gl!(gl.bind_framebuffer(glow::DRAW_FRAMEBUFFER, Some(draw_fbo))) };
            }
            C::InvalidateAttachments(ref list) => {
                if self
                    .shared
                    .private_caps
                    .contains(PrivateCapabilities::INVALIDATE_FRAMEBUFFER)
                {
                    unsafe { profile_gl!(gl.invalidate_framebuffer(glow::DRAW_FRAMEBUFFER, list)) };
                }
            }
            C::SetDrawColorBuffers(count) => {
                self.draw_buffer_count.store(count, Ordering::Relaxed);
                let indices = (0..count as u32)
                    .map(|i| glow::COLOR_ATTACHMENT0 + i)
                    .collect::<ArrayVec<_, { crate::MAX_COLOR_ATTACHMENTS }>>();
                unsafe { profile_gl!(gl.draw_buffers(&indices)) };
            }
            C::ClearColorF {
                draw_buffer,
                ref color,
                is_srgb,
            } => {
                if self
                    .shared
                    .workarounds
                    .contains(super::Workarounds::MESA_I915_SRGB_SHADER_CLEAR)
                    && is_srgb
                {
                    unsafe { self.perform_shader_clear(gl, draw_buffer, *color) };
                } else {
                    unsafe { profile_gl!(gl.clear_buffer_f32_slice(glow::COLOR, draw_buffer, color)) };
                }
            }
            C::ClearColorU(draw_buffer, ref color) => {
                unsafe { profile_gl!(gl.clear_buffer_u32_slice(glow::COLOR, draw_buffer, color)) };
            }
            C::ClearColorI(draw_buffer, ref color) => {
                unsafe { profile_gl!(gl.clear_buffer_i32_slice(glow::COLOR, draw_buffer, color)) };
            }
            C::ClearDepth(depth) => {
                // Prefer `clear` as `clear_buffer` functions have issues on Sandy Bridge
                // on Windows.
                unsafe {
                    profile_gl!(gl.clear_depth_f32(depth));
                    profile_gl!(gl.clear(glow::DEPTH_BUFFER_BIT));
                }
            }
            C::ClearStencil(value) => {
                // Prefer `clear` as `clear_buffer` functions have issues on Sandy Bridge
                // on Windows.
                unsafe {
                    profile_gl!(gl.clear_stencil(value as i32));
                    profile_gl!(gl.clear(glow::STENCIL_BUFFER_BIT));
                }
            }
            C::ClearDepthAndStencil(depth, stencil_value) => {
                // Prefer `clear` as `clear_buffer` functions have issues on Sandy Bridge
                // on Windows.
                unsafe {
                    profile_gl!(gl.clear_depth_f32(depth));
                    profile_gl!(gl.clear_stencil(stencil_value as i32));
                    profile_gl!(gl.clear(glow::DEPTH_BUFFER_BIT | glow::STENCIL_BUFFER_BIT));
                }
            }
            C::BufferBarrier(raw, usage) => {
                let mut flags = 0;
                if usage.contains(wgt::BufferUses::VERTEX) {
                    flags |= glow::VERTEX_ATTRIB_ARRAY_BARRIER_BIT;
                    unsafe { profile_gl!(gl.bind_buffer(glow::ARRAY_BUFFER, Some(raw))) };
                    unsafe { profile_gl!(gl.vertex_attrib_pointer_f32(0, 1, glow::BYTE, true, 0, 0)) };
                }
                if usage.contains(wgt::BufferUses::INDEX) {
                    flags |= glow::ELEMENT_ARRAY_BARRIER_BIT;
                    unsafe { profile_gl!(gl.bind_buffer(glow::ELEMENT_ARRAY_BUFFER, Some(raw))) };
                }
                if usage.contains(wgt::BufferUses::UNIFORM) {
                    flags |= glow::UNIFORM_BARRIER_BIT;
                }
                if usage.contains(wgt::BufferUses::INDIRECT) {
                    flags |= glow::COMMAND_BARRIER_BIT;
                    unsafe { profile_gl!(gl.bind_buffer(glow::DRAW_INDIRECT_BUFFER, Some(raw))) };
                }
                if usage.contains(wgt::BufferUses::COPY_SRC) {
                    flags |= glow::PIXEL_BUFFER_BARRIER_BIT;
                    unsafe { profile_gl!(gl.bind_buffer(glow::PIXEL_UNPACK_BUFFER, Some(raw))) };
                }
                if usage.contains(wgt::BufferUses::COPY_DST) {
                    flags |= glow::PIXEL_BUFFER_BARRIER_BIT;
                    unsafe { profile_gl!(gl.bind_buffer(glow::PIXEL_PACK_BUFFER, Some(raw))) };
                }
                if usage.intersects(wgt::BufferUses::MAP_READ | wgt::BufferUses::MAP_WRITE) {
                    flags |= glow::BUFFER_UPDATE_BARRIER_BIT;
                }
                if usage.intersects(
                    wgt::BufferUses::STORAGE_READ_ONLY | wgt::BufferUses::STORAGE_READ_WRITE,
                ) {
                    flags |= glow::SHADER_STORAGE_BARRIER_BIT;
                }
                unsafe { profile_gl!(gl.memory_barrier(flags)) };
            }
            // because `STORAGE_WRITE_ONLY` and `STORAGE_READ_WRITE` are only states
            // we can transit from due OpenGL memory barriers are used to make _subsequent_
            // operations see changes from the _shader_ side. We filter out usage changes that are
            // does not comes from the shader side in `transition_textures`
            C::TextureBarrier(usage) => {
                let mut flags = 0;
                if usage.contains(wgt::TextureUses::RESOURCE) {
                    flags |= glow::TEXTURE_FETCH_BARRIER_BIT;
                }
                if usage.intersects(
                    wgt::TextureUses::STORAGE_READ_ONLY
                        | wgt::TextureUses::STORAGE_WRITE_ONLY
                        | wgt::TextureUses::STORAGE_READ_WRITE,
                ) {
                    flags |= glow::SHADER_IMAGE_ACCESS_BARRIER_BIT;
                }
                if usage.intersects(wgt::TextureUses::COPY_SRC) {
                    flags |= glow::PIXEL_BUFFER_BARRIER_BIT;
                }
                if usage.contains(wgt::TextureUses::COPY_DST) {
                    flags |= glow::TEXTURE_UPDATE_BARRIER_BIT;
                }
                if usage.intersects(
                    wgt::TextureUses::COLOR_TARGET
                        | wgt::TextureUses::DEPTH_STENCIL_READ
                        | wgt::TextureUses::DEPTH_STENCIL_WRITE,
                ) {
                    flags |= glow::FRAMEBUFFER_BARRIER_BIT;
                }
                unsafe { profile_gl!(gl.memory_barrier(flags)) };
            }
            C::SetViewport {
                ref rect,
                ref depth,
            } => {
                unsafe { profile_gl!(gl.viewport(rect.x, rect.y, rect.w, rect.h)) };
                unsafe { profile_gl!(gl.depth_range_f32(depth.start, depth.end)) };
            }
            C::SetScissor(ref rect) => {
                unsafe { profile_gl!(gl.scissor(rect.x, rect.y, rect.w, rect.h)) };
                unsafe { profile_gl!(gl.enable(glow::SCISSOR_TEST)) };
            }
            C::SetStencilFunc {
                face,
                function,
                reference,
                read_mask,
            } => {
                unsafe { profile_gl!(gl.stencil_func_separate(face, function, reference as i32, read_mask)) };
            }
            C::SetStencilOps {
                face,
                write_mask,
                ref ops,
            } => {
                unsafe { profile_gl!(gl.stencil_mask_separate(face, write_mask)) };
                unsafe { profile_gl!(gl.stencil_op_separate(face, ops.fail, ops.depth_fail, ops.pass)) };
            }
            C::SetVertexAttribute {
                buffer,
                ref buffer_desc,
                attribute_desc: ref vat,
            } => {
                unsafe { profile_gl!(gl.bind_buffer(glow::ARRAY_BUFFER, buffer)) };
                unsafe { profile_gl!(gl.enable_vertex_attrib_array(vat.location)) };

                if buffer.is_none() {
                    match vat.format_desc.attrib_kind {
                        super::VertexAttribKind::Float => unsafe {
                            profile_gl!(gl.vertex_attrib_format_f32(
                                vat.location,
                                vat.format_desc.element_count,
                                vat.format_desc.element_format,
                                true, // always normalized
                                vat.offset,
                            ))
                        },
                        super::VertexAttribKind::Integer => unsafe {
                            profile_gl!(gl.vertex_attrib_format_i32(
                                vat.location,
                                vat.format_desc.element_count,
                                vat.format_desc.element_format,
                                vat.offset,
                            ))
                        },
                    }

                    //Note: there is apparently a bug on AMD 3500U:
                    // this call is ignored if the current array is disabled.
                    unsafe { profile_gl!(gl.vertex_attrib_binding(vat.location, vat.buffer_index)) };
                } else {
                    match vat.format_desc.attrib_kind {
                        super::VertexAttribKind::Float => unsafe {
                            profile_gl!(gl.vertex_attrib_pointer_f32(
                                vat.location,
                                vat.format_desc.element_count,
                                vat.format_desc.element_format,
                                true, // always normalized
                                buffer_desc.stride as i32,
                                vat.offset as i32,
                            ))
                        },
                        super::VertexAttribKind::Integer => unsafe {
                            profile_gl!(gl.vertex_attrib_pointer_i32(
                                vat.location,
                                vat.format_desc.element_count,
                                vat.format_desc.element_format,
                                buffer_desc.stride as i32,
                                vat.offset as i32,
                            ))
                        },
                    }
                    unsafe { profile_gl!(gl.vertex_attrib_divisor(vat.location, buffer_desc.step as u32)) };
                }
            }
            C::UnsetVertexAttribute(location) => {
                unsafe { profile_gl!(gl.disable_vertex_attrib_array(location)) };
            }
            C::SetVertexBuffer {
                index,
                ref buffer,
                ref buffer_desc,
            } => {
                unsafe { profile_gl!(gl.vertex_binding_divisor(index, buffer_desc.step as u32)) };
                unsafe {
                    profile_gl!(gl.bind_vertex_buffer(
                        index,
                        Some(buffer.raw),
                        buffer.offset as i32,
                        buffer_desc.stride as i32,
                    ))
                };
            }
            C::SetDepth(ref depth) => {
                unsafe { profile_gl!(gl.depth_func(depth.function)) };
                unsafe { profile_gl!(gl.depth_mask(depth.mask)) };
            }
            C::SetDepthBias(bias) => {
                if bias.is_enabled() {
                    unsafe { profile_gl!(gl.enable(glow::POLYGON_OFFSET_FILL)) };
                    unsafe { profile_gl!(gl.polygon_offset(bias.slope_scale, bias.constant as f32)) };
                } else {
                    unsafe { profile_gl!(gl.disable(glow::POLYGON_OFFSET_FILL)) };
                }
            }
            C::ConfigureDepthStencil(aspects) => {
                if aspects.contains(crate::FormatAspects::DEPTH) {
                    unsafe { profile_gl!(gl.enable(glow::DEPTH_TEST)) };
                } else {
                    unsafe { profile_gl!(gl.disable(glow::DEPTH_TEST)) };
                }
                if aspects.contains(crate::FormatAspects::STENCIL) {
                    unsafe { profile_gl!(gl.enable(glow::STENCIL_TEST)) };
                } else {
                    unsafe { profile_gl!(gl.disable(glow::STENCIL_TEST)) };
                }
            }
            C::SetAlphaToCoverage(enabled) => {
                if enabled {
                    unsafe { profile_gl!(gl.enable(glow::SAMPLE_ALPHA_TO_COVERAGE)) };
                } else {
                    unsafe { profile_gl!(gl.disable(glow::SAMPLE_ALPHA_TO_COVERAGE)) };
                }
            }
            C::SetProgram(program) => {
                unsafe { profile_gl!(gl.use_program(Some(program))) };
            }
            C::SetPrimitive(ref state) => {
                unsafe { profile_gl!(gl.front_face(state.front_face)) };
                if state.cull_face != 0 {
                    unsafe { profile_gl!(gl.enable(glow::CULL_FACE)) };
                    unsafe { profile_gl!(gl.cull_face(state.cull_face)) };
                } else {
                    unsafe { profile_gl!(gl.disable(glow::CULL_FACE)) };
                }
                if self.features.contains(wgt::Features::DEPTH_CLIP_CONTROL) {
                    //Note: this is a bit tricky, since we are controlling the clip, not the clamp.
                    if state.unclipped_depth {
                        unsafe { profile_gl!(gl.enable(glow::DEPTH_CLAMP)) };
                    } else {
                        unsafe { profile_gl!(gl.disable(glow::DEPTH_CLAMP)) };
                    }
                }
                // POLYGON_MODE_LINE also implies POLYGON_MODE_POINT
                if self.features.contains(wgt::Features::POLYGON_MODE_LINE) {
                    unsafe { profile_gl!(gl.polygon_mode(glow::FRONT_AND_BACK, state.polygon_mode)) };
                }
            }
            C::SetBlendConstant(c) => {
                unsafe { profile_gl!(gl.blend_color(c[0], c[1], c[2], c[3])) };
            }
            C::SetColorTarget {
                draw_buffer_index,
                desc: super::ColorTargetDesc { mask, ref blend },
            } => {
                use wgt::ColorWrites as Cw;
                if let Some(index) = draw_buffer_index {
                    unsafe {
                        profile_gl!(gl.color_mask_draw_buffer(
                            index,
                            mask.contains(Cw::RED),
                            mask.contains(Cw::GREEN),
                            mask.contains(Cw::BLUE),
                            mask.contains(Cw::ALPHA),
                        ))
                    };
                    if let Some(ref blend) = *blend {
                        unsafe { profile_gl!(gl.enable_draw_buffer(glow::BLEND, index)) };
                        if blend.color != blend.alpha {
                            unsafe {
                                profile_gl!(gl.blend_equation_separate_draw_buffer(
                                    index,
                                    blend.color.equation,
                                    blend.alpha.equation,
                                ))
                            };
                            unsafe {
                                profile_gl!(gl.blend_func_separate_draw_buffer(
                                    index,
                                    blend.color.src,
                                    blend.color.dst,
                                    blend.alpha.src,
                                    blend.alpha.dst,
                                ))
                            };
                        } else {
                            unsafe { profile_gl!(gl.blend_equation_draw_buffer(index, blend.color.equation)) };
                            unsafe {
                                profile_gl!(gl.blend_func_draw_buffer(index, blend.color.src, blend.color.dst))
                            };
                        }
                    } else {
                        unsafe { profile_gl!(gl.disable_draw_buffer(glow::BLEND, index)) };
                    }
                } else {
                    unsafe {
                        profile_gl!(gl.color_mask(
                            mask.contains(Cw::RED),
                            mask.contains(Cw::GREEN),
                            mask.contains(Cw::BLUE),
                            mask.contains(Cw::ALPHA),
                        ))
                    };
                    if let Some(ref blend) = *blend {
                        unsafe { profile_gl!(gl.enable(glow::BLEND)) };
                        if blend.color != blend.alpha {
                            unsafe {
                                profile_gl!(gl.blend_equation_separate(
                                    blend.color.equation,
                                    blend.alpha.equation,
                                ))
                            };
                            unsafe {
                                profile_gl!(gl.blend_func_separate(
                                    blend.color.src,
                                    blend.color.dst,
                                    blend.alpha.src,
                                    blend.alpha.dst,
                                ))
                            };
                        } else {
                            unsafe { profile_gl!(gl.blend_equation(blend.color.equation)) };
                            unsafe { profile_gl!(gl.blend_func(blend.color.src, blend.color.dst)) };
                        }
                    } else {
                        unsafe { profile_gl!(gl.disable(glow::BLEND)) };
                    }
                }
            }
            C::BindBuffer {
                target,
                slot,
                buffer,
                offset,
                size,
            } => {
                unsafe { profile_gl!(gl.bind_buffer_range(target, slot, Some(buffer), offset, size)) };
            }
            C::BindSampler(texture_index, sampler) => {
                unsafe { profile_gl!(gl.bind_sampler(texture_index, sampler)) };
            }
            C::BindTexture {
                slot,
                texture,
                target,
                aspects,
                ref mip_levels,
            } => {
                unsafe { profile_gl!(gl.active_texture(glow::TEXTURE0 + slot)) };
                unsafe { profile_gl!(gl.bind_texture(target, Some(texture))) };

                // Multisample textures have no mip/filter parameters.
                if target != glow::TEXTURE_2D_MULTISAMPLE {
                    unsafe {
                        profile_gl!(gl.tex_parameter_i32(target, glow::TEXTURE_BASE_LEVEL, mip_levels.start as i32))
                    };
                    unsafe {
                        profile_gl!(gl.tex_parameter_i32(
                            target,
                            glow::TEXTURE_MAX_LEVEL,
                            (mip_levels.end - 1) as i32,
                        ))
                    };

                    let version = gl.version();
                    let is_min_es_3_1 = version.is_embedded && (version.major, version.minor) >= (3, 1);
                    let is_min_4_3 = !version.is_embedded && (version.major, version.minor) >= (4, 3);
                    if is_min_es_3_1 || is_min_4_3 {
                        let mode = match aspects {
                            crate::FormatAspects::DEPTH => Some(glow::DEPTH_COMPONENT),
                            crate::FormatAspects::STENCIL => Some(glow::STENCIL_INDEX),
                            _ => None,
                        };
                        if let Some(mode) = mode {
                            unsafe {
                                profile_gl!(gl.tex_parameter_i32(
                                    target,
                                    glow::DEPTH_STENCIL_TEXTURE_MODE,
                                    mode as _,
                                ))
                            };
                        }
                    }
                }
            }
            C::BindImage { slot, ref binding } => {
                unsafe {
                    profile_gl!(gl.bind_image_texture(
                        slot,
                        Some(binding.raw),
                        binding.mip_level as i32,
                        binding.array_layer.is_none(),
                        binding.array_layer.unwrap_or_default() as i32,
                        binding.access,
                        binding.format,
                    ))
                };
            }
            C::InsertDebugMarker(ref range) => {
                let marker = extract_marker(data_bytes, range);
                unsafe {
                    if self
                        .shared
                        .private_caps
                        .contains(PrivateCapabilities::DEBUG_FNS)
                    {
                        profile_gl!(gl.debug_message_insert(
                            glow::DEBUG_SOURCE_APPLICATION,
                            glow::DEBUG_TYPE_MARKER,
                            DEBUG_ID,
                            glow::DEBUG_SEVERITY_NOTIFICATION,
                            to_debug_str(marker),
                        ))
                    }
                };
            }
            C::PushDebugGroup(ref range) => {
                let marker = extract_marker(data_bytes, range);
                unsafe {
                    if self
                        .shared
                        .private_caps
                        .contains(PrivateCapabilities::DEBUG_FNS)
                    {
                        profile_gl!(gl.push_debug_group(
                            glow::DEBUG_SOURCE_APPLICATION,
                            DEBUG_ID,
                            to_debug_str(marker),
                        ))
                    }
                };
            }
            C::PopDebugGroup => {
                unsafe {
                    if self
                        .shared
                        .private_caps
                        .contains(PrivateCapabilities::DEBUG_FNS)
                    {
                        profile_gl!(gl.pop_debug_group())
                    }
                };
            }
            C::SetImmediates {
                ref uniform,
                offset,
            } => {
                fn get_data<T, const COUNT: usize>(data: &[u8], offset: u32) -> [T; COUNT]
                where
                    [T; COUNT]: bytemuck::AnyBitPattern,
                {
                    let data_required = size_of::<T>() * COUNT;
                    let raw = &data[(offset as usize)..][..data_required];
                    bytemuck::pod_read_unaligned(raw)
                }

                let location = Some(&uniform.location);

                match uniform.ty {
                    //
                    // --- Float 1-4 Component ---
                    //
                    naga::TypeInner::Scalar(naga::Scalar::F32) => {
                        let data = get_data::<f32, 1>(data_bytes, offset)[0];
                        unsafe { profile_gl!(gl.uniform_1_f32(location, data)) };
                    }
                    naga::TypeInner::Vector {
                        size: naga::VectorSize::Bi,
                        scalar: naga::Scalar::F32,
                    } => {
                        let data = &get_data::<f32, 2>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_2_f32_slice(location, data)) };
                    }
                    naga::TypeInner::Vector {
                        size: naga::VectorSize::Tri,
                        scalar: naga::Scalar::F32,
                    } => {
                        let data = &get_data::<f32, 3>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_3_f32_slice(location, data)) };
                    }
                    naga::TypeInner::Vector {
                        size: naga::VectorSize::Quad,
                        scalar: naga::Scalar::F32,
                    } => {
                        let data = &get_data::<f32, 4>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_4_f32_slice(location, data)) };
                    }

                    //
                    // --- Int 1-4 Component ---
                    //
                    naga::TypeInner::Scalar(naga::Scalar::I32) => {
                        let data = get_data::<i32, 1>(data_bytes, offset)[0];
                        unsafe { profile_gl!(gl.uniform_1_i32(location, data)) };
                    }
                    naga::TypeInner::Vector {
                        size: naga::VectorSize::Bi,
                        scalar: naga::Scalar::I32,
                    } => {
                        let data = &get_data::<i32, 2>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_2_i32_slice(location, data)) };
                    }
                    naga::TypeInner::Vector {
                        size: naga::VectorSize::Tri,
                        scalar: naga::Scalar::I32,
                    } => {
                        let data = &get_data::<i32, 3>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_3_i32_slice(location, data)) };
                    }
                    naga::TypeInner::Vector {
                        size: naga::VectorSize::Quad,
                        scalar: naga::Scalar::I32,
                    } => {
                        let data = &get_data::<i32, 4>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_4_i32_slice(location, data)) };
                    }

                    //
                    // --- Uint 1-4 Component ---
                    //
                    naga::TypeInner::Scalar(naga::Scalar::U32) => {
                        let data = get_data::<u32, 1>(data_bytes, offset)[0];
                        unsafe { profile_gl!(gl.uniform_1_u32(location, data)) };
                    }
                    naga::TypeInner::Vector {
                        size: naga::VectorSize::Bi,
                        scalar: naga::Scalar::U32,
                    } => {
                        let data = &get_data::<u32, 2>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_2_u32_slice(location, data)) };
                    }
                    naga::TypeInner::Vector {
                        size: naga::VectorSize::Tri,
                        scalar: naga::Scalar::U32,
                    } => {
                        let data = &get_data::<u32, 3>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_3_u32_slice(location, data)) };
                    }
                    naga::TypeInner::Vector {
                        size: naga::VectorSize::Quad,
                        scalar: naga::Scalar::U32,
                    } => {
                        let data = &get_data::<u32, 4>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_4_u32_slice(location, data)) };
                    }

                    //
                    // --- Matrix 2xR ---
                    //
                    naga::TypeInner::Matrix {
                        columns: naga::VectorSize::Bi,
                        rows: naga::VectorSize::Bi,
                        scalar: naga::Scalar::F32,
                    } => {
                        let data = &get_data::<f32, 4>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_matrix_2_f32_slice(location, false, data)) };
                    }
                    naga::TypeInner::Matrix {
                        columns: naga::VectorSize::Bi,
                        rows: naga::VectorSize::Tri,
                        scalar: naga::Scalar::F32,
                    } => {
                        // repack 2 vec3s into 6 values.
                        let unpacked_data = &get_data::<f32, 8>(data_bytes, offset);
                        #[rustfmt::skip]
                        let packed_data = [
                            unpacked_data[0], unpacked_data[1], unpacked_data[2],
                            unpacked_data[4], unpacked_data[5], unpacked_data[6],
                        ];
                        unsafe { profile_gl!(gl.uniform_matrix_2x3_f32_slice(location, false, &packed_data)) };
                    }
                    naga::TypeInner::Matrix {
                        columns: naga::VectorSize::Bi,
                        rows: naga::VectorSize::Quad,
                        scalar: naga::Scalar::F32,
                    } => {
                        let data = &get_data::<f32, 8>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_matrix_2x4_f32_slice(location, false, data)) };
                    }

                    //
                    // --- Matrix 3xR ---
                    //
                    naga::TypeInner::Matrix {
                        columns: naga::VectorSize::Tri,
                        rows: naga::VectorSize::Bi,
                        scalar: naga::Scalar::F32,
                    } => {
                        let data = &get_data::<f32, 6>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_matrix_3x2_f32_slice(location, false, data)) };
                    }
                    naga::TypeInner::Matrix {
                        columns: naga::VectorSize::Tri,
                        rows: naga::VectorSize::Tri,
                        scalar: naga::Scalar::F32,
                    } => {
                        // repack 3 vec3s into 9 values.
                        let unpacked_data = &get_data::<f32, 12>(data_bytes, offset);
                        #[rustfmt::skip]
                        let packed_data = [
                            unpacked_data[0], unpacked_data[1], unpacked_data[2],
                            unpacked_data[4], unpacked_data[5], unpacked_data[6],
                            unpacked_data[8], unpacked_data[9], unpacked_data[10],
                        ];
                        unsafe { profile_gl!(gl.uniform_matrix_3_f32_slice(location, false, &packed_data)) };
                    }
                    naga::TypeInner::Matrix {
                        columns: naga::VectorSize::Tri,
                        rows: naga::VectorSize::Quad,
                        scalar: naga::Scalar::F32,
                    } => {
                        let data = &get_data::<f32, 12>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_matrix_3x4_f32_slice(location, false, data)) };
                    }

                    //
                    // --- Matrix 4xR ---
                    //
                    naga::TypeInner::Matrix {
                        columns: naga::VectorSize::Quad,
                        rows: naga::VectorSize::Bi,
                        scalar: naga::Scalar::F32,
                    } => {
                        let data = &get_data::<f32, 8>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_matrix_4x2_f32_slice(location, false, data)) };
                    }
                    naga::TypeInner::Matrix {
                        columns: naga::VectorSize::Quad,
                        rows: naga::VectorSize::Tri,
                        scalar: naga::Scalar::F32,
                    } => {
                        // repack 4 vec3s into 12 values.
                        let unpacked_data = &get_data::<f32, 16>(data_bytes, offset);
                        #[rustfmt::skip]
                        let packed_data = [
                            unpacked_data[0], unpacked_data[1], unpacked_data[2],
                            unpacked_data[4], unpacked_data[5], unpacked_data[6],
                            unpacked_data[8], unpacked_data[9], unpacked_data[10],
                            unpacked_data[12], unpacked_data[13], unpacked_data[14],
                        ];
                        unsafe { profile_gl!(gl.uniform_matrix_4x3_f32_slice(location, false, &packed_data)) };
                    }
                    naga::TypeInner::Matrix {
                        columns: naga::VectorSize::Quad,
                        rows: naga::VectorSize::Quad,
                        scalar: naga::Scalar::F32,
                    } => {
                        let data = &get_data::<f32, 16>(data_bytes, offset);
                        unsafe { profile_gl!(gl.uniform_matrix_4_f32_slice(location, false, data)) };
                    }
                    _ => panic!("Unsupported uniform datatype: {:?}!", uniform.ty),
                }
            }
            C::SetClipDistances {
                old_count,
                new_count,
            } => {
                // Disable clip planes that are no longer active
                for i in new_count..old_count {
                    unsafe { profile_gl!(gl.disable(glow::CLIP_DISTANCE0 + i)) };
                }

                // Enable clip planes that are now active
                for i in old_count..new_count {
                    unsafe { profile_gl!(gl.enable(glow::CLIP_DISTANCE0 + i)) };
                }
            }
        }
    }
}

impl crate::Queue for super::Queue {
    type A = super::Api;

    unsafe fn submit(
        &self,
        command_buffers: &[&super::CommandBuffer],
        _surface_textures: &[&super::Texture],
        (signal_fence, signal_value): (&mut super::Fence, crate::FenceValue),
    ) -> Result<(), crate::DeviceError> {
        #[cfg(gles_with_std)]
        let mut cpu_sample = cpu_timings::Sample::new(command_buffers.len());
        #[cfg(gles_with_std)]
        let mut finish_sample = draw_finish_timings::Sample::new();
        #[cfg(gles_with_std)]
        let lock_start = cpu_sample.as_ref().map(|_| std::time::Instant::now());
        let shared = Arc::clone(&self.shared);
        let guard = shared.context.lock();
        let gl = &guard;
        #[cfg(all(gles_with_std, not(target_arch = "wasm32")))]
        let mut framebuffer_cache = framebuffer_cache::Cache::new(gl, self);
        #[cfg_attr(not(all(gles_with_std, not(target_arch = "wasm32"))), allow(unused_mut))]
        let mut pass_framebuffer = (self.draw_fbo, false);
        #[cfg(gles_with_std)]
        if let (Some(sample), Some(start)) = (&mut cpu_sample, lock_start) { sample.record(10, start.elapsed()); }
        for cmd_buf in command_buffers.iter() {
            #[cfg(gles_with_std)]
            if let Some(sample) = &mut finish_sample { sample.reset_state(); }
            // The command encoder assumes a default state when encoding the command buffer.
            // Reset before buffers that use GL state, including when outside
            // code modified it. Empty/debug-only native ES buffers preserve
            // that state; their debug markers are still processed below.
            #[cfg(gles_with_std)]
            let reset_start = cpu_sample.as_ref().map(|_| std::time::Instant::now());
            #[cfg(all(gles_with_std, not(target_arch = "wasm32")))]
            let skip_transfer = skip_transfer_reset(gl, &cmd_buf.commands);
            #[cfg(not(all(gles_with_std, not(target_arch = "wasm32"))))]
            let skip_transfer = false;
            #[cfg(all(gles_with_std, not(target_arch = "wasm32")))]
            let skip_reset = skip_empty_reset(gl, &cmd_buf.commands) || skip_transfer;
            #[cfg(not(all(gles_with_std, not(target_arch = "wasm32"))))]
            let skip_reset = skip_transfer;
            #[cfg(all(gles_with_std, not(target_arch = "wasm32")))]
            let keep_draw = framebuffer_cache.as_ref().is_some_and(|cache| cache.reuse_bindings);
            #[cfg(not(all(gles_with_std, not(target_arch = "wasm32"))))]
            let keep_draw = false;
            if !skip_reset { unsafe { self.reset_state(gl, keep_draw) }; }
            #[cfg(gles_with_std)]
            if let (Some(sample), Some(start)) = (&mut cpu_sample, reset_start) {
                if skip_reset {
                    sample.record(if skip_transfer { 27 } else { 23 }, std::time::Duration::ZERO);
                } else {
                    let elapsed = start.elapsed();
                    sample.record(8, elapsed);
                    sample.record(24, elapsed);
                }
            }
            if let Some(ref label) = cmd_buf.label {
                if self
                    .shared
                    .private_caps
                    .contains(PrivateCapabilities::DEBUG_FNS)
                {
                    unsafe {
                        profile_gl!(gl.push_debug_group(
                            glow::DEBUG_SOURCE_APPLICATION,
                            DEBUG_ID,
                            to_debug_str(label),
                        ))
                    };
                }
            }

            for (command_index, command) in cmd_buf.commands.iter().enumerate() {
                #[cfg(gles_with_std)]
                if let Some(sample) = &mut finish_sample {
                    sample.before(gl, command, self.shared.private_caps.contains(PrivateCapabilities::DEBUG_FNS));
                }
                #[cfg(gles_with_std)]
                let start = cpu_sample.as_ref().map(|_| std::time::Instant::now());
                #[cfg(all(gles_with_std, not(target_arch = "wasm32")))]
                if let C::ResetFramebuffer { is_default } = command {
                    pass_framebuffer = (self.draw_fbo, false);
                    if !is_default {
                        if let Some(framebuffer) = framebuffer_cache.as_mut().and_then(|cache| cache.select(&cmd_buf.commands[command_index + 1..])) {
                            pass_framebuffer = (framebuffer, true);
                        }
                    }
                }
                unsafe { self.process(gl, command, &cmd_buf.data_bytes, &cmd_buf.queries, pass_framebuffer) };
                #[cfg(gles_with_std)]
                if let (Some(sample), Some(start)) = (&mut cpu_sample, start) { sample.command(command, start.elapsed()); }
                #[cfg(gles_with_std)]
                if let Some(sample) = &mut finish_sample { sample.after(gl); }
            }

            if cmd_buf.label.is_some()
                && self
                    .shared
                    .private_caps
                    .contains(PrivateCapabilities::DEBUG_FNS)
            {
                unsafe { profile_gl!(gl.pop_debug_group()) };
            }
        }

        #[cfg(all(gles_with_std, not(target_arch = "wasm32")))]
        {
            let start = cpu_sample.as_ref().map(|_| std::time::Instant::now());
            drop(framebuffer_cache);
            if let (Some(sample), Some(start)) = (&mut cpu_sample, start) {
                let elapsed = start.elapsed();
                sample.record(8, elapsed);
                sample.record(22, elapsed);
            }
        }
        #[cfg(gles_with_std)]
        if let Some(sample) = finish_sample { sample.finish(); }

        #[cfg(gles_with_std)]
        let fence_start = cpu_sample.as_ref().map(|_| std::time::Instant::now());
        signal_fence.maintain(gl);
        signal_fence.signal(gl, signal_value)?;

        // This is extremely important. If we don't flush, the above fences may never
        // be signaled, particularly in headless contexts. Headed contexts will
        // often flush every so often, but headless contexts may not.
        unsafe { profile_gl!(gl.flush()) };
        #[cfg(gles_with_std)]
        if let (Some(sample), Some(start)) = (&mut cpu_sample, fence_start) { sample.record(11, start.elapsed()); }
        #[cfg(gles_with_std)]
        let release_start = cpu_sample.as_ref().map(|_| std::time::Instant::now());
        drop(guard);
        #[cfg(gles_with_std)]
        if let (Some(mut sample), Some(start)) = (cpu_sample, release_start) {
            sample.record(12, start.elapsed());
            sample.finish();
        }

        Ok(())
    }

    unsafe fn present(
        &self,
        surface: &super::Surface,
        texture: super::Texture,
    ) -> Result<(), crate::SurfaceError> {
        unsafe { surface.present(texture, &self.shared.context) }
    }

    unsafe fn get_timestamp_period(&self) -> f32 {
        1.0
    }
}

#[cfg(send_sync)]
unsafe impl Sync for super::Queue {}
#[cfg(send_sync)]
unsafe impl Send for super::Queue {}
