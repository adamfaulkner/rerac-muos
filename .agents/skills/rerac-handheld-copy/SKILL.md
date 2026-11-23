---
name: rerac-handheld-copy
description: Copy changed files to an owned SSH destination or an RG40XX H lab directory while minimizing storage writes. Use for ad hoc file transport. Use the ReRAC release skill for installing a production build.
---

For an ordinary SSH destination, run from the game checkout.

```sh
python3 -B tools/handheld/sync.py SOURCE USER@HOST:/absolute/owned/directory
```

For muOS, the command uses the configured handheld. Set `RC_HANDHELD_HOST` to select another enrolled address. Use an owned directory on SD2.

```sh
podman exec -e RC_HANDHELD_HOST -e RC_HANDHELD_PASSWORD rerac-handheld-device \
  python3 -B tools/handheld/sync.py --console SOURCE /mnt/sdcard/rerac/lab/sync/NAME
```

Both ends need rsync. A directory source copies its contents. Rsync compares checksums and applies deltas in place, so the destination must be idle and exclusively owned. If interrupted, rerun the same command before using the files. Exit zero confirms completion. Use `--dry-run` for an itemized preview. Destination-only files are preserved.
