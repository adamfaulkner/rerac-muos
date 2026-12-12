//! Persistent quick checkpoints for Ratchet & Clank. Save states have their own
//! files and use the same progression and level reconstruction as the memory card.

use crate::game_camera::CameraSource;
use crate::gameplay::{Persistent, Play, PlayScript, Session};
use crate::input_map::PadFrame;
use crate::level_switch::LevelChange;
use anyhow::{Context, Result, ensure};
use bevy::prelude::*;
use rc_game::game_state::{GameState, LEVEL_COUNT, SessionState};
use rc_game::pad::{PadInput, button};
use std::fs::{self, File, OpenOptions};
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

const SLOTS: usize = 3;
const MAGIC: &[u8; 8] = b"RERACQS1";
const HEADER_LEN: usize = MAGIC.len() + 5 * 4 + 2;
const DIRECTIONS: u32 = button::UP | button::DOWN | button::LEFT | button::RIGHT;

#[derive(Resource, Debug, PartialEq)]
pub(crate) struct ResumePose {
    pub pos: [f32; 3],
    pub yaw: f32,
}

pub(crate) struct Restore {
    pub state: GameState,
    pub session: SessionState,
    pub pose: ResumePose,
    pub slot: usize,
}

#[derive(Resource, Default)]
pub(crate) struct Controls {
    slot: usize,
    chord: u32,
    message: Option<(String, Instant)>,
}

impl Controls {
    pub(crate) fn notice(&mut self, text: impl Into<String>) {
        let text = text.into();
        println!("save states: {text}");
        self.message = Some((text, Instant::now() + Duration::from_secs(3)));
    }
}

#[derive(Clone, Copy)]
enum Action { Save, Load, Previous, Next }

fn action(keys: &ButtonInput<KeyCode>, chord: Option<u32>) -> Option<Action> {
    match chord {
        Some(button::UP) => Some(Action::Save),
        Some(button::DOWN) => Some(Action::Load),
        Some(button::LEFT) => Some(Action::Previous),
        Some(button::RIGHT) => Some(Action::Next),
        _ if keys.just_pressed(KeyCode::F5) => Some(Action::Save),
        _ if keys.just_pressed(KeyCode::F6) => Some(Action::Next),
        _ if keys.just_pressed(KeyCode::F7) => Some(Action::Load),
        _ => None,
    }
}

fn chord(pad: PadInput) -> u32 {
    let buttons = u32::from(pad.buttons);
    if buttons & button::SELECT != 0 && buttons & button::START == 0 { buttons & DIRECTIONS } else { 0 }
}

pub(crate) fn game_pad(mut pad: PadInput) -> PadInput {
    if chord(pad).count_ones() == 1 {
        pad.buttons &= !(button::SELECT | DIRECTIONS) as u16;
        pad.pressure[..4].fill(0);
    }
    pad
}

pub(crate) fn input(
    keys: Res<ButtonInput<KeyCode>>,
    (pad, mut edges): (Res<PadFrame>, ResMut<crate::input_map::TickButtons>),
    (source, script): (Res<CameraSource>, Res<PlayScript>),
    (mode, fade): (Option<Res<crate::menu_render::MenuMode>>, Option<Res<crate::scene_render::FadeHold>>),
    play: Option<ResMut<Play>>,
    (state, session): (Option<Res<Persistent>>, Option<Res<Session>>),
    mut change: ResMut<LevelChange>,
    mut controls: ResMut<Controls>,
) {
    let Some((mut play, (state, session))) = play.zip(state.zip(session)) else { return };
    let scripted = script.at(mode.as_ref().map_or(play.game.counter.saturating_sub(1), |m| m.loop_frame));
    let chord = chord(scripted.unwrap_or(pad.0));
    let previous = std::mem::replace(&mut controls.chord, chord);
    if *source != CameraSource::Play || crate::saves::front_end_active()
        || play.death_pending || play.game.camera_paused || change.restoring()
        || mode.is_some_and(|m| m.state.mode != rc_game::menus::mode::Mode::Gameplay)
        || fade.is_some_and(|f| f.frames != 0)
    {
        return;
    }
    if chord.count_ones() == 1 {
        edges.set_enabled(false, pad.0);
    }
    let no_keys = ButtonInput::default();
    let Some(action) = action(if scripted.is_some() { &no_keys } else { &keys }, (chord != previous).then_some(chord)) else { return };
    let step = match action {
        Action::Previous => SLOTS - 1,
        Action::Next => 1,
        _ => 0,
    };
    if step != 0 {
        controls.slot = (controls.slot + step) % SLOTS;
        let slot = controls.slot + 1;
        controls.notice(format!("Save state slot {slot}"));
        return;
    }
    let slot = controls.slot;
    let result = match action {
        Action::Save => save(slot, &mut play, &state.0),
        Action::Load => load(slot, &state.0, session.0.tick_scale).and_then(|restore| {
            ensure!(change.start_restore(restore), "a level change is already in progress");
            Ok(())
        }),
        _ => unreachable!(),
    };
    match result {
        Ok(()) => controls.notice(format!("{} state {}", if matches!(action, Action::Save) { "Saved" } else { "Loading" }, slot + 1)),
        Err(error) => controls.notice(format!("{error}")),
    }
}

