//! Keyboard, mouse and gamepad → the 18 libpad2 bytes the game reads each tick (`sceScfPad2Read`: buttons
//! active-low in bytes 0/1, then rx, ry, lx, ly, then the 12 pressures), so `rc_game::pad` decodes exactly
//! what a PS2 pad would give it (docs/plan/player_controller.md §1, "Engine wiring").
//!
//! Encoding. Sticks: 127/128 = centre, 0 = full up/left, 255 = full down/right; the game's per-axis dead
//! zone (|b − 127| < 48) and scale (/76) are applied by `PadState`, not here. A gamepad stick is scaled per
//! axis by [`STICK_SCALE`] and clamped, then mapped linearly (`round(127.5 + 127.5·v)`, Bevy's y up → PS2 y
//! down): the DualShock 2's range, which reads full on both axes at a full diagonal; keys give full deflection
//! (0 / 255), or half deflection (`PadInput::axis_byte(±0.5)`) with Shift held. Buttons are digital: pressure
//! 0xff while held (`PadInput::press`).
//!
//! Scripted input (`RC_PLAY_SCRIPT`), for deterministic runs: see [`Script`]. With a script the devices are
//! ignored.

use bevy::input::mouse::{AccumulatedMouseMotion, MouseButtonInput};
use bevy::input::keyboard::KeyboardInput;
use bevy::input::gamepad::GamepadButtonStateChangedEvent;
use std::collections::{HashMap, VecDeque};
use bevy::prelude::*;
use rc_game::pad::{button, PadInput};

pub const CONTROLS: &str = "\
play controls (PS2 pad):  left stick = WASD / arrow keys (Shift: half stick = walk) | X = Space | [] = J | O = K | /\\ = L
                          L1 = Q | R1 = E or Ctrl (crouch) | L2 = Z | R2 = C | Start = Enter | Select = Backspace
                          d-pad = T/F/G/H | right stick = mouse with the right button held, or , and . | R3 = V or middle mouse
                          gamepad: sticks, South = X, East = O, West = [], North = /\\, bumpers L1/R1, triggers L2/R2,
                          Start/Select, stick clicks L3/R3, d-pad
engine keys:              Tab = fly camera <-> game camera (the fly camera takes the keys; the pad is neutral) |
                          R = respawn at the level's uid-0 moby | P = print the camera | Esc releases the cursor
                          F5 = save state | F6 = next state slot | F7 = load state
                          gamepad: Select + d-pad up/down = save/load state, Select + left/right = change state slot
                          F9 = dump the hero and the mobys near him | F10 = the respawn state (compare with the PCSX2 respawn probe) | N = noclip (dev builds)";

/// A gamepad stick's scale per axis before the byte, clamped (PCSX2's DualShock 2 default, 133 %). A DualShock 2
/// reads full on both axes at a full diagonal; a modern pad's round gate gives 0.71 on each, which the game's dead
/// zone and scale decode to a stick length of 0.80, under the walk / run table's 0.82 (`SPEED_TABLE`): held fully
/// toward a diagonal, Ratchet walked. Scaled, a full diagonal decodes to full on both axes, the right stick turns the
/// camera at full rate from about three quarters of its travel, and the game's dead zone (48 of 127) covers about
/// 28 % of the travel instead of 38 %.
pub const STICK_SCALE: f32 = 1.33;

/// Mouse pixels per frame for a full right-stick deflection.
const MOUSE_FULL: f32 = 12.0;

