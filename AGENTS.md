# Animated Items - Renewed

These instructions apply to this repository, including when it is opened without the parent mod workspace.
The workspace `AGENTS.md` one folder up still governs releases, packaging, Git identity and communication.

## Venolio

Tasks, history and test lists: the **Animated Items - Renewed board** in the author's Venolio app (space
Local files, page Starsector mods), database `3d95ac39-b876-4fac-a143-4e328cc01508`, prefix ACI. Videos for grading:
database `aef2d620-1e01-4426-8f85-4bea10c0eb1a`, one record per item. The Venolio tools (`mcp__venolio__*`) are
deferred: load them with ToolSearch first.

## Release

Public repository `starsector-animated-items-renewed`, first release 1.0.0 (2026-12-29). `tools/preview.py` renders the
picture in the README: run it again when an icon is added or changed.

## Art rule (author, 2026-12-28)

Move what the icon already shows. Add no new objects: a printed starship and assembling cubes were both rejected on
the Pristine Nanoforge. Fullerene Spool and Pristine Nanoforge are approved: do not change their frames.

## How it works

- `tools/*.py` paint 72 or 96 frames of 80x80 per item over the game's icon (24 frames a second, seamless loops) into
  `build/frames`; `tools/pack.py [ids]` packs them as sheets, ten 80x80 cells a row, at least ten rows, in `graphics/animated_items_renewed`. The last cell of a
  sheet is the game's own icon.
- `AnimatedIcon` loads each sheet as a texture, copies its pixels back (mods may not read files), then unloads it:
  once, while the game starts (`onApplicationLoad`). A picture switched off then is read when it is switched on.
- `IconPlayer`, a transient campaign UI listener (runs in every dialog, the Codex and while paused), puts the next
  frame into the game's icon texture with glTexSubImage2D. Everything that draws the icon moves with it. The first 14 cost
  about 0.07 ms a step.
- LunaLib tabs Items and Buildings: one switch per id, `aci_item_<id>` and `aci_building_<id>`, on by default. The build checks that
  every animation has its switch in `LunaSettings.csv`. All versions of a building share one switch.
- LunaLib setting `aci_onlyOnHover` (`Settings`, `LunaBridge`; LunaLib is optional). `Hover` searches the screen parts
  for the icon under the mouse, at most 0.5 ms, 24 times a second, only with the setting on. What it has to know: the
  Codex is on its own layer (`getOverlayPanelForCodex`); pop-ups, buttons and tables hold parts that are not among
  their children (`getInnerPanel`, `getPanel`, `getRows`); parts can stick out of their container, only scrolling lists
  clip; the page behind the open one stays in place with its fader at 0. If the search fails, it logs once and all
  icons move.
- One texture per icon: hovering one copy moves every copy of that item on the screen.
- An icon another mod replaced (other path, size or picture) is left alone.
- An id is the game's own item id (`drugs`, `hand_weapons`), not the name on screen: a wrong one leaves the icon still.
- An item added here needs its row in `AnimatedIcon.ITEMS`, its row in `tools/pack.py` and its sheet. The build checks
  that rows and sheets agree.
- Under Fast Rendering, reading pixels back works for these few reads at the start. Never do it every frame.
- A fourth value in an `AnimatedIcon.ITEMS` row is the rest: steps the last frame stays before the loop starts again.
- Art rules from the author's grades (2026-12-29): no glint as a stand-in for goods where nothing moves (ore, metals, luxury
  goods stay still; only transplutonics keep it), do not spin things that are not wheels, and turning parts need their
  real geometry (the bore's rings have different centers).
- Before painting a new icon: show the author its sprite with an idea and wait for the answer (2026-12-29). Some items stay
  still (survey data). Everyday goods get one small movement, the rest of the icon does not move.
- Items of the AoTD mods (since 2026-12-29, the author has permission): painted and packed by `tools/aotd.py`, rows in
  `AnimatedIcon.AOTD_ITEMS`, switches in the LunaLib tab AoTD Items. Without those mods the rows are skipped. The author wants these still:
  Water, Refined Metal, and all five JayDee Piracy items (Omega Core, Dead Alpha Core, Lobster Eggs, Frictionless NMC-000, Hacked Sixth
  Battlegroup Package).
- Colony building pictures (since 2026-12-29): 190x95 (Gas Giant Mining 256x128), painted and packed by `tools/buildings.py` into
  `graphics/animated_items_renewed/buildings`, one row each in `AnimatedIcon.BUILDINGS`. Some buildings show another picture by
  colony size or in orbit (Light Industry has six, Farming, Commerce, Population and Military Base have some too): animate all
  of them, or the building stands still on some colonies. A version's row ends with the game's own name for it (`getSpriteName("industry", ...)`).
  Mining moves on gas giants only so far.
- The author likes painted things really moving, not only light on them (2026-12-29): the Spaceport's ship lands on its pad and lifts off,
  the Patrol HQ's ships fly a circuit back into the hangars. Take the thing out of the picture first (`fill`), then draw it on its way. Smoke must behave like smoke:
  puffs that stay where they were left, curl and thin out (`smoke_at`), never one painted plume that moves along with the ship.
- Memory: only pixels that ever change are kept (about 128 MB for 65 pictures, 134 MB with the 16 AoTD items; Patrol HQ and Heavy Batteries take 10 each, the four Farming pictures 19). So a building should
  leave as many pixels alone as it can. Fast Rendering copies the pixels of glTexSubImage2D at once, so one upload buffer is shared.
- Reading all sheets makes the start of the game about 2.5 s longer (51 pictures).
- Real smoke is `puffs()` in `tools/buildings.py` (Spaceport, Megaport, Mining): hand it the puffs, the engine height and the flame.
