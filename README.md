# Fleetworks

Ships for Helldivers 2, on HellForge. Each one takes the place of the inside of your Super Destroyer: you pick it, and buy it, from a menu in Ship Management. The first is the Flagship. More will follow.

**It requires [Shipyard](https://github.com/TG-HD2-MODS/HD2-Shipyard-Framework)**, the framework that swaps the ship. For HellForge 0.6.0-nightly.20261221 (SDK 23, game build 25480438). In co-op everyone needs the same mods.

**Status:** early work in progress, no release yet. The menu, the swap and the Flagship's sixteen rooms work in the game. The ship's outside is not swapped yet.

**The plan: [docs/plan.md](docs/plan.md).** It has what is done, what comes next and what is still open.

![The flagship from the bow](docs/pictures/flagship/1-bow.jpg)

| | | |
|---|---|---|
| ![The bridge](docs/pictures/flagship/decks/bridge.jpg) | ![The hangar](docs/pictures/flagship/decks/hangar.jpg) | ![The hellpod bay](docs/pictures/flagship/decks/hellpod-bay.jpg) |

## The ships

| Ship | What it is | Status |
|---|---|---|
| [Flagship](ships/flagship/README.md) | A 3,600 m flagship: sixteen rooms, eight hellpod places, a hangar and three orbital strikes | Pre-Release Build 11. Build 10 works in the game |
| [Drill Hall](ships/drill-hall/README.md) | A small free ship for testing, and the example to copy for new ships. A mod of its own | Pre-Release Build 3, works in the game |

Up to Build 11 the Flagship is called Flagship in HellForge's list of mods. From its next build on it is called Fleetworks there. It is the same mod, so what you bought stays yours.

## What is where

| Folder | |
|---|---|
| `ships/` | the ships. They need no code; [MAKING-A-SHIP.md](https://github.com/TG-HD2-MODS/HD2-Shipyard-Framework/blob/main/MAKING-A-SHIP.md) explains how to add one |
| `art/` | the models of the flagship's outside, and the Blender scripts for it and its rooms |
| `docs/` | [the plan](docs/plan.md), [the tests to do in game](docs/in-game-tests.md), [the look](docs/style.md) and pictures |
| `tests/` | `run.sh <HellForge source folder> <Shipyard clone>` runs every check outside the game |

The heavy weapons, vehicles and stratagems that go with the Flagship are a mod of their own, [Siegeworks](https://github.com/TG-HD2-MODS/HD2-Siegeworks-Mod).

## Credits

- Made by TG.
- Shipyard is built on the [Developer Section](https://github.com/riggs11/deck-crew-developer-section) by **Riggs**, its original author, and the **Deck Crew Modding Team**: standing on solid floors and walls, the teleport, moving the ship's stations, and places that open menus. This is a modified version of those parts, not the original. See [LICENSE](https://github.com/TG-HD2-MODS/HD2-Shipyard-Framework/blob/main/LICENSE) and [NOTICE](https://github.com/TG-HD2-MODS/HD2-Shipyard-Framework/blob/main/NOTICE).
- Runs on HellForge.