const KEY_BUTTONS: &[(KeyCode, u32)] = &[
    (KeyCode::Space, button::CROSS),
    (KeyCode::KeyJ, button::SQUARE),
    (KeyCode::KeyK, button::CIRCLE),
    (KeyCode::KeyL, button::TRIANGLE),
    (KeyCode::KeyQ, button::L1),
    (KeyCode::KeyE, button::R1),
    (KeyCode::ControlLeft, button::R1),
    (KeyCode::KeyZ, button::L2),
    (KeyCode::KeyC, button::R2),
    (KeyCode::Enter, button::START),
    (KeyCode::Backspace, button::SELECT),
    (KeyCode::KeyV, button::R3),
    (KeyCode::KeyT, button::UP),
    (KeyCode::KeyG, button::DOWN),
    (KeyCode::KeyF, button::LEFT),
    (KeyCode::KeyH, button::RIGHT),
];
const PAD_BUTTONS: &[(GamepadButton, u32)] = &[
    (GamepadButton::South, button::CROSS),
    (GamepadButton::West, button::SQUARE),
    (GamepadButton::East, button::CIRCLE),
    (GamepadButton::North, button::TRIANGLE),
    (GamepadButton::LeftTrigger, button::L1),
    (GamepadButton::RightTrigger, button::R1),
    (GamepadButton::LeftTrigger2, button::L2),
    (GamepadButton::RightTrigger2, button::R2),
    (GamepadButton::Start, button::START),
    (GamepadButton::Select, button::SELECT),
    (GamepadButton::LeftThumb, button::L3),
    (GamepadButton::RightThumb, button::R3),
    (GamepadButton::DPadUp, button::UP),
    (GamepadButton::DPadDown, button::DOWN),
    (GamepadButton::DPadLeft, button::LEFT),
    (GamepadButton::DPadRight, button::RIGHT),
];


/// Live gameplay edges survive render frames with no game tick. Independent
/// buttons advance together; a release/repress of one button occupies two ticks.
/// Menus/media retain their existing raw snapshot path. Gameplay explicitly
/// enables this queue only while it owns live input, preventing paused/load
/// inputs from replaying after a context change.
#[derive(Resource, Default)]
pub struct TickButtons {
    keys: ButtonInput<KeyCode>,
    pad: u16,
    middle: bool,
    pads: HashMap<Entity, u16>,
    observed: u16,
    delivered: u16,
    pending: [VecDeque<bool>; 16],
    enabled: bool,
    suppressed: bool,
}

impl TickButtons {
    fn combined(&self) -> u16 {
        KEY_BUTTONS.iter().filter(|(key, _)| self.keys.pressed(*key))
            .fold(self.pad | if self.middle { button::R3 as u16 } else { 0 }, |mask, (_, bit)| mask | *bit as u16)
    }

    fn record_pad(&mut self, entity: Entity, bit: u16, pressed: bool) {
        let Some(mask) = self.pads.get_mut(&entity) else { return };
        if pressed { *mask |= bit; } else { *mask &= !bit; }
        self.pad = self.pads.values().fold(0, |mask, value| mask | value);
        self.record(self.combined());
    }

    fn record(&mut self, held: u16) {
        for bit in 0..16 {
            let mask = 1 << bit;
            if (held ^ self.observed) & mask != 0 {
                let queue = &mut self.pending[bit];
                // Bound pathological input floods; never replay an arbitrarily
                // old backlog or leave a button stuck after an overflow.
                if queue.len() == 8 { queue.clear(); }
                queue.push_back(held & mask != 0);
            }
        }
        self.observed = held;
    }

    fn reset(&mut self, held: u16) {
        for queue in &mut self.pending { queue.clear(); }
        self.observed = held;
        self.delivered = held;
    }

    pub fn set_enabled(&mut self, enabled: bool, raw: PadInput) {
        if self.enabled != enabled || !enabled { self.reset(raw.buttons); }
        self.enabled = enabled;
    }

    pub fn suppress(&mut self) {
        self.reset(0);
        self.suppressed = true;
    }

    /// Called only after gameplay's early returns: skipped ticks consume nothing.
    pub fn next_tick(&mut self, raw: PadInput) -> PadInput {
        if !self.enabled { return raw; }
        let before = self.delivered;
        for bit in 0..16 {
            if let Some(held) = self.pending[bit].pop_front() {
                if held { self.delivered |= 1 << bit; } else { self.delivered &= !(1 << bit); }
            }
        }
        if before != self.delivered && input_trace_enabled() {
            println!("gameplay pad edge: us={} buttons={:#06x}", input_trace_micros(), self.delivered);
        }
        PadInput { buttons: 0, pressure: [0; 12], ..raw }.press(self.delivered as u32)
    }
}

/// SDL mappings for pads missing from gilrs' bundled SDL_GameControllerDB. Without one, gilrs maps evdev codes by
/// name, and `xpad` reports the Xbox X button as `BTN_X` (= `BTN_NORTH`): X and Y swap.
const EXTRA_SDL_MAPPINGS: &str = "\
03000000c82d00000f20000000020000,8BitDo Ultimate 3-mode Controller for Xbox,a:b0,b:b1,back:b6,dpdown:h0.4,dpleft:h0.8,dpright:h0.2,dpup:h0.1,guide:b8,leftshoulder:b4,leftstick:b9,lefttrigger:a2,leftx:a0,lefty:a1,misc1:b11,rightshoulder:b5,rightstick:b10,righttrigger:a5,rightx:a3,righty:a4,start:b7,x:b2,y:b3,platform:Linux,";

