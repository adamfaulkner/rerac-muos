//! Audio output: the game's audio (`rc_game::audio`: sound slots, 989snd, music, software SPU2) run once per
//! 60 Hz game tick and played through Bevy's audio as one endless rodio source (docs/plan/audio.md §6.7).
//!
//! * **With the game tick** (crate::gameplay): the sound layer is part of the tick
//!   (`rc_game::audio::class_sounds`): the moby loop's class sounds get their slot during the moby loop, and
//!   the tick's sound step (after the camera, before the counter increment) plays Ratchet's animation-trigger
//!   sounds and runs the EE frame (`sound_update`) and its 800 samples ([`AudioOut::push_frame`]), all on the
//!   game's one `rand` stream (`Game::rng`). The listener is the game camera 0x167240 of that tick (also while
//!   the fly camera is shown: the game's draws must not depend on the debug view), the owners' positions come
//!   from the moby table. A rendered frame whose game ticks did not run (a menu pausing the tick, a frame the
//!   catch-up rule skipped) gets IOP-only frames here (989snd and the SPU keep playing; no EE update, no draw).
//! * **In a scene** (crate::scene_render, game mode 2: the gameplay tick is suspended): [`scene_sound`] runs
//!   the audio frame of each scene frame (`AudioSystem::scene_frame_with`): the scene's requests (music pause,
//!   speech, speech stop, music resume) apply at once, the EE frame (`sound_update`, `music_Update`) runs on the
//!   frames whose world update runs (`CutsceneModeUpdate`), on the game's stream with the scene camera as the
//!   listener (0x167240), and the blocking fades / vsync waits get IOP-only frames.
//! * **Without it** (`RC_PLAY=0`): each 60 Hz tick ([`GameTicks`]) runs the EE part of the frame on the audio
//!   system's private stream (`srand(1234)`) with the listener = the main camera and the hero position = the
//!   camera, then renders exactly 800 samples (48 kHz stereo).
//! * The mix is a pure function of the tick sequence and those inputs, so frame-exact runs give identical
//!   audio. `RC_AUDIO=0` removes the sound layer's draws from the game stream (the game without sound).
//! * The samples go to a ring buffer read by [`MixerDecoder`], a `rodio::Source` behind the `Decodable` asset
//!   [`MixerStream`] (bevy_audio 0.19, `add_audio_source`). The reader waits for 50 ms of audio before it
//!   starts (and again after an underrun, outputting silence meanwhile); the ring is capped at 0.25 s.
//! * The underwater flag 0x167494 comes from crate::fog_state (`UnderwaterTest` 0x20e9f0 in its camera update, which
//!   runs after the frame's ticks: the sound step reads the flag of the previous frame's camera, one tick late
//!   [L]); [`sync_underwater`] copies it into the audio system before the tick. The reverb (zones and effect:
//!   `rc_game::audio::reverb`) runs inside the audio system.
//! * Not connected yet: the flag-0x40 rotated owner offsets.
//!
//! Environment:
//! - `RC_AUDIO=0`: no audio (nothing is loaded).
//! - `RC_AUDIO_WAV=path`: also write the first 10 s of the mix as a 16-bit 48 kHz stereo WAV (on reaching
//!   10 s, or whatever was rendered when the app exits earlier); `RC_AUDIO_WAV_SECONDS=n` changes the length.
//! - `RC_AUDIO_TRACE=1`: one line per 60 output frames: music stream voices playing / held, speech, the main
//!   music player's state and track, the cutscene volumes, the pending resume; and one line per class sound played
//!   (tick, class, index, flags, the slot it got or −1), footstep and level sound (`PlayLevelSoundAtMoby`), and one
//!   line per reverb command (`SetReverbEx` / `snd_AutoReverb`: type, depth).
//! - `RC_REVERB=0`: no reverb output (a developer switch for A/B captures; the zones still run).
//! - `RC_AUDIO_MUSIC` / `RC_AUDIO_SFX`: the options menu volumes 0..=1024 (0x15edec / 0x15edf0; defaults 716 and
//!   1024 from the boot data), e.g. `RC_AUDIO_MUSIC=0` to hear or record the effects alone.

use crate::determinism::GameTicks;
use bevy::audio::{AddAudioSource, AudioPlayer, ChannelCount, Decodable, SampleRate, Source};
use bevy::prelude::*;
use bevy::reflect::TypePath;
use rc_formats::level::LevelCore;
use rc_game::audio::{self, AudioSystem, FrameInput, LevelAudio};
use std::collections::VecDeque;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::time::Instant;

/// `RC_AUDIO` is not "0".
pub fn enabled() -> bool { !std::env::var("RC_AUDIO").is_ok_and(|v| v.trim() == "0") }

