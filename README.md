<p align="center">
  <img src="docs/assets/rerac-logo.png" alt="ReRAC" width="480">
</p>

<h1 align="center">ReRAC</h1>

<p align="center">An unofficial native PC port of Ratchet & Clank (2002).</p>

<p align="center">
  <a href="https://discord.gg/v2Ek44kdyu">Discord</a> ·
  <a href="https://re-rac.github.io">Website</a> ·
  <a href="https://github.com/re-rac/rerac-launcher">Launcher</a>
</p>

## Play on muOS

Add the [ReRAC source in PortMaster](packaging/portmaster/README.h700.md#install-and-update-over-wi-fi)
to install and update over Wi-Fi. For a manual install, download `rerac.zip` from
[GitHub Releases](https://github.com/adamfaulkner/rerac-muos/releases) and follow the
[autoinstall instructions](packaging/portmaster/README.h700.md#install-from-a-zip). You supply a plain ISO
of your own North American Ratchet & Clank PS2 disc, **SCUS-97199 v1.00**.

The release reached the title screen on the **RG35XX H (SD1)** and **RG40XX H (SD2)** with
muOS 2606.0 Andromeda. On the RG35XX H, PortMaster autoinstalled the ZIP and fetched Westonpack 0.2,
and ReRAC relaunched with the ISO set aside. First-run extraction took about nine minutes.
The tests recorded audio buffer underruns.

See the [handheld build guide](packaging/portmaster/BUILD.h700.md) to build the package and
[maintaining the port](MAINTAINING.md) for upstream ancestry and individual fixes.

## Please read first

> [!IMPORTANT]
> For upstream desktop development and news about the ReRAC Launcher, see
> [re-rac.github.io](https://re-rac.github.io).

> [!WARNING]
> You need your own copy of the game: no game assets are included here. ReRAC currently supports one disc, listed on
> the [supported versions](https://re-rac.github.io/docs/supported-versions/) page. ReRAC is an unofficial fan project
> and is not affiliated with or endorsed by Sony Interactive Entertainment or Insomniac Games.

## About

ReRAC rebuilds Ratchet & Clank (2002, PlayStation 2) as a native PC game, written in Rust on the Bevy engine. The
game's systems are ported and run natively, with no emulator in between. The goal is a port
that looks, sounds and plays like the original.

## Status

ReRAC is in early, active development and is not yet playable from start to finish. All levels load and render, and
more of the game comes to life with each update. See the [status page](https://re-rac.github.io/status/) for what
works today.

## Codex and this Linux workspace

Start future coding tasks with [AGENTS.md](AGENTS.md) and the
[current handoff](docs/workflows/codex-handoff.md). This checkout uses rootless
Podman dev containers for all builds and dependency installation; host packages
are not needed. The [backend/container guide](docs/workflows/render-backends.md)
documents initial setup, controllers, persistent cards and isolated testing.

With the image and extracted data ready, normal play starts from the **host**,
at this checkout's root:

```sh
MESA_GL_VERSION_OVERRIDE=3.2 MESA_GLES_VERSION_OVERRIDE=3.1 .devcontainer/play.sh gl
```

Tests follow [testing.md](docs/workflows/testing.md), with fixture-enabled
container commands in the guide. Dependency patch provenance and licenses are
in [vendor/README.md](vendor/README.md). Run the generic Cargo examples below
inside `rerac-dev` for this workspace; its image already provides Rust.
The existing `/game-data` mount contains extracted files only. Extraction needs
an additional read-only ISO mount at an explicit container path, such as
`/disc/game.iso`; pass that container path to `--iso`. When reusing `/game-data`
for fixture tests, first set `export RC_EXTRACTED=/game-data` inside the container.

## Building from source

You need Rust, installed through [rustup](https://rustup.rs), and an image (`.iso`) of your own disc. Development has
been tested on macOS with Apple Silicon and Linux with Mesa on a Radeon 760M. Run every command from the repository root.

First, extract the game data from your disc into `extracted/`. This builds `rerac-extract`, checks that your disc is
supported, and verifies every extracted file:

```sh
cargo xtask regen-data --iso "<path to your disc image>.iso"
```

Then build and run the game:

```sh
cargo dev
```

The first build takes a few minutes; later rebuilds take seconds. Tests run through `cargo xtask`:

```sh
cargo xtask test-quick      # fast unit tests
cargo xtask test-job hero   # unit tests plus one area's integration tests
cargo xtask test-full       # the full suite
```

More detail is in [`docs/workflows/`](docs/workflows/), for example
[`game-data.md`](docs/workflows/game-data.md) for the extractor and
[`dev-switches.md`](docs/workflows/dev-switches.md) for debugging options.
For Linux development with container-only build dependencies and native GLES 3.1,
see [`render-backends.md`](docs/workflows/render-backends.md).

### Save states

Use **F5** to save, **F6** to cycle through three slots, and **F7** to load.
On a controller, hold **Select** and press D-pad **Up** to save, **Down** to
load, or **Left/Right** to select the slot.

Save while Ratchet is standing on solid ground. A state restores his location,
health, and campaign progress after restarting the game. The level is rebuilt
from that progress, so enemies and other temporary objects may reset. Each
memory-card slot has three separate state files under the card root's
`states/` directory.

## Repository layout

| Folder | Contents |
|---|---|
| `crates/` | The game itself: file formats, game logic, the engine (`rerac`) and the extractor (`rerac-extract`) |
| `tools/` | Development tools that never ship, including `cargo xtask` |
| `docs/` | [Developer documentation](docs/): format specs, plans and workflows |
| `vendor/` | Exact upstream dependency sources with [focused GLES fixes](vendor/README.md) and retained licenses |

## Related

- [ReRAC Launcher](https://github.com/re-rac/rerac-launcher), which installs and runs the game.
- [re-rac.github.io](https://re-rac.github.io), the project website.

## License

ReRAC is released under the ISC license. See [LICENSE](LICENSE).
Vendored dependencies retain their own license grants; see [`vendor/README.md`](vendor/README.md).