/// Hands [`EXTRA_SDL_MAPPINGS`] to gilrs through `SDL_GAMECONTROLLERCONFIG` (Bevy builds gilrs itself, with no
/// mapping hook), before any mappings already there (the user's or Steam's): gilrs keeps the last line per UUID, so
/// theirs win. Call before any thread starts.
pub fn install_sdl_mappings() {
    let existing = std::env::var("SDL_GAMECONTROLLERCONFIG").unwrap_or_default();
    std::env::set_var("SDL_GAMECONTROLLERCONFIG", format!("{EXTRA_SDL_MAPPINGS}\n{existing}"));
}

/// This frame's pad read (sampled in `PreUpdate`, used by every tick of the frame).
#[derive(Resource, Clone, Copy, Debug, Default)]
pub struct PadFrame(pub PadInput);

/// Observe the platform before frame-exact runs clear live input. Gameplay
/// samples only after that optional filter, so diagnostics cannot affect play.
#[derive(SystemSet, Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum InputPhase { Observe, Clear }

pub fn configure_sampling(app: &mut App) {
    app.init_resource::<TickButtons>()
        .configure_sets(PreUpdate, (InputPhase::Observe, InputPhase::Clear).chain().after(bevy::input::InputSystems))
        .add_systems(PreUpdate, trace_system.in_set(InputPhase::Observe));
    let exit_mode = match std::env::var("RC_HANDHELD_EXIT_CHORD").as_deref() {
        Ok("1") => Some(HandheldExitMode::Both),
        Ok("fallback") => Some(HandheldExitMode::FallbackOnly),
        _ => None,
    };
    if let Some(mode) = exit_mode {
        app.insert_resource(mode).add_systems(Update, handheld_exit_chord);
    }
}

#[derive(Resource, PartialEq)]
enum HandheldExitMode { Both, FallbackOnly }

#[derive(Default)]
struct HandheldExit {
    fallback_hold: f32,
    requested: bool,
}

impl HandheldExit {
    fn update(&mut self, menu_start: bool, start_select: bool, delta: f32, card_idle: bool) -> bool {
        self.fallback_hold = if start_select { self.fallback_hold + delta } else { 0.0 };
        // Remember an exit requested during a card operation so a brief M +
        // Start press completes as soon as the operation has finished.
        self.requested |= menu_start || self.fallback_hold >= 2.0;
        self.requested && card_idle
    }
}

/// Hold Start + Select to exit after card operations finish. When there is no
/// independent supervisor, M + Start also requests a graceful exit.
fn handheld_exit_chord(
    gamepads: Query<&Gamepad>,
    mode: Res<HandheldExitMode>,
    time: Res<Time<Real>>,
    mut state: Local<HandheldExit>,
    mut exit: MessageWriter<AppExit>,
) {
    let menu_start = *mode == HandheldExitMode::Both
        && gamepads.iter().any(|pad| pad.pressed(GamepadButton::Mode) && pad.pressed(GamepadButton::Start));
    let start_select = gamepads.iter().any(|pad| pad.pressed(GamepadButton::Start) && pad.pressed(GamepadButton::Select));
    let idle = crate::saves::with_card(|card| card.idle()).unwrap_or(false);
    if state.update(menu_start, start_select, time.delta_secs(), idle) {
        exit.write(AppExit::Success);
    }
}

/// A Bevy stick value in [−1, 1] (y up) → the raw libpad2 byte (y down).
fn raw_axis(v: f32) -> u8 { (127.5 + 127.5 * v.clamp(-1.0, 1.0)).round().clamp(0.0, 255.0) as u8 }

