// Runs game.h on a Mac: asserts the rules, and dumps frames as PGM for a preview sheet.
// From the repo root:  c++ -std=c++17 -Ifirmware/desk_arcade tools/sim.cpp -o sim && ./sim .
#include "game.h"
#include <cmath>
#include <string>
#include <cstdlib>
int fails = 0;
void check(bool ok, const char *what) { printf("%s  %s\n", ok ? "PASS" : "FAIL", what); fails += !ok; }
void dump(Game &g, const std::string &path) {
  g.draw(); FILE *f = fopen(path.c_str(), "wb"); fprintf(f, "P5 128 64 255\n");
  for (int y = 0; y < 64; y++) for (int x = 0; x < 128; x++) fputc(g.fb[x + (y >> 3) * 128] >> (y & 7) & 1 ? 255 : 0, f);
  fclose(f);
}
int main(int argc, char **argv) {
  std::string out = argc > 1 ? argv[1] : ".";
  Game g; Input idle{0, false, false}, press{0, false, true};
  for (int i = 0; i < 80; i++) g.tick(idle, 30);
  check(g.state == TITLE, "stays on the title until a press");
  dump(g, out + "/01-title.pgm");
  g.tick(press, 30);
  check(g.state == PLAY, "button starts the game");
  float y0 = g.py; Input up{-100, false, false};
  for (int i = 0; i < 6; i++) g.tick(up, 30);
  check(g.py < y0, "stick up moves the ship up");
  y0 = g.py; Input dn{100, false, false};
  for (int i = 0; i < 6; i++) g.tick(dn, 30);
  check(g.py > y0, "stick down moves the ship down");
  // immortal run: clear anything near the ship, so only the gate decides when PROD starts
  g.newRun();
  bool early = false; uint32_t at = 0; int atScore = 0, sounds = 0;
  for (int i = 0; i < 20000 && g.state == PLAY; i++) {
    for (auto &b : g.bug) if (b.on && b.x < 26) b.y = 200;
    g.snd = SND_NONE; g.tick(idle, 30);
    if (g.snd == SND_POINT) sounds++;
    if (i == 428) dump(g, out + "/02-playing.pgm");
    if (g.state != PLAY) { at = g.run; atScore = g.score; }
    if (g.state != PLAY && g.run < 10000) early = true;
  }
  check(sounds > 5, "points score and beep");
  check(g.state == WARN, "surviving long enough reaches the second game");
  check(!early, "second game does not appear in the first 10 s");
  check(atScore >= BOSS_SCORE && at >= BOSS_MIN_MS, "second game waits for BOTH the score and the time");
  printf("      (reached at score %d, %.1f s)\n", atScore, at / 1000.0);
  // score alone must not be enough
  { Game h; h.newRun(); h.score = BOSS_SCORE + 5; h.tick(idle, 30); check(h.state == PLAY, "high score alone does not unlock it"); }
  { Game h; h.newRun(); h.run = BOSS_MIN_MS + 5; h.tick(idle, 30); check(h.state == PLAY, "time alone does not unlock it"); }
  for (int i = 0; i < 15; i++) g.tick(idle, 30);
  dump(g, out + "/03-deploying.pgm");
  for (int i = 0; i < 45; i++) g.tick(idle, 30);
  dump(g, out + "/04-prod.pgm");
  for (int i = 0; i < 40 && g.state == WARN; i++) g.tick(idle, 30);
  check(g.state == BOSS, "warning turns into the boss fight");
  Input fire{0, true, true};
  int hp0 = g.hp;
  for (int i = 0; i < 6000 && g.state == BOSS; i++) {
    for (auto &s : g.spit) if (s.x < 30) s.on = false;
    g.py = g.by + 8; if (g.py > 46) g.py = 46;
    g.tick(fire, 30);
    if (i == 130) dump(g, out + "/05-boss.pgm");
  }
  check(hp0 == BOSS_HP && g.hp <= 0, "the button shoots and the boss loses health");
  check(g.state == WIN, "killing the boss wins");
  for (int i = 0; i < 20; i++) g.tick(idle, 30);
  dump(g, out + "/06-shipped.pgm");
  // game over
  Game d; d.newRun();
  d.bug[0] = {18, d.py, 0, true};
  for (int i = 0; i < 20 && d.state == PLAY; i++) { d.spawnIn = 9999; d.tick(idle, 30); }
  check(d.state == OVER, "a bug hitting the ship is game over");
  d.score = 13;
  for (int i = 0; i < 50; i++) d.tick(idle, 30);
  dump(d, out + "/07-game-over.pgm");
  d.tick(press, 30);
  check(d.state == PLAY && d.score == 0, "button restarts from zero");
  d.startBoss();
  for (int i = 0; i < 100; i++) d.tick(idle, 30);
  d.spit[0] = {15, d.py + 3, 0, true};
  d.tick(idle, 30);
  check(d.state == OVER, "boss shots can kill you");
  printf("%d failure(s)\n", fails);
  return fails != 0;
}
