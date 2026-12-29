# Animated Items - Renewed

A Starsector mod. The item icons and some colony buildings of the base game really move, frame by frame, in cargo, in markets, in colonies and
in the Codex: all 14 colony items, the 4 AI cores, 10 special items and 9 trade goods.

![All 37 moving icons](preview/all-icons.webp)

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
| Supplies | One lamp on the front blinks |
| Fuel | The two buttons on the front light up in turn |
| Planetkiller | The red nose slowly glows and dims |
| Janus Device | Text scrolls up its small screen |
| Wormhole Anchor | The ball in the middle pulses, the three small eyes answer |
| Wormhole Scanner | A charge builds up, then a spark runs out between the blades |
| Fragment Fabricator | The light in its mouth flickers |
| Threat Processing Unit | Green light runs along the lines into the ring, lamps blink |
| Shrouded Substrate | The orb rotates |
| Shrouded Thunderhead | Lightning strikes in changing shapes and lights up the cloud |
| Shrouded Mantle | The black tendrils sway |
| Shrouded Lens | The two sparks twinkle in turn, the swirl drifts around them |
| Heavy Machinery | The drill bit moves down and up a little |
| Organics | The green lamp on each cylinder slowly fades out and back at its own pace |
| Harvested Organs | The organ wobbles and beats in its jar |
| Recreational Drugs | Light blobs rise and sink like in a lava lamp |
| Heavy Armaments | Both barrels fire |
| Lobster | The two taped claws clack together |

| Colony building | What moves |
| --- | --- |
| Refining | Molten metal bubbles in the furnaces and flows along the gutters |
| Aquaculture | The kelp sways, bubbles rise |
| Light Industry | Smoke drifts from the chimneys, in all six versions of the picture |
| High Command | The globe turns |

If another mod has replaced an icon, that icon stays as the other mod made it.

With LunaLib, the tabs "Items" and "Buildings" switch every animation on or off on its own, and the setting "Only animate on hover" (off by default) keeps icons still until the mouse is on the item, or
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
