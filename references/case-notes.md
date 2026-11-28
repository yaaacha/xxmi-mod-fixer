# Case notes (WuWa, XXMI Launcher 2.5 / XXMI-Libs 1.3.3 / WWMI 1.2.2, Nov 2026)

1. **Cantarella "Seaside Vibes" — modded shape, vanilla textures.** Mesh hash `5432f939`
   still valid; every texture hash changed. Menu dump showed 2048 px textures where the mod
   was authored from 4096 px. Mapping: 6 exact image matches, rest by component + slot role.
   22 aliases fixed the menu.
2. **Same mods broken only in the overworld.** Overworld textures stream: dump shows
   `hash=8c4d1c53 orig_hash=d16d242b`; aliases from one overworld dump did not survive a
   relaunch. dHash identical to the menu texture (`42d95bd82ada5921`) ⇒ dHash filters fixed it.
3. **St. Louis gown matte instead of silver.** The mod's shared normal/material map
   (old `83a99602`) was aliased to component 5's normal slot; the gown is drawn by component 7.
   Re-pointing to comp 7's normal hash restored the metallic look. Lesson: shared atlases
   belong to the component that *draws* the custom mesh.
4. **Old-generation mods (WWMI 0.70) on the same character.** Their hashes predate the
   intermediate fix. A previous version of another mod by the same author bridged the gap
   (identical images, different hash generations) — chain the mappings.
5. **Lynae: 3 mods dead, 3 fine.** Dead ones used mesh `0c33d628`; working ones `7e400733` with
   identical `match_first_index/count`. A working mod still had its fixer `.BAK`, giving the
   mesh swap and 30 texture old→new sets (with LOD/wet variants). Another "mod" was an
   official-skin replacer (different `object_guid`), another a truncated zip.
6. **Lucilla toggles "do nothing".** User tested in the character menu; the mod has a separate
   UI model ini with no toggles and the keys were conditioned on the world model. Added
   `alt_detected` bridge, split the UI model's merged draws (`mesh_parts.py locate`), mirrored
   texture toggles via `Resource\World\...`. Hair/sash variants absent from UI buffers ⇒
   world-only, told the user.
7. **Key collisions / mouse.** `0` used by two inis of one character, `/` bound twice
   (hold + cycle), help overlay dragged with `VK_LBUTTON` (also attack). Rebound one to
   `VK_OEM_MINUS`, overlay to a single `/` cycle with fixed position.
8. **Hunting would not turn on.** XXMI Launcher rewrote `hunting = 0` at launch; had to set
   `enable_hunting` in the launcher config; user had no numpad ⇒ rebound `toggle_hunting` to F9.
10. **Lucilla menu: round vanilla pattern on the calves after adding menu toggles.** The menu ini
    used `this = Resource\LuciaWorld\…` — silently dropped, so normal/mask/light slots stayed
    vanilla. Fixed with local `[ResourceWorld_*] filename = ../lucia/Textures/…`. Overworld Lucilla:
    mesh drawn but all textures streamed ⇒ dHash filters mirroring each override's toggle logic
    (as if/else), dHashes taken from the *menu* dump where hashes equal the mod's.
9. **Loader package installed as a mod** (`WWMI-PACKAGE-v1.2.2` under Uncategorized) — duplicate
   core inis. Not the cause of the texture bug, but disable it.
11. **Cartethyia: one map, five mods.** Absolver, Riptorn MiniCarte, Beach_Encounter and More
    Revealing all used the same pre-update hash set ⇒ one menu + overworld map (from one mod's
    exact matches) reused, dHash filters built from a dump already in the Recycle Bin (its `log.txt`
    still readable). Per-mod differences still bit: see 12–14.
12. **Riptorn MiniCarte red/black body after aliasing.** The ini's comp3 resource pointed to
    `t=923d8c06.dds`, absent from the package (a 0-byte file with another name was there).
    Copying the file (a vanilla body texture) from a sibling mod fixed the colour; the clothes then
    showed the vanilla pattern, so the main diffuse was repointed to the author's atlas.
13. **Reddish skin (Absolver, Beach).** Comp3 has a lit diffuse and a darker second copy drawn by
    another pass (vanilla ratio ≈ 0.82/0.72/0.70). The role-based map had them swapped. Measuring
    the mean skin RGB of both mod atlases against the vanilla pair settled it.
14. **More Revealing: black on the belly, then "not smooth".** The second-copy slot held the vanilla
    body (black cloth there); the author atlas removed the black. A darkened copy generated with the
    vanilla curve made the belly *whitish* ⇒ that slot is not a plain shadow colour. Reverted; left as is.
