// desk arcade: the whole game, with no Arduino in it.
// Draws into a 128x64 1-bit buffer (SSD1306 page layout), so it runs on the ESP32 and in sim/ on a Mac.
//
//   BUGS  (main game)  up/down to dodge. every bug that gets past you is a point. one hit and it's over.
//   PROD  (held back)  at BOSS_SCORE points, and not before BOSS_MIN_MS of play: one huge bug,
//                      a health bar, and the red button finally does something. it shoots.
#pragma once
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include "font5x7.h"

#define BOSS_SCORE   20      // points before the second game can start
#define BOSS_MIN_MS  20000   // and this much play in the same run, whichever is later
#define BOSS_HP      24
#define TOP          16      // rows 0..15 are yellow on a two-colour OLED: score lives there

struct Input { int y; bool fire; bool start; };           // y: -100 (up) .. 100 (down)
enum State { TITLE, PLAY, WARN, BOSS, OVER, WIN };
static const char *STATE_NAME[] = {"title", "play", "warn", "boss", "over", "win"};
enum Snd { SND_NONE, SND_POINT, SND_START, SND_SHOT, SND_HIT, SND_WARN, SND_OVER, SND_WIN };

struct Game {
  uint8_t fb[1024];
  State state = TITLE;
  uint32_t t = 0, run = 0;      // ms in this state, ms of play in this run
  int score = 0, best = 0, hp = BOSS_HP;
  bool newBest = false;
  Snd snd = SND_NONE;           // loudest sound asked for this frame; the caller plays and clears it
  uint32_t rng = 0x1234567;
  float py = 36;
  struct Obj { float x, y, vy; bool on; } bug[6], shot[5], spit[5];
  uint32_t spawnIn = 0, shotIn = 0, spitIn = 0;
  float by = 30, bvy = 18;
  bool prevStart = false;

  int rnd(int n) { rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5; return (int)(rng % (uint32_t)n); }
  void say(Snd s) { if (s > snd) snd = s; }
  void go(State s) { state = s; t = 0; }

  void newRun() {
    score = 0; run = 0; hp = BOSS_HP; newBest = false; py = 36; spawnIn = 600;
    memset(bug, 0, sizeof bug); memset(shot, 0, sizeof shot); memset(spit, 0, sizeof spit);
    go(PLAY); say(SND_START);
  }
  void startBoss() {
    memset(bug, 0, sizeof bug); memset(shot, 0, sizeof shot); memset(spit, 0, sizeof spit);
    hp = BOSS_HP; py = 36; by = 30; spitIn = 1200; shotIn = 0;
    go(WARN); say(SND_WARN);
  }
  void die() {
    if (score > best) { best = score; newBest = true; }
    go(OVER); say(SND_OVER);
  }
  void movePlayer(const Input &in, float dt) {
    int y = in.y; if (y > -12 && y < 12) y = 0;
    py += y * 0.95f * dt;
    if (py < TOP + 1) py = TOP + 1;
    if (py > 46) py = 46;
  }

  void tick(const Input &in, uint32_t dms) {
    float dt = dms / 1000.0f;
    bool press = in.start && !prevStart; prevStart = in.start;
    t += dms;
    switch (state) {
      case TITLE:
        if (press) newRun();
        break;
      case PLAY: {
        run += dms; movePlayer(in, dt);
        float speed = 48 + score * 1.3f;
        if (spawnIn <= dms) {
          for (auto &b : bug) if (!b.on) { b = {128, (float)(TOP + rnd(33)), 0, true}; break; }
          int gap = 1100 - score * 18; spawnIn = (gap < 700 ? 700 : gap) + rnd(260);
        } else spawnIn -= dms;
        for (auto &b : bug) if (b.on) {
          b.x -= speed * dt;
          if (b.x < -19) { b.on = false; score++; say(SND_POINT); }
          else if (b.x + 2 < 19 && b.x + 16 > 5 && b.y + 14 > py + 4 && b.y + 3 < py + 14) { die(); return; }
        }
        if (score >= BOSS_SCORE && run >= BOSS_MIN_MS) startBoss();
        break;
      }
      case WARN:
        if (t >= 2600) go(BOSS);
        break;
      case BOSS: {
        run += dms; movePlayer(in, dt);
        float rage = 1.0f + (BOSS_HP - hp) / (float)BOSS_HP;
        by += bvy * rage * dt;
        if (by < TOP) { by = TOP; bvy = -bvy; }
        if (by > 64 - 32) { by = 64 - 32; bvy = -bvy; }
        if (shotIn > dms) shotIn -= dms; else shotIn = 0;
        if (in.fire && shotIn == 0)
          for (auto &s : shot) if (!s.on) { s = {21, py + 8, 0, true}; shotIn = 230; say(SND_SHOT); break; }
        for (auto &s : shot) if (s.on) {
          s.x += 130 * dt;
          if (s.x > 128) s.on = false;
          else if (s.x > 94 && s.y > by + 2 && s.y < by + 30) {
            s.on = false; hp--; say(SND_HIT);
            if (hp <= 0) { score += 100; if (score > best) { best = score; newBest = true; } go(WIN); say(SND_WIN); return; }
          }
        }
        if (spitIn <= dms) {
          for (auto &s : spit) if (!s.on) { s = {90, by + 16, (float)(rnd(31) - 15), true}; break; }
          spitIn = (uint32_t)(1050 / rage);
        } else spitIn -= dms;
        for (auto &s : spit) if (s.on) {
          s.x -= 58 * dt; s.y += s.vy * dt;
          if (s.x < -4 || s.y < TOP || s.y > 62) s.on = false;
          else if (s.x < 19 && s.x + 3 > 5 && s.y + 3 > py + 4 && s.y < py + 14) { die(); return; }
        }
        break;
      }
      case OVER: case WIN:
        if (press && t > 900) newRun();
        else if (t > (state == WIN ? 15000u : 9000u)) go(TITLE);
        break;
    }
  }

