# Symptom → cause → fix

| Symptom | Likely cause | Check | Fix |
|---|---|---|---|
| Character fully vanilla, mod enabled | Mesh hash changed (game update) | Mod's component `hash` absent from dump file names (`vb0=`) | Find the draw with the same index layout and use its **vb0** hash (not ib); `--mesh OLD:NEW`. Layout differs ⇒ needs Blender re-export |
| Still fully vanilla after a mesh swap | Swapped to the `ib=` hash | Mod's hash shows as `ib=` in dump names, sibling mods use the `vb0=` one | Swap again to vb0 |
| Same, but other mods of that character work | Mod made for another object (official skin, other form) | `object_guid` / mesh hash differs from working mods | Wear that outfit in game, or not fixable by hashes |
| Same, nothing loads at all (any character) | Loader broken / mods folder not included / WWMI too old | `d3dx.ini` `include_recursive`, `required_wwmi_version` vs `Core/WWMI/*.ini` `$wwmi_version`, on-screen errors with `mute_warnings=0` | Update loader; fix include |
| Modded shape, but vanilla colours/patterns | Texture hashes changed | Mod's texture hashes absent from dump | §4 mapping + aliases |
| OK in character menu, vanilla in overworld | Texture streaming: hashes change per session / mip level | `dump_draws.py` shows `[orig_hash]`, hashes differ menu vs overworld, dHash identical | dHash filters (§4c) |
| OK at high texture quality, broken at lower (or vice-versa) | Different resolution ⇒ different hash | Dumped textures smaller than mod's (`dds_info`) | Add aliases for that quality (or dHash filters) |
| Wrong material: matte instead of metallic, wrong gloss | Normal/material map aliased to the wrong component slot | Which component draws the part (mesh_parts) vs which slot you mapped | Re-point the alias to the slot of the component that draws it |
| Part of skin dark / tanned / black | Light/shadow map or diffuse alias to wrong texture; or missing ramp | Compare slot roles | Fix mapping |
| Body turns red/black right after adding aliases (was vanilla before) | The ini's resource for that hash points to a missing or 0-byte file | `filename =` of the aliased resource exists? | Supply the file (often a vanilla copy in a sibling mod) or point the alias elsewhere |
| Skin redder/darker than the preview after mapping | Lit diffuse and its darker second copy (other pass) swapped | Mean skin RGB of both mod atlases vs the vanilla pair's ratio | Swap the two aliases (and their dHash filters) |
| Vanilla pattern (e.g. black cloth) inside a mod area | A slot still holds a vanilla copy the author left in | Which file the ini binds to that slot | Point it at the author's atlas |
| Mod "works" although its texture hashes are old | Fully streamed overworld textures still hash to the old value; partly streamed ones don't | Same texture with different hashes across dumps | Keep the old sections, add dHash filters |
| Mod shows on wrong character / flickers | Hash collision with shared textures, too-loose dHash filter | Filter on flat texture; shared hashes (e.g. eyes) | Raise `match_confidence`, add `match_format`, drop flat filters |
| Toggles do nothing | Key `condition` false in that context (menu vs world model), key bound to a key the OS/game eats, numpad on keyboard without numpad, var not used in draw logic | Read `[Key*]` condition; grep var usage in component sections | Add alt-detected logic / rebind / wire var |
| Two things change on one key | Same key in two inis of the same character, or same key twice in one ini with different conditions | `grep -n "^key ="` | Rebind |
| Help panel needs mouse / clicking attacks | `VK_LBUTTON` hold + cursor math | Read the overlay ini | Replace with keyboard `cycle`, fixed position |
| Game crashes on F8 | Dump too big (overworld, many effects) | Folder exists, log ends mid-draw | Check if the character's draws are already in it; else dump in a quieter spot / menu |
| `End-of-central-directory signature not found` | Incomplete download | `unzip -l`; no `PK\x05\x06` in the file | Re-download |
| Mod folder holds only a zip + preview | Never extracted (often also truncated) | Test the zip | Extract into the managed folder, or re-download |
| Textures `not a DDS` / 0 bytes, mod half-applied | Interrupted extraction (bundled zip may be corrupt too) | `dds_info.py Textures` | Copy intact files from a duplicate copy (`<name> (1)`) or re-download |
| No `.ini`; `.bundle`/`.ini.resS` files and a custom `d3d11.dll` | Obfuscated mod locked to the author's loader | Folder listing | Not fixable; don't install the DLL |
| Fine normally, vanilla textures only in a skill/forte state | State swaps to other texture hashes (same dHash) | Dump per state; hashes differ, no `[orig_hash]` | Alias state hashes for custom textures only (SKILL §4d) |
| Body/outfit parts vanish from a state on (e.g. forte stage 2) | State pixel shader `discard`s by a per-vertex attribute the mod has wrong (Changli: uv3 constant `(0,1)`) | Log shows the mod's `DrawIndexed` still running; state PS hash differs | Export the shader, trace `discard`, copy that attribute from correctly-behaving geometry (SKILL §5b) |
| Parts stretched into spikes towards the ground | Part drawn under a component whose vertex shader expects other inputs (cloth/wind), or bone cb bound to the wrong slot | Was a `drawindexed` moved between components? Compare `VSSetShader` hashes | Draw it in its own component again |
| A vanilla accessory (blindfold, weapon, hat) never shows, even in the state that should draw it | A side ini hides that mesh with `handling = skip` | `grep -l "handling = skip"` in the mod folder; hash = accessory mesh | Rename that ini to `DISABLED_*.ini` if the user wants it back |
| Giant shards / stretched blocks right after switching skins in the manager | Old mod still loaded | Did the user press `F10` after the switch? | Reload; not a bug |
| Filter never matches although the dHash is right | `match_format` taken from a dump where the mod had already replaced the texture | Format of that slot in a mod-off / overworld dump (e.g. `R8_UNORM` vs BC7) | Fix `match_format` |
| Transparent part (visor, glass) solid only in the overworld | Its flat mask had no dHash filter (skipped as flat) | Which component draws it; which of its slots have filters | Hand-add the filter after a dHash-distance check |
| Overworld vanilla again right after teleport / map load, fixes itself after battle | A low-res stream stage (64/128 px) with yet another hash and drifted dHash | Dump taken while broken; `dds_info` size of the slot | Second filter from that dump, or slot binding (SKILL §4e) |
| Arms, fingers, torso twisted/bent; textures and mesh hash fine | Game reordered bones in that component | Mod-off dump bone order vs mod's `Blend.buf`; a sibling mod fixed by a VG-remap tool | Remap bone indices in `Blend.buf` / `BlendRemapForward.buf` (SKILL §5) |
| Some parts of a component invisible, others of the same component fine | NaN in a UV set (`TexCoord.buf`) of those parts | Scan the buffer for NaN per part | NaN → 0 only |
| A RabbitFX-textured mod turns vanilla while some other mod is active | That other mod's `[ShaderOverride…] filter_index` on a RabbitFX-matched shader | `d3d11_log.txt` `ShaderRegex … matches [ShaderRegex\RabbitFX\Main]`; grep all inis for that shader hash | Comment the override out; gate on RabbitFX texture classes |
| Playable character copies an enemy's pose, stretched neck, only in one boss fight | Boss uses the same model (vb0 + dHash); skeleton merge mixes both | Dump in the fight: two draws with the mod's vb0 | Not fixable by hashes; offer an off-key |
| Part colour differs from the preview, mod reuses that vanilla part | Game changed the part's material (cb) since the preview | Mod-off dump: same colour, identical textures and cb | Tell the user; don't experiment (SKILL §5a) |
| Dark/black patches on clothes only in the overworld, moving with animation and camera; menu fine | A separate vanilla object (own vb0, e.g. a black inner layer) drawn only in the overworld, not hidden by this mod | Diff vb0 hashes drawn in the broken vs the fine dump; sibling mods' side inis with `handling = skip` | `[TextureOverride…] hash = <vb0> / match_first_index / match_index_count / handling = skip` (case 34) |
| Overworld fixed yesterday, vanilla/patchy again today, nothing changed | Streamed textures got new hashes this session | Slot hashes differ from the aliased ones, dHash identical | Aliases for today's hashes **and** dHash filters (SKILL §4c) |
| Author's `[ShaderOverride…]` skip stopped working after an update | That shader hash no longer exists | Hash absent from dumps and `ShaderCache` | Find what it hid by diffing draws; the skip never stopped the mod's own `drawindexed` |
| Toggles dead, `Invalid condition=` in `d3d11_log.txt` | Key condition uses a variable nothing defines (`$ActiveCharacter`) | grep the log for the mod path | Use the mod's own `$object_detected` |
| Keys became digits the author never used | Mod manager rewrote the key lines | Diff with `DISABLED_IMM_INI_BACKUP/` and the readme | Restore the original lines (or the user's choice) |
| Keys from the readme do nothing at all | Readme belongs to a paid/full version | No `[Key*]` sections in the ini | Tell the user |
| Mod folder contains `Core/`, `d3dx.ini`, `ShaderFixes/` | Loader package installed as a mod ⇒ core inis loaded twice | Look for `WuWa-Model-Importer.ini` under Mods | Disable it in the manager |

## Reading WWMI Tools texture names
`Components-0-2-3 t=3845f69e.dds` = original game hash `3845f69e`, seen in components 0, 2, 3
**of the author's dump**. Fixer tools rename nothing, so `t=` keeps the oldest hash while
`hash =` lines get updated — a free old→new mapping. Different authors' dumps list different
component sets for the same hash; trust the hash, not the component list.

## Same image, two hashes
Game updates sometimes merge two old textures into one (old A and old B both now = new C).
If one mod maps A→vanilla copy and B→its custom atlas, alias C to the **custom** one.
