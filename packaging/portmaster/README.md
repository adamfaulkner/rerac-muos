# ReRAC on muOS

Launch **ReRAC** from Ports. Use the handheld controls as a PS2 controller;
press M and Start together to exit to muOS. Holding Start and Select for two
seconds also exits. ReRAC waits for an in-progress memory card operation to
finish before closing; wait for saves before switching off or removing SD2.

The face buttons follow PlayStation positions: handheld X is Triangle, A is
Circle, B is Cross, and Y is Square.

The memory card is in `/mnt/sdcard/rerac/port/memcard/`. Ports play uses a fixed
fullscreen 640×480 profile with a 4:3 frame, anti-aliasing off, Far detail, Smooth textures,
the Original HUD, shadows off, audio on and display lift 2. The launcher
temporarily raises a low screen backlight and restores the muOS setting on exit.

This is a private playtest installation using the player's existing extracted
game data and the shared Weston runtime. It is not a PortMaster catalog release.
