# Moat water blend mod - design spec (working name; final name: USER TO NAME)

Author's request, 2026-09-24: "make moats visually blend in with the sea or rivers, two optional
installs. This one I will need to test. It'll need its own repo. I want the moats to look pretty."

## Goal
Moat water in Stronghold Crusader: Definitive Edition looks like the map's natural water instead of
the stock moat look, so a moat reads as part of the landscape.

## Two optional installs (player picks one)
1. **Sea look**: moats use the sea / coastal water appearance.
2. **River look**: moats use the river water appearance.
Each is its own package; installing both at once must not be possible or must be clearly defined.

## Quality bar ("look pretty")
- Seamless: no hard seams where moat tiles meet sea/river tiles or each other; edges/banks blend.
- Consistent with the game's lighting, zoom levels and map rotation; animated if the source water animates.
- Minimap colour consistent with the chosen water if feasible.
- No gameplay change: moats keep their game behaviour (digging, filling, crossing rules).

## Constraints
- Prefer a pure asset mod (SHCDE-SE asset overrides, no DLL) if it can deliver the quality bar.
- SHCDE-SE 2.8.0+. Separate repo, separate Nexus/Workshop pages when released.
- User tests in-game before any release.
