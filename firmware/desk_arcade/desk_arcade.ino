// desk arcade. ESP32-WROOM-32 dev board + 0.96" SSD1306 OLED + KY-023 joystick + MX keyboard switch (or a KY-004 button) + KY-006 buzzer.
// No soldering and no libraries. The game is in game.h; this file is only the hardware.
#include <Wire.h>
#include <Preferences.h>
#include <driver/gpio.h>
#include "game.h"

// wiring (see README)
#define PIN_SDA      21
#define PIN_SCL      22
#define PIN_JOY_VCC  32   // driven HIGH: 3.3 V for the two pots
#define PIN_JOY_GND  13   // driven LOW
#define PIN_JOY_X    34
#define PIN_JOY_Y    35
#define PIN_JOY_SW   33
#define PIN_BTN      27
#define PIN_BTN_GND  14   // driven LOW
#define PIN_BUZZ     25

Game g;
Preferences prefs;
bool oledOk = false, flip = false, useX = false, invert = false, mute = false;
int centre[2] = {1900, 1900};
int savedBest = 0;
// serial override, so the game can be tested without touching it
int remoteY = 0; uint32_t remoteYUntil = 0, remoteBtnUntil = 0; bool autopilot = false;

void cmd(uint8_t c) {
  Wire.beginTransmission(0x3C); Wire.write(0x00); Wire.write(c); Wire.endTransmission();
}
void orient() { cmd(flip ? 0xA0 : 0xA1); cmd(flip ? 0xC0 : 0xC8); }
bool oledInit() {
  Wire.beginTransmission(0x3C);
  if (Wire.endTransmission() != 0) return false;
  const uint8_t init[] = {0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00,
                          0xDA, 0x12, 0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0x2E};
  for (uint8_t b : init) cmd(b);
  orient(); cmd(0xAF);
  return true;
}
void oledShow() {
  cmd(0x21); cmd(0); cmd(127); cmd(0x22); cmd(0); cmd(7);
  for (int i = 0; i < 1024; i += 64) {
    Wire.beginTransmission(0x3C); Wire.write(0x40); Wire.write(g.fb + i, 64); Wire.endTransmission();
  }
}

// ---------- sound: short note lists, played without blocking ----------
struct Note { uint16_t hz, ms; };
const Note N_POINT[] = {{1760, 45}, {0, 0}};
const Note N_START[] = {{784, 70}, {1047, 70}, {1568, 110}, {0, 0}};
const Note N_SHOT[]  = {{2400, 25}, {0, 0}};
const Note N_HIT[]   = {{520, 50}, {0, 0}};
const Note N_WARN[]  = {{880, 280}, {660, 280}, {880, 280}, {660, 280}, {880, 280}, {660, 420}, {0, 0}};
const Note N_OVER[]  = {{659, 140}, {523, 140}, {392, 140}, {262, 380}, {0, 0}};
const Note N_WIN[]   = {{1047, 110}, {1319, 110}, {1568, 110}, {2093, 220}, {1568, 110}, {2093, 450}, {0, 0}};
const Note *const TUNES[] = {nullptr, N_POINT, N_START, N_SHOT, N_HIT, N_WARN, N_OVER, N_WIN};
const Note *tune = nullptr; uint32_t noteEnd = 0; int tunePri = 0;

void playSound() {
  uint32_t now = millis();
  if (g.snd != SND_NONE) {
    if (!tune || g.snd >= tunePri) { tune = TUNES[g.snd]; tunePri = g.snd; noteEnd = 0; }
    g.snd = SND_NONE;
  }
  if (tune && (noteEnd == 0 || (int32_t)(now - noteEnd) >= 0)) {
    if (tune->ms == 0) { ledcWriteTone(PIN_BUZZ, 0); tune = nullptr; return; }
    ledcWriteTone(PIN_BUZZ, mute ? 0 : tune->hz);
    noteEnd = now + tune->ms; tune++;
  }
}

int readAxis(int pin) { int s = 0; for (int i = 0; i < 4; i++) s += analogRead(pin); return s / 4; }
int joyY() {
  int i = useX ? 0 : 1;
  int v = readAxis(useX ? PIN_JOY_X : PIN_JOY_Y) - centre[i];
  int span = v < 0 ? centre[i] : 4095 - centre[i];
  if (span < 200) return 0;
  v = v * 130 / span;                 // full speed a bit before the end stop
  v = constrain(v, -100, 100);
  return invert ? -v : v;
}