  // ---------- drawing ----------
  void px(int x, int y, bool on = true) {
    if ((unsigned)x > 127 || (unsigned)y > 63) return;
    if (on) fb[x + (y >> 3) * 128] |= 1 << (y & 7); else fb[x + (y >> 3) * 128] &= ~(1 << (y & 7));
  }
  void rect(int x, int y, int w, int h, bool on = true) {
    for (int i = 0; i < w; i++) for (int j = 0; j < h; j++) px(x + i, y + j, on);
  }
  void text(int x, int y, const char *s, int k) {
    for (; *s; s++, x += 6 * k) {
      int c = *s - 32; if (c < 0 || c > 63) continue;
      for (int i = 0; i < 5; i++) for (int j = 0; j < 8; j++)
        if (FONT5X7[c * 5 + i] >> j & 1) rect(x + i * k, y + j * k, k, k);
    }
  }
  void mid(int y, const char *s, int k) { text((128 - ((int)strlen(s) * 6 - 1) * k) / 2, y, s, k); }
  void num(int y, int n, int k) { char b[12]; snprintf(b, sizeof b, "%d", n); mid(y, b, k); }
  void sprite(int x, int y, const char *const *rows, int h, int k = 1) {
    for (int j = 0; j < h; j++) for (int i = 0; rows[j][i]; i++)
      if (rows[j][i] == '#') rect(x + i * k, y + j * k, k, k);
  }
  void drawShip(int y) {
    static const char *S[] = {"##.......", "####.....", "######...", "########.", "#########",
                              "########.", "######...", "####.....", "##......."};
    sprite(3, y, S, 9, 2);
  }
  void drawBug(int x, int y, int k = 1) {
    static const char *A[] = {"#.......#", ".#.....#.", "..#####..", "##.###.##", ".#######.", "#########", "#.#...#.#", "...#.#..."};
    static const char *B[] = {"..#...#..", "...#.#...", "..#####..", ".#.###.#.", "#########", "#.#####.#", ".#.....#.", "#.......#"};
    sprite(x, y, (t / 220) & 1 ? B : A, 8, k);
  }

  void draw() {
    memset(fb, 0, sizeof fb);
    switch (state) {
      case TITLE: {
        uint32_t c = t % 9000;
        if (c < 4500) mid(1, "BUGS", 2);
        else { mid(1, "BEST", 1); char b[12]; snprintf(b, sizeof b, "%d", best); text(80, 1, b, 2); }
        int x = 128 - (int)(t / 22 % 190);                    // a bug walks past, forever
        drawBug(x, 22, 3);
        if (t / 500 & 1) mid(53, "PRESS START", 1);
        break;
      }
      case PLAY:
        num(1, score, 2);
        drawShip((int)py);
        for (auto &b : bug) if (b.on) drawBug((int)b.x, (int)b.y, 2);
        break;
      case WARN:
        if (t / 260 & 1) mid(1, "! ! !", 2);
        if (t < 1300) { mid(22, "DEPLOYING", 2); mid(44, "TO", 2); }
        else { mid(25, "PROD", 4); }
        break;
      case BOSS:
        rect(0, 3, 128, 10); rect(2, 5, 124, 6, false);
        rect(3, 6, 122 * hp / BOSS_HP, 4);
        drawShip((int)py);
        drawBug(92, (int)by, 4);
        for (auto &s : shot) if (s.on) rect((int)s.x, (int)s.y, 6, 2);
        for (auto &s : spit) if (s.on) rect((int)s.x, (int)s.y, 3, 3);
        break;
      case OVER:
        mid(1, newBest ? "NEW BEST" : "SEGFAULT", 2);
        num(19, score, 4);
        if (t > 900 && (t / 500 & 1)) mid(55, "AGAIN?", 1);
        break;
      case WIN:
        mid(1, "SHIPPED.", 2);
        if (t % 6000 < 3500) num(22, score, 4);
        else { mid(24, "IT'S", 2); mid(44, "FRIDAY.", 2); }
        break;
    }
  }
};
