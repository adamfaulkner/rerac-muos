# ReRAC on muOS

Launch **ReRAC** from Ports. Use the handheld controls as a PS2 controller;
press M and Start together to exit to muOS. Holding Start and Select for two
seconds also exits. ReRAC waits for an in-progress memory card operation to
finish before closing; wait for saves before switching off or removing SD2.

The face buttons follow PlayStation positions: handheld X is Triangle, A is
Circle, B is Cross, and Y is Square.

The memory card and settings are in `/mnt/sdcard/rerac/port/`. The first launch
uses native 640×480 with Reduced detail, Original textures and anti-aliasing off.
The in-game Port Options menu can change these settings. The native profile
avoids redundant frame copies and separates fully opaque terrain; textures
retain their original appearance. To adjust the display lift, create `brightness.txt` in that
directory containing `0` (no display-curve adjustment), `1` (brighter, the
default) or `2` (more brightening); restart the game after changing it. While
the game runs, its launcher also temporarily raises a low screen backlight;
it restores the muOS setting on exit.

This is a private playtest installation using the player's existing extracted
game data and the shared Weston runtime. It is not a PortMaster catalog release.