/// Loads the level's audio data (bank, defs, sound instances, music VAGs; the collision mesh for the occlusion
/// rays). None when disabled or when the bank is missing (with a warning).
pub fn load(root: &Path, index: u32, core_index: &[u8], core: &LevelCore, core_data: &[u8], gameplay: &[u8], collision: Option<Arc<rc_formats::collision::Collision>>) -> Option<LevelAudio> {
    if !enabled() { return None; }
    let t0 = Instant::now();
    let read = |name: &str| crate::disc_source::level_file(root, index, name);
    let run = move || -> anyhow::Result<LevelAudio> {
        let bank = read("sound_bank.bin")?;
        let header = read("level_header.bin")?;
        let table = rc_formats::sound_bank::music_table(&header)?;
        let music: [Option<Vec<u8>>; 15] = std::array::from_fn(|k| (table[k] != 0).then(|| read(&format!("music/{k:03}.bin")).ok()).flatten());
        Ok(LevelAudio::from_parts_shared(&bank, core_index, core, core_data, gameplay, &header, &music, collision)?)
    };
    match run() {
        Ok(a) => {
            let names: Vec<&str> = a.music.iter().flatten().map(|m| m.name.as_str()).collect();
            println!(
                "audio: {} sounds, {} samples, {} level defs, {} sound instances, music {:?}; load {:.1} ms (RC_AUDIO=0 disables, RC_AUDIO_WAV=path records 10 s)",
                a.bank.sounds.len(), a.bank.vags.len(), a.sounds.level_defs.len(), a.instances.len(), names, t0.elapsed().as_secs_f64() * 1e3
            );
            Some(a)
        }
        Err(e) => {
            eprintln!("audio: cannot load the level's sound data ({e:#}); no audio");
            None
        }
    }
}

/// Frames the reader waits for before (re)starting: 50 ms.
const PREFILL: usize = 2400;
/// Ring cap: 0.25 s (older frames are dropped when the game runs ahead of the device).
const RING_CAP: usize = 12_000;
/// `RC_AUDIO_WAV` length: 10 s unless `RC_AUDIO_WAV_SECONDS`.
fn wav_frames() -> usize {
    let secs = std::env::var("RC_AUDIO_WAV_SECONDS").ok().and_then(|v| v.trim().parse::<usize>().ok()).filter(|&s| s > 0).unwrap_or(10);
    secs * audio::OUTPUT_RATE as usize
}

#[derive(Default)]
struct RingState {
    frames: VecDeque<[i16; 2]>,
    running: bool,
    underruns: u64,
    dropped_frames: u64,
}

/// Rendered frames waiting for the audio device.
#[derive(Default)]
pub struct Ring(Mutex<RingState>);

impl Ring {
    fn push(&self, frames: &[[i16; 2]]) {
        let mut r = self.0.lock().unwrap_or_else(|e| e.into_inner());
        r.frames.extend(frames.iter().copied());
        let over = r.frames.len().saturating_sub(RING_CAP);
        r.frames.drain(..over);
        r.dropped_frames += over as u64;
    }

    fn pop(&self) -> [i16; 2] {
        let mut r = self.0.lock().unwrap_or_else(|e| e.into_inner());
        if !r.running {
            if r.frames.len() < PREFILL { return [0, 0]; }
            r.running = true;
        }
        match r.frames.pop_front() {
            Some(f) => f,
            None => {
                r.running = false;
                r.underruns += 1;
                [0, 0]
            }
        }
    }
}

/// Post-mix output shared by synchronous and asynchronous producers. The
/// optional adapter keeps stereo samples together and never changes the SPU.
struct OutputPublisher {
    ring: Arc<Ring>,
    adapter: Mutex<RecoveryResampler>,
}

impl OutputPublisher {
    fn new(ring: Arc<Ring>) -> Self { Self { ring, adapter: Mutex::new(RecoveryResampler::default()) } }

    fn publish(&self, samples: &[[i16; 2]], recover: bool, capture: bool) -> Option<Vec<[i16; 2]>> {
        let mut adapter = self.adapter.lock().unwrap_or_else(|e| e.into_inner());
        if !recover && adapter.previous.is_none() {
            self.ring.push(samples);
            return capture.then(|| samples.to_vec());
        }
        let queued = self.ring.0.lock().map(|r| r.frames.len()).unwrap_or(0);
        let output = adapter.process(samples, recover, queued);
        self.ring.push(output);
        capture.then(|| output.to_vec())
    }
}

/// A bounded 1.1x linear resampler, only while recovery and buffer pressure
/// coincide. It keeps one input frame across chunks and shares phase for both
/// stereo channels. Normal output bypasses it byte-for-byte.
struct RecoveryResampler {
    scratch: Vec<[i16; 2]>,
    previous: Option<[i16; 2]>,
    phase: u32,
    compressing: bool,
    rate: u32,
    ramp: u32,
    adapted_frames: u64,
    max_rate: u32,
}

impl Default for RecoveryResampler {
    fn default() -> Self { Self { scratch: Vec::new(), previous: None, phase: 0, compressing: false, rate: 1_000, ramp: 0, adapted_frames: 0, max_rate: 1_000 } }
}

impl RecoveryResampler {
    fn process<'a>(&'a mut self, input: &'a [[i16; 2]], active: bool, queued: usize) -> &'a [[i16; 2]] {
        // Hysteresis avoids toggling at every short audio job.
        self.compressing = active && if self.compressing { queued >= 2_400 } else { queued >= 3_840 };
        if !active && self.previous.is_none() { return input; }
        if active && !self.compressing && self.rate == 1_000 && self.previous.is_none() { return input; }
        self.scratch.clear();
        if !active || (!self.compressing && self.rate == 1_000) {
            if let Some(last) = self.previous.take() { self.scratch.push(last); }
            self.scratch.extend_from_slice(input);
            self.phase = 0;
            self.rate = 1_000;
            self.ramp = 0;
            return &self.scratch;
        }
        let start_rate = self.rate;
        for &current in input {
            if let Some(previous) = self.previous {
                if self.phase < 1_000 {
                    let a = (1_000 - self.phase) as i32;
                    let b = self.phase as i32;
                    self.scratch.push(std::array::from_fn(|channel| {
                        ((i32::from(previous[channel]) * a + i32::from(current[channel]) * b) / 1_000) as i16
                    }));
                    self.phase += self.rate;
                    self.ramp += 1;
                    if self.ramp == 120 {
                        self.ramp = 0;
                        if self.compressing { self.rate = (self.rate + 1).min(1_100); }
                        else { self.rate = self.rate.saturating_sub(1).max(1_000); }
                    }
                }
                self.phase -= 1_000;
            }
            self.previous = Some(current);
        }
        self.adapted_frames += self.scratch.len() as u64;
        self.max_rate = self.max_rate.max(start_rate).max(self.rate);
        &self.scratch
    }
}

