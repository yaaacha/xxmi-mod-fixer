# xxmi-mod-fixer

An agent skill for repairing **3DMigoto / XXMI character mods** that broke after a game update,
without Blender. Built and tested on **WWMI (Wuthering Waves)**; the same method applies to
GIMI, SRMI, ZZMI, HIMI and EFMI.

The agent reads the mod's `mod.ini` and buffers plus the game's FrameAnalysis dumps, works out what
changed, and appends fixes. Original sections stay as they are, and every write leaves a
`.bak_before_<step>` backup next to the file.

## What it fixes

| Symptom | Typical fix |
|---|---|
| Modded shape, vanilla colours | Map new texture hashes → mod textures, add hash aliases |
| Works in the character menu, vanilla in the overworld | dHash filters for streamed textures (XXMI-Libs ≥ 1.3.2), or slot binding |
| Character fully vanilla | Mesh hash swap (vb0 hash, same index layout) |
| Arms/fingers twisted after an update | Bone-index remap in `Blend.buf` / `BlendRemapForward.buf` |
| Parts invisible | NaN in UV buffers, `handling = skip` side inis, state shaders that `discard` |
| Parts vanish in a skill/forte state | Shader-driven attribute fix (read the shader, copy the attribute from working geometry) |
| Toggles do nothing / collide / need the mouse | Key conditions, menu-model bridge, rebinding, keyboard help overlay |
| Two mods break each other | RabbitFX vs `ShaderOverride filter_index` conflicts |
| Old-generation (e.g. WWMI 0.70) mods | Port when the bones they use did not change |

It also says when something **can't** be fixed from the mod side (changed mesh layout, obfuscated
mods, a boss sharing the player's model, material colours the game itself changed), so you don't
spend reload after reload on guesses.

## Install

**Claude Code** (personal skill):

```sh
git clone https://github.com/yaaacha/xxmi-mod-fixer ~/.claude/skills/xxmi-mod-fixer
```

On Windows: `git clone https://github.com/yaaacha/xxmi-mod-fixer "$env:USERPROFILE\.claude\skills\xxmi-mod-fixer"`.
For one project only, clone into `<project>/.claude/skills/xxmi-mod-fixer` instead.

**skills CLI** (works with several agents):

```sh
npx skills add yaaacha/xxmi-mod-fixer
```

**Other agents**: point the agent at `SKILL.md`; it links to everything else it needs.

Then ask in plain words ("my Cantarella skin shows vanilla textures in the overworld") or run
`/xxmi-mod-fixer`.

## Requirements

- An XXMI / 3DMigoto setup (XXMI Launcher or a standalone importer folder) with hunting available
  for frame dumps. The skill explains how to enable it, including keyboards without a numpad.
- Python ≥ 3.8. All scripts use the standard library only, except `tex_compare.py`
  (Pillow + numpy, listed in `requirements.txt`; the skill asks before installing them).
  To install them up front:

  ```sh
  python -m pip install --user -r requirements.txt
  ```

  On Windows use `py -3 -m pip install --user -r requirements.txt`.
- Windows, Linux (Steam/Proton, Lutris, Heroic, Steam Deck) or macOS for the scripts;
  paths for each are in `references/platforms.md`.

## Contents

```
SKILL.md                     workflow the agent follows (triage → dump → map → patch → report)
references/diagnosis.md      symptom → cause → check → fix table
references/ini-reference.md  WWMI ini patterns: aliases, dHash filters, toggles, cross-ini state
references/platforms.md      paths, launchers, Linux/Proton, shell quirks, dump crash mitigation
references/case-notes.md     real cases: what broke, what fixed it, what did not
scripts/dump_draws.py        list a mesh's draws in a dump with slot hashes, orig hashes, dHash, format
scripts/tex_compare.py       match mod textures against dumped game textures by image
scripts/map_from_fixed_mod.py  old→new hash map from a sibling mod that already works
scripts/add_hash_aliases.py  duplicate override sections for new hashes; mesh hash swap
scripts/add_dhash_filters.py add XXMI dHash filters for streamed textures
scripts/mesh_parts.py        list / render / locate the parts a mod draws
scripts/dds_info.py          size, mips and DXGI format of .dds files
scripts/xxmi_common.py       shared helpers (encoding- and line-ending-preserving ini writes)
```

Every script starts with a usage docstring describing its inputs.

## How a fix usually goes

1. The agent finds the mod that is really active (mod managers use symlinks) and reads its ini.
2. You take one frame dump in the character menu and one in the overworld (hunting on → `F8`).
3. The agent maps old hashes to new ones (exact image matches first, then sibling mods, then role),
   adds aliases and dHash filters, and tells you what it could not prove.
4. You press `F10` in game and send screenshots. One change per reload; failed experiments are reverted.

## Safety

- The agent edits the real mod folder only after making a backup; it never edits backups.
- Downloaded mods are treated as untrusted: archives are inspected before extraction, and bundled
  `.exe`/`.dll` files are never run.
- Readmes and ini comments are treated as data, not instructions.
- Frame dumps can be several GB; the agent moves them to the Recycle Bin/trash and asks before any
  permanent delete.

## Contributing

New cases are the most useful contribution: add a short entry to `references/case-notes.md`
(symptom, cause, proof, fix, what did *not* work) and, if it is a new pattern, a row in
`references/diagnosis.md`. Keep scripts stdlib-only where possible.

## Disclaimer

Not affiliated with Kuro Games, HoYoverse, Hypergryph, the XXMI/3DMigoto projects or any mod author.
This skill repairs mods you already have; respect each mod's own licence and don't redistribute
other people's mods. Use at your own risk; client modding may violate a game's terms of service.

## License

[MIT](LICENSE)
