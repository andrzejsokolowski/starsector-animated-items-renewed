# Animated Items - Renewed

A Starsector mod. Item icons move, in cargo and in colonies: so far all 14 colony items of the base game, the AI
cores, survey data, supplies, fuel and transplutonics.

| Item | What moves |
| --- | --- |
| Corrupted Nanoforge | A red stream that stutters and cuts out |
| Pristine Nanoforge | A steady stream through the circuits, status lights |
| Synchrotron Core | Pulses around the ports, spinning core |
| Orbital Fusion Lamp | Plasma light over the lamp |
| Hypershunt Tap | Energy running out of the core along the machine |
| Autonomous Mantle Bore | The cutter head turns |
| Catalytic Core | Melt, lamps and a running display |
| Soil Nanites | Specks drifting in the tank |
| Biofactory Embryo | A heartbeat, bubbles |
| Fullerene Spool | The thread winds |
| Plasma Dynamo | Lightning jumps from the hoop into the center |
| Cryoarithmetic Engine | Frost grows and thaws, cold mist sinks |
| Combat Drone Replicator | Welding flashes and sparks |
| Dealmaker Holosuite | The two figures talk, scan lines cross the picture |
| Alpha Core | Signals run along the circuits, down the cable and out to the fibers |
| Gamma Core | Its four lamps light up in turn, signals run along the red wiring and the cable |
| Beta Core | The two green chips pulse, signals run along the wiring and the cable |
| Omega Core | Its rings pulse in turn, light drifts through the crystal, the spines stir |
| Transplutonics | A bright line travels around the cylinders, then rests |
| Class I Survey Data | A weak signal: static, torn lines, short dropouts |
| Class II Survey Data | A scan bar goes down the screen and lights up the grid |
| Class III Survey Data | A radar beam goes around the planet, echoes light up |
| Class IV Survey Data | The planet turns |
| Class V Survey Data | The moon orbits the planet, survey points call in |
| Supplies | Tray lights, a running readout, a lock that slides open and shut |
| Fuel | Fuel sways and bubbles in its window, a charge climbs to the cap |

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