/// The asset bevy_audio plays: a handle on the ring.
#[derive(Asset, TypePath)]
pub struct MixerStream {
    ring: Arc<Ring>,
}

/// The rodio source: interleaved stereo f32 at 48 kHz, endless.
pub struct MixerDecoder {
    ring: Arc<Ring>,
    right: Option<f32>,
}

impl Iterator for MixerDecoder {
    type Item = f32;
    fn next(&mut self) -> Option<f32> {
        if let Some(r) = self.right.take() { return Some(r); }
        let [l, r] = self.ring.pop();
        self.right = Some(r as f32 / 32768.0);
        Some(l as f32 / 32768.0)
    }
}

impl Source for MixerDecoder {
    fn current_span_len(&self) -> Option<usize> { None }
    fn channels(&self) -> ChannelCount { ChannelCount::new(2).unwrap() }
    fn sample_rate(&self) -> SampleRate { SampleRate::new(audio::OUTPUT_RATE).unwrap() }
    fn total_duration(&self) -> Option<std::time::Duration> { None }
}

impl Decodable for MixerStream {
    type Decoder = MixerDecoder;
    fn decoder(&self) -> MixerDecoder { MixerDecoder { ring: Arc::clone(&self.ring), right: None } }
}

/// `RC_AUDIO_WAV`: the first 10 s (`RC_AUDIO_WAV_SECONDS`).
struct WavCapture {
    path: PathBuf,
    frames: Vec<[i16; 2]>,
    limit: usize,
    written: bool,
}

impl WavCapture {
    fn write(&mut self) {
        if self.written { return; }
        self.written = true;
        match std::fs::write(&self.path, audio::wav_bytes(&self.frames)) {
            Ok(()) => println!("audio: wrote {:.2} s to {}", self.frames.len() as f64 / audio::OUTPUT_RATE as f64, self.path.display()),
            Err(e) => eprintln!("audio: cannot write {}: {e}", self.path.display()),
        }
    }
}

impl Drop for WavCapture {
    fn drop(&mut self) { self.write(); }
}

/// One outstanding render at most. PCM is published by the worker as soon as
/// it is ready; the next sound step rejoins the backend before consuming its
/// replies. The spare system holds only the exchanged backend while idle.
struct AudioWorker {
    sender: Option<std::sync::mpsc::SyncSender<(AudioSystem, bool, bool)>>,
    receiver: Mutex<std::sync::mpsc::Receiver<(AudioSystem, Option<Vec<[i16; 2]>>, u128)>>,
    thread: Option<std::thread::JoinHandle<()>>,
    spare: Option<AudioSystem>,
    pending: bool,
    profile: bool,
    profile_frames: u64,
    render_ns: u128,
    wait_ns: u128,
    max_wait_ns: u128,
}

impl AudioWorker {
    fn new(system: &AudioSystem, publisher: Arc<OutputPublisher>) -> Self {
        let spare = system.render_spare();
        let profile = std::env::var("RC_AUDIO_ASYNC_PROFILE").is_ok_and(|v| v.trim() == "1");
        let (sender, jobs) = std::sync::mpsc::sync_channel::<(AudioSystem, bool, bool)>(1);
        let (results, receiver) = std::sync::mpsc::sync_channel(1);
        let thread = std::thread::spawn(move || {
            let mut samples = Vec::with_capacity(audio::SAMPLES_PER_FRAME);
            while let Ok((mut system, capture, recover)) = jobs.recv() {
                samples.clear();
                let started = profile.then(Instant::now);
                system.render(audio::SAMPLES_PER_FRAME, &mut samples);
                let render_ns = started.map(|t| t.elapsed().as_nanos()).unwrap_or(0);
                let captured = publisher.publish(&samples, recover, capture);
                if results.send((system, captured, render_ns)).is_err() { break; }
            }
        });
        Self { sender: Some(sender), receiver: Mutex::new(receiver), thread: Some(thread), spare: Some(spare), pending: false,
            profile, profile_frames: 0, render_ns: 0, wait_ns: 0, max_wait_ns: 0 }
    }
}

/// The audio system and its output (ring, WAV capture). crate::gameplay runs the sound step of each game tick
/// on it ([`AudioOut::system`], then [`AudioOut::push_frame`]).
#[derive(Resource)]
pub struct AudioOut {
    system: AudioSystem,
    worker: Option<AudioWorker>,
    mono: bool,
    ring: Arc<Ring>,
    publisher: Arc<OutputPublisher>,
    wav: Option<WavCapture>,
    /// 800-sample frames output so far.
    done: u64,
    /// The frame being rendered (the sound step appends to it).
    pub buf: Vec<[i16; 2]>,
    last_report: u64,
    /// `RC_AUDIO_TRACE`.
    trace: bool,
    /// `RC_AUDIO_SFX` / `RC_AUDIO_MUSIC` given: they win over the saved game's options ([`sync_options`]).
    fixed_sfx: bool,
    fixed_music: bool,
}