/// Keyboard + mouse + every gamepad → one pad read. Gamepads are merged (buttons ORed, a deflected stick wins)
/// rather than taking the first: on Linux, gilrs also lists non-pads with axes (e.g. a wireless keyboard
/// receiver), which can come first and would leave the real pad unread.
pub fn sample<'a>(
    keys: &ButtonInput<KeyCode>,
    mouse: &ButtonInput<MouseButton>,
    motion: &AccumulatedMouseMotion,
    gamepads: impl IntoIterator<Item = &'a Gamepad>,
) -> PadInput {
    let mut p = PadInput::neutral();
    let mut buttons = 0u32;

    // Keyboard left stick (per axis full or half deflection).
    let k = |a: KeyCode, b: KeyCode| keys.pressed(a) || keys.pressed(b);
    let x = k(KeyCode::KeyD, KeyCode::ArrowRight) as i32 - k(KeyCode::KeyA, KeyCode::ArrowLeft) as i32;
    let y = k(KeyCode::KeyS, KeyCode::ArrowDown) as i32 - k(KeyCode::KeyW, KeyCode::ArrowUp) as i32;
    if x != 0 || y != 0 {
        let walk = keys.any_pressed([KeyCode::ShiftLeft, KeyCode::ShiftRight]);
        let byte = |v: i32| if v == 0 { 0x7f } else if walk { PadInput::axis_byte(0.5 * v as f32) } else if v < 0 { 0 } else { 0xff };
        p.lx = byte(x);
        p.ly = byte(y);
    }
    // Right stick: mouse while the right button is held (the fly camera's grab locks the cursor), or , and .
    let rkx = keys.pressed(KeyCode::Period) as i32 - keys.pressed(KeyCode::Comma) as i32;
    if rkx != 0 { p.rx = if rkx < 0 { 0 } else { 0xff }; }
    if mouse.pressed(MouseButton::Right) && motion.delta != Vec2::ZERO {
        p.rx = raw_axis(motion.delta.x / MOUSE_FULL);
        p.ry = raw_axis(-motion.delta.y / MOUSE_FULL);
    }
    for &(key, b) in KEY_BUTTONS {
        if keys.pressed(key) { buttons |= b; }
    }
    if mouse.pressed(MouseButton::Middle) { buttons |= button::R3; }

    for g in gamepads {
        let (l, r) = (g.left_stick(), g.right_stick());
        if l != Vec2::ZERO {
            p.lx = raw_axis(l.x * STICK_SCALE);
            p.ly = raw_axis(-l.y * STICK_SCALE);
        }
        if r != Vec2::ZERO {
            p.rx = raw_axis(r.x * STICK_SCALE);
            p.ry = raw_axis(-r.y * STICK_SCALE);
        }
        for &(gb, b) in PAD_BUTTONS {
            if g.pressed(gb) { buttons |= b; }
        }
    }
    p.press(buttons)
}

/// Samples the devices into [`PadFrame`] (after Bevy's input systems).
pub fn sample_system(
    keys: Res<ButtonInput<KeyCode>>,
    mouse: Res<ButtonInput<MouseButton>>,
    motion: Res<AccumulatedMouseMotion>,
    gamepads: Query<(Entity, &Gamepad)>,
    mut frame: ResMut<PadFrame>,
    mut edges: ResMut<TickButtons>,
    (mut key_events, mut mouse_events, mut pad_events): (
        MessageReader<KeyboardInput>, MessageReader<MouseButtonInput>, MessageReader<GamepadButtonStateChangedEvent>,
    ),
) {
    frame.0 = sample(&keys, &mouse, &motion, gamepads.iter().map(|(_, pad)| pad));
    let pad_mask = |pad: &Gamepad| PAD_BUTTONS.iter().filter(|(key, _)| pad.pressed(*key))
        .fold(0u16, |mask, (_, bit)| mask | *bit as u16);
    let topology_changed = edges.pads.len() != gamepads.iter().count()
        || gamepads.iter().any(|(id, _)| !edges.pads.contains_key(&id));
    if topology_changed {
        edges.pads = gamepads.iter().map(|(id, pad)| (id, pad_mask(pad))).collect();
        edges.pad = edges.pads.values().fold(0, |mask, value| mask | value);
        edges.reset(frame.0.buttons);
    }
    if std::mem::take(&mut edges.suppressed) {
        key_events.clear(); mouse_events.clear(); pad_events.clear();
        edges.reset(frame.0.buttons);
    } else {
        for event in key_events.read() {
            if event.repeat || !KEY_BUTTONS.iter().any(|(key, _)| *key == event.key_code) { continue; }
            if event.state.is_pressed() { edges.keys.press(event.key_code); } else { edges.keys.release(event.key_code); }
            let held = edges.combined();
            edges.record(held);
        }
        for event in mouse_events.read() {
            if event.button != MouseButton::Middle { continue; }
            edges.middle = event.state.is_pressed();
            let held = edges.combined();
            edges.record(held);
        }
        for event in pad_events.read() {
            let Some((_, bit)) = PAD_BUTTONS.iter().find(|(key, _)| *key == event.button) else { continue };
            edges.record_pad(event.entity, *bit as u16, event.state.is_pressed());
        }
    }
    edges.keys = keys.clone();
    edges.middle = mouse.pressed(MouseButton::Middle);
    edges.pads = gamepads.iter().map(|(id, pad)| (id, pad_mask(pad))).collect();
    edges.pad = edges.pads.values().fold(0, |mask, value| mask | value);
    // Reconcile focus/disconnect/synthetic state changes that have no message.
    edges.record(frame.0.buttons);
    if !edges.enabled { edges.reset(frame.0.buttons); }
}

