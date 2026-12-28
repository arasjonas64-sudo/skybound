# Skybound

Pick an aircraft, pick the time and the weather (or leave them random), and fly. Every minute in the air earns money, a good landing
earns more, and money buys better aircraft. 37 aircraft and 18 cities with
their real airports: Vilnius (where you start), London, New York, Paris, Barcelona, Nice, Rome, Zurich, Amsterdam, Copenhagen,
Riga, Dubai, Los Angeles, San Francisco, Tokyo, Sydney, Singapore and St. Maarten.
You can fly around one of them or from any city to any other.

## Missions

Choose Mission in the menu and press Play. It starts as a normal flight from one city to another, and somewhere on the way something happens. What it is is random, and no two are alike: a warzone, a secret flight at night, an air race, a plane thief, a volcano, giant waves, a hidden meadow between high mountains, a dark airport, somebody who storms into the cockpit, and many more. The same one does not come back before you have seen the others. If a mission needs a certain plane, it is lent to you. Finishing one pays far more than normal flying, and the hard ones pay most.

## Playing with friends

Press Play with friends, make a party and send the link or the 6 letter code to your friends (up to 8 players). Then choose:

- Fly together: everybody starts on the same runway with their own plane, and you see each other in the sky and on the map.
- Fight: everybody gets a fighter jet for free. Space shoots, Enter fires a missile when the circle is red, X escapes from a missile. The first with 5 points wins.

No account and no server is needed. The computers connect to each other directly, so only play with people you know. Some school or work networks block this kind of connection.

## Controls (all can be changed in Settings)

Ten of the aircraft can wear the paint of different airlines: choose one when you buy, change it later for free.

W / S nose down / up, A / D turn, Shift more power, F less power (Ctrl in the Windows program), B or Space brake (wheels on the ground, air brake in flight). The arrow keys also steer.
Z autopilot, L show me the way to land, C camera, M map, K skip ahead, T ask the tower (extra money), X flip and N smoke (stunt planes and fighters), H hide the display, P or Esc pause.
Hold the mouse button to look around. A gamepad works too. Flaps, wheels and lights work by themselves.

## For developers

- `node server.js 8123` runs the game in a browser. `node tools/build_desktop.mjs <electron folder> <out>` builds the desktop program.
- Aircraft: js/aircraft/specs.js and a model folder in assets/aircraft (tools/build_aircraft.py)
- Airports: js/core/geo.js, js/nav/runways.js, tools/geo.py. Data: tools/fetch_region.py, build_airport.py, build_terrain.py, build_near.py
- After changing assets run: node tools/manifest.js
- Tests: `node --import ./test/hook.mjs test/fly.mjs b738` flies a whole circuit (DEP=EGLL for another airport), `node test/buttons.js menu|flight|end <out>` clicks every button.

Sources and licences: CREDITS.md.
