# Moat water - research (2026-09-24)

Read-only research. Nothing was launched. Sources:
- Game Assembly-CSharp decompile (ilspycmd, reused from `crusader-de-fog-of-war/_decompiled/acs/`, git-ignored there).
- SHCDE-SE 2.8.0 source `shcde-script-extender@5b4d48e` (paths relative to `src/SHCDESE.BepInEx/` unless noted).
- Game data `resources.assets`, read with UnityPy 1.25.3 (`scripts/extract.py`, output in git-ignored `_extracted/`).
- Terrain drawing background: `crusader-de-fog-of-war/docs/RESEARCH.md` section 2 (row tilemaps, sorting bands).

Tags: **[verified]** read in code/data, **[unverified]** inferred, needs an in-game check.

## TL;DR

- All water (sea, river, moat) is ground-tile sprites chosen by the **native** engine per tile as a
  `(GM file, image id)` pair. Unity only maps that pair to a `Sprite` and a tint. [verified]
- Those sprites live in one 8192x8192 BC7 atlas `AllTileSprites` (resources.assets), as named sprites
  `tile_sea8 NNN`, `tile_sea_new_01 NNN`, `tile_sea_shore NNN`. [verified]
- SE 2.8.0 **partial atlas overrides** (`Override/Atlas/<gm>/atlas.png|dds + atlas.json`) replace
  individual frames of exactly these groups, from a Manifest 0 asset mod. [verified]
- Therefore a pure asset mod can repaint the moat frames. Blocker: **which image ids are moat is decided in
  native code and is not in any file I can read offline.** The frame list is a hypothesis (section 3) and the
  repo ships a diagnostic package that settles it in one in-game look.
- Not reachable by assets: the minimap (native radar), and making a static moat animate like the flowing
  river/sea. Both need code (section 5).

## 1. How water is drawn

### 1.1 Pipeline [verified]
1. Native `DLL_RunTick` fills a per-tile render buffer (21 ints per tile). `GameMap` reads ground file
   and image from it and calls `SpriteMapping.setGenericBuildingTileGraphic(mapTile, file, image, light)`
   (`GameMap.cs:938,959,981`).
2. `setGenericBuildingTileGraphic` (`SpriteMapping.cs:22-268`) turns the native image id into a base
   sprite id plus a light value, then `spriteLoader.GetGMSprite(file, id)` (`spriteLoader.cs:621`).
3. `gameTile.GetTileData` (`gameTile.cs:112-192`) puts `mapTile.tileImage` into the row Tilemap and tints it
   with `setTileColour` (`gameTile.cs:6-110`). Water light values 50-55 map to `TilemapManager.waterShadow1..5`.
4. Sprites come from `Resources.LoadAll<Sprite>("Sprites/AllTiles/AllTileSprites")` (`spriteLoader.cs:249`)
   and are registered per GM group by name `"<file> NNN"` (`spriteLoader.cs:264-285,597-608`).

### 1.2 Water GM groups [verified]
| GM enum (id) | Sprite group | Frames present | Load line |
|---|---|---|---|
| `GM_SEA` (5) | `tile_sea8` | 1-13, 205-208, 237-240, 269-272, 301-304, 333, 533-536, 565-568, 597-600, 629-632, 661, 669-676, 733-736, 765-1864 (1159) | `spriteLoader.cs:265` |
| `GM_NEW_SEA` (166) | `tile_sea_new_01` + `tile_sea_shore` (offset 2167) | 1-246, 1477-2167 / 1-816 | `spriteLoader.cs:280-281` |
| `GM_ANIM_WHITECAPS` (173) | `anim_whitecaps_wave` (sprite, not tile) | 212 | `spriteLoader.cs:452` |

`GM_RIVERS` (13) exists in the enum but is never loaded (`spriteLoader.cs` has no `addGMFile` for it).
All tile frames are 64 px wide, 32 px tall (up to 62 for bank/rock frames), pivot 16.5 px above the bottom,
64 ppu, plain URP sprite material (`plainShader: true`).