15. **Fleurdelys vanilla after a mesh swap.** Swapped to the dump's `ib=` hash; WWMI components hook
    the **vb0** hash. A newer sibling mod (Radiant Knight) used the vb0 hash, which had stayed
    stable for a year. Form only exists in the overworld ⇒ overworld-only dump.
16. **Radiant Knight Fleurdelys: flat pink upper arms — unresolved.** Texture overrides are dead
    (files absent, empty CheckTextureOverride list); comp3 is textured via RabbitFX. Arm and torso
    share diffuse, mask, normal map, vertex colour and outward normals; only UV2/UV3 differed.
    Replacing the vanilla mask (confirmed active in a dump) and resetting arm UV2/UV3 changed nothing.
    Both reverted; user accepted it.
17. **Girl band: folder held only a 6 MB zip.** Local headers, no central directory, cut inside the
    first texture ⇒ truncated download. Re-downloaded; the mod binds textures to `ps-t*` with its own
    `filter_index` sections, so it worked with no hash fixes (only digit keys rebound).
18. **Changli "Star-painted swimsuit" / "Pavo" — vanilla textures.** Mesh `d14bed8b` valid, old
    texture hashes. Most textures were vanilla copies (1.00); custom ones only in comps 3–5, mapped
    by slot. Changli swaps texture hashes per **forte stage** (same dHash): aliased the forte hashes
    for custom textures only, so the game's own forte visuals stay.
19. **Changli queen (WWMI 0.70).** 21 of 28 DDS were 0 bytes (interrupted extraction; the zip in the
    folder was corrupt) — copied from the intact `(1)` duplicate. Port: new mesh/shapekey hashes,
    `object_guid`, comp 3 +1020 indices ⇒ comps 4–7 `match_first_index` shifted, comp 5 48→47
    vertex groups. `Blend.buf` used only bones 0–228 (comps 0–4, unchanged) ⇒ safe port; worked.
20. **Chang Li Swimwear — obfuscated** (`.bundle`, `.ini.resS`, custom `d3d11.dll`). Declined.
21. **Rose Holiday — body gone from forte stage 2.** Slot-bound textures replaced by aliases (not the
    cause). Wrong guesses, each costing a user reload: vertex colour, uv2, uv1, vertex-ID rebasing,
    bones, mask sRGB/alpha; dump stage labels were also off by one. Shader export showed the forte PS
    selects uv3 (`cb4[17]=(0,0,0,1)`), samples a fire texture there and `discard`s; the body part had
    uv3 `(0,1)` on every vertex. Fix: that part's uv3 copied from Star-painted's body (nearest vertex,
    0.56 cm median). Compare 16: there UV2/UV3 resets did nothing — check the shader, not the pattern.
22. **Second Coming — make jacket/stockings/bag vanish at forte 3 (request, abandoned).** Moved their
    draws into comp 5 (the vanilla outer coat, which vanishes at stage 3) and copied coat attributes.
    Comp 5 has its own VS (`900d344b`, extra cloth/wind inputs) ⇒ spikes to the ground even at stage 0;
    a forced `vs-cb4` bind made it worse. Reverted from backups. Lesson: read the target component's
    VS first, and stop after one failed attempt on a skin the user is wearing.
23. **Pavo: no blindfold at forte stage 4.** A side ini (`blindfold.ini`: `hash = baaa6262`,
    `handling = skip`) always hid the vanilla blindfold mesh. Renamed to `DISABLED_blindfold.ini`;
    the game draws it only at stage 4 again. Check side inis for `handling = skip` on accessory
    meshes before suspecting the main mod.
24. **Mornye: one mod's visor solid, the other's legs purple.** "Ultimate Sortie" had 4 of 32 texture
    hashes left; the sibling mod (Moonlight Mirage) supplied old→new pairs, `tex_compare` the rest
    (76 aliases + 23 filters). Overworld visor solid: three filters carried the mod's BC7 format instead
    of the game's `R8_UNORM` (menu dump taken with the mod active), and the visor's flat BC3 mask had no
    filter. Moonlight's purple crystal legs: two body options reuse the vanilla leg; ramp/mask
    replacement, vertex colours from a mod-off dump and a neutral copy of the material cb (`cb3`/`cb6`,
    identical with mod on/off, purple `(0.200, 0.115, 0.385)`) changed nothing but a faint outline ⇒
    the game's current look. All reverted; user stopped there. Lesson: mod-off dump first (SKILL §5a).
25. **Cantarella St. Louis gown: skin blocks + brown dress back after teleports.** The overworld streams
    64/128/512 px stages, each with a new hash; filters built from full-res drifted 6–8 bits. Two rounds
    of aliases each fixed one stage only. Binding the textures to slots inside the mod's draws (per pass:
    body ps `5949f185` t0/t1/t2, dress ps `a6262cc1` t0/t2, 2nd dress pass `a6e3ef9b` t0) ended it.
