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
  `build/frames`; `tools/pack.py [ids]` packs them into small files in `graphics/animated_items_renewed`: the game's own icon,
  a mask of the changing pixels, and only those pixels (`tools/sheet.py`, the same file as in Colony Sprites Animated).
- `AnimatedIcon` loads the files as textures, copies their pixels back (mods may not read files), then unloads them. Each icon is read when it
  first shows, one piece a screen frame, taken together every sixth frame: Fast Rendering refuses reads once 30 of 60 frames wait for the graphics
  card, all mods together (ExcessiveSynchronizationException). The reasons are in the `AGENTS.md` of Colony Sprites Animated. `Hover.look()` stops after 0.3 ms a frame
  (1.3.1, was 1 ms) and skips parts of a list more than 300 outside its visible part (`Look.farFrom`).
- `IconPlayer`, a transient campaign UI listener (runs in every dialog, the Codex and while paused), puts the next
  frame into the game's icon texture with glTexSubImage2D. Everything that draws the icon moves with it. The first 14 cost
  about 0.07 ms a step.
- LunaLib tabs Items and AoTD Items: one switch per id, `aci_item_<id>`, on by default. The build checks that
  every animation has its switch in `LunaSettings.csv`.
- Only the icons on the screen get new frames: `Hover.look()` searches the screen parts 6 times a second (once a second with no window open, `nothingOpen`), also
  the plugins of mods' own panels for fields that hold a picture (Building Menu Overhaul, AoTD, Ashlib). Writing all of them all the time halved the FPS (1.2.0,
  2026-12-30). A new kind of screen: paint every icon that is not found bright pink in a test game; pink on the screen means the search misses it.
- VRAM Optimizer (BC7 textures): writes into compressed textures are refused or slow (4 FPS), so `makeWritable` turns the few icons back into plain pixels, once
  read and again when a campaign opens. The sheets are named `.d.png`, which it skips (since its 1.0.50): compressed frames would be damaged.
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
- Colony building pictures are a mod of their own since 2026-12-29: `Colony Sprites Animated`, one folder up. The two share no code at run time:
  a fix in `AnimatedIcon`, `Hover` or `Settings` probably belongs in both.
- Memory: only pixels that ever change are kept. Fast Rendering copies the pixels of glTexSubImage2D at once, so one upload buffer is shared.