fn input_trace_enabled() -> bool {
    static ENABLED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *ENABLED.get_or_init(|| std::env::var("RC_INPUT_TRACE").as_deref() == Ok("1"))
}

fn input_trace_micros() -> u128 {
    std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap_or_default().as_micros()
}

fn trace_system(
    keys: Res<ButtonInput<KeyCode>>,
    mouse: Res<ButtonInput<MouseButton>>,
    motion: Res<AccumulatedMouseMotion>,
    gamepads: Query<&Gamepad>,
    mut events: MessageReader<GamepadButtonStateChangedEvent>,
    mut previous: Local<Option<(usize, [u8; 18])>>,
) {
    // Observe the real platform adapter even when a deterministic gameplay
    // script supplies the tick's input. This does not inject or change input.
    if input_trace_enabled() {
        for event in events.read() {
            println!("platform pad edge: us={} gamepad={:?} button={:?} state={:?}",
                input_trace_micros(), event.entity, event.button, event.state);
        }
        let state = (gamepads.iter().count(), sample(&keys, &mouse, &motion, &gamepads).bytes());
        if *previous != Some(state) {
            println!("platform pad: gamepads {}, libpad2 bytes {:?}", state.0, state.1);
            *previous = Some(state);
        }
    } else { events.clear(); }
}

/// Exercise the production gilrs/Bevy/libpad2 path without graphics or game
/// data. JSON packets change only when actual platform state changes; no script
/// or injected Bevy state supplies the result. The caller bounds this mode.
pub fn platform_probe() -> anyhow::Result<AppExit> {
    use std::time::{Duration, Instant};
    let mut app = App::new();
    app.add_plugins((MinimalPlugins, bevy::input::InputPlugin, bevy::gilrs::GilrsPlugin))
        .init_resource::<PadFrame>();
    configure_sampling(&mut app);
    app.add_systems(PreUpdate, sample_system.after(InputPhase::Clear));
    app.finish();
    app.cleanup();
    let start = Instant::now();
    let mut previous = None;
    let mut packets = 0;
    let mut connected = false;
    println!("RERAC_PLATFORM_INPUT {{\"schema\":1,\"kind\":\"ready\",\"limit_seconds\":45}}");
    while start.elapsed() < Duration::from_secs(45) {
        app.update();
        let world = app.world_mut();
        let count = world.query_filtered::<Entity, With<Gamepad>>().iter(world).count();
        let state = (count, world.resource::<PadFrame>().0.bytes());
        connected |= count != 0;
        if previous != Some(state) {
            packets += 1;
            println!("RERAC_PLATFORM_INPUT {{\"schema\":1,\"kind\":\"packet\",\"gamepads\":{},\"bytes\":{:?}}}", state.0, state.1);
            previous = Some(state);
        }
        std::thread::sleep(Duration::from_millis(8));
    }
    println!("RERAC_PLATFORM_INPUT {{\"schema\":1,\"kind\":\"complete\",\"connected\":{connected},\"packets\":{packets}}}");
    anyhow::ensure!(connected, "No platform gamepad was observed");
    Ok(AppExit::Success)
}

