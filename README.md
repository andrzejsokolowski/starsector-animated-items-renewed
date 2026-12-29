# Animated Items - Renewed

A Starsector mod. Item icons move, in cargo and in colonies: so far all 14 colony items of the base game, the AI
cores, ores, metals and luxury goods.

| Item | What moves |
| --- | --- |
| Corrupted Nanoforge | A red stream that stutters and cuts out |
| Pristine Nanoforge | A steady stream through the circuits, status lights |
| Synchrotron Core | Pulses around the ports, spinning core |
| Orbital Fusion Lamp | Plasma light over the lamp |
| Hypershunt Tap | Energy running out of the core along the machine |
| Autonomous Mantle Bore | The drill heads turn |
| Catalytic Core | Melt, lamps and a running display |
| Soil Nanites | Specks drifting in the tank |
| Biofactory Embryo | A heartbeat, bubbles |
| Fullerene Spool | The thread winds |
| Plasma Dynamo | Current running round the coils, turning rotor |
| Cryoarithmetic Engine | Spinning fans, frost, cold mist |
| Combat Drone Replicator | Welding flashes and sparks |
| Dealmaker Holosuite | The two figures talk, scan lines cross the picture |
| Alpha Core | Signals run along the circuits, down the cable and out to the fibers |
| Gamma Core | Its four lamps light up in turn, signals run along the red wiring and the cable |
| Beta Core | The two green chips pulse, signals run along the wiring and the cable |
| Omega Core | Its rings pulse in turn, light drifts through the crystal, the spines stir |
| Transplutonic ore, metals, transplutonics, luxury goods | A passing light glints on them |
| Ore | A passing light catches the stones and the metal in them |

If another mod has replaced an icon, that icon stays as the other mod made it.

With LunaLib, the setting "Only animate on hover" (off by default) keeps icons still until the mouse is on the item, or
on the building it is installed in.

Needs Starsector 0.98.5a. LunaLib is optional. Can be added to or removed from a running campaign.

## Building

Python with numpy and Pillow paints the frames from the game's own icons, then packs them:

    python tools/animate.py
    python tools/fullerene_spool.py
    python tools/pristine_nanoforge.py
    python tools/pack.py

`./gradlew releaseZip` builds against the game set in `gradle.properties` (`starsectorPath`), runs the checks and
writes `AnimatedItems.zip`.

## License

The code is CC0 1.0 Universal, see `LICENSE`. The frames are painted over Starsector's own icons, which belong to
Fractal Softworks.
