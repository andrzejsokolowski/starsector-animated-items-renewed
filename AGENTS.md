# Animated Colony Items - Renewed

These instructions apply to this repository, including when it is opened without the parent mod workspace.
The workspace `AGENTS.md` one folder up still governs releases, packaging, Git identity and communication.

## Venolio

Tasks, history and test lists: the **Animated Colony Items - Renewed board** in the author's Venolio app (space
Local files, page Starsector mods), database `3d95ac39-b876-4fac-a143-4e328cc01508`, prefix ACI. Videos for grading:
database `aef2d620-1e01-4426-8f85-4bea10c0eb1a`, one record per item. The Venolio tools (`mcp__venolio__*`) are
deferred: load them with ToolSearch first.

## Art rule (author, 2026-12-28)

Move what the icon already shows. Add no new objects: a printed starship and assembling cubes were both rejected on
the Pristine Nanoforge. Fullerene Spool and Pristine Nanoforge are approved: do not change their frames.

## How it works

- `tools/*.py` paint 72 or 96 frames of 80x80 per item over the game's icon (24 frames a second, seamless loops) into
  `build/frames`; `tools/pack.py` packs them as 800x800 sheets in `graphics/animated_colony_items`. The last cell of a
  sheet is the game's own icon.
- `AnimatedIcon` loads each sheet as a texture, copies its pixels back (mods may not read files), then unloads it:
  about half a second at the first campaign start of a session, 34 MB of memory.
- `IconPlayer`, a transient script that also runs while paused, puts the next frame into the game's icon texture with
  glTexSubImage2D. Everything that draws the icon moves with it. All 14 cost about 0.07 ms a step.
- An icon another mod replaced (other path, size or picture) is left alone.
- An item added here needs its row in `AnimatedIcon.ITEMS`, its row in `tools/pack.py` and its sheet. The build checks
  that rows and sheets agree.
- Under Fast Rendering, reading pixels back works for these few reads at the start. Never do it every frame.
