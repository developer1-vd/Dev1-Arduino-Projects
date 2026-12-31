/*
  Mouse LEDs - Arduino UNO Q (App Lab app)

  Three LEDs on the breadboard, controlled by a USB mouse plugged into the
  UNO Q:

    Left click    -> LED 1 (pin D2) on / off
    Middle click  -> LED 2 (pin D3) on / off
    Right click   -> LED 3 (pin D4) on / off
    Scroll wheel  -> LED 2 flashes while you scroll (and 1.5 s after),
                     then goes back to how it was

  The board's Linux side reads the mouse (board/mouse_to_leds.py), sends
  each click to this app's Python, which calls mouseEvent() here through the
  Bridge:  1 = left, 2 = middle, 3 = right, 4 = scroll.

  Wiring (each LED): pin -> 220 ohm resistor -> LED long leg (+);
  LED short leg (-) -> GND.
*/

#include <Arduino_RouterBridge.h>

const int LED_PINS[3] = { 2, 3, 4 };   // LED 1, LED 2, LED 3

const int EVENT_LEFT = 1;
const int EVENT_MIDDLE = 2;
const int EVENT_RIGHT = 3;
const int EVENT_SCROLL = 4;

const unsigned long FLASH_EVERY_MS = 100;   // LED 2 blink speed while scrolling
const unsigned long FLASH_FOR_MS = 1500;    // keep flashing this long after the last scroll

bool ledOn[3] = { false, false, false };

// Set from the Bridge, handled in loop()
volatile int pendingToggles[3] = { 0, 0, 0 };
volatile unsigned long lastScrollMs = 0;
volatile bool scrolled = false;

// Called by the Python side for every mouse event
void mouseEvent(int event) {
  switch (event) {
    case EVENT_LEFT:   pendingToggles[0]++; break;
    case EVENT_MIDDLE: pendingToggles[1]++; break;
    case EVENT_RIGHT:  pendingToggles[2]++; break;
    case EVENT_SCROLL:
      lastScrollMs = millis();
      scrolled = true;
      break;
  }
}

void setup() {
  for (int i = 0; i < 3; i++) {
    pinMode(LED_PINS[i], OUTPUT);
    digitalWrite(LED_PINS[i], LOW);
  }

  Bridge.begin();
  Bridge.provide("mouse_event", mouseEvent);

  // Quick test at start-up: each LED blinks once, 1 -> 2 -> 3
  for (int i = 0; i < 3; i++) {
    digitalWrite(LED_PINS[i], HIGH);
    delay(200);
    digitalWrite(LED_PINS[i], LOW);
  }
}

void loop() {
  // Clicks toggle their LED
  for (int i = 0; i < 3; i++) {
    while (pendingToggles[i] > 0) {
      pendingToggles[i]--;
      ledOn[i] = !ledOn[i];
    }
  }

  unsigned long now = millis();
  bool flashing = scrolled && (now - lastScrollMs < FLASH_FOR_MS);
  if (!flashing) scrolled = false;

  digitalWrite(LED_PINS[0], ledOn[0] ? HIGH : LOW);
  digitalWrite(LED_PINS[2], ledOn[2] ? HIGH : LOW);
  if (flashing) {
    digitalWrite(LED_PINS[1], (now / FLASH_EVERY_MS) % 2 ? HIGH : LOW);
  } else {
    digitalWrite(LED_PINS[1], ledOn[1] ? HIGH : LOW);
  }

  delay(5);
}
