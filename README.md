# ReRAC for muOS

Download `rerac.zip` from this project's GitHub Releases. ReRAC is an unofficial port based on [upstream ReRAC](https://github.com/re-rac/rerac). You supply a plain ISO of your own North American Ratchet & Clank PlayStation 2 disc, **SCUS-97199 v1.00**.

The first release was tested on an **RG40XX H running muOS 2606.0 Andromeda**, with the port and game data on SD2. On that setup, disc extraction took about nine minutes before the game's startup sequence. The test reached the title screen and used Start and Select to return to Ports. The test log recorded audio buffer underruns during startup and at the menu.

Follow the [installation guide](packaging/portmaster/README.h700.md) for folder paths, runtime setup, controls and saves. See the [build guide](packaging/portmaster/BUILD.h700.md) to build the port from source. ReRAC is distributed under the [ISC license](LICENSE), and the ZIP includes separate notices for its dependencies.

This source tree is based on upstream ReRAC `ae1e3432a0d5e21bd08d3872d3b04afef98be666`. The first commit in this repository contains the corresponding release source subset. The following commit carries the handheld changes, so its diff can be applied against a newer upstream when updating the port.
