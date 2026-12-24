// TEST 3: Do the servos work?
//
// Wiring: same as test 2, plus servos plugged into the PCA board
// (channel 0, 1, 2, ...) and a separate 5V power supply on the PCA's
// green V+ / GND terminal. Do NOT power servos from the Nano.
//
// Open the Serial Monitor at 9600 baud, set line ending to "Newline",
// and type one of these:
//   0 .. 15  -> wiggle that one servo (90 -> 60 -> 120 -> 90)
//   c        -> center: move all servos to 90 degrees
//   x        -> off: stop sending signal, servos go limp
//
// PASS if: each servo moves when you type its number.

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

const int NUM_SERVOS = 6;   // how many servos the arm has (channels 0..5)

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();  // address 0x40

// Turn an angle (0..180) into a servo pulse and send it.
// MG90S: 500 microseconds = 0 degrees, 2400 microseconds = 180 degrees.
void moveServo(int channel, int angle) {
  int pulse = map(angle, 0, 180, 500, 2400);
  pwm.writeMicroseconds(channel, pulse);
}

void setup() {
  Serial.begin(9600);
  pwm.begin();
  pwm.setOscillatorFrequency(27000000);
  pwm.setPWMFreq(50);  // servos want 50 Hz
  Serial.println("Ready. Type a channel number, c, or x.");
}

void loop() {
  if (Serial.available() == 0) {
    return;  // nothing typed yet
  }

  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line.length() == 0) {
    return;
  }

  if (line == "c") {
    Serial.println("Centering all servos to 90");
    for (int ch = 0; ch < NUM_SERVOS; ch++) {
      moveServo(ch, 90);
    }
  } else if (line == "x") {
    Serial.println("All servos off (limp)");
    for (int ch = 0; ch < 16; ch++) {
      pwm.setPWM(ch, 0, 0);
    }
  } else {
    int ch = line.toInt();
    if (ch < 0 || ch > 15) {
      Serial.println("Channel must be 0..15");
      return;
    }
    Serial.print("Wiggling servo ");
    Serial.println(ch);
    moveServo(ch, 90);
    delay(700);
    moveServo(ch, 60);
    delay(700);
    moveServo(ch, 120);
    delay(700);
    moveServo(ch, 90);
    Serial.println("Done");
  }
}
