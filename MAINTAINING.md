# Maintaining the muOS port

`main` follows the original handheld development history and descends from upstream ReRAC
`ae1e3432a0d5e21bd08d3872d3b04afef98be666`. The port keeps its original sequence of
66 commits and its merge with upstream at that revision. The port commits preserve their
author dates and carry an `Original-Commit` trailer with the development SHA.

```sh
git clone https://github.com/adamfaulkner/rerac-muos.git
cd rerac-muos
git remote add upstream https://github.com/re-rac/rerac.git
git fetch upstream main
git merge-base main upstream/main
git log --reverse --first-parent ae1e3432..main
```

The standalone `muos-0.1.0` tag identifies the original source snapshot for the tested
release. Use `main` as the starting point for further upstream work.

## Import individual fixes

From an upstream checkout, fetch `main` from this repository and cherry-pick the changes
you want to import. The `-x` option adds a reference to the public commit.

```sh
git remote add muos https://github.com/adamfaulkner/rerac-muos.git
git fetch muos main
git cherry-pick -x 546772490a
```

| Fix | Commit | Import notes |
| --- | --- | --- |
| Boot warning opacity | [`5467724`](https://github.com/adamfaulkner/rerac-muos/commit/546772490ac40e0d01727a02b50d2b5438a1ccff) | This commit also adds the controller-enabled play container. |
| Probe shadows without cloning the moby table | [`113508f`](https://github.com/adamfaulkner/rerac-muos/commit/113508f0d199e13d93d4006295fa03d1484bfde6) | Review with the shadow pose changes. |
| Reduce shadow pose and upload work | [`a1970d3`](https://github.com/adamfaulkner/rerac-muos/commit/a1970d36b36ea409491d03899679d1e77614f8f9) | Apply after the shadow probe change. |
| Preserve short button presses between frames | [`1aa0f44`](https://github.com/adamfaulkner/rerac-muos/commit/1aa0f44d110d950c6b0ae9d56dbd73068601d8bc) | Review the gameplay input paths when importing. |
| Render the Swingshot on GLES | [`056a85b`](https://github.com/adamfaulkner/rerac-muos/commit/056a85bb0f3d9dcf7af337c0ea335efad5cfeed9) | Review alongside the earlier GLES renderer changes. |
| Preserve grates and retire outgoing ship actors | [`70a42de`](https://github.com/adamfaulkner/rerac-muos/commit/70a42de04be3cd237ce98c5843e591ca3b650429) | Review with the scene and travel lifecycle commits. |
| Fix Umbris ladder flicker and Rilgar skyline pop-in | [`674f779`](https://github.com/adamfaulkner/rerac-muos/commit/674f77911bb0807242d16b1154f6f97f9f8f31a0) | The fixes use the port's level-of-detail changes. |
| Fix degenerate contacts and camera handoffs | [`309d9e9`](https://github.com/adamfaulkner/rerac-muos/commit/309d9e9362c23ef59d9d5527e3df7d217221ccf2) | Review the preceding native-math commits for context. |

Check applicability, compile, and test each fix in the target branch before merging it.

## Update to a newer upstream

Create a working branch for the integration and keep the upstream merge structure.

```sh
git fetch upstream main
git switch -c port/upstream-update main
git rebase --rebase-merges upstream/main
```

## Prepare a handheld release

1. Choose the package version, for example `0.1.1`. From the source commit you plan to
   release, follow the [handheld build guide](packaging/portmaster/BUILD.h700.md) with that
   version to produce `rerac.zip` and `SHA256SUMS`. Review the dependency notices and
   inspect the ZIP against the package manifest. Keep the filename `rerac.zip` because
   PortMaster uses it to identify existing installations.
2. Use the [installation guide](packaging/portmaster/README.h700.md) to qualify PortMaster
   autoinstall, runtime setup, first-launch extraction, and relaunch using installed data.
   Record the muOS version, device, and storage card.
3. On [GitHub Releases](https://github.com/adamfaulkner/rerac-muos/releases), tag the tested
   source commit `muos-0.1.1` and publish the release with the tested `rerac.zip`,
   `SHA256SUMS`, and release notes. Ship code and the reviewed runtime components. Keep
   the player's ISO, extracted data, game captures, and device records out of the archive.
4. On a branch based on `origin/main`, run the catalog generator with the published tag.
   It downloads the ZIP and checksum, verifies the ZIP, and uses its embedded PortMaster
   metadata. The `--check` command validates the generated catalog against GitHub.

   ```sh
   python3 -B packaging/portmaster/update_feed.py muos-0.1.1
   python3 -B packaging/portmaster/update_feed.py muos-0.1.1 --check
   ```

5. Commit the generated `packaging/portmaster/ports.json` and open a PR into `main`. To
   preview the update, point a copy of `rerac.source.json` at the branch's raw `ports.json`
   URL. Test an in-place PortMaster upgrade from the previous release on both supported
   card layouts and load an existing save. Merging the catalog PR makes the update
   available to players when PortMaster refreshes. To offer the previous package again,
   revert the catalog change and keep the previous release ZIP available.
