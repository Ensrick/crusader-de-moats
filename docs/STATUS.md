# Moats - status

## 2026-09-27: diagnostic package deactivated

- `CrusaderDEMoats_Diagnostic` 0.2.0 (every water frame tinted + lettered) was still installed. It hid the
  normal water while the author tested the landscape themes mod, so it was moved out of the scan root to
  `<game>\BepInEx\plugins_archive\CrusaderDEMoats_Diagnostic.disabled-20260927\` (nothing deleted). No moat
  package is installed now.
- The log from the last run (`BepInEx\LogOutput.log`, 2026-09-27 18:04) shows it loaded: SE auto-registered
  atlas overrides for `tile_sea8`, `tile_sea_new_01` and `tile_sea_shore` (7 files indexed, Global asset mode).
- **The diagnostic run's result was never recorded.** The frame list in `scripts/moat_frames.json` is still a
  hypothesis.

## Diagnostic data still needed (README "Diagnostic run")

For each of these, the letter shown on the tiles (a screenshot is enough):
1. moat interior tiles
2. moat edge (bank) tiles
3. river tiles
4. sea tiles
5. the tiles where a moat joins the sea, and where it joins a river

To collect it: move the folder back to `BepInEx\plugins\CrusaderDEMoats_Diagnostic\` (game closed), or run
`pwsh scripts\install.ps1 -Variant diagnostic`. Remove it again afterwards: it makes all water garish.

## Related finding from the landscape themes mod

`shcde-landscape-themes` (LandscapeThemes plugin 0.1.x) postfixes `SpriteMapping.setGenericBuildingTileGraphic`
and swaps ground tile sprites per tile, then calls `triggerTMFullRefresh`. The author confirmed in game on
2026-09-27 that the swap works map-wide. That is the same per-tile hook `docs/SE_API_REQUEST.md` asks SE for,
so a moat-only repaint (checking `IsMoat` per tile) could be done in our own plugin without waiting on SE.
