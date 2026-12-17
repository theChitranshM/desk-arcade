<div align="center">

# desk arcade

gift 4 of the 24 i'm building for myself

**a whole arcade machine, so i can avoid my bugs by dodging bugs.**

<img src="media/cabinet-hero.png" width="420" alt="render of a small red and blue arcade cabinet with a joystick, a red button and a red pixel bug on the marquee">

*render. it's 12 cm tall.*

</div>

## what it does

<img src="media/screens.png" width="640" alt="seven screens from the game: title, dodging bugs, deploying to prod, the boss fight, shipped, and segfault">

| you | it |
|---|---|
| press the red button | starts |
| push the stick up and down | dodges bugs. every one that gets past is a point |
| get hit once | `SEGFAULT` |
| survive to 20 points | `DEPLOYING TO PROD` |
| hold the red button after that | it shoots. it never did that before. kill the big one |
| actually win | `SHIPPED.` |

## the kit

| part | exactly what |
|---|---|
| board | ESP32-WROOM-32 dev board, 30 pin, USB-C (i used the ELEGOO one) |
| screen | 0.96" OLED, SSD1306, I2C, 4 pins. the yellow/blue one puts the score in yellow |
| stick | KY-023 joystick module |
| button | any MX style keyboard switch. blue, obviously. it has to click. (a KY-004 button module from the kit works on the same two pins, just not in this cabinet) |
| sound | KY-006 passive buzzer module. this and the stick come in any "37 in 1" sensor kit |
| wires | 13 or so female-to-female dupont jumpers |
| cable | usb-c that carries **data**. some only charge |
| cabinet | PLA. [files here](case/). optional, it plays fine as a pile |

no soldering. no breadboard. no libraries.

## what's actually tested

- **tested:** the game logic. the real `game.h` runs on a mac against 16 checks (starts, moves, scores, game over, the boss stays locked until 20 points *and* 20 seconds, it shoots, it can be beaten): [`tools/sim.cpp`](tools/sim.cpp). the screens above are its actual output.
- **tested:** both sketches compile for the ESP32 (core 3.3.12). the case parts are watertight and don't intersect in the model.
- **not tested yet:** anything on the physical board (screen, stick, button, buzzer, `flash.sh`), and the cabinet has never been printed. this line changes when that does.

## build it

### 1. wire it (10 minutes)

everything goes straight from a module pin to a board pin. a few board pins are used as grounds or power on purpose, so you don't need a breadboard.

| module | module pin | board pin |
|---|---|---|
| oled | VCC | 3V3 |
| oled | GND | GND (the one next to 3V3) |
| oled | SDA | D21 |
| oled | SCL | D22 |
| joystick | +5V | D32 (yes. the code puts 3.3 V on it) |
| joystick | GND | D13 |
| joystick | VRx | D34 |
| joystick | VRy | D35 |
| joystick | SW | D33 |
| switch | one leg | D27 |
| switch | other leg | D14 |
| buzzer | S | D25 |
| buzzer | - | GND (the one next to VIN) |

push a female dupont onto each leg of the switch and tape them on. it doesn't matter which leg is which. the middle pin on the buzzer stays empty. if your buzzer has a transistor on it and stays silent, give its middle pin VIN.

> [!WARNING]
> check VCC and GND on your oled before you power it. some are printed `GND VCC SCL SDA`, some `VCC GND SCL SDA`. swapped is how they die.

### 2. put the game on (2 minutes)

plug the board in, then:

```bash
git clone https://github.com/theChitranshM/desk-arcade.git
```

```bash
./desk-arcade/flash.sh
```

mac and linux, needs python 3. press the red button. **that's the build.**

### 3. put it in the cabinet

<img src="media/cabinet-front.png" width="300" alt="render, front"> <img src="media/cabinet-side.png" width="300" alt="render, side">

renders, not photos. print files and assembly are in [`case/`](case/).

## how to play

stick up and down. don't get touched. score 20. then hold the button.

## make it yours

- **the game** is one file, [`firmware/desk_arcade/game.h`](firmware/desk_arcade/game.h). the sprites are drawn with `#`. `BOSS_SCORE` is at the top.
- **to upload your changes:** Arduino IDE, `esp32` boards package by Espressif, board `ESP32 Dev Module`, open `firmware/desk_arcade/`.
- **serial, 115200:** `?` prints every sensor. `a` uses the other stick axis, `i` inverts it, `f` flips the screen, `m` mutes, `z` wipes the high score, `p` makes it play itself. all of it is remembered except `p`.

## when it doesn't

- **no board found** · different cable. it's the cable
- **black screen** · SDA and SCL are swapped, or VCC and GND are. flash `firmware/hwtest/` and it'll tell you over serial
- **stick goes left to right instead of up and down** · send `a`
- **up is down** · send `i`
- **the stick drifts** · don't touch it while it boots, it takes its centre then
- **screen is upside down** · send `f`
- **it works on your machine** · congratulations

---

by [chitransh](https://github.com/theChitranshM). code is MIT. the font is the classic Adafruit_GFX 5x7, BSD.