### 1.3 Id encoding for file 5 (`SpriteMapping.cs:32-174`) [verified]
The native id packs base frame + light (shadow) level:
- 1-32 -> base 1-4, 33-64 -> base 5-8 (4 frames x 8 light); 65-104 -> base 9-13 (8 light each)
- 205-332 -> bases 205/237/269/301 (+0..3), 8 light; 333-340 -> 333
- 533-660 -> bases 533/565/597/629 (+0..3); 661-668 -> 661; 669-732 -> 669-676; 733-764 -> 733-736
- >= 1805 -> 1805 + (id-1805) % 60, light = (id-1805)/60 (a 60-frame block)
- anything else (765-1804): used as-is (foam / wave / debris animation frames)

File 166: 1-1476 -> base 1-246 with light (id-1)/246; 2168-7063 -> shore base + light (`SpriteMapping.cs:234-252`).

### 1.4 What the native grid says [verified, SE docs]
`docs/grid-analysis/native-grids.md:17-29` (SE repo): `gfx_layer` = file<<16 | image.
Sea = `0x00A6xxxx` (file 166, new sea), River = `0x0005xxxx` (file 5, `tile_sea8`),
beach-to-sea = `0x0002xxxx` (file 2, `tile_land8`). Moat is not listed.

### 1.5 Visual families inside `tile_sea8` (contact sheets, `scripts/sheet.py`)
| Ids | Look | Mean water RGB |
|---|---|---|
| 205-208, 1805-1864 | green water; 1805+ has drifting streaks (flowing) | (63,121,99) |
| 237-332, 333 | green water with sandy banks | |
| 533-536, 733-736 | blue-teal water (733 with ripples) | (72,110,109) |
| 565-632, 661 | teal water with dug earth / rocky banks | |
| 669-676 | teal water with boulders | |
| 1-13 | small teal pools ringed by sand, some with foam | |
| 765-1804 | white foam, rock foam, debris and beach-wave animation frames | |
`tile_sea_new_01` 1-42 = plain dark sea (31,62,64); 43-246 = sand bars and rocks; 1477-2167 = sea
animation/foam frames; `tile_sea_shore` = shore transitions.

## 2. Can a pure SE asset override replace the moat look? Yes, for the frames. [verified]

- Manifest 0 asset mods index `Override/` (`API/GameAssetManagerAPI.cs:205-211`) and auto-register every
  `Override/Atlas/<gmFileName>/atlas.json` (`GameAssetManagerAPI.cs:606-673`). The folder name must be in
  `_gmFileNameToEnum`; `tile_sea8`, `tile_sea_new_01`, `tile_sea_shore` are (`API/GameAtlasManagerAPI.cs:592-609`),
  space-format names `"tile_sea8 533"` (`GameAtlasManagerAPI.cs:378-384`).
- Partial overrides: only listed frames change, every other frame keeps the vanilla sprite
  (`GameAtlasManagerAPI.cs:160-235`; guide `docs/guides/mod-types.md:882-890`). Frames are resolved by name
  against the built arrays, so the composite `GM_NEW_SEA` offset is handled (`GameAtlasManagerAPI.cs:161,178`).
- JSON schema: `{ "pixelsPerUnit":64, "material":"Plain", "frames":[{name, rect{x,y,w,h} bottom-left, pivot}] }`
  (`API/Components/Sprite/AtlasJsonParser.cs:117-155`). No mask -> Plain material (`GameAtlasManagerAPI.cs:200-206`),
  which matches vanilla tiles.
- Texture: PNG or DDS BC1/BC3/BC7 (`mod-types.md:774-786`, SE commit 57996a1). DDS must be `-vflip`ed and
  4-aligned. Our override atlases are small (2176x84), so PNG is fine; `texconv` is installed if we want BC7.
- Loaded textures get `FilterMode.Point`, `Clamp` (`GameAtlasManagerAPI.cs:412-413`). Whether the vanilla
  atlas is also point-filtered is [unverified]; watch for a crispness difference at high zoom.
- Collision rule: registry is keyed by GM name, last registration wins (`GameAtlasManagerAPI.cs:20,46`).
  Sea and river therefore share one GUID/plugin folder (`CrusaderDEMoats`) so they cannot coexist; the
  diagnostic has its own folder and `scripts/install.ps1` archives every moat folder before installing.
- Sprites are created with `SpriteMeshType.FullRect` (`GameAtlasManagerAPI.cs:248-255`); tiles are drawn with
  alpha, so the transparent corners are harmless.