fn path(slot: usize) -> Result<PathBuf> {
    crate::saves::with_card(|card| {
        let root = card.fs.root.as_ref()?;
        let campaign = if card.card.slot >= 0 { format!("save{}", card.card.slot) } else { "unslotted".into() };
        Some(root.join("states").join(card.dir.trim_start_matches('/')).join(format!("{campaign}-{}.bin", slot + 1)))
    }).flatten().context("Save states require an enabled memory card")
}

fn save(slot: usize, play: &mut Play, state: &GameState) -> Result<()> {
    let hero = &play.game.hero;
    ensure!((0..LEVEL_COUNT).contains(&state.global.level) && hero.health > 0
        && hero.mode == 0 && hero.gravity_mode == 0 && hero.grounded() && hero.ground_moby.is_none(),
        "Save states require Ratchet on solid ground");
    let pose = ResumePose { pos: hero.position(), yaw: hero.yaw().to_f32() };
    let hp = hero.health;
    let mut state = state.clone();
    rc_game::memcard::capture(&mut state, &crate::saves::capture(play));
    let file = path(slot)?;
    atomic_write(&file, &encode(&pose, hp, &state)).context("Could not write save state")
}

fn encode(pose: &ResumePose, hp: i32, state: &GameState) -> Vec<u8> {
    let mut bytes = MAGIC.to_vec();
    for component in pose.pos.into_iter().chain([pose.yaw]) {
        bytes.extend_from_slice(&component.to_le_bytes());
    }
    bytes.extend_from_slice(&hp.to_le_bytes());
    bytes.extend_from_slice(&rc_formats::save_game::crc16(&bytes).to_le_bytes());
    bytes.extend_from_slice(&state.to_save_file().to_bytes());
    bytes
}

fn load(slot: usize, state: &GameState, tick_scale: f32) -> Result<Restore> {
    let file = path(slot)?;
    let file = File::open(file).with_context(|| format!("Save state {} is unavailable", slot + 1))?;
    let size = HEADER_LEN + state.tables.file_size();
    let mut bytes = Vec::with_capacity(size);
    file.take((size + 1) as u64).read_to_end(&mut bytes).context("Could not read save state")?;
    decode(slot, state, tick_scale, &bytes).context("Save state is damaged or incompatible")
}

fn decode(slot: usize, state: &GameState, tick_scale: f32, bytes: &[u8]) -> Result<Restore> {
    ensure!(bytes.len() == HEADER_LEN + state.tables.file_size() && bytes.starts_with(MAGIC));
    let checksum = u16::from_le_bytes(bytes[HEADER_LEN - 2..HEADER_LEN].try_into().unwrap());
    ensure!(checksum == rc_formats::save_game::crc16(&bytes[..HEADER_LEN - 2]));
    let word = |n: usize| bytes[MAGIC.len() + n * 4..][..4].try_into().unwrap();
    let [x, y, z, yaw] = std::array::from_fn(|n| f32::from_le_bytes(word(n)));
    ensure!([x, y, z, yaw].iter().all(|v| v.is_finite()));
    let mut state = GameState::zeroed(state.tables.clone());
    let report = state.load_card_file(&bytes[HEADER_LEN..])?;
    ensure!(report.errors.iter().all(|&errors| errors == 0) && (0..LEVEL_COUNT).contains(&state.global.level));
    let hp = i32::from_le_bytes(word(4));
    ensure!((1..=state.global.max_hp).contains(&hp));
    let session = SessionState { hp, tick_scale, ..Default::default() };
    Ok(Restore { state, session, pose: ResumePose { pos: [x, y, z], yaw }, slot })
}

