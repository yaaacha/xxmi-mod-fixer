# Platforms, paths, tools

## Where things live
| Item | Windows | Linux (Steam/Proton, Lutris, Heroic, Steam Deck) |
|---|---|---|
| XXMI Launcher config | `%APPDATA%\XXMI Launcher\XXMI Launcher Config.json` | inside the Wine/Proton prefix: `<prefix>/drive_c/users/steamuser/AppData/Roaming/XXMI Launcher/` (Steam: `~/.steam/steam/steamapps/compatdata/<appid>/pfx/`) |
| Importer folder (d3dx.ini, Mods, FrameAnalysis-*) | `Importers.<WWMI\|GIMI\|SRMI\|ZZMI…>.Importer.importer_folder` in that json (often `%APPDATA%\XXMI Launcher\WWMI` or a custom drive) | same json key; path is a Windows path inside the prefix (`Z:\home\...` = `/home/...`) |
| Mod manager storage | IMM: `Mods/DISABLED - ALL MODS ARE STORED HERE (Managed by IMM)/`, live symlinks in `Mods/DO NOT MODIFY (Managed by IMM)/`; JASM / others: check its settings | symlinks may be Wine symlinks or plain copies — check with `ls -l` |
| Per-mod saved toggle values | `d3dx_user.ini` (keyed by lowercase ini path + var) and manager prefs (IMM `.USER_PREFS`) | same |

Older setups without XXMI Launcher: 3DMigoto loader next to the game exe or a standalone
`WWMI/` folder with `d3dx.ini` edited by hand — then d3dx.ini edits stick.

## Shell / Python
- Prefer the bundled scripts (stdlib, Python ≥ 3.8). Windows: `py -3 script.py` (the
  `python3` alias may be the Microsoft Store stub); Linux/macOS: `python3`.
- Pillow + numpy only for `tex_compare.py`. Install into a disposable venv after the user agrees:
  `python -m venv .venv` then `.venv/Scripts/pip install pillow numpy` (Windows) or
  `.venv/bin/pip …` (POSIX). Pillow decodes BC1–BC7 incl. DX10 headers (script remaps sRGB
  variants it lacks). ffmpeg cannot decode BC7.
- Paths with spaces, brackets and CJK characters are normal; always quote. On Windows set
  `PYTHONIOENCODING=utf-8` or rely on the scripts' `reconfigure` (`py -I` ignores the env var;
  call `sys.stdout.reconfigure(encoding='utf-8')` instead).
- Brackets in paths: Git Bash `/e/…[x]…` args can reach Windows Python unconverted — pass `E:/…`;
  PowerShell treats `[` as a wildcard — use `-LiteralPath`.
- Git Bash on Windows: `sed -i` keeps CR bytes but heredoc/printf output is LF — use the Python
  helpers for writes. `\` in heredocs can be eaten by tooling; build backslash strings with `chr(92)`.
- Pillow rejects some DX10 formats in your own scripts (`Unimplemented DXGI format 72` =
  BC1_UNORM_SRGB, 91 = B8G8R8A8_UNORM_SRGB). Decode a copy with byte 128 patched to the UNORM
  id (72→71, 91→87); the raw values are what a UNORM read sees.
- PowerShell: one-letter function names can collide with aliases (`H` = `Get-History`); use
  Verb-Noun names. `py -I` from PowerShell is fine for the scripts.
- PowerShell: read json with `Get-Content -Raw | ConvertFrom-Json`; write back with
  `[IO.File]::WriteAllText(path, text, (New-Object Text.UTF8Encoding $false))` to avoid a BOM.
- Recycle instead of delete (Windows): `Microsoft.VisualBasic.FileIO.FileSystem.DeleteDirectory(p,'OnlyErrorDialogs','SendToRecycleBin')`;
  restore with `Shell.Application` → `Namespace(10)` → `InvokeVerb('undelete')`. Linux: `gio trash`.
  A recycled dump is still readable in place: `Namespace(10).Items()` → item `.Path`
  (`<drive>\$RECYCLE.BIN\<SID>\$R…`) can be passed to `--dump`.

## Hunting / dump keys by situation
| Situation | What to do |
|---|---|
| Keyboard without numpad (laptops, 60–75 %) | rebind `toggle_hunting` (e.g. `no_modifiers VK_F9`), or launcher `hunting=1` (always on, slower) |
| Launcher overwrites d3dx.ini | change `enable_hunting` in launcher settings/json; launcher "on" = 2 |
| Steam Deck / controller only | bind keys via Steam Input to the needed VK keys, or temporarily set hunting=1 and bind F8 |
| Non-US layouts | `VK_OEM_*` keys move (e.g. `/`, `[`, `=`); prefer letters/F-keys or `VK_NUMPAD*` when a numpad exists |
| DX12 mode (WWMI-DX12 add-on) | dumps/dHash supported by recent add-on builds; check its release notes; texture hashes differ from DX11 |
| Multiple monitors / ultrawide | irrelevant for hashes; overlays using `res_width` adapt |

## Dump crashes (overworld) — mitigation
Dumps land in `<importer folder>/FrameAnalysis-<date-time>/` (300–700 MB each with the
default options). Crashes come from dumping hundreds of render targets and converting them.
In `d3dx.ini` `[Hunting]` (the launcher does not manage these keys):
```
analyse_options = dump_tex dds dump_vb dump_ib buf     ; was: dump_rt dump_tex dump_cb dump_vb dump_ib buf txt
dump_mips = 0                                           ; XXMI-Libs >= 1.3.3
```
`dump_rt` (render targets), `dump_cb` and `txt` are not needed for mod fixing; `log.txt` still
contains every slot hash/orig_hash/dHash, `dds` skips jpg conversion. Also: dump in a quiet spot
(no combat/effects, few NPCs), keep ≥ 5 GB free, and check a crashed dump before retrying —
the character's draws are usually early in the frame and already written.

## Texture quality / streaming
The same texture gets different hashes at different resolutions (game quality preset, VRAM
budget, distance streaming). Menu vs overworld vs low-VRAM machines can all differ.
Hash aliases from one machine may not cover another; dHash filters do. When a user on another
device reports the same mod broken, ask for a dump from *their* machine before mapping.

## Other XXMI games (same method)
GIMI (Genshin), SRMI (Star Rail), ZZMI (ZZZ), HIMI (Honkai Impact 3rd), EFMI (Endfield):
component layouts and slot roles differ (GIMI uses `ib` hashes and `ps-t0..` diffuse/lightmap,
many mods use `CheckTextureOverride`+`this`), and object_guid is WWMI-only. dump_draws.py,
tex_compare.py, add_hash_aliases.py and mesh_parts.py are format-agnostic as long as the ini
uses `hash =` overrides and `Meshes/*.buf` exports; add_dhash_filters.py needs the
WWMI-Tools style `CommandListTriggerResourceOverrides` (otherwise it prints a snippet to paste).
