# Moats (working name - PLACEHOLDER, the author names this mod)

Stronghold Crusader: Definitive Edition asset mod (SHCDE Script Extender 2.8.0+, no DLL). Moat water is
repainted to look like the map's natural water. Two optional installs, pick ONE:

| Package | Plugin folder / GUID (placeholder) | Moat water becomes |
|---|---|---|
| `packages/sea` | `CrusaderDEMoats` | DE sea water (`tile_sea_new_01` 1-42) |
| `packages/river` | `CrusaderDEMoats` | river water (`tile_sea8` 205-208) |
| `packages/diagnostic` | `CrusaderDEMoats_Diagnostic` | TEST ONLY: every water frame tinted + lettered |

Sea and river share one GUID and plugin folder, so installing one replaces the other. The diagnostic has
its own folder; `scripts/install.ps1` archives every moat folder before installing, so exactly one of the
three is ever present.

Status: prototype 0.2.0. The moat frame list is a hypothesis until the diagnostic run confirms it
(`docs/RESEARCH.md` section 3). Minimap colours are not changed (native radar).

## Build
```
pwsh scripts\build.ps1                    # all variants; needs Python 3 ("py -3") and the game installed
pwsh scripts\build.ps1 -Variants sea
```
Extracts the vanilla water tiles from `resources.assets` into `_extracted/` (git-ignored), repaints the frames
listed in `scripts/moat_frames.json`, writes `packages/<variant>/Override/Atlas/tile_sea8/atlas.png|json` and an
offline preview `dist/preview_<variant>.png`.

## Install / uninstall (game must be closed)
```
pwsh scripts\install.ps1 -Variant sea     # or river / diagnostic
pwsh scripts\install.ps1 -Uninstall
```
Manual install: copy `packages/<variant>/info.json` and `Override/` into
`<game>\BepInEx\plugins\<folder from the table>\`. Uninstall: move that folder out of `plugins\`.
Old folders go to `<game>\BepInEx\plugins_archive\` (never deleted). BepInEx\config is not touched.

## Test checklist (in-game)
Check `BepInEx\LogOutput.log` for `Applied [tile_sea8]: 42 frames sliced` (diagnostic: three `Applied` lines).
1. **Moat inland**: dig a straight moat, an L-bend, a 1-tile pool and a wide (3+ tiles) moat. Water colour
   matches the chosen water; banks look like vanilla; no square/diamond seams between moat tiles.
2. **Moat touching sea** (sea variant) / **touching a river** (river variant): dig into it. Is there a sandy
   line or colour step at the junction? Is the still moat next to moving water acceptable?
3. **Rivers and sea elsewhere must look unchanged** (a changed river = wrong frame list).
4. **Zoom**: every zoom level; look for blur/crispness differences or edge shimmer.
5. **Rotation**: rotate the map all four ways at a moat corner.
6. **Lighting**: moat in shadow of walls/towers and cliffs darkens like vanilla water.
7. **Digging / filling**: dig a moat, let it flood, fill part of it back in; siege troops filling an enemy moat.
8. **Minimap**: note the moat colour (expected unchanged, vanilla).
9. **Map editor**: place moat/river/sea with the editor tools, same checks.

### Diagnostic run (do this FIRST)
Goal: find out which tile frames the game really uses for moats, so the sea/river packages repaint the right
ones. Every water tile is tinted a loud colour and carries a letter; the letters identify the frame block.

1. Install: `pwsh scripts\install.ps1 -Variant diagnostic` (game closed).
2. Confirm it loaded: `BepInEx\LogOutput.log` contains these three lines (the rest of each line may vary):
   - `Applied [tile_sea8]: 1159 frames sliced`
   - `Applied [tile_sea_new_01]: 937 frames sliced`
   - `Applied [tile_sea_shore]: 816 frames sliced`
3. Load a map (or the map editor) that has sea and a river. Dig a moat and let it flood:
   - a straight moat inland, well away from other water
   - a moat dug so it touches the sea
   - a moat dug so it touches a river (if the map has one)
4. For each of these, report or screenshot the letters you see:
   - moat interior tiles
   - moat edge (bank) tiles
   - river tiles
   - sea tiles
   - the tiles where the moat joins the sea/river
5. Uninstall afterwards (`pwsh scripts\install.ps1 -Uninstall`) or install a real variant; the diagnostic
   makes all water look garish.

Letter table:

| Letter | Frames | | Letter | Frames |
|---|---|---|---|---|
| A | tile_sea8 1-8 | | K | tile_sea8 765-1196 |
| B | tile_sea8 9-13 | | L | tile_sea8 1197-1452 |
| C | tile_sea8 205-208 | | M | tile_sea8 1453-1708 |
| D | tile_sea8 237-332 | | N | tile_sea8 1709-1804 |
| E | tile_sea8 333 | | O | tile_sea8 1805-1864 |
| F | tile_sea8 533-536 | | P | tile_sea_new_01 1-42 |
| G | tile_sea8 565-632 | | Q | tile_sea_new_01 43-144 |
| H | tile_sea8 661 | | R | tile_sea_new_01 145-246 |
| I | tile_sea8 669-676 | | S | tile_sea_new_01 1477-2167 |
| J | tile_sea8 733-736 | | T | tile_sea_shore 1-816 |

## Game assets
No game files are in git. The generated `Override/` textures are **derived from the game's own tiles**
(`resources.assets` -> `AllTileSprites`: `tile_sea8`, `tile_sea_new_01`, `tile_sea_shore`) and are rebuilt
locally by `scripts/build.ps1`. Releasing them publicly ships derived Firefly art.