What exactly is overridden: `Override/Atlas/tile_sea8/atlas.png + atlas.json` with the moat base frames only
(42 frames: see `scripts/moat_frames.json`). Light variants need nothing: the game tints the same base sprite.

## 3. Which frames are moat? [unverified - decide in-game]

Hypothesis used by the sea/river packages: **moat = the teal family** of `tile_sea8`
(1-13, 533-536, 565-568, 597-600, 629-632, 661, 669-676, 733-736). Reasons:
- River is file 5 (native-grids.md:29) and the only flowing (60-frame) block, 1805-1864, is green; the green
  bank set 205-340 matches it exactly in colour, so green = river.
- DE sea is file 166, so the teal family of file 5 is not the DE sea; teal frames 565-632 have steep dug-earth
  banks, which fits a dug moat.
Counter-risks: the teal family could be legacy SH1 sea (unused on DE maps) or lakes/oases, and moats could
share the green river frames. If the moat shares frames with rivers, a frame repaint changes rivers too, and
the asset route cannot separate them (section 5, hook 1).

**Diagnostic package** (`packages/diagnostic`): tints every frame of `tile_sea8`, `tile_sea_new_01`,
`tile_sea_shore` by id block and stamps a letter (A-T, table in README). One look at a moat, a river and the
sea in-game gives the true frame list; update `scripts/moat_frames.json` and rebuild.

## 4. Seams

- Moat to moat: the repaint samples target water from a canvas that tiles the target base frames on the
  game's iso lattice, anchored so each frame's footprint diamond equals one real target tile
  (`scripts/build_variants.py`). Pure-water moat frames become pixel copies of target tiles, so they join each
  other and the real sea/river exactly as vanilla water joins itself (offline mock-up: `dist/preview_*.png`).
- Moat to land: bank pixels are kept; only the water component is swapped with a distance-based waterness mask
  (full water -> target, partial blend pixels -> bank texture with the moat tint removed). Banks keep the
  vanilla dug-moat look.
- Moat to sea/river: what the native engine draws at that junction (full-water frame vs a bank frame) is
  [unverified]. If it draws bank frames there, a sandy line stays visible where moat meets sea/river. That
  needs a code hook (hook 1) to fix properly.
- Motion: moat frames are static (4 variants x 8 light). The river (1805-1864) and the DE sea (1477-2167 +
  whitecap sprites) animate. A still moat next to moving water will read as a still patch; assets cannot fix
  that because the native engine never cycles moat ids.
- Lighting: unchanged; the game still applies `waterShadow` tints by light value.

## 5. Minimal code hooks if the asset route is not enough

| # | Need | Hook | SE today |
|---|---|---|---|
| 1 | Moat shares frames with river/sea, or junction bank frames must become full water, or moat should animate | Postfix `SpriteMapping.setGenericBuildingTileGraphic(GameMapTile, file, image, light)`: if the tile has `TilePropertyFlag.IsMoat` (`Interop/Enums/TileProperty.cs`, bit 30), swap `tile.tileImage` for the chosen river/sea sprite (and cycle 1805-1864 by game tick to animate). Tile x/y from `GameMapTile.gameMapX/Y`, flag from `GameTileManagerAPI` logic layer. | Not hooked by SE (only `SetBodySprite` is, `ManagedHooks/SpriteMapping_Hooks.cs:14`). Candidate SE request: `GameTileManagerAPI.RegisterTileSpriteOverride(Func<x,y,file,image,Sprite?>)` (same ask as fog-of-war H2). |
| 2 | Minimap moat colour | Native radar (`GameMap.ApplyRadarMap`, `DLL_RunTick(... radarMap ...)`), see fog-of-war RESEARCH section 3 | No SE radar API. Post-process of `getRadarTexture()` in LateUpdate is possible but needs pixel<->tile calibration. |

## 6. Licensing
The packages contain textures **derived from Firefly's game art** (vanilla moat frames with the water pixels
replaced by vanilla sea/river pixels). Nothing is copied into git: `scripts/build.ps1` regenerates them from
the user's own install, and `packages/*/Override/` is git-ignored. Distribution (Nexus/Workshop) still ships
derived game art; see the user's Firefly permission policy before release.
