# Plan of action

Updated 2027-01-01. ✓ done, ▶ under way, ○ to do.

## The goal

One mod that holds every ship: the Flagship now, more later. The Flagship is to a Super Destroyer what the Executor is to an Imperial Star Destroyer.

- **The new ship replaces the Super Destroyer completely.** The end goal is that nothing of the old ship is left: not under the new one, not on the map, not from outside.
- **More ships later**, without new code for each. What the game or HellForge can't do goes into [Shipyard](https://github.com/TG-HD2-MODS/HD2-Shipyard-Framework), the framework, where every ship can use it.

## Where it stands

| Part | Done | Not yet |
|---|---|---|
| Ship menu (Shipyard) | Works in the game: menu, swapping, stations, the way back | A mission from the ship and back |
| Flagship inside | Works in the game: 16 finished rooms, 8 hellpod places, 4 working stations, the hangar | Its own large war table seen in the game; a use for the newer rooms |
| Flagship outside | Finished hull model | Showing it in orbit, with the Super Destroyer gone |
| Flagship strikes | Broadside, Siege Shell and Fire Curtain are written | Any run in the game |
| Drill Hall | Works in the game | - |

## The steps

### 1. Prove the ship swap in the game ▶

- ✓ Shipyard Build 3, Drill Hall Build 3 and Flagship Build 8, all three seen working in the game on 2026-12-25
- ✓ Shipyard Build 4 and Flagship Build 9: the Pelican's model asked of the game, Eagle One, the newest hull on the preview and the shop card
- ✓ Shipyard Build 5: the galactic map opened from a new ship no longer goes to the old bridge. Opened three times in the game without errors
- ✓ Shipyard Build 8 and Flagship Build 11, flown on 2027-01-01: a war table of the Flagship's own, 2.4 times as large, with the planet's hologram and the galactic map over it. Written and checked outside the game, not seen in it yet
- ✓ Fly both ships: menu, solid floor, stations, going back
- ○ The three aircraft in the hangar ([the test](in-game-tests.md))
- ○ A mission from the Flagship and back, with its three strikes

**Done when** a mission can be launched from the Flagship and brings you back aboard. Everything else about the ship builds on this. Rooms added by code hold up, so the ship's level doesn't have to be edited.

### 2. Finish the flagship ○

- ○ Find the ship seen in orbit and swap in the flagship's hull
- ✓ Eagle One in the hangar, not seen in the game yet
- ✓ The Spinal Lance and Final Protocol strikes (in Siegeworks, the gear mod, so any ship can call them)
- ○ Set the price and the name
- ✓ The 16 rooms at finished quality, with lit screens, holograms and glass: Flagship Build 10 with Shipyard Build 7, flown at about 115 to 125 frames a second
- ○ Give the newer rooms something to do
- ○ Two-player test: the host's ship, moved stations, late joiners
- ○ Later, much later (TG, 2027-01-02): better orbital strikes. TG does not like the three as they are; the Broadside landed wider than it should

### 3. The end goal: replace the Super Destroyer completely ○

Today a new ship stands 480 m above the old one, which is still there. The way to be rid of it, to be proven one piece at a time:

- ▶ Take what is seen of the old ship out of sight. Shipyard Build 5 does it while the galactic map is open, which is the first proof
- ○ Put the new ship where the old one is, war table on war table, so the galactic map, the launch and every other scene with a fixed camera fit without a workaround
- ○ Get rid of what stops the player on the old ship. It may not follow when the ship is moved
- ○ The new hull in orbit in place of the old one (step 2)
- ○ The game's own hellpods and launch scene in the new bay
- ○ A way back to the Super Destroyer in the ship menu without loading the ship again

### 4. More ships ○

- ○ Several ships in one mod. Shipyard reads one `ship.txt` from each mod today, and a ship's purchase and the last ship flown are kept by the mod's id. It needs a folder and a key for each ship. The Flagship keeps the id `tg.flagship` and its key, so a purchase made now stays
- ○ The second ship

### 5. Release ○

- ○ Co-op test
- ○ First GitHub release, with the to-do list and the credits from the README in its description

## The flagship

