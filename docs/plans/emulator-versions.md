# Emulator versions (2026-10-31)

Goal: know how far each standalone emulator is behind upstream, and bump the cheap ones first.

## Where they are

Each standalone emulator is a package `packages/emulators/standalone/<name>/package.mk`. The version is
`PKG_VERSION`: a release tag (`2026.1.0`) or a commit sha with the tag in a trailing comment (`# tag v0.2.1`).
`PKG_SITE` is the upstream repo. Patches sit in the package's `patches/`; check them against a new version with
`patch -p1 --dry-run` (ROCKNIX applies them with fuzz, so `git apply` lies).

Exceptions:
- `duckstation-sa` downloads upstream's AppImage from the rolling `latest` release (the numbered tags no longer carry Linux AppImages): `PKG_VERSION` is the build it held when pinned (`0.1-13173`, read from the AppImage), and its sha256 breaks when upstream replaces the file, so a clean build then needs a bump.
- `aethersx2-sa` (not in the image since 2026-12-18), `drastic-sa`: prebuilt, closed source, tarballs from `ROCKNIX/packages` (see `rocknix-sources.md`).
- `eden-sa`: upstream is Forgejo (`git.eden-emu.dev`), not GitHub.
- Libretro cores (`packages/emulators/libretro/`) are not covered here.

## Status (checked 2026-10-31)

| Emulator | Package | Ours | Latest upstream | Gap |
|---|---|---|---|---|
| Azahar | `azahar-sa` | 2127.1 (checked on a Thor 2026-11-30) | 2127.1 (2026-11-29) | ✅ current Not in the image since 2026-12-17 (recipe kept). |
| Azahar RF | `azahar-rf-sa` | experimental b36570a5ad (2026-12; from rfandango/azahar-rf) | b36570a5a-rc | ✅ the branch's tip |
| Eden | `eden-sa` | nightly v1795656132.1cd2ecd562 (2026-11-26; checked on a Thor 2026-11-30) | v0.2.1 (2026-06-01) is still the latest release | ✅ newer than the release; Eden Duo 1.4.1's base |
| Eden Duo | `eden-duo-sa` | 1.4.1 (checked on a Thor 2026-11-30) | v1.4.1 (2026-11-27) | ✅ |
| Lichii | `lichii-sa` | nx2 39bcd3604d (2026-12-07; from our fork) | build-457 (2026-12-01); nx2 moves daily | ✅ newer than the release |
| Dolphin | `dolphin-sa` | 2609b (2026-12-16; built, not yet run on a Thor) | 2609b | ✅ current |
| PPSSPP | `ppsspp-sa` | v2.0 (2026-12-16; built, not yet run on a Thor) | v2.0 (2026-12-09) | ✅ current (the libretro core `ppsspp-lr` stays on v1.20.4: four of its patches need rework for 2.0) Not in the image since 2026-12-17 (recipe kept). |
| ARMSX2 | `armsx2-sa` | 3.0.3 (2026-12-16; built, not yet run on a Thor) | 3.0.3 (2026-12-10) | ✅ current |
| DuckStation | `duckstation-sa` | 0.1-13173 (2026-12-16; built, not yet run on a Thor) | 0.1-13173 | ✅ current (pins the rolling `latest` AppImage: rebump when upstream replaces it) |
| RPCS3 | `rpcs3-sa` | v0.0.44 (2026-12-16; built, not yet run on a Thor) | v0.0.44 (2026-11-30) | ✅ current Not in the image since 2026-12-17 (recipe kept). |
| Vita3K | `vita3k-sa` | commit of 2026-04-06 | continuous (2026-10-30) | ❌ 299 commits behind |
| Cemu | `cemu-sa` | master of 2026-12-05, v2.6-437 (2026-12-16; built, not yet run on a Thor) | v2.6, plus master | ✅ master Not in the image since 2026-12-17 (recipe kept). |
| xemu | `xemu-sa` | v0.8.141 (2026-12-16; built, not yet run on a Thor) | v0.8.141 | ✅ current Not in the image since 2026-12-17 (recipe kept). |
| melonDS | `melonds-sa` | master of 2026-12 (068ef390) | 1.1, plus master | ✅ master |
| Flycast | `flycast-sa` | v2.7 | v2.7 | ✅ Not in the image since 2026-12-17 (recipe kept). |
| gopher64 | `gopher64-sa` | v1.2.4 (2026-12-16; built, not yet run on a Thor) | v1.2.4 | ✅ current |
| ares | `ares-sa` | v148 | v148 | ✅ Not in the image since 2026-12-17 (recipe kept). |
| ScummVM | `scummvm-sa` | 2026.4.0 (2026-12-16; built, not yet run on a Thor) | 2026.4.0 | ✅ current |
| GZDoom | `gzdoom-sa` | g4.14.2 | g4.14.2 | ✅ |
| Amiberry | `amiberry` | 8.5.0 (2026-12-16; built, not yet run on a Thor) | v8.5.0 (2026-10-27) | ✅ current |
| GBA DS | `gba-ds-sa` | v1.5.6 (added 2026-11-21) | v1.5.6 (2026-11-19) | ✅ (its mGBA, `gba-ds-mgba`, is the commit its `scripts/mgba-options.sh` names: bump the two together) |

Not checked: mupen64plus, hatari, the other small standalones.

## Plan

1. **Cheap bumps**: done 2026-12-16 (PPSSPP 2.0, Dolphin 2609b, ScummVM 2026.4.0, ARMSX2 3.0.3).
2. **Big jumps**: DuckStation, RPCS3, Cemu and xemu moved on 2026-12-16, in one image at the user's choice, none yet
   run on a Thor. Vita3K is held: its latest build replaces the pad-driven built-in menu with a desktop Qt window, and
   its exit-on-close patch has nothing left to patch; that needs a decision on how it should start before a bump.
3. **Amiberry**: moved to 8.5.0 on 2026-12-16 (the user chose to keep it).

## How to check next time

From the tree root (needs `gh` logged in). `latest` is upstream's latest GitHub release; `behind` is how many commits
a pinned sha is behind the default branch (a sha on a release tag still shows commits since that tag, so compare
the tag first).

```sh
for pf in packages/emulators/standalone/*/package.mk; do
  ver=$(sed -n 's/^PKG_VERSION="\([^"]*\)".*/\1/p' "$pf" | head -1)
  repo=$(sed -n 's|^PKG_SITE="https://github.com/\([^/"]*/[^/"]*\)/*".*|\1|p' "$pf" | head -1)
  [ -n "$repo" ] || continue
  latest=$(gh api "repos/$repo/releases/latest" --jq .tag_name 2>/dev/null) || latest=-
  behind=-; [ ${#ver} = 40 ] && { behind=$(gh api "repos/$repo/compare/$ver...HEAD" --jq .ahead_by 2>/dev/null) || behind=-; }
  printf '%-22s %-42s latest=%-14s behind=%s\n' "$(basename "$(dirname "$pf")")" "$ver" "$latest" "$behind"
done
```

Eden (Forgejo) and Dolphin (tags only, no GitHub releases):

```sh
curl -s 'https://git.eden-emu.dev/api/v1/repos/eden-emu/eden/releases?limit=3' | jq -r '.[] | .tag_name + " " + .published_at[:10]'
gh api repos/dolphin-emu/dolphin/tags --jq '.[0:3][].name'
```

DuckStation's GitHub release is a rolling `latest`; its newest build number is the newest tag:
`gh api repos/stenzek/duckstation/tags --jq '.[0].name'`.