impl AudioOut {
    /// General access may touch the SPU, so restore any outstanding render.
    pub fn system(&mut self) -> &mut AudioSystem {
        self.finish_render();
        &mut self.system
    }

    /// The class/hero sound sinks only touch EE-side state during a game tick.
    pub fn frontend_system(&mut self) -> &mut AudioSystem { &mut self.system }

    fn finish_render(&mut self) {
        let Some(worker) = self.worker.as_mut().filter(|w| w.pending) else { return };
        let started = worker.profile.then(Instant::now);
        let (mut spare, capture, render_ns) = worker.receiver.lock().unwrap_or_else(|e| e.into_inner())
            .recv().expect("audio render worker stopped with a frame pending");
        if let Some(started) = started {
            let wait = started.elapsed().as_nanos();
            worker.profile_frames += 1;
            worker.render_ns += render_ns;
            worker.wait_ns += wait;
            worker.max_wait_ns = worker.max_wait_ns.max(wait);
            if worker.profile_frames >= 120 {
                let ms = |n: u128| n as f64 / worker.profile_frames as f64 / 1e6;
                println!("audio worker: {} frames, render {:.3}ms/frame, join wait {:.3}ms/frame, max join {:.3}ms",
                    worker.profile_frames, ms(worker.render_ns), ms(worker.wait_ns), worker.max_wait_ns as f64 / 1e6);
                worker.profile_frames = 0; worker.render_ns = 0; worker.wait_ns = 0; worker.max_wait_ns = 0;
            }
        }
        self.system.swap_render_state(&mut spare);
        worker.spare = Some(spare);
        worker.pending = false;
        if let (Some(samples), Some(w)) = (capture, self.wav.as_mut()) {
            if !w.written {
                let take = (w.limit - w.frames.len()).min(samples.len());
                w.frames.extend_from_slice(&samples[..take]);
                if w.frames.len() == w.limit { w.write(); }
            }
        }
    }

    /// Run the EE sound step now and, when safe, overlap its 800 samples with
    /// the following game tick. Scene and trace paths retain synchronous audio.
    pub fn game_sound_step(
        &mut self, table: &rc_game::moby_runtime::MobyTable, hero: &rc_game::hero::Hero,
        cam: &rc_game::follow_camera::CameraView, rng: &mut rc_game::rng::Rng, counter: u64, recover_audio: bool,
    ) {
        self.finish_render();
        let listener = audio::class_sounds::listener_with_water(cam, self.system.underwater, hero);
        let input = FrameInput { listener, hero_pos: [hero.pos[0].to_f32(), hero.pos[1].to_f32(), hero.pos[2].to_f32()] };
        self.system.game_frame_with(&input, counter as u32, rng, &|id| audio::class_sounds::owner_position(table, id));
        let scene = &self.system.scene;
        let normal_gameplay = !self.trace && !scene.music_paused && !scene.cutscene
            && scene.groups_paused == 0 && scene.resume_in.is_none();
        let asynchronous = self.worker.is_some() && normal_gameplay;
        let recover_audio = recover_audio && normal_gameplay;
        if asynchronous {
            let worker = self.worker.as_mut().unwrap();
            let mut spare = worker.spare.take().expect("idle audio worker has no spare system");
            self.system.swap_render_state(&mut spare);
            let capture = self.wav.as_ref().is_some_and(|wav| !wav.written);
            match worker.sender.as_ref().unwrap().send((spare, capture, recover_audio)) {
                Ok(()) => { worker.pending = true; self.done += 1; return; }
                Err(error) => {
                    let (mut spare, _, _) = error.0;
                    self.system.swap_render_state(&mut spare);
                    worker.spare = Some(spare);
                }
            }
        }
        self.buf.clear();
        self.system.render(audio::SAMPLES_PER_FRAME, &mut self.buf);
        self.push_frame_with_recovery(recover_audio);
    }

    /// A runtime level change (crate::level_switch): the next level's sound data (bank, defs, sound instances, music) in a
    /// new audio system, with the options, the reverb switch and the logs of the old one; the output (ring, WAV capture,
    /// frame count) goes on.
    pub fn swap_level(&mut self, data: LevelAudio) {
        self.finish_render();
        self.flush_output_adapter();
        let old = &self.system;
        let mut system = AudioSystem::new(data);
        (system.music_option, system.sfx_option) = (old.music_option, old.sfx_option);
        system.spu.reverb.enabled = old.spu.reverb.enabled;
        system.spu.linear_interpolation = old.spu.linear_interpolation;
        if old.play_log.is_some() { system.play_log = Some(Vec::new()); }
        if old.reverb_log.is_some() { system.reverb_log = Some(Vec::new()); }
        self.system = system;
        self.mono = self.system.snd.vm.mono;
        if let Some(worker) = self.worker.as_mut() { worker.spare = Some(self.system.render_spare()); }
    }

    pub fn stats(&mut self) -> audio::AudioStats { self.finish_render(); self.system.stats }

    /// The audio system and the frame buffer, borrowed together (the sound step renders into `buf`).
    pub fn parts(&mut self) -> (&mut AudioSystem, &mut Vec<[i16; 2]>) {
        self.finish_render();
        (&mut self.system, &mut self.buf)
    }

    /// Frames rendered but not yet taken by the audio device (the output latency the movie clock subtracts).
    pub fn queued(&self) -> usize { self.ring.0.lock().map(|r| r.frames.len()).unwrap_or(0) }

