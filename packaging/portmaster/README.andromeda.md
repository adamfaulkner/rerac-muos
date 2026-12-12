# ReRAC on the RG35XX H

This private port targets MustardOS 2606.0 Andromeda with ReRAC on SD1.

1. Copy `rerac.zip` to `SD1/MUOS/PortMaster/autoinstall/` and open PortMaster.
2. Copy the contents of your own extracted Ratchet & Clank USA disc
   (`SCUS-97199`) to `SD1/ports/rerac/gamedata/`. The `boot`, `global` and
   `levels` directories go directly inside `gamedata`. Allow about 4 GiB.
3. Select **Explore Content → Ports → ReRAC**.

B is Cross, A is Circle, Y is Square, and X is Triangle. Hold **Start + Select**
for two seconds for a save-aware exit. **M + Start** is the immediate force quit.
The memory card lives in `SD1/ports/rerac/memcard/`.
While Ratchet is on solid ground, hold **Select** and press **Up** to save a
state. Hold **Select** and press **Down** to load or **Left/Right** to choose
one of three slots.

The compiled Ports preset uses fullscreen 640×480 at 4:3, AA off, Far detail,
Smooth textures, original HUD, shadows off, audio on, and display lift 2.
The game hides Port Options during Ports play.

For launch diagnostics, check `SD1/ports/rerac/launch.log` and the `sessions/`
directory next to it.
