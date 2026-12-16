// TEST 1: Is the Arduino Nano alive?
//
// Nothing needs to be connected except the USB cable.
// PASS if: the little "L" LED on the board blinks once per second
//          AND the Serial Monitor (9600 baud) prints a counting number.

int count = 0;

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(9600);
  Serial.println("Nano is alive!");
}

void loop() {
  digitalWrite(LED_BUILTIN, HIGH);
  delay(500);
  digitalWrite(LED_BUILTIN, LOW);
  delay(500);

  count = count + 1;
  Serial.println(count);
}