    /// 800-sample frames output so far (one per 60 Hz tick).
    pub fn frames_out(&self) -> u64 { self.done }

    fn flush_output_adapter(&mut self) {
        let capture = self.wav.as_ref().is_some_and(|wav| !wav.written);
        let published = self.publisher.publish(&[], false, capture);
        if let (Some(w), Some(samples)) = (&mut self.wav, published) {
            if !w.written {
                let take = (w.limit - w.frames.len()).min(samples.len());
                w.frames.extend_from_slice(&samples[..take]);
                if w.frames.len() == w.limit { w.write(); }
            }
        }
    }

    /// Output the rendered frame [`AudioOut::buf`] (ring and WAV capture) and clear it.
    pub fn push_frame(&mut self) {
        self.push_frame_with_recovery(false);
    }

    fn push_frame_with_recovery(&mut self, recover_audio: bool) {
        self.finish_render();
        self.done += 1;
        let capture = self.wav.as_ref().is_some_and(|wav| !wav.written);
        let published = self.publisher.publish(&self.buf, recover_audio, capture);
        if let Some(w) = &mut self.wav {
            if !w.written {
                let samples = published.as_deref().unwrap_or(&[]);
                let take = (w.limit - w.frames.len()).min(samples.len());
                w.frames.extend_from_slice(&samples[..take]);
                if w.frames.len() == w.limit { w.write(); }
            }
        }
        self.buf.clear();
        if self.trace {
            for (tick, class, index, flags, slot) in self.system.play_log.as_mut().map(std::mem::take).unwrap_or_default() {
                if class == audio::class_sounds::FOOTSTEP_LOG_CLASS {
                    println!("audio trace: tick {tick}: footstep, level def {index}, flags {flags:#x} -> slot {slot}");
                    continue;
                }
                if class == audio::class_sounds::LEVEL_SOUND_LOG_CLASS {
                    println!("audio trace: tick {tick}: level sound {index}, flags {flags:#x} -> slot {slot}");
                    continue;
                }
                let who = match class { 0 => "Ratchet", 0x47 => "wrench", 0xd0 => "Swingshot", _ => "moby" };
                println!("audio trace: tick {tick}: class sound {index} of class {class} ({who}), flags {flags:#x} -> slot {slot}");
            }
        }
        if self.trace {
            for (frame, c) in self.system.reverb_log.as_mut().map(std::mem::take).unwrap_or_default() {
                let name = |k: u8| audio::reverb::mode::NAMES.get(k as usize).copied().unwrap_or("?");
                match c {
                    audio::voices::SndCommand::SetReverb { kind, depth, delay, feedback } => {
                        println!("audio trace: frame {frame}: SetReverbEx type {kind} ({}), depth {depth}, delay {delay}, feedback {feedback}", name(kind))
                    }
                    audio::voices::SndCommand::AutoReverb { depth, delta, .. } => println!("audio trace: frame {frame}: AutoReverb depth {depth} over {delta}"),
                    _ => {}
                }
            }
        }
        if self.trace && self.done.is_multiple_of(60) {
            let s = &self.system;
            let (music, held) = s.music_voices();
            let m = s.music.main;
            println!(
                "audio trace: frame {} ({:.2} s): music voices {music} playing, {held} held; speech {}; main player state {:#x} track {} handle {}; cutscene {}; resume in {:?}",
                self.done, self.done as f64 / 60.0, s.speech_playing(), m.state, m.track, m.handle, s.scene.cutscene, s.scene.resume_in
            );
        }
    }
}

impl Drop for AudioOut {
    fn drop(&mut self) {
        self.finish_render();
        self.flush_output_adapter();
        if let Some(worker) = self.worker.as_mut() {
            drop(worker.sender.take());
            if let Some(thread) = worker.thread.take() { let _ = thread.join(); }
        }
    }
}

/// Adds the audio when the level's data loaded.
pub struct AudioOutPlugin(Mutex<Option<LevelAudio>>);

impl AudioOutPlugin {
    pub fn new(data: Option<LevelAudio>) -> Self { AudioOutPlugin(Mutex::new(data)) }
}

