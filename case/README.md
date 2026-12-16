# the cabinet

66 x 92 x 150 mm, seven parts, no supports. **never printed yet**: it is checked in the model only.

| file | colour in the render | how it sits on the bed |
|---|---|---|
| `arcade_body.stl` | black | on its closed side, open side up |
| `arcade_side.stl` | black | outside face down |
| `arcade_deck.stl` | yellow | top face down, rails up |
| `arcade_bezel.stl` | yellow | front face down, holder up |
| `arcade_marquee.stl` | yellow, bug in black | art up. add a filament change at **2.4 mm** and the bug comes out black |
| `arcade_sled.stl` | anything, it's hidden | flat |
| `arcade_button.stl` | red | top face down |

PLA, 0.2 mm layers, 3 walls, 15% infill, no supports. the STLs are already in print orientation.

## print this first

`arcade_fit_test.3mf`: the deck, the screen holder and the button, on their own. it checks the four numbers no datasheet gave me:

1. **the oled drops into the holder from the top and the whole lit picture shows in the window.** if the picture is cut off, change `WIN_UP`
2. **the joystick board slides into the wide rails and the stick tilts all the way without touching the hole.** if not: `JOY_DROP`, `JOY_HOLE`, `JOY_V`
3. **the button board slides into the narrow rails.** if not: `BTN_W`
4. **the red button clicks, and springs back.** if it's always pressed print `arcade_button_shorter.stl`, if it never clicks print `arcade_button_longer.stl`

all four fine: print `arcade_plate.3mf`, which is everything.

## putting it together

1. wire everything and test it loose, before any of it goes in.
2. esp32 onto the sled **upside down** (pins up), usb end to the back. buzzer stands in the two posts at the front.
3. slide the sled in along the floor, from the open side.
4. joystick and button into the rails under the deck. the red cap goes up through its hole *from underneath*, first.
5. oled into the holder behind the bezel.
6. slide the bezel, then the deck, then the marquee into their slots from the open side.
7. press the side on. it's a push fit, no glue.

## changing it

`source/cabinet.py` makes every file here. every bought-part dimension at the top is tagged `[DS]` (seller or maker spec, source listed) or `[EST]` (i estimated it). change a number, run it, it re-checks for collisions and rewrites `source/out/`.

```bash
pip install numpy trimesh manifold3d
```

```bash
python desk-arcade/case/source/cabinet.py
```