/// `RC_PLAY_SCRIPT`: pad input per gameplay tick, `item,item,...` with `item = range:action`.
///
/// * `range`: `a-b` (ticks a through b, inclusive) or `a`. Tick t is the (t+1)-th gameplay tick since the
///   level started (`Game::counter` before the tick); in frame-exact mode (`RC_SCREENSHOT_FRAME` /
///   `RC_DETERMINISTIC=1`) tick t runs in update t+1, so `RC_SCREENSHOT_FRAME=N` shows the state after
///   ticks 0..N−1.
/// * `action`: `stick x y` (left stick, x right, y down, each in [−1, 1]: `stick 0 -1` = full forward;
///   `PadInput::stick`, the byte that decodes to exactly that value), `rstick x y` (right stick), or
///   `press B[+B...]` (hold buttons: `X`/`CROSS`, `SQUARE`, `CIRCLE`/`O`, `TRIANGLE`, `L1`, `R1`, `L2`, `R2`,
///   `L3`, `R3`, `START`, `SELECT`, `UP`, `DOWN`, `LEFT`, `RIGHT`).
///
/// Items whose ranges overlap combine (the last stick item wins). Ticks no item covers are neutral.
/// Example: `0-179:stick 0 -1` runs forward for 180 ticks; `60-90:press X` holds jump for 31 ticks.
#[derive(Clone, Debug, Default)]
pub struct Script {
    items: Vec<(u64, u64, Action)>,
}

#[derive(Clone, Copy, Debug)]
enum Action {
    Stick(f32, f32),
    RStick(f32, f32),
    Press(u32),
}

fn button_named(s: &str) -> Option<u32> {
    Some(match s.to_ascii_uppercase().as_str() {
        "X" | "CROSS" => button::CROSS,
        "SQUARE" => button::SQUARE,
        "O" | "CIRCLE" => button::CIRCLE,
        "TRIANGLE" => button::TRIANGLE,
        "L1" => button::L1,
        "R1" => button::R1,
        "L2" => button::L2,
        "R2" => button::R2,
        "L3" => button::L3,
        "R3" => button::R3,
        "START" => button::START,
        "SELECT" => button::SELECT,
        "UP" => button::UP,
        "DOWN" => button::DOWN,
        "LEFT" => button::LEFT,
        "RIGHT" => button::RIGHT,
        _ => return None,
    })
}

impl Script {
    pub fn parse(s: &str) -> Result<Script, String> {
        let mut items = Vec::new();
        for item in s.split(',').map(str::trim).filter(|i| !i.is_empty()) {
            let (range, action) = item.split_once(':').ok_or_else(|| format!("{item:?}: expected range:action"))?;
            let num = |v: &str| v.trim().parse::<u64>().map_err(|_| format!("{item:?}: bad tick {v:?}"));
            let (a, b) = match range.split_once('-') {
                Some((a, b)) => (num(a)?, num(b)?),
                None => (num(range)?, num(range)?),
            };
            if b < a { return Err(format!("{item:?}: empty range")); }
            let words: Vec<&str> = action.split_whitespace().collect();
            let f = |v: &str| v.parse::<f32>().map_err(|_| format!("{item:?}: bad number {v:?}"));
            let action = match words.as_slice() {
                ["stick", x, y] => Action::Stick(f(x)?, f(y)?),
                ["rstick", x, y] => Action::RStick(f(x)?, f(y)?),
                ["press", names] => Action::Press(
                    names.split('+').try_fold(0u32, |m, n| button_named(n).map(|b| m | b).ok_or_else(|| format!("{item:?}: unknown button {n:?}")))?,
                ),
                _ => return Err(format!("{item:?}: expected `stick x y`, `rstick x y` or `press B[+B]`")),
            };
            items.push((a, b, action));
        }
        Ok(Script { items })
    }

    /// The pad read of tick `t`.
    pub fn at(&self, t: u64) -> PadInput {
        let mut p = PadInput::neutral();
        for &(a, b, act) in &self.items {
            if t < a || t > b { continue; }
            p = match act {
                Action::Stick(x, y) => p.stick(x, y),
                Action::RStick(x, y) => p.rstick(x, y),
                Action::Press(m) => p.press(m),
            };
        }
        p
    }

    /// The last tick any item covers.
    pub fn end(&self) -> u64 { self.items.iter().map(|i| i.1).max().unwrap_or(0) }
}