26. **…which broke Radiant Knight Cartethyia.** The slot fix used `[ShaderOverride] filter_index` on
    `5949f185`, a RabbitFX-matched shader: RabbitFX's `ps == 1718.1` failed for every character, so Carte
    turned vanilla. A load-order theory (who sets filter_index last) did not survive a restart; commenting
    out that one section proved it in one reload. Final: gate on RabbitFX texture classes. Residual:
    rare skin blocks right after loading (texture size between RabbitFX classes), gone after a team swap.
27. **Fleurdelys boss.** A boss with the same model (vb0 `2416ec07`, same texture dHashes) got the mod
    too; the merged skeleton mixed boss and player bones (player sat when the boss was downed, long
    neck). Offered an auto-off or an off-key; user chose to leave it.
28. **Lynae Marin: arms/fingers twisted.** Mesh hash and textures were fixed earlier, but the update moved
    3 bones in the body component (old 154→144, 226→166, 224→183; later ones shift by 1–2). Map read
    from a mod-off dump by bind-pose position, checked 53/53 against a sibling fixed with woju's VG remap
    and reproduced woju's output byte for byte, then applied to `Blend.buf` + `BlendRemapForward.buf`.
    Iridescent (newer export) needed only the Forward table. Klukai mod: toggles dead because their
    condition used an undefined `$ActiveCharacter` (log: `Invalid condition`); it targets another outfit.
29. **Phrolova Bloody Rose "flickering red shards".** Only seen before `F10` after switching in IMM.
    After reload: a plain texture re-hash (map shared with Black Dahlia). Two body inis switch by an
    ult-only marker mesh that never appeared in dumps, so the ult model stayed untested.
30. **Aemeath: three mods vanilla, then skirt/panels invisible.** Mesh `2738a0f0` → `8d8097bc` (same
    layout; also in the help-image ini). After the fix every part with uv1 = NaN (10–36k vertices per
    mod) stayed invisible; NaN → 0 fixed it. "Holiday"'s readme keys belonged to the paid version.
31. **Lupa: six skins, one game map.** Exact matches (vanilla copies) gave most OLD→menu/overworld pairs.
    Project Lupa: older export, `hash =` ≠ file `t=`, mapped by image. Lupa Restored: ini half-updated,
    and IMM had rewritten the author's arrow/letter keys to digits (originals in `DISABLED_IMM_INI_BACKUP`);
    L and O collide with game keys. The tail colour toggle only knew the menu hash — overworld alias +
    filter went into the tail ini, not into the body ini that ships a copy of the same texture.
32. **Solaris navel (request).** Vanilla Lupa has none; Champion's painted navel was reprojected by 3D
    position onto Solaris' diffuse as a multiplicative shade and saved as uncompressed sRGB with mips.
    Size/position tweaks were rebuilt from the original backup each time.
33. **Lynae "Simple Cleavage" (Jan 2026, WWMI BETA-2 export, mesh `0c33d628`).** Same port as Marin:
    mesh swap, 126 aliases, bone remap, uv1 NaN → 0 (105k values). Merging several siblings' map files
    assigned one new hash to two old textures (`265d844d` under both comp-0 and comp-1 atlases); building
    the map from each sibling ini's own per-texture alias sections (first match wins) removed it. Two
    `Components-6` "textures" were 2560×1440 screen captures (R10G10B10A2 / DXGI 46) — ignored.
34. **…then black patches on the shirt, overworld only, shifting with movement; skin fine.** About ten
    reloads went to wrong theories: uv1 copied from vanilla, uv1 recomputed from smoothed normals, junk
    uv1 zeroed, vertex colours from vanilla (not read by the shader), shape keys moved/off, under-top
    bone weights copied from the shirt, inward outline, the author's dead `[ShaderOverride]`
    (`83810838…` gone since the update), streamed-texture aliases + dHash filters (needed for that
    session's hashes, but not the cause). The cause: Lynae has a separate black inner mesh (vb0
    `34c0d81d`, 14520 indices, solid-black texture `32a05905`) and a shadow mesh (`957ea5bd`, 1014),
    drawn only in the overworld. Every other Lynae mod hides both in a side ini (`thing`, `Black Mesh`,
    `BlackMesh`, `Shadow`); this one didn't. Two `handling = skip` sections fixed it. Lesson: diff the
    objects drawn in the fine (menu) and broken (overworld) dumps first.
35. **Reinstall in the middle of it.** IMM put back the original files; every fix was gone. Saved maps
    and scripts reapplied the confirmed steps with identical counts; unconfirmed experiments were left out.