impl Plugin for AudioOutPlugin {
    fn build(&self, app: &mut App) {
        let Some(data) = self.0.lock().unwrap_or_else(|e| e.into_inner()).take() else { return };
        if std::env::var("RC_RECOVER_GENTLE").is_ok_and(|v| v.trim() == "1") {
            println!("audio: experimental gradual recovery may raise pitch by up to 10%");
        }
        let ring = Arc::new(Ring::default());
        let publisher = Arc::new(OutputPublisher::new(Arc::clone(&ring)));
        let mut system = AudioSystem::new(data);
        if std::env::var("RC_AUDIO_LINEAR").as_deref() == Ok("1") {
            system.spu.linear_interpolation = true;
            println!("audio: linear interpolation enabled (48 kHz output)");
        }
        let option = |name: &str| std::env::var(name).ok().and_then(|v| v.trim().parse::<i32>().ok()).map(|v| v.clamp(0, 0x400));
        let (fixed_music, fixed_sfx) = (option("RC_AUDIO_MUSIC"), option("RC_AUDIO_SFX"));
        if let Some(v) = fixed_music { system.music_option = v; }
        if let Some(v) = fixed_sfx { system.sfx_option = v; }
        let limit = wav_frames();
        let wav = std::env::var_os("RC_AUDIO_WAV").filter(|v| !v.is_empty()).map(|p| WavCapture { path: p.into(), frames: Vec::with_capacity(limit), limit, written: false });
        let trace = std::env::var("RC_AUDIO_TRACE").is_ok_and(|v| v.trim() == "1");
        if trace {
            system.play_log = Some(Vec::new());
            system.reverb_log = Some(Vec::new());
        }
        if std::env::var("RC_REVERB").is_ok_and(|v| v.trim() == "0") {
            system.spu.reverb.enabled = false;
            println!("audio: RC_REVERB=0: no reverb output");
        }
        let worker = std::env::var("RC_AUDIO_ASYNC").is_ok_and(|v| v.trim() == "1")
            .then(|| AudioWorker::new(&system, Arc::clone(&publisher)));
        if worker.is_some() { println!("audio: experimental asynchronous rendering enabled"); }
        let mono = system.snd.vm.mono;
        app.add_audio_source::<MixerStream>()
            .insert_resource(AudioOut { system, worker, mono, ring, publisher, wav, done: 0, buf: Vec::new(), last_report: 0, trace, fixed_sfx: fixed_sfx.is_some(), fixed_music: fixed_music.is_some() })
            .add_systems(Startup, start_output)
            // After the scene frame (which runs before the tick) and the tick, which a running scene suspends.
            .add_systems(FixedUpdate, scene_sound.after(crate::gameplay::GameTick))
            .add_systems(FixedUpdate, sync_underwater.before(crate::gameplay::GameTick))
            .add_systems(FixedUpdate, sync_options.before(crate::gameplay::GameTick))
            .add_systems(FixedUpdate, sync_game_mode.before(crate::gameplay::GameTick))
            .add_systems(PostUpdate, run_audio);
    }
}

/// The underwater flag 0x167494 into the audio system (the sound step's listener; module docs).
fn sync_underwater(mut out: ResMut<AudioOut>, fog: Option<Res<crate::fog_state::FogState>>) {
    let flag = fog.is_some_and(|f| f.underwater_flag());
    if out.system.underwater != flag { out.system.underwater = flag; }
}

/// The game mode 0x15f5c4 into the audio system: `sound_update` only polls the running sounds outside modes 0, 2 and 6
/// and tests the occlusion in 0 and 2 only. The vendor and page-menu frames copy it again before their `sound_update`.
fn sync_game_mode(mut out: ResMut<AudioOut>, play: Option<Res<crate::gameplay::Play>>) {
    let mode = play.map_or(0, |p| p.svc.game_mode);
    if out.system.game_mode != mode { out.system.game_mode = mode; }
}

/// The saved game's sound options into the mixer every frame, as the game's `sound_update` resends the master volumes
/// from them: effects 0x15edf0 and music 0x15edec (0..0x400; `voices::master_volumes`), and mono when the stereo option
/// 0x15ede8 is 0 (`snd_SetPlaybackMode`). `RC_AUDIO_SFX` / `RC_AUDIO_MUSIC` keep their values.
fn sync_options(mut out: ResMut<AudioOut>, gs: Option<Res<crate::gameplay::Persistent>>) {
    let Some(gs) = gs else { return };
    let g = &gs.0.global;
    let (fixed_sfx, fixed_music) = (out.fixed_sfx, out.fixed_music);
    let s = &mut out.system;
    if !fixed_sfx && s.sfx_option != g.effects_volume.clamp(0, 0x400) { s.sfx_option = g.effects_volume.clamp(0, 0x400); }
    if !fixed_music && s.music_option != g.music_volume.clamp(0, 0x400) { s.music_option = g.music_volume.clamp(0, 0x400); }
    let mono = g.stereo & 0xff == 0;
    let pending = out.worker.as_ref().is_some_and(|w| w.pending);
    if (pending && out.mono != mono) || (!pending && out.system.snd.vm.mono != mono) {
        out.system().snd.vm.mono = mono;
    }
    out.mono = mono;
}

fn start_output(mut commands: Commands, out: Res<AudioOut>, mut streams: ResMut<Assets<MixerStream>>) {
    let handle = streams.add(MixerStream { ring: Arc::clone(&out.ring) });
    commands.spawn(AudioPlayer(handle));
}

/// The audio frame of a scene frame while the scene suspends the gameplay tick (module docs): the EE frame
/// on the game's stream and counter when the world runs, the listener = the scene camera (the play camera
/// before the first scene tick), the hero position and the owners from the game.
fn scene_sound(
    mut out: ResMut<AudioOut>,
    scene: Option<Res<crate::scene_render::ActiveScene>>,
    play: Option<ResMut<crate::gameplay::Play>>,
    mut counter_seen: Local<Option<u64>>,
) {
    let Some(scene) = scene else { return };
    let ran = play.as_ref().map(|p| p.game.counter);
    let tick_ran = ran.is_some() && *counter_seen != ran;
    *counter_seen = ran;
    if !scene.running { return; }
    // A world-running scene frame whose gameplay tick ran (its mode-2 form) already made the EE audio frame in the
    // tick's sound step (crate::scene_render); only the frames without one are made here.
    if tick_ran && scene.world_runs { return; }
    let (Some(mut play), Some(last)) = (play, scene.last.as_ref()) else { return };
    let game = &mut play.game;
    let mut listener = rc_game::audio::class_sounds::listener_with_water(&game.camera.out, out.system.underwater, &game.hero);
    if let Some(c) = &last.camera { (listener.pos, listener.rows) = (c.eye, c.rows); }
    let h = game.hero.pos;
    let input = FrameInput { listener, hero_pos: [h[0].to_f32(), h[1].to_f32(), h[2].to_f32()] };
    let counter = game.counter as u32;
    let table = &game.mobys;
    let (sys, buf) = out.parts();
    buf.clear();
    sys.scene_frame_with(last.world_runs, &input, counter, &mut game.rng, &|id| rc_game::audio::class_sounds::owner_position(table, id), buf);
    out.push_frame();
}

