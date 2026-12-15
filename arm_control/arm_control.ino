// ARM CONTROL: set the angle of each joint.
//
// Open the Serial Monitor at 9600 baud, line ending "Newline",
// and type:   joint angle
//   e.g.  0 90    -> joint 0 to 90 degrees
//         3 45    -> joint 3 to 45 degrees
//
// On power-up every joint goes to 90 degrees.

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

const int NUM_JOINTS = 6;   // joints are PCA channels 0..5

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

  for (int j = 0; j < NUM_JOINTS; j++) {
    moveServo(j, 90);
  }
  Serial.println("Ready. Type: joint angle   (example: 0 90)");
}

void loop() {
  if (Serial.available() == 0) {
    return;
  }

  String line = Serial.readStringUntil('\n');
  line.trim();
  int space = line.indexOf(' ');
  if (space == -1) {
    Serial.println("Type it like this: 0 90");
    return;
  }

  int joint = line.substring(0, space).toInt();
  int angle = line.substring(space + 1).toInt();

  if (joint < 0 || joint >= NUM_JOINTS) {
    Serial.println("Bad joint number");
    return;
  }
  if (angle < 0 || angle > 180) {
    Serial.println("Angle must be 0..180");
    return;
  }

  moveServo(joint, angle);
  Serial.print("Joint ");
  Serial.print(joint);
  Serial.print(" -> ");
  Serial.println(angle);
}
