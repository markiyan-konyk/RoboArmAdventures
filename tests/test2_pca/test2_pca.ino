// TEST 2: Can the Nano talk to the PCA9685 board?
//
// Wiring (Nano -> PCA9685):
//   5V  -> VCC
//   GND -> GND
//   A4  -> SDA
//   A5  -> SCL
//
// This looks at every I2C address and prints the ones that answer.
// It repeats every 2 seconds, so you can wiggle wires and watch.
// PASS if: it prints "Found device at 0x40".
// (It may also find 0x70. That is normal, it is the same PCA board.)

#include <Wire.h>

void setup() {
  Serial.begin(9600);
  Wire.begin();
}

void loop() {
  Serial.println("Scanning...");
  int found = 0;

  for (int address = 1; address < 127; address++) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      Serial.print("Found device at 0x");
      Serial.println(address, HEX);
      found = found + 1;
    }
  }

  if (found == 0) {
    Serial.println("Nothing found. Check SDA/SCL/VCC/GND wires.");
  }

  Serial.println();
  delay(2000);
}