fn run_audio(
    mut out: ResMut<AudioOut>,
    ticks: Res<GameTicks>,
    cams: Query<&Transform, With<crate::fly_cam::FlyCam>>,
    play: Option<Res<crate::gameplay::Play>>,
) {
    let Some(cam) = cams.iter().next() else { return };
    let eye = crate::game_camera::game_eye(cam);
    let rows = crate::game_camera::game_rows(cam);
    let listener = audio::voices::Listener { pos: eye.to_array(), rows: rows.map(|r| r.to_array()), underwater: out.system.underwater, water_height: 0.0 };
    let input = FrameInput { listener, hero_pos: listener.pos };
    let out = &mut *out;
    // With the game tick the EE frames ran in its sound step; fill the ticks it did not run with IOP-only frames.
    let driven = play.is_some();
    while out.done < ticks.0 {
        out.finish_render();
        out.buf.clear();
        if driven {
            out.system.render(audio::SAMPLES_PER_FRAME, &mut out.buf);
        } else {
            out.system.tick(&input, &mut out.buf);
        }
        out.push_frame();
    }
    if out.done >= out.last_report + 600 {
        out.finish_render();
        out.last_report = out.done;
        let s = &out.system;
        let (underruns, dropped) = out.ring.0.lock().map(|r| (r.underruns, r.dropped_frames)).unwrap_or_default();
        let (adapted, max_rate) = out.publisher.adapter.lock().map(|a| (a.adapted_frames, a.max_rate)).unwrap_or_default();
        println!(
            "audio: tick {}, {} slots busy, {} SPU voices active, {} sounds playing, {} plays so far ({} of {} class sounds got a slot), {} underruns, {} audio frames dropped, {} recovery-adapted output frames (max rate {:.3}){}",
            out.done,
            s.slots.slots.iter().filter(|x| x.state != audio::voices::state::FREE).count(),
            s.spu.voices.iter().filter(|v| v.active()).count(),
            s.snd.playing(),
            s.stats.plays,
            s.stats.class_slots,
            s.stats.class_sounds,
            underruns,
            dropped,
            adapted,
            max_rate as f64 / 1_000.0,
            if s.snd.unimplemented.is_empty() { String::new() } else { format!(", unported grains {:?}", s.snd.unimplemented) }
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use rc_formats::sound_bank::{Bank, LevelSounds, SfxHeader};
    use rc_game::audio::{scene::SceneAudioCmd, VoiceData};

    #[test]
    fn ring_reports_frames_discarded_when_output_falls_behind() {
        let ring = Ring::default();
        ring.push(&vec![[1, 1]; RING_CAP]);
        ring.push(&[[2, 2]; 7]);
        let state = ring.0.lock().unwrap();
        assert_eq!(state.frames.len(), RING_CAP);
        assert_eq!(state.dropped_frames, 7);
        assert_eq!(state.frames.back(), Some(&[2, 2]));
    }

    #[test]
    fn recovery_resampling_is_stereo_consistent_across_chunks_and_stops_cleanly() {
        let input: Vec<[i16; 2]> = (0..48_000).map(|i| { let v = (i % 20_000) as i16; [v, -v] }).collect();
        let mut whole = RecoveryResampler::default();
        let mut chunks = RecoveryResampler::default();
        let mut a = whole.process(&input, true, 4_000).to_vec();
        a.extend_from_slice(whole.process(&[], false, 0));
        let mut b = Vec::new();
        for chunk in input.chunks(137) { b.extend_from_slice(chunks.process(chunk, true, 4_000)); }
        b.extend_from_slice(chunks.process(&[], false, 0));
        assert_eq!(a, b, "chunk boundaries must not change output");
        assert!((43_636..46_000).contains(&a.len()), "bounded 10% speed-up: {} frames", a.len());
        assert!(a.iter().all(|[l, r]| *l == -*r));
        let normal = [[11, -11], [12, -12]];
        assert_eq!(chunks.process(&normal, false, 0), &normal);
    }

    #[test]
    fn ordinary_publisher_output_is_unchanged() {
        let ring = Arc::new(Ring::default());
        let publisher = OutputPublisher::new(Arc::clone(&ring));
        let input = [[-7, 8], [9, -10], [11, 12]];
        assert_eq!(publisher.publish(&input, false, true).as_deref(), Some(&input[..]));
        assert_eq!(ring.0.lock().unwrap().frames.iter().copied().collect::<Vec<_>>(), input);
    }

    #[test]
    fn recovery_rate_returns_to_normal_when_buffer_pressure_falls() {
        let input = vec![[123, -123]; 48_000];
        let mut adapter = RecoveryResampler::default();
        adapter.process(&input, true, 4_000);
        assert_eq!(adapter.rate, 1_100);
        adapter.process(&input, true, 2_000);
        assert_eq!(adapter.rate, 1_000);
        assert!(!adapter.compressing);
        let _ = adapter.process(&[], false, 0);
        let ordinary = [[321, -321], [654, -654]];
        assert_eq!(adapter.process(&ordinary, false, 0), &ordinary);
    }

    #[test]
    fn recovery_publisher_captures_exactly_the_samples_it_queues() {
        let ring = Arc::new(Ring::default());
        let publisher = OutputPublisher::new(Arc::clone(&ring));
        ring.push(&vec![[0, 0]; 4_000]);
        let input: Vec<[i16; 2]> = (0..800).map(|i| [i, -i]).collect();
        let captured = publisher.publish(&input, true, true).unwrap();
        assert!(!captured.is_empty());
        let queued = ring.0.lock().unwrap();
        assert_eq!(queued.frames.iter().skip(4_000).copied().collect::<Vec<_>>(), captured);
    }

    #[test]
    fn gradual_recovery_keeps_up_with_a_playing_audio_device() {
        let ring = Arc::new(Ring::default());
        let publisher = OutputPublisher::new(Arc::clone(&ring));
        let frame = [[123, -123]; audio::SAMPLES_PER_FRAME];
        ring.push(&vec![[0, 0]; 3_200]);
        // 30 presents/s, with two ordinary 60 Hz ticks per present and one
        // extra tick every fifth present: 10% gradual repayment.
        for present in 0..600 {
            for _ in 0..(2 + usize::from(present % 5 == 0)) {
                publisher.publish(&frame, true, false);
            }
            for _ in 0..1_600 { ring.pop(); }
        }
        let state = ring.0.lock().unwrap();
        assert_eq!(state.dropped_frames, 0, "recovery must not overflow the audio ring");
        assert_eq!(state.underruns, 0, "continuous simulated playback must not run dry");
        assert!(state.frames.len() < RING_CAP);
        drop(state);
        let adapter = publisher.adapter.lock().unwrap();
        assert!(adapter.adapted_frames > 0, "the test must exercise audio adaptation");
        assert_eq!(adapter.max_rate, 1_100);
    }

    #[test]
    fn async_worker_preserves_audio_and_drains_for_scene() {
        let mut block = [0x55u8; 16];
        block[0] = 0;
        block[1] = 7; // loop-start, repeat and end
        let bytes = block.to_vec();
        let ram: Arc<[u8]> = Arc::from(bytes.clone());
        let data = LevelAudio {
            bank: Arc::new(Bank { file_type: 3, chunks: [(0, 0); 2], header: SfxHeader::default(),
                sounds: Vec::new(), grains: Vec::new(), vags: Vec::new(), samples: bytes }),
            sounds: LevelSounds::default(), instances: Vec::new(), instance_pvars: Vec::new(),
            music: std::array::from_fn(|_| None), env_points: Vec::new(), collision: None,
        };
        let create = |worker_enabled: bool| {
            let mut system = AudioSystem::new(data.clone());
            system.spu.voices[0].key_on(VoiceData::Ram(ram.clone()), 0, 0x0b31, 0x00ff, 0x1fc0);
            system.spu.voices[0].vol = [0x2fff, 0x1fff];
            let ring = Arc::new(Ring::default());
            ring.push(&vec![[1, -1]; 4_000]);
            let publisher = Arc::new(OutputPublisher::new(Arc::clone(&ring)));
            let worker = worker_enabled.then(|| AudioWorker::new(&system, Arc::clone(&publisher)));
            let mono = system.snd.vm.mono;
            AudioOut { system, worker, mono, ring, publisher, wav: None, done: 0, buf: Vec::new(), last_report: 0,
                trace: false, fixed_sfx: false, fixed_music: false }
        };
        let mut reference = create(false);
        let mut candidate = create(true);
        assert!(Arc::ptr_eq(&candidate.system.spu.ram, &candidate.worker.as_ref().unwrap().spare.as_ref().unwrap().spu.ram));
        let mut reference_rng = rc_game::rng::Rng::new();
        let mut candidate_rng = reference_rng;
        let table = rc_game::moby_runtime::MobyTable::default();
        let hero = rc_game::hero::Hero::default();
        let camera = rc_game::follow_camera::CameraView::default();
        for frame in 0..5 {
            if frame == 2 {
                // Backend access while a frame is in flight must join before
                // the pause; subsequent scene frames are synchronous.
                reference.system().scene_command(SceneAudioCmd::PauseMusic);
                candidate.system().scene_command(SceneAudioCmd::PauseMusic);
            }
            if frame == 3 {
                for out in [&mut reference, &mut candidate] {
                    out.system().scene_command(SceneAudioCmd::StopSpeech);
                    out.system().music_unpause();
                }
            }
            reference.game_sound_step(&table, &hero, &camera, &mut reference_rng, frame, true);
            candidate.game_sound_step(&table, &hero, &camera, &mut candidate_rng, frame, true);
            if frame != 2 { assert!(candidate.worker.as_ref().unwrap().pending); }
            else { assert!(!candidate.worker.as_ref().unwrap().pending); }
            // Frontend requests remain available before the worker is joined.
            reference.frontend_system().sfx_option -= 1;
            candidate.frontend_system().sfx_option -= 1;
        }
        candidate.finish_render();
        assert_eq!(candidate_rng, reference_rng);
        assert_eq!(candidate.done, reference.done);
        assert_eq!(candidate.system.stats, reference.system.stats);
        let expected = reference.ring.0.lock().unwrap().frames.clone();
        let actual = candidate.ring.0.lock().unwrap().frames.clone();
        assert_eq!(actual, expected);
        assert!(actual.iter().any(|&sample| sample != [0, 0]));
    }
}
