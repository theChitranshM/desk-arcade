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

the v1 files above stay as they were. these three are new, made by `source/v2_parts.py`:

| file | what | why |
|---|---|---|
| `arcade_deck_v2_blue.stl` | the control deck, plus a spine down the middle and a leg to the floor | pressing the button and the stick flexed the v1 deck. the spine joins the stick's and the button's inner rails into one beam, and the leg takes the push straight to the cabinet floor. it stands in front of the esp32 tray, between the stick and the button, so the wires off the back of both boards have the space they had before |
| `arcade_stick_v1_red.stl` | stick cap: a 7 mm deep bore that pushes onto the stick's metal pin, a long thin stem, a 16 mm bat-top knob | the stock black cap is too broad for the deck hole |
| `arcade_stick_bore_test_red.stl` | ten short sleeves, bores 2.6 to 4.4 mm in 0.2 mm steps. the tab marks the 2.6 end, and each sleeve is a little taller than the one before | the pin has not been measured. print this first (a few minutes), find the sleeve that pushes on snug, then `python desk-arcade/case/source/v2_parts.py --bore 3.4` with that sleeve's size makes the cap with that bore |

print them like the v1 parts: 0.28 mm layers, 2 walls, no supports. the deck v2 prints face down, leg up, like v1. give the deck 15% infill and 3 walls, it carries the load now. the cap and the test print stand upright, bore on the bed.

the deck v2 slides in from the open side like v1. its foot slides along the floor just in front of the tray and stops 0.2 mm above it, so the deck still seats in its slots. if it rocks when you press, a strip of tape under the foot. if it won't seat, sand the foot.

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
