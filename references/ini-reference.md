# WWMI / XXMI ini patterns

## Anatomy (WWMI Tools export)
```ini
[Constants]
global $object_guid = 216714        ; character object id (WWMI)
global $mesh_vertex_count = 156729
global $object_detected = 0
global persist $swapvar_x = 0       ; persist = saved in d3dx_user.ini

[Present]
if $object_detected
    if $mod_enabled
        post $object_detected = 0
        run = CommandListProcessToggles
    ...

[TextureOverrideComponent3]          ; one per original component
hash = 5432f939                      ; mesh (VB/IB) hash
match_first_index = 61314
match_index_count = 82620
$object_detected = 1
if $mod_enabled
    ...
    handling = skip
    run = CommandListTriggerResourceOverrides   ; CheckTextureOverride = ps-t0..7
    run = CommandListOverrideSharedResources
    if $draw_component_3_002
        drawindexed = 94512, 98301, 0           ; count, start, base
    endif
    run = CommandListCleanupSharedResources

[ResourceTexture14]
filename = Textures/Components-3 t=787c92b8.dds
[TextureOverrideTexture14]
hash = 787c92b8
match_priority = 0
if $object_detected
    this = ResourceTexture14
endif
```

## Hash alias (what add_hash_aliases.py writes)
```ini
[TextureOverrideTexture14_menu_9120962f]
hash = 9120962f
match_priority = 0
if $object_detected
    this = ResourceTexture14
endif
```
Keep conditional bodies (`if $wet == 0 … elif …`) identical to the original section.

## dHash filter (XXMI-Libs ≥ 1.3.2; WWMI-DX12 add-on also supports it)
```ini
[FilterFix_9120962f]
match_dhash = ab95a9b757d7aed1      ; 16 hex digits from log.txt "dhash="
match_format = BC7_UNORM_SRGB       ; optional, DXGI name
match_confidence = 0.90             ; optional, default 0.75

[CommandListTriggerResourceOverrides]
CheckTextureOverride = ps-t0 … vs-cb4
run = SnapshotInitialTextures
ps-t[FilterFix_9120962f] = ref ResourceTexture14

[CommandListCleanupSharedResources]
vb0 = ref ResourceBypassVB0
run = RestoreInitialTextures
```
Snapshot/restore bracket the draws; each filter binds to the best-matching declared `ps-t`
slot of the current pixel shader. Filters only work on `ps-t` slots.

## Toggle (cycle) key
```ini
[KeySwapTop]
condition = $object_detected == 1
key = no_alt no_shift no_ctrl 5      ; top-row 5. Numpad: VK_NUMPAD5. Others: VK_OEM_MINUS, VK_OEM_PLUS, VK_OEM_4 ([) ...
type = cycle                          ; or toggle / hold
$swapvar_top = 0, 1, 2

[CommandListProcessToggles]
$draw_component_4_001 = ($swapvar_top == 0 || $swapvar_top == 1)
$draw_component_4_004 = ($swapvar_top == 0 || $swapvar_top == 2)
```
Older mods put `if $var == 0 … drawindexed … endif` directly in the component section; both work.
Key names: https://learn.microsoft.com/windows/win32/inputdev/virtual-key-codes (3DMigoto accepts
`VK_*` names, single characters, and `no_modifiers` / `no_ctrl` / `ctrl` … prefixes).

## Cross-ini state (menu/UI model + world model)
```ini
; world ini (namespace = CharWorld)
global $alt_detected = 0
[KeySomething]
condition = $object_detected || $alt_detected
[Present]
...
if $alt_detected
    post $alt_detected = 0
endif

; ui ini (loaded later; path sorts after the world ini)
[TextureOverrideComponent3]
...
$object_detected = 1
$\CharWorld\alt_detected = 1
    if $\CharWorld\toggle_var == 0
        drawindexed = 6963, 208728, 0
    endif
```
Files without `namespace =` get an implicit one from their path. Prefer referencing
namespaces of files that load *before* the referencing file.

**Variables** cross namespaces fine (`$\CharWorld\var`). **Resources do not**:
`this = Resource\CharWorld\ResourceTexture7_B` is silently ignored at runtime (the log shows the
`if` but no assignment). Declare a local copy instead:
```ini
[ResourceWorld_Texture7_B]
filename = ../world/Textures/b.dds     ; path relative to this ini
...
this = ResourceWorld_Texture7_B
```
Always confirm in a dump `log.txt` that the `this =` line actually executed.

**Filters assigned twice** to the same `ps-t[Filter]` in one draw do not override each other
(a later assignment wins only with a better match). Convert "default, then `if` variant"
patterns into `if … else …` when mirroring toggle logic into filter assignments.

## Help overlay without mouse
```ini
[KeyHelp]
condition = $active == 1
key = no_modifiers /
type = cycle
$help = 0, 1
[Present]
post $active = 0
if $help == 1 && $active == 1
    $norm_width = $image_width / res_width
    $norm_height = $image_height / res_height
    $img_x = 0
    $img_y = 1 - $norm_height          ; bottom-left
    ps-t100 = ResourceImageToRender
    run = CustomShaderDraw
endif
```

## d3dx.ini facts
- `include_recursive = Mods`, `exclude_recursive = DISABLED*`.
- `[Hunting] hunting = 0|1|2`, `toggle_hunting`, `analyse_frame = VK_F8`, `analyse_options`.
- `[Rendering] texture_hash = 1`, `track_texture_updates = 1` (needed for streamed textures; it is
  why `orig_hash` exists).
- XXMI Launcher manages many of these keys and rewrites the file on launch
  (`manage_xxmi_dll_config`), but keeps keys it does not manage.
