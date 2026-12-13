# ReRAC for muOS

Download `rerac.zip` from this project's GitHub Releases. ReRAC is an unofficial port based on [upstream ReRAC](https://github.com/re-rac/rerac). You supply a plain ISO of your own North American Ratchet & Clank PlayStation 2 disc, **SCUS-97199 v1.00**.

The first release was tested on **muOS 2606.0 Andromeda** on the **RG35XX H using SD1** and the **RG40XX H using SD2**. On the RG35XX H, PortMaster autoinstalled the ZIP and fetched Westonpack 0.2. ReRAC reached the title screen on both devices and relaunched using the installed data on the RG35XX H with the ISO set aside. First-run extraction took about nine minutes. The tests recorded audio buffer underruns.

Follow the [installation guide](packaging/portmaster/README.h700.md) for folder paths, runtime setup, controls and saves. See the [build guide](packaging/portmaster/BUILD.h700.md) to build the port from source. ReRAC is distributed under the [ISC license](LICENSE), and the ZIP includes separate notices for its dependencies.

This source tree is based on upstream ReRAC `ae1e3432a0d5e21bd08d3872d3b04afef98be666`. The first commit in this repository contains the corresponding release source subset. The diff from that commit carries the handheld changes for future upstream updates.
