# the cabinet

54 x 73 x 123 mm, red and blue, eight parts that plug together. no supports, no glue. **never printed yet**: it is checked in the model only.

## print it

two files, one per colour, so there are no colour changes and no purging. both are laid out for **by object** printing (64 mm between parts, the one tall part last).

1. load red. open `arcade_plate_1_red.3mf`: body, board tray, button cap, marquee bug.
2. load blue. open `arcade_plate_2_blue.3mf`: side, control deck, screen panel, marquee.
3. check the slicer says: by object, 0.28 mm layers, 2 walls, 5% infill, supports off. it's set in the files.

every part is also here as its own STL, already in print orientation, colour in the filename.

## put it together

1. wire everything and test it loose, before any of it goes in.
2. esp32 onto the tray **upside down** (pins up), usb end to the back. slide the tray in along the floor, from the open side.
3. buzzer into the two rails up inside the body, by the vents.
4. red button cap goes up through its hole *from underneath*, first. then the joystick board and the button board slide into their rails under the deck.
5. oled into the holder behind the screen panel.
6. slide the screen panel, the deck and the marquee into their slots from the open side.
7. bug presses into the marquee.
8. press the blue side on.

## v2 parts (after the first real build)

the v1 files above stay as they were. these two are new, made by `source/v2_parts.py`, each as an STL and as a `.3mf` with its print settings in:

| file | what | why |
|---|---|---|
| `arcade_deck_v2_blue` | the control deck, plus a spine down the middle and a leg to the floor | pressing the button and the stick flexed the v1 deck. the spine joins the stick's and the button's inner rails, and the leg takes the push straight to the cabinet floor. it stands in front of the esp32 tray, between the stick and the button, so the wires off the back of both boards have the space they had before. everything that meets the v1 body (both slot ends, the face, the width) is v1's, unchanged |
| `arcade_stick_v1_red` | stick cap: a 3.2 mm bore, 7 mm deep, with a slit so it springs onto the stick's 3 mm metal pin, a long thin stem, a 14 mm bat-top knob | the stock black cap is too broad for the deck hole |

least filament, no supports: 0.28 mm layers, 2 walls, 3 top and 3 bottom layers, 10% gyroid infill, no brim, no skirt. the deck prints face down, leg up, like v1. the cap stands upright, bore on the bed. about 7 g for the deck and 1 g for the cap.

the deck v2 slides in from the open side like v1. its foot slides along the floor just in front of the tray and stops 0.2 mm above it, so the deck still seats in its slots. if it rocks when you press, a strip of tape under the foot. if it won't seat, sand the foot. if the cap is loose or won't go on, `python desk-arcade/case/source/v2_parts.py --bore 3.1` (or 3.3) remakes it.

## deck v3 (four legs)

v1 and v2 stay as they were. `arcade_deck_v3_blue` (STL and `.3mf` with its settings in) is made by `source/v3_deck.py`.

it is the v1 deck with a braced frame under it, so presses on either side go straight to the floor:

- three front legs, one under the stick, one between the stick and the button, one under the button. they stand on the floor strip in front of the esp32 tray
- a post under the button side, standing on the tray's base plate beside the esp32, joined to the front leg by a beam under the button
- a ridge along the floor tying the three front feet together

the board, its wires and the stick's and button's wires keep the space they had. everything that meets the v1 body (both slot ends, the face, the width) is v1's, unchanged. every foot stops 0.1 mm above what it stands on, so the deck still seats in its slots. if one drags on the way in, sand it. if it rocks, a strip of tape under it.

prints face down, legs up, no supports: 0.28 mm layers, 3 walls, 3 top and 3 bottom layers, 15% gyroid infill, no brim, no skirt. about 15 g.

## deck v4 (deep ribs to the back)

v1, v2 and v3 stay as they were. `arcade_deck_v4_blue` (STL and `.3mf`) is made by `source/v4_deck.py`: v3 plus

- the stick's outer rail, the middle spine and the button's outer rail run as deep ribs from the front legs to the back slot ledge, down to 1.5 mm above the esp32 and its wires, so a press anywhere goes into a rib and on to a leg or the ledge
- a second post on the tray plate under the back of the button side, with a rail along the plate joining both posts
- a ridge across under both boards tying the three front legs together

the strength is in the shape, so it prints at the original v1 settings: 0.28 mm layers, 2 walls, 5% infill, no supports, face down. about 12 g. feet stop 0.1 mm above the floor and the tray; sand one if it drags.

## stick cap v2 (flat slot)

the stick's metal pin is a thin flat post, not round. `arcade_stick_v2_red` (STL and `.3mf`), made by `source/cap_v2.py`, has a tapered flat slot: 4.4 x 2.4 mm at the mouth, 2.6 x 0.9 mm at 7 mm deep, with a slit so the sides spring. push it on until it wedges; any flat pin about 1.0 to 2.3 mm thick and 2.7 to 4.3 mm wide fits. same long stem and 14 mm knob as cap v1. stands upright, slot on the bed: 0.28 mm, 2 walls, 5% infill, no supports. about 1 g. if you measure the pin, change `MOUTH` and `INNER` in `cap_v2.py` for an exact fit.

## stick cap v3 (fit ladder)
Cap v2's slot came out far too big. v3 has a straight slot sized from the original black cap, measured from a photo on a cutting mat: about 1.5 x 2.7 mm. `arcade_stick_v3_red.3mf` prints three caps on one plate, so one print finds the fit:
- one notch on the knob's rim: 1.5 x 2.7 mm (tight, same as the original)
- two notches: 1.7 x 2.9 mm (best guess for a printed hole)
- three notches: 1.9 x 3.1 mm (loose)

Push each onto the pin and keep the snuggest one that goes all the way on. Single sizes: `arcade_stick_v3_red_size1/2/3.stl`. Print upright, slot on the bed: 0.28 mm, 2 walls, 5% infill, no supports. About 1 g each. Source: `source/cap_v3.py`.

## stick cap v4 (short, broad knob)
Cap v3's size 1 slot (1.5 x 2.7 mm, same as the original cap) on one cap, with no ladder. The stem is 8 mm instead of 16, so the cap stands 28.4 mm tall instead of 33.9, and the knob is 18 mm across instead of 14. The sleeve has no slit, so it is a plain snug press fit. It still clears the deck hole and the cabinet at full tilt. `arcade_stick_v4_red` (STL and `.3mf`), made by `source/cap_v4.py`. Print upright, slot on the bed: 0.28 mm, 2 walls, 5% infill, no supports. About 1.3 g.

## if something doesn't fit

- button always pressed: print `arcade_button_red_shorter.stl`. never clicks: `arcade_button_red_longer.stl`. a few minutes.
- picture cut off in the window: `WIN_UP` in `source/cabinet.py`.
- stick rubs or sits low: `JOY_DROP`, `JOY_HOLE`, `JOY_V`.

every bought-part dimension at the top of `source/cabinet.py` is tagged `[DS]` (spec sheet, source listed) or `[EST]` (i estimated it). change a number, run it, it re-checks for collisions and rewrites `source/out/`.

```bash
pip install numpy trimesh manifold3d
```

```bash
python desk-arcade/case/source/cabinet.py
```