#[cfg(test)]
mod tests {
    #[test]
    fn multiple_pads_preserve_edges_without_releasing_another_pads_button() {
        let mut world = World::new();
        let a = world.spawn_empty().id();
        let b = world.spawn_empty().id();
        let mut edges = TickButtons::default();
        edges.pads.insert(a, 0);
        edges.pads.insert(b, 0);
        edges.set_enabled(true, PadInput::neutral());
        let cross = button::CROSS as u16;
        edges.record_pad(b, cross, true);
        edges.record_pad(a, cross, true);
        edges.record_pad(b, cross, false);
        assert_eq!(edges.next_tick(PadInput::neutral()).buttons, cross);
        assert_eq!(edges.next_tick(PadInput::neutral()).buttons, cross);
        edges.record_pad(a, cross, false);
        edges.record_pad(b, cross, true);
        assert_eq!(edges.next_tick(PadInput::neutral()).buttons, 0);
        assert_eq!(edges.next_tick(PadInput::neutral()).buttons, cross);
    }

    use super::*;
    use rc_game::pad::{axis, PadState};

    fn edge_app() -> (App, Entity) {
        let mut app = App::new();
        app.add_plugins((MinimalPlugins, bevy::input::InputPlugin)).init_resource::<PadFrame>();
        configure_sampling(&mut app);
        app.add_systems(PreUpdate, sample_system.after(InputPhase::Clear));
        let pad = app.world_mut().spawn(Gamepad::default()).id();
        app.update();
        app.world_mut().resource_mut::<TickButtons>().set_enabled(true, PadInput::neutral());
        (app, pad)
    }

    fn pad_event(app: &mut App, pad: Entity, key: GamepadButton, held: bool) {
        use bevy::input::gamepad::{RawGamepadEvent, RawGamepadButtonChangedEvent};
        app.world_mut().resource_mut::<Messages<RawGamepadEvent>>()
            .write(RawGamepadEvent::Button(RawGamepadButtonChangedEvent::new(pad, key, if held { 1.0 } else { 0.0 })));
    }

    fn read_tick(app: &mut App, state: &mut PadState) -> PadInput {
        let raw = app.world().resource::<PadFrame>().0;
        let input = app.world_mut().resource_mut::<TickButtons>().next_tick(raw);
        state.update(Some(&input.bytes()), false);
        input
    }

    #[test]
    fn live_edges_preserve_second_jump_press_in_one_render_batch() {
        let (mut app, pad) = edge_app();
        let mut state = PadState::default();
        pad_event(&mut app, pad, GamepadButton::South, true);
        app.update();
        read_tick(&mut app, &mut state);
        assert_eq!(state.pressed & button::CROSS, button::CROSS);
        let mut old_snapshot_path = state.clone();
        pad_event(&mut app, pad, GamepadButton::South, false);
        pad_event(&mut app, pad, GamepadButton::South, true);
        app.update();
        // This is the old bug: the final snapshot still says held, so no new edge.
        old_snapshot_path.update(Some(&app.world().resource::<PadFrame>().0.bytes()), false);
        assert_eq!(old_snapshot_path.pressed & button::CROSS, 0);
        let release = read_tick(&mut app, &mut state);
        assert_eq!(state.released & button::CROSS, button::CROSS);
        assert_eq!(release.pressure[6], 0);
        let press = read_tick(&mut app, &mut state);
        assert_eq!(state.pressed & button::CROSS, button::CROSS);
        assert_eq!(press.pressure[6], 255);
        read_tick(&mut app, &mut state);
        assert_eq!(state.pressed & button::CROSS, 0);
    }

    #[test]
    fn live_edges_keep_two_short_taps_across_frames_without_ticks() {
        let (mut app, pad) = edge_app();
        for held in [true, false, true, false] { pad_event(&mut app, pad, GamepadButton::South, held); }
        app.update();
        // No game tick (e.g. exhausted catch-up budget) must not discard the taps.
        app.update();
        assert_eq!(app.world().resource::<PadFrame>().0.buttons, 0);
        let mut state = PadState::default();
        let mut presses = 0;
        for expected in [true, false, true, false] {
            let input = read_tick(&mut app, &mut state);
            assert_eq!(input.buttons & button::CROSS as u16 != 0, expected);
            presses += usize::from(state.pressed & button::CROSS != 0);
        }
        assert_eq!(presses, 2);
    }