- **Size:** 3,600 m long, about 21 times a Super Destroyer by the wikis' 170 m. The real size still has to be measured in the game.
- **Rooms:** bridge, concourse, armory, engineering, barracks, trophy hall, briefing hall, war council, firing range, cryo and medical bay, stratagem workshop, broadcast studio, hellpod bay, hangar and two gun decks. [Map of the decks](pictures/flagship/decks/map.jpg).
- **Hangar:** the Pelican, Eagle One, the Buzzard (needs the [Buzzard Port](https://github.com/TG-HD2-MODS/HD2-Buzzard-Port-Mod) mod) and one free place.
- **Hellpods:** eight places. The game takes four players; more needs a separate mod on everyone's PC.
- **How it is swapped in:** the rooms are added by code above the normal ship, which stays as it is, so no restart should be needed.

| Strike | What it does | Drawback | Status |
|---|---|---|---|
| Flagship Broadside | 3 salvos of 10 heavy shells raking a line | 4-minute cooldown, wide spread | Written |
| Siege Shell | One huge shell | 3-minute cooldown, 40 m shockwave | Written |
| Fire Curtain | A wall of napalm across your throw | Blocks your own path too | Written |
| Spinal Lance | The bow cannon carves a line of blasts | 2 uses, 3-second warm-up | Written, in the Siegeworks gear mod |
| Final Protocol | A drilling missile and every gun aboard on one target | 1 use, 20-second warning | Written, in the Siegeworks gear mod |

## Open decisions

| Decision | Now | Needed by |
|---|---|---|
| The flagship's price | 200 medals and 60 super samples, a placeholder | Step 2, before anyone buys it for real |
| The flagship's name | "SES Super Earth" on the hull, a placeholder | Step 2 |
| Who can use the flagship's strikes | Anyone who bought them, from any ship | Step 2 |

## Known limits and risks

- **Launch and return scenes** are made for the normal ship and may look wrong from the flagship.
- **The ship from outside** may turn out not to be swappable.

## How the work is kept

- Builds are named "Pre-Release Build N", counted separately for each ship and for Shipyard.
- This plan and [the in-game tests](in-game-tests.md) are updated with each build.
- Finished models go in `art/`.
- The heavy weapons, vehicles and stratagems are a mod of their own, Siegeworks. Until 2027-01-01 the ships were in the same repo.

## Replacing the Super Destroyer (asked 2027-01-01, in progress)

The Flagship is to take the Super Destroyer's place, with the war table exactly where the game's table is (middle 0 15.5, floor 19.6, top 20.84), instead of floating above it. Choosing the Super Destroyer leaves everything as the game has it. Fallback while this is built: Shipyard Pre-Release Build 12 with Flagship Pre-Release Build 14.

How (a runtime switch, no patched level):
- The old rooms, crew and lights: moved out of sight with their places kept, and `UpdateUnit` after every move.
- The old collision: switch the physics actors of the old ship's units off, and on again for the Super Destroyer. **Unproven**: HellForge switches actors off on corpses; nobody has shown it on static ship collision. If it fails: a patched `physics` resource (`bridge_collision` 9dfd0e3b5172e41c in archive fc5b6bff0db90aab, as Complex Operations does), which is fixed for the session.
- Kept: the war table, its hologram, the map and its camera. Pods and launch stay vanilla until tested. The outside hull comes last (`se_destroyer_shiphub`, one unit).
- Open: the Flagship's table is 2.4 times the game's, and the map cannot be enlarged. In place it needs a game-size table (new bridge model) or the rooms shrunk while the flat map is open.

Steps:
1. [x] Drill Hall proving build: seen in the game 2027-01-01. The old walls are switched off, the camera stays put at the war table, and the Super Destroyer is normal afterwards. Boarding pulled a walking player back and some crew stayed; both fixed in Shipyard Pre-Release Build 14.
2. [x] The Flagship in place, seen in the game 2027-01-01 (Build 15): it works. Build 16 follows up: brighter high rooms (`lamplight`), a ring whose inner edge slopes down to the map, the old ceiling pieces by the table gone, armory weapons left on their racks.
3. [ ] Hellpods and launch.
4. [ ] The outside hull.

The SHIP TYPE button's new place (clear of CHANGE SHIP NAME) is on Shipyard's main and goes out with step 1.

### Measured on the game's exported models (by Codex, 2027-01-01, not re-measured)
- `se_destroyer_shiphub`: 60 wide, 38.5 high, 226 long; the origin about 102 from the stern and 13.5 over the bottom. In the exported files forward is -Z (+Y before the export swaps axes).
- `se_destroyer_spacebattle`: 96 by 46 by 244, origin about 72 from the stern.
- The hub hull carries left and right turrets (yaw, pitch, barrel), left and right rocket launchers, a voice node and five unnamed bones. The space-battle hull has 15 turrets, two thrusters and hellpod points.
- So a stand-in has to be about this size and probably needs those points. Shipyard's `outside` line (branch claude/project-thread-n4nzt7, not tried) swaps the hub hull only.

### The outside hull (research by Gemini, 2027-01-01, not checked)
- Probably seen in the FTL jump and the hellpod launch: `se_destroyer_spacebattle`, the full outside (about 244 m). `se_destroyer_shiphub` is the lighter hull by the ship area; whether cutscenes show it is unknown. `ship_destroyer` is probably not the outside ship. `se_destroyer/se_destroyer` is not in the installed game.
- Ways: a patched resource (most likely to show in cutscenes, fixed for the session), `SetResourceOverride` (per ship, takes effect when the hull is next loaded, untried), a runtime swap (live, cutscene animation unlikely to follow).
- Checked against our own earlier reading of the game files: `se_destroyer_spacebattle` is the full 244 m outside and `se_destroyer/se_destroyer` is not installed. Which scene shows which model is still unknown.
- The stand-in box cannot be made with a HellForge data spec: a new resource may not take a game resource's name (`ModDataBuilder.cs`). It needs an edit of the game's unit or textures, or a patch file built from the game's bytes, made on the PC. Left until the walls test shows that replacing works.
- Smallest test, after the walls test: a bright box in place of the hull before the ship loads, a log of which models appear; look out of a window, jump, drop.

### The hull at full size round the rooms (ON HOLD since 2027-01-02, TG: wait for the word)

While aboard, put the hull at its own size, so that its command deck's front glass is at the bridge's windows. The whole interior then lies inside the command deck hung under the stern (its slab is about 82 m thick, 216 to 412 wide and 540 long; the rooms span about 98 by 310 m and under 35 m high). This replaces the 226 m copy inside the ship. Done in Flagship Build 20 (art/flagship/source/hull_aboard.py, five units), not seen in the game yet.

- Position: the deck's front is design y -1078 to -1101 in art/flagship/source/exterior.py (after `hang`), the bridge's windows are at the front of layout.json's bridge. Line them up and check with renders from inside the bridge.
- Model: a cut-down copy of flagship/final/2k (1.8 million triangles there; aim at about 200 to 300 thousand and under 30 MB), cut clear of every room as hull_standin.py does.
- Shadows: give it a tiny shadow caster, or the hull may shade the rooms inside it.
- Outside scenes: no conflict. The jump and the pod launch draw the game's own `se_destroyer_spacebattle`, not the unit Shipyard puts up, so the 226 m copy does not show there either. Showing the Flagship in those scenes is still unsolved.
- Only the game can tell: how far it draws (the bow is about 2.8 km ahead of the bridge), the frame rate, and whether a unit this size blocks walking with its default body. Build 17's 226 m copy already tries the last one.

Idea from TG, also on hold: the Flagship is to feel far bigger than the Super Destroyer, so all rooms should fit in the structure hanging under the hull. The model and the interior may be changed for it: drop the inside gun decks and put the hangar at the back of that structure, or move the bridge closer to the hull and add a second level for the hangar and more.

### The Flagship in the jump and launch scenes (researched 2027-01-02, nothing tried)

- The game has a third destroyer of its own for cutscenes: `content/cutscenes/cutscene_destroyer/cutscene_destroyer` (filediver export: 190 nodes, 120 by 53 by 283, with gun levels, ten thrusters, hellpod doors and latches as joints). It is the model of the jump scene (log, Build 23). `se_destroyer_spacebattle` (hellpod_player and hellpod_stratagem points) is the model of the pod launch (log, Build 23).
- Way to try: a copy of our hull for each, with every joint of the game's unit under the same name and rest pose (two of the cutscene unit's joints are known only by hash; a node name with that hash can be found by search, as for the hub hull), and for the cutscene unit HellForge's `animationsFrom`, which gives it the game's own animations. While the Flagship is flown, Shipyard looks the game's unit up as ours (`SetResourceOverride`), set on boarding and cleared on leaving the ship.
- Open: whether the scene spawns its unit anew each time (the override only acts then), and whether the ship's package is still loaded when it does. A jump started from aboard is the case most likely to work, so try it first.
- Work: the two models belong to the Modeling thread; the `ship.txt` line and the override are Shipyard's. Follow the refit, so the copies are made from the final hull.
- Joint lists of both game units, from the filediver exports (2026-12-25), are on the development PC in the `scene-joints` folder beside the Codex jobs, one JSON per unit with name or hash, parent, translation, rotation and scale. Cutscene destroyer: 190 nodes, 139 skin joints, 120.4 x 53.1 x 283.5 m, 76 nodes known only by hash. Space battle destroyer: 70 nodes, 65 skin joints, 95.7 x 45.9 x 244.0 m, all named. No node is scaled in either.
- A ship's `outside` may now be up to 8 units, so a large hull can come in parts (tests pass, not tried in game).
- Launch scene built, not in a build or tried: `scene se_destroyer_spacebattle tg/flagship/scene_launch` (Shipyard `scene` line, `art/flagship/source/scene_hulls.py`; run it after `hull_aboard.py`). The jump scene waits for a model with every joint, since 76 are known only by hash.
- Corrected 2027-01-02 (Build 32's video and log): the jump and the pod launch shot both draw `cutscene_destroyer`; `se_destroyer_spacebattle` spawns in the mission's world. `scene cutscene_destroyer tg/flagship/scene_jump` (`art/flagship/source/scene_jump.py`) has all 139 joints, with names searched for where only the hash is known, and the game's animations through `animationsFrom`. Not yet seen in the game.
