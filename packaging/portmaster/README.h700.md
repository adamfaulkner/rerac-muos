# ReRAC H700 for muOS

ReRAC H700 is an unofficial handheld port based on [ReRAC](https://github.com/re-rac/rerac). It requires your own copy of the original North American Ratchet & Clank PlayStation 2 disc, SCUS-97199 v1.00. The supported input is a plain ISO. See [ReRAC's disc guide](https://re-rac.github.io/docs/supported-versions/) for supported builds.

The package uses PortMaster and the AArch64 Westonpack 0.2 runtime. The public installation procedure is pending hardware validation.

| Handheld | muOS | Port and game data card |
|---|---|---|
| RG40XX H | 2601.0 Jacaranda | SD2 |
| RG40XX H | 2606.0 Andromeda | SD2 |
| RG35XX H | 2606.0 Andromeda | SD1 |

1. Start with about 10 GiB free on the card listed above. Place the unopened `rerac_h700.zip` in PortMaster's autoinstall directory. The path is `ports/autoinstall/` on the games card or `MUOS/PortMaster/autoinstall/` on older installations.
2. Create `rerac/` at the root of that card and copy one plain `.iso` there.
3. Open PortMaster and let it install the package. Then launch **ReRAC H700** from **Explore Content → Ports**. Keep the handheld powered on while it reads and installs the disc. After a successful install, the ISO is optional for future launches.

For offline installation, get AArch64 Westonpack 0.2 from [PortMaster's runtime list](https://portmaster.games/installation/runtimes/) and place it in `MUOS/PortMaster/libs/` on the PortMaster card before launching.

## Controls and saves

The face buttons follow PlayStation positions. B is Cross, A is Circle, Y is Square and X is Triangle. Hold Start and Select for two seconds to exit after any save finishes. Menu + Start force-quits. While standing on solid ground, hold Select and press D-pad Up to save a state, Down to load, or Left/Right to change slots.

Back up `rerac/player/memcard/`, including its `states/` folder. The launcher uses separate folders for player data and the installed package. PortMaster can replace or remove the package files in `ports/rerac_h700/`. To reclaim disk space after uninstalling, back up your saves and remove the extracted folder under `rerac/player/data/` separately.

## Troubleshooting

If the installer reports low space, free at least 5 GiB on the port card after copying the ISO. If it reports the wrong disc, check the region and version. A failed or interrupted install can be tried again from Ports.

Report the release version, device, firmware, PortMaster version and failing step. Include the relevant error from `rerac/player/install.log` or `rerac/player/last-game.log` after removing personal paths. Keep your ISO, saves and extracted files private.

ReRAC is in active development. Expect unfinished gameplay and platform-specific issues. ReRAC H700 is unaffiliated with Sony Interactive Entertainment or Insomniac Games.