    #[test]
    fn live_edges_keep_chords_together_and_latest_sticks() {
        let (mut app, pad) = edge_app();
        pad_event(&mut app, pad, GamepadButton::RightTrigger, true);
        pad_event(&mut app, pad, GamepadButton::South, true);
        app.update();
        app.world_mut().resource_mut::<PadFrame>().0.lx = 255;
        let input = read_tick(&mut app, &mut PadState::default());
        assert_eq!(input.buttons as u32, button::R1 | button::CROSS);
        assert_eq!(input.lx, 255);
    }

    #[test]
    fn live_edges_respect_shared_button_sources_and_context_reset() {
        let (mut app, pad) = edge_app();
        app.world_mut().resource_mut::<ButtonInput<KeyCode>>().press(KeyCode::Space);
        pad_event(&mut app, pad, GamepadButton::South, true);
        app.update();
        let mut state = PadState::default();
        read_tick(&mut app, &mut state);
        pad_event(&mut app, pad, GamepadButton::South, false);
        app.update();
        read_tick(&mut app, &mut state);
        assert_eq!(state.released & button::CROSS, 0, "keyboard still holds jump");
        app.world_mut().resource_mut::<ButtonInput<KeyCode>>().release(KeyCode::Space);
        pad_event(&mut app, pad, GamepadButton::South, true);
        pad_event(&mut app, pad, GamepadButton::South, false);
        app.update();
        let raw = app.world().resource::<PadFrame>().0;
        let mut edges = app.world_mut().resource_mut::<TickButtons>();
        edges.set_enabled(false, raw); // Menu/fly/scene/loading takes ownership.
        edges.set_enabled(true, raw);
        assert_eq!(edges.next_tick(raw).buttons, 0, "no stale action after resuming");
    }

    #[test]
    fn handheld_exit_waits_for_card_and_keeps_the_fallback() {
        let mut exit = HandheldExit::default();
        assert!(!exit.update(true, false, 0.1, false));
        assert!(exit.update(false, false, 0.1, true));

        let mut fallback = HandheldExit::default();
        assert!(!fallback.update(false, true, 1.9, true));
        assert!(fallback.update(false, true, 0.1, true));

        let mut released = HandheldExit::default();
        assert!(!released.update(false, true, 1.5, true));
        assert!(!released.update(false, false, 0.1, true));
        assert!(!released.update(false, true, 0.6, true));
    }

    #[test]
    fn script_ranges_and_actions() {
        let s = Script::parse("0-120:stick 0 -1, 60:press X+R1, 200-201:rstick 1 0").unwrap();
        assert_eq!(s.at(0), PadInput::neutral().stick(0.0, -1.0));
        assert_eq!(s.at(60), PadInput::neutral().stick(0.0, -1.0).press(button::CROSS | button::R1));
        assert_eq!(s.at(121), PadInput::neutral());
        assert_eq!(s.at(201).rx, PadInput::axis_byte(1.0));
        assert_eq!(s.end(), 201);
        assert!(Script::parse("5-1:press X").is_err());
        assert!(Script::parse("1:press Y").is_err());
        assert!(Script::parse("1:jump").is_err());
    }

    #[test]
    fn device_encoding_decodes_like_a_pad() {
        // Linear gamepad bytes: centre decodes to 0, full deflection to ±1, up/left negative.
        assert_eq!(axis(raw_axis(0.0)).to_f32(), 0.0);
        assert_eq!(axis(raw_axis(1.0)).to_f32(), 1.0);
        assert_eq!(axis(raw_axis(-1.0)).to_f32(), -1.0);
        assert_eq!(axis(raw_axis(0.3)).to_f32(), 0.0); // inside the game's dead zone (|b - 127| < 48)
        // Keyboard forward = stick up = ly byte 0.
        let mut keys = ButtonInput::<KeyCode>::default();
        keys.press(KeyCode::KeyW);
        keys.press(KeyCode::Space);
        let p = sample(&keys, &ButtonInput::default(), &AccumulatedMouseMotion::default(), []);
        let mut pad = PadState::default();
        pad.update(Some(&p.bytes()), false);
        assert_eq!((pad.lx.to_f32(), pad.ly.to_f32()), (0.0, -1.0));
        assert!(pad.pressed & button::CROSS != 0);
        // Shift: half stick.
        keys.press(KeyCode::ShiftLeft);
        let p = sample(&keys, &ButtonInput::default(), &AccumulatedMouseMotion::default(), []);
        pad.update(Some(&p.bytes()), false);
        assert!((pad.ly.to_f32() + 0.5).abs() < 0.01);
    }
}
