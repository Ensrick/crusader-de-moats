# DRAFT - not filed. SE API request: per-tile ground sprite override

Only needed if the diagnostic run shows that moats reuse the same `tile_sea8` frames as rivers or the
sea (or that the moat/sea junction uses bank frames). In those cases an atlas override cannot tell moat
tiles from other water, and the mod needs to choose the sprite per tile. Target: SHCDE-SE (Rawra),
against 2.8.0 (`5b4d48e`).

## Title
Tile API: hook to override the ground sprite a tile gets from `SpriteMapping.setGenericBuildingTileGraphic`

## Problem
Ground sprites are chosen natively as `(file, image)` per tile and mapped to a Unity `Sprite` in
`SpriteMapping.setGenericBuildingTileGraphic(GameMapTile tile, int file, int image, int light)`, called from
`GameMap` (decompile `GameMap.cs:938,959,981`). SE hooks `SpriteMapping.SetBodySprite`
(`ManagedHooks/SpriteMapping_Hooks.cs:14`) but not this method, so an asset or BepInEx mod cannot:
- draw moat water differently from river/sea water when they share frames,
- animate a static tile type (e.g. cycle the flowing river frames `tile_sea8` 1805-1864 on moat tiles),
- replace a frame for some tiles only (frozen last-seen buildings for fog of war need the same thing).

## Proposal
A managed postfix on `SpriteMapping.setGenericBuildingTileGraphic`, exposed as:

```csharp
// GameTileManagerAPI
public delegate bool TileSpriteOverride(in TileSpriteContext ctx, ref Sprite sprite, ref int light);

public readonly struct TileSpriteContext
{
    public int TileX { get; }        // GameMapTile.gameMapX (native local tile)
    public int TileY { get; }        // GameMapTile.gameMapY
    public int TileId { get; }       // GetTileId(TileX, TileY)
    public int GmFile { get; }       // file as passed by the native render buffer
    public int ImageId { get; }      // image as passed (before light/animation decoding)
    public TilePropertyFlag Flags { get; } // GetTilePropertyFlag(TileId), e.g. IsMoat (bit 30)
}

public void RegisterTileSpriteOverride(TileSpriteOverride handler);   // last registered runs last
public void UnregisterTileSpriteOverride(TileSpriteOverride handler);
```

Runs after vanilla has set `tile.tileImage` / `tile.light`; returning true writes `sprite` and `light` back.
Handlers run on the main thread in the per-tile update path, so they must be cheap (a flag test and an
array lookup).

Existing pieces it builds on: `GameTileManagerAPI.GetTileId` (`API/GameTileManagerAPI.cs:507`),
`GetTilePropertyFlag` (`:576`), `TilePropertyFlag.IsMoat` (`Interop/Enums/TileProperty.cs`),
`spriteLoader.GetGMSprite` for the replacement sprite.

## How the moat mod would use it
```csharp
GameTileManagerAPI.Instance.RegisterTileSpriteOverride((in TileSpriteContext c, ref Sprite s, ref int light) =>
{
    if (c.GmFile != (int)Enums.GM.GM_SEA || (c.Flags & TilePropertyFlag.IsMoat) == 0) return false;
    s = waterFor(c);   // chosen sea/river sprite; full-water frame at junctions, bank frames kept inland
    return true;
});
```
A "refresh these tiles" call (public wrapper of `TilemapManager.triggerTMTileRefresh`) would also be needed
for animation; same ask as the fog-of-war request H1 (`crusader-de-fog-of-war/docs/RESEARCH.md` section 5).

## Multiplayer
Visual only: changes the Unity sprite, never native memory, so lockstep is unaffected (`NetworkMode: 0` mods
stay valid).
