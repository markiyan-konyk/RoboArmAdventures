// TEST 4: Does the feedback wire on the last servo work?
//
// Wiring: same as test 3, plus the extra feedback wire from the last
// servo going to pin A0 on the Nano.
// The servo power supply GND and the Nano GND must be connected
// (they already are if the PCA board's GND goes to the Nano).
//
// Open the Serial Monitor at 9600 baud, line ending "Newline",
// and type an angle (0..180). The servo moves there, waits, then
// prints the number read from the feedback wire (0..1023).
//
// PASS if: different angles give clearly different numbers,
//          and the same angle gives about the same number each time.
// FAIL if: the number is always about 0, always about 1023,
//          or jumps around randomly -> check the feedback wire.

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

const int FEEDBACK_CHANNEL = 5;   // PCA channel of the servo with the feedback wire
const int FEEDBACK_PIN = A0;      // Nano pin the feedback wire goes to

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();

void moveServo(int channel, int angle) {
  int pulse = map(angle, 0, 180, 500, 2400);
  pwm.writeMicroseconds(channel, pulse);
}

void setup() {
  Serial.begin(9600);
  pwm.begin();
  pwm.setOscillatorFrequency(27000000);
  pwm.setPWMFreq(50);
  Serial.println("Ready. Type an angle 0..180.");
}

void loop() {
  if (Serial.available() == 0) {
    return;
  }

  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line.length() == 0) {
    return;
  }

  int angle = line.toInt();
  if (angle < 0 || angle > 180) {
    Serial.println("Angle must be 0..180");
    return;
  }

  moveServo(FEEDBACK_CHANNEL, angle);
  delay(1000);  // give the servo time to get there

  int reading = analogRead(FEEDBACK_PIN);
  Serial.print("Angle ");
  Serial.print(angle);
  Serial.print(" -> feedback ");
  Serial.println(reading);
}
