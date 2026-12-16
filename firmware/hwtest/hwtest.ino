// desk arcade wiring check. Flash this first. Prints one line twice a second and beeps while the button is down.
#include <Wire.h>
#include <driver/gpio.h>
void setup() {
  Serial.begin(115200);
  pinMode(32, OUTPUT); digitalWrite(32, HIGH);   // joystick power
  pinMode(13, OUTPUT); digitalWrite(13, LOW);    // joystick ground
  pinMode(14, OUTPUT); digitalWrite(14, LOW);    // button ground
  pinMode(27, INPUT_PULLUP);                     // button
  pinMode(33, INPUT_PULLUP);                     // joystick click
  ledcAttach(25, 2000, 10);
  gpio_set_drive_capability(GPIO_NUM_25, GPIO_DRIVE_CAP_0);
  Wire.begin(21, 22);
}
void loop() {
  static uint32_t last = 0;
  bool b = !digitalRead(27);
  ledcWriteTone(25, b ? 1760 : 0);
  if (millis() - last > 500) {
    last = millis();
    Wire.beginTransmission(0x3C);
    bool oled = Wire.endTransmission() == 0;
    Serial.printf("oled=%s  x=%4d  y=%4d  click=%d  button=%d\n", oled ? "OK" : "MISSING",
                  analogRead(34), analogRead(35), !digitalRead(33), b);
  }
  delay(15);
}