fn atomic_write(file: &Path, bytes: &[u8]) -> std::io::Result<()> {
    let dir = file.parent().unwrap();
    fs::create_dir_all(dir)?;
    let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_nanos();
    let temp = dir.join(format!(".state-{}-{nonce}.tmp", std::process::id()));
    let mut output = OpenOptions::new().write(true).create_new(true).open(&temp)?;
    let written = output.write_all(bytes).and_then(|()| output.sync_all());
    drop(output);
    let result = written.and_then(|()| fs::rename(&temp, file));
    if result.is_err() {
        let _ = fs::remove_file(&temp);
    }
    result
}

#[derive(Component)]
pub(crate) struct Notice;

pub(crate) fn draw_notice(
    mut commands: Commands,
    controls: Res<Controls>,
    mut notices: Query<(Entity, &mut Text), With<Notice>>,
    camera: Query<Entity, With<crate::fly_cam::FlyCam>>,
) {
    let Some((message, _)) = controls.message.as_ref().filter(|(_, until)| Instant::now() < *until) else {
        for (entity, _) in &mut notices { commands.entity(entity).despawn(); }
        return;
    };
    if let Some((_, mut text)) = notices.iter_mut().next() {
        if text.0 != *message { text.0.clone_from(message); }
    } else if let Ok(camera) = camera.single() {
        commands.spawn((
            Notice,
            Text::new(message.clone()),
            TextFont::from_font_size(20.0),
            TextColor(Color::WHITE),
            Node { position_type: PositionType::Absolute, top: px(12), left: px(12), padding: UiRect::all(px(8)), ..default() },
            BackgroundColor(Color::srgba(0.0, 0.0, 0.0, 0.85)),
            GlobalZIndex(20),
            bevy::ui::UiTargetCamera(camera),
        ));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn state_round_trip_preserves_progress_and_rejects_damage() {
        use rc_formats::save_game::{ChunkDesc, ChunkTables};
        let desc = |(id, size)| ChunkDesc { id, size, addr: 0 };
        let tables = ChunkTables {
            global: [(0, 4), (1, 4), (14, 20), (19, 4), (20, 80)].map(desc).to_vec(),
            level: vec![desc((3004, 16))],
        };
        let mut state = GameState::zeroed(tables);
        state.global.level = 10;
        state.global.max_hp = 8;
        state.global.bolts = 1057;
        state.unlock_planet(12);
        state.levels[10].missions[4] = 0xff;
        let pose = ResumePose { pos: [12.75, -100.5, 2.0], yaw: 0.75 };
        let mut bytes = encode(&pose, 7, &state);
        let restored = decode(1, &state, 1.0, &bytes).unwrap();
        assert_eq!(restored.state.to_save_file(), state.to_save_file());
        assert_eq!(restored.pose, pose);
        assert_eq!((restored.session.hp, restored.slot), (7, 1));
        assert!(decode(1, &state, 1.0, &bytes[..bytes.len() - 1]).is_err());
        bytes[MAGIC.len()] ^= 1;
        assert!(decode(1, &state, 1.0, &bytes).is_err());
        bytes[MAGIC.len()] ^= 1;
        bytes[HEADER_LEN + 12] ^= 1;
        assert!(decode(1, &state, 1.0, &bytes).is_err());
    }

    #[test]
    fn save_chords_leave_other_buttons_and_emergency_exit_available() {
        let combo = PadInput::neutral().press(button::SELECT | button::UP | button::CROSS);
        assert_eq!(chord(combo), button::UP);
        assert_eq!(game_pad(combo), PadInput::neutral().press(button::CROSS));
        let exit = combo.press(button::START);
        assert_eq!(chord(exit), 0);
        assert_eq!(game_pad(exit), exit);
    }
}
