# Tests to do in the game

## Waiting for a test: Shipyard Pre-Release Build 33, Flagship Pre-Release Build 28

1. Switch to the Flagship from Ship Management and from F4: no pointer should stay once the ship is there.
2. With F4, Options, LAUNCH SHOT SHIP on: an FTL jump and a pod launch should both show the Flagship. Watch for a crash at either.
3. Come back from a mission and walk the concourse: no floating head or tool.
4. Look along the walls at every doorway, most of all between the launch bay and the hangar: no slits with space behind.

## 2027-01-02, Shipyard Build 32, Flagship Build 27

Right: no invisible walls on the Super Destroyer after swapping back, no gray sheets, the bridge consoles can be walked between, the light is good. Wrong: the pointer stays for a moment after a ship swap; LAUNCH SHOT SHIP changed nothing (the jump and the pod launch shots both draw `cutscene_destroyer`, not `se_destroyer_spacebattle`, which spawns in the mission's world); a crew member's head and welding tool floating in the concourse after a mission; open slits between rooms.

## 2027-01-02, Shipyard Build 30, Flagship Build 25

Right: the hall's light, eight Eagles, four Buzzards on their legs, both swaps without a crash, the SHIPS menu. Wrong: a gray sheet across the launch bay stairs and the hangar door (the outside hull ran through the rooms); invisible walls on the Super Destroyer after swapping back; no way between two bridge consoles; the window light glared and the bridge was black behind it; the hangar floor and the craft nearly black; the launch bay and trophy hall dim.

## 2027-01-02, Shipyard Build 29, Flagship Build 24

The lamp strength test in the long hall works: "I like medium lighting", wanted in every room but the bridge and hangar, the hangar brighter, the bridge lit from its front windows.

## 2027-01-02, Shipyard Build 28, Flagship Build 23

Right: no crash; the hanging Eagles and the Buzzards' legs; a pod launch; the screen black until the player is aboard again. Wrong: "the light is terrible" (the fill light: flat, and it does not light characters or craft); the cursor stays on screen after swapping ships. Wanted: many more hanging Eagles, two more Buzzards.

## 2027-01-02, Shipyard Build 27, Flagship Build 23

Crashed while the ship loaded: the launch camera logging asked the game about a unit it could not handle. Fixed in Shipyard Build 28.

## 2027-01-02, Shipyard Build 25, Flagship Build 22

Second flight: all three strikes fire; the Broadside landed wider than it should have; back from a mission the player stood about 4 s on the Super Destroyer.

Right: the hellpods are there and a launch from one goes through to the mission. Wrong: "light is still bad" (the log shows all 236 lamps up, the rooms near black all the same); the launch "looked really weird", seen from where the old ship's windows are.

## 2027-01-02, Shipyard Build 23, Flagship Build 21

Right: the third gun hangs on the right panel again; the bridge's light is good. Wrong: "the lighting outside of the bridge was pretty bad", the hellpod bay practically black; the hellpods are only models, so no launch from the Flagship. The log's `scene:` lines: the jump spawns `cutscene_destroyer`, the pod launch `se_destroyer_spacebattle`.

- From aboard, an FTL jump and a pod launch. Nothing changes on screen yet: the log's `scene:` lines say which of the game's ship models each scene spawns.
- After going back, all the armory's guns hang, the right panel's lowest one too.
- The hangar's floor and parked craft are lit, and the bridge and rooms are brighter again.

## 2027-01-02, Shipyard Build 21, Flagship Build 20

Right: the guns hang and stay up after going back; no stray boxes; the full-size hull outside; the doubled hangar ("the hangar size was fine"); smooth (the log: 110 to 117 frames a second). Wrong: one gun gone from the right panel (it was not on the list and fell); the hangar dark beside the middle strip (the build had lost `lamplight` from ship.txt); hull plates with a stepped edge in view at the hangar's mouth.

## 2027-01-02, Shipyard Build 20, Flagship Build 19

Right: the stray boxes are gone. Wrong: armory guns still fall. The log's `armory:` lines: nothing moved while the old ship was away; they moved 0.6 s after it came back, a tenth of a second after being made solid.

## 2027-01-02, Shipyard Build 19, Flagship Build 19

Wrong: armory guns still fall after going back, as far as in Build 18 though no longer moved; things the game keeps hidden (a green speaker box, a white block) showed at the armory, because the mod showed everything on that wall again.

## 2027-01-01, Shipyard Build 18, Flagship Build 18

Seen in the game: SHIP TYPE on the Destroyer tab only; the bridge's light is good. Wrong: armory guns still fall after going back. The log's `armory:` lines showed why: guns whose names were not known were still moved with the old ship, and dropped 0.6 to 1.1 m.

## 2027-01-01, Shipyard Build 17, Flagship Build 17

Seen in the game: switching both ways, the war table, the ring, and the Flagship's hull outside the windows; no leftovers of the old ship noticed (not every room walked). Wrong: armory weapons still fall after going back; SHIP TYPE shows on the other tabs too; bridge very dark away from the lamps; the hull outside sits badly and the underside needs rework so the scale is right.

## 2027-01-01, Shipyard Build 16, Flagship Build 16

Seen in the game: switching both ways, walking, the war table, an FTL jump from aboard, the ring sloping into the map. Wrong: the old ship's window shutters, ceiling shell and cylinders still on the bridge; armory weapons fell off their racks after going back; rooms still too dark.

## 2027-01-01, Shipyard Build 15, Flagship Build 15

Seen in the game: boarding, the war table and map, an FTL jump from aboard, the officer clear of the ring, and back to a normal Super Destroyer all work. Wrong: bridge and concourse dark; dark cylinders of the old ship under the ceiling; the map sunk too deep in the ring; armory weapons fell off their racks after going back; the jump's cutscene shows the Super Destroyer.

## The ship: what has been seen in the game

**2026-12-25, Shipyard Build 3, Drill Hall Build 3, Flagship Build 8.** The player's words: "all 3 work really well". The logs of that run show:

- The SHIPS tab opened over Ship Management and opened the ship menu. F4 opened it too.
- Drill Hall: its room, 10 solid boxes and 9 lamps up in 0.1 seconds, and all nine stations moved aboard. Three menus opened there, the armory's among them.
- Flagship: 16 rooms, 372 solid boxes and 240 lamps up in 0.6 seconds, flown twice, once straight from the Drill Hall.
- Going back put all nine stations back and took all 628 units away. No errors and no crash.
- The Pelican was missing: HellForge would not load the package its model is in. Shipyard Build 4 asks the game for it instead.
- The galactic map, opened from a new ship, took the camera down to the map on the old bridge. Shipyard Build 5 brings the new ship down around the map while it is open and takes the old one out of sight.
- The Buzzard was missing because the Buzzard Port mod was not switched on.

**2026-12-25, Shipyard Build 6, Flagship Build 10.** The game crashed five seconds after the player was aboard. The cause was Shipyard's list of the units in the ship's world (`survey:`): some of the game's units have no place, and asking one for it crashed the game. Fixed in Build 7. Up to there the log shows all 16 rooms, 509 solid boxes, 16 glows and 240 lamps up in about a second, the stations moved, and the Pelican, Eagle One and the Buzzard in the hangar.

**2026-12-25, Shipyard Build 7, Flagship Build 10.** Eight minutes, closed normally, no crash. The log shows:

- All 16 rooms with 16 glows and 240 lamps up twice, and the three aircraft in the hangar.
- About 115 to 125 frames a second aboard, worked out from HellForge's own once-a-frame counts. Short stutters would not show in that.
- The galactic map opened and closed three times from the Flagship, 1,513 units of the old ship sunk and put back each time. An operation was chosen there. No mission was launched.
- The list of units came out: 5,337 of 476 kinds. The hull is `content/env_ship/hangar/se_destroyer_shiphub` (E16FE7E3D573D361) at 0 0 20, one of it, with `shiphub_collision` at 7.5 -4 14 and its support cannons as units of their own. Crew, weapons, stratagem props and parked vehicles were not among the units that were sunk.
- Bug: from the hellpods below, "Go back up" failed five times in 7.5 seconds, and the ship was put away. Picking it again worked. The log does not say why. Three of the five tries fell while Shipyard's menu was open. Build 8 does not try while a menu is open, tries for longer and logs where the player is.
- The player asked for a larger war table of the Flagship's own, in the place of the made-up one on the bridge. Shipyard Build 8 and Flagship Build 11.

**2027-01-01, Shipyard Build 8, Flagship Build 11.** Seven minutes aboard, no crash. The log shows:

- The large war table with the planet's hologram over it, and the galactic map opened and closed four times. About 1,836 units of the old ship, crew and vehicles among them, went out of sight each time.
- The game's camera left the player after 0.06 s and was at the map after 0.86 s.
- 86 to 122 frames a second, the longest frame 23 ms.
- The Pelican, Eagle One and the Buzzard came up in the hangar.
- On the way back 8 of 9 stations were put back; the log doesn't name the ninth.
- Not tried: a mission, the strikes, the hellpod places.

Shipyard Build 9 has its solid floors, its teleport, the moving of stations and the places to stand on written anew. It should play the same, so the first thing to look for is a difference.

## The ship: next test, about ten minutes

Seen 2027-01-01 with Shipyard 10 and Flagship 12: TG liked the table; F4 drew no menu (HellForge's overlay drew nothing that run, cause unknown), the camera dipped below the ship on leaving the table, and the table's top stayed blank. Shipyard 11 and Flagship 13 give the top its picture back (hidden only for the flat map) and log the camera's way out (`camera:` lines): open the map, look at the planet and the flat map, leave, and check F4.

**Replacing the Super Destroyer: Shipyard Build 13 and Drill Hall Build 4**, not seen in the game yet. Choose Drill Hall with SHIP TYPE. Do not start a mission from it yet.

- Walk the hall away from the table: are your feet on the floor, or do you float about half a metre? Anything invisible in the way?
- Is anything of the old bridge visible, crew and lights included?
- Does the map open and close without a jump?
- Choose the Super Destroyer again: floor, walls, crew and terminals as always? Twice.

New in Shipyard Build 12 and Flagship Build 14, not seen in the game yet:

- Leaving the war table and opening it: does the camera stay above the floor, with no look at empty space?
- The table when the map is closed: does it show the game's own galaxy map? The flat map: are the blue rings gone?
- Ship Management: SHIP TYPE sits between the ship's name and CHANGE SHIP NAME, and only on the Destroyer tab. It follows Q, E and clicks on the tabs, so say if it hides or shows on the wrong one. The menu shows the Super Destroyer with the game's long hologram.
- Not fixed yet: the flat map reaches past the table's rim, and the table cuts off the bottom of the planet.

New in Shipyard Build 10 and Flagship Build 12, made after the test of 2027-01-01 and not seen in the game yet:

- Walk the whole ship: can anything you do not see still stop you, and can you walk through anything you do see?
- The galactic map: is the war table's blue and white top gone, and does the map lie level with the table?
- The planet view: is any wall in the way, and does closing the map look smooth?
- Ship Management's own terminal: does it still open, with only one screen moved aboard?

With Shipyard Build 10, Flagship Build 12 and Buzzard Port switched on.

0. Walk about: floors, walls, ramps and steps hold, nothing invisible is in the way, and the terminals, armory and officers came along.
1. The large war table on the bridge. Is the planet's hologram over it, large, and is the game's small table gone? Can you use it from every side? Open the map, look around, zoom out, pick a planet, close it. Does the map fit the table, does the camera glide there and back smoothly, is anything of the old bridge left in view, and is the light in the room the same? Once more on the Drill Hall, which has the game's own table. The log has `table:`, `map:` and `map survey:` lines with the camera's place and timing.
2. Walk to the hangar. Are the Pelican, Eagle One and the Buzzard there, the right way up, on the floor and inside their 29 by 29 m places? The log names each one.
3. Stand on a hellpod's place, go down, launch a mission, come back. Are you brought aboard again?
4. On that mission, call the three orbital strikes: look, damage, spread.
5. Look through the glass strips in the floor of the hellpod bay and the bridge. Can you see through them, and is a planet visible under the rooms? If they look solid, the tiles go back in.
6. Is the Flagship still owned after the game has been closed and started again?
7. Walk through all 16 finished rooms. Are the screens lit, the glass see-through and the holograms there? Is anything in the way that you cannot see, or can you walk through something you do see? Does the frame rate hold, the hangar and the gun decks above all? The rooms are 2.6 million triangles and about 372 MB on the graphics card. The log counts the glows that came up, 16 of 16.
8. Later: switch hellpods to moved aboard and launch once more. The launch scene is the part most likely to look wrong.

The log also has a `frame rate:` line for every 15 seconds aboard, with where the player was.

## Checks to make from the logs of that test

- The purchase ids in the profile are 1401366435 (the 200 medals) and 1516339137 (the 60 super samples).
- A profile with everything unlocked owns the ship.
- The strikes' codes don't clash with a stratagem of the game (chosen from memory).

## Needs the game's files

- **The ship from outside.** The hull model is finished. The unit it has to take the place of is `content/env_ship/hangar/se_destroyer_shiphub` (E16FE7E3D573D361), found in the game on 2026-12-25. The `outside` word in ship.txt is read but does nothing yet.
- Reading the game's ship level (the hall test's other route), only if the rooms by code don't hold up.

## Needs a second player

- The host's ship is shown to a friend, also one who hasn't bought it and one who joins late.
- Stations and hellpods moved by the host are seen in the same place by the friend.

## Needs a decision or a mod by others

- Eight players: the flagship has eight places. Working pods five to eight need Complex Operations, and more than four players need the 8 Player Mod on everyone's PC. Neither has been tried with Shipyard.