int pilot() {                         // dumb autopilot, for testing over serial
  if (g.state == BOSS) {
    for (auto &s : g.spit) if (s.on && s.x < 55 && fabsf(s.y - (g.py + 9)) < 14) return s.y > 40 ? -100 : 100;
    float d = g.by + 16 - (g.py + 9); return d > 4 ? 70 : d < -4 ? -70 : 0;
  }
  float bestY = g.py, bestCost = 1e9;
  for (int y = 17; y <= 46; y += 2) {
    float cost = fabsf(y - g.py);
    for (auto &b : g.bug) if (b.on && b.x > -16 && b.x < 85 && b.y + 16 > y && b.y - 16 < y) cost += 4000 / (b.x + 12);
    if (cost < bestCost) { bestCost = cost; bestY = y; }
  }
  float d = bestY - g.py; return d > 1 ? 100 : d < -1 ? -100 : 0;
}

void status() {
  Serial.printf("state=%s score=%d best=%d run=%lu hp=%d oled=%d rawX=%d rawY=%d joy=%d btn=%d click=%d axis=%c inv=%d flip=%d mute=%d\n",
    STATE_NAME[g.state], g.score, g.best, (unsigned long)g.run, g.hp, oledOk, readAxis(PIN_JOY_X), readAxis(PIN_JOY_Y),
    joyY(), !digitalRead(PIN_BTN), !digitalRead(PIN_JOY_SW), useX ? 'x' : 'y', invert, flip, mute);
}
void serialKeys() {
  while (Serial.available()) {
    switch (Serial.read()) {
      case 's': remoteBtnUntil = millis() + 120; break;               // press the button
      case 'u': remoteY = -100; remoteYUntil = millis() + 250; break; // stick up
      case 'd': remoteY = 100; remoteYUntil = millis() + 250; break;  // stick down
      case 'p': autopilot = !autopilot; Serial.printf("autopilot %d\n", autopilot); break;
      case 'a': useX = !useX; prefs.putBool("useX", useX); status(); break;      // use the other axis
      case 'i': invert = !invert; prefs.putBool("inv", invert); status(); break; // up is down
      case 'f': flip = !flip; prefs.putBool("flip", flip); orient(); status(); break; // screen upside down
      case 'm': mute = !mute; prefs.putBool("mute", mute); status(); break;
      case 'z': g.best = savedBest = 0; prefs.putInt("best", 0); status(); break;    // forget the high score
      case '?': status(); break;
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_JOY_VCC, OUTPUT); digitalWrite(PIN_JOY_VCC, HIGH);
  pinMode(PIN_JOY_GND, OUTPUT); digitalWrite(PIN_JOY_GND, LOW);
  pinMode(PIN_BTN_GND, OUTPUT); digitalWrite(PIN_BTN_GND, LOW);
  pinMode(PIN_BTN, INPUT_PULLUP);
  pinMode(PIN_JOY_SW, INPUT_PULLUP);
  ledcAttach(PIN_BUZZ, 2000, 10);
  // many kit "passive buzzers" are a bare coil: keep the pin at its weakest drive
  gpio_set_drive_capability((gpio_num_t)PIN_BUZZ, GPIO_DRIVE_CAP_0);
  ledcWriteTone(PIN_BUZZ, 0);

  prefs.begin("arcade");
  g.best = savedBest = prefs.getInt("best", 0);
  useX = prefs.getBool("useX", false); invert = prefs.getBool("inv", false);
  flip = prefs.getBool("flip", false); mute = prefs.getBool("mute", false);

  delay(150);   // let the pots settle, then take the resting position as centre
  centre[0] = readAxis(PIN_JOY_X); centre[1] = readAxis(PIN_JOY_Y);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  oledOk = oledInit();
  g.rng ^= esp_random();
  Serial.println("desk arcade up");
  status();
}

void loop() {
  static uint32_t last = millis(), retry = 0;
  static State was = TITLE;
  uint32_t now = millis();
  if (now - last < 25) { playSound(); return; }
  uint32_t dt = now - last; last = now;
  if (dt > 60) dt = 60;

  serialKeys();
  bool btn = !digitalRead(PIN_BTN) || !digitalRead(PIN_JOY_SW) || (int32_t)(remoteBtnUntil - now) > 0;
  Input in = {joyY(), btn, btn};
  if ((int32_t)(remoteYUntil - now) > 0) in.y = remoteY;
  if (autopilot && (g.state == PLAY || g.state == BOSS)) { in.y = pilot(); in.fire = g.state == BOSS; }

  g.tick(in, dt);
  if (g.state != was) {
    was = g.state;
    Serial.printf("-> %s score=%d run=%lu t=%lu\n", STATE_NAME[g.state], g.score, (unsigned long)g.run, (unsigned long)now);
  }
  if ((g.state == OVER || g.state == WIN) && g.best > savedBest) { savedBest = g.best; prefs.putInt("best", g.best); }
  playSound();
  g.draw();
  if (oledOk) oledShow();
  else if (now - retry > 1000) { retry = now; oledOk = oledInit(); }
}
