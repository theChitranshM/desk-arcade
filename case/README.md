# the cabinet

54 x 73 x 123 mm, red and blue, eight parts that plug together. no supports, no glue. **never printed yet**: it is checked in the model only.

## print it

two files, one per colour, so there are no colour changes and no purging. both are laid out for **by object** printing (64 mm between parts, the one tall part last).

1. load red. open `arcade_plate_1_red.3mf`: body, board tray, keycap, marquee bug.
2. load blue. open `arcade_plate_2_blue.3mf`: side, control deck, screen panel, marquee.
3. check the slicer says: by object, 0.28 mm layers, 2 walls, 5% infill, supports off. it's set in the files.

every part is also here as its own STL, already in print orientation, colour in the filename.

## put it together

1. wire everything and test it loose, before any of it goes in.
2. esp32 onto the tray **upside down** (pins up), usb end to the back. slide the tray in along the floor, from the open side.
3. buzzer into the two rails up inside the body, by the vents.
4. joystick board into the rails under the deck. keyboard switch clicks into the square hole from the top, wires go on its legs after.
5. oled into the holder behind the screen panel.
6. slide the screen panel, the deck and the marquee into their slots from the open side.
7. bug presses into the marquee. keycap presses onto the switch.
8. press the blue side on.

## if something doesn't fit

- keycap too tight or too loose: print `arcade_button_red_looser.stl` or `arcade_button_red_tighter.stl`. a few minutes.
- picture cut off in the window: `WIN_UP` in `source/cabinet.py`.
- stick rubs or sits low: `JOY_DROP`, `JOY_HOLE`, `JOY_V`.

every bought-part dimension at the top of `source/cabinet.py` is tagged `[DS]` (spec sheet, source listed) or `[EST]` (i estimated it). change a number, run it, it re-checks for collisions and rewrites `source/out/`.

```bash
pip install numpy trimesh manifold3d
```

```bash
python desk-arcade/case/source/cabinet.py
```
