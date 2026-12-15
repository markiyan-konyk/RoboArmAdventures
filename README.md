# RoboArmAdventures

MG90S robot arm: Arduino Nano + PCA9685 servo board.

## Setup (once)

1. Install the Arduino IDE.
2. Library Manager: install **Adafruit PWM Servo Driver Library**.
3. Board: **Arduino Nano**. If upload fails, try
   Tools -> Processor -> **ATmega328P (Old Bootloader)** (common on clones).

## Tests (run in order)

Open each `.ino`, upload, open the Serial Monitor at **9600 baud**,
line ending **Newline**. Instructions are at the top of each file.

| # | Sketch | Checks | Pass if |
|---|--------|--------|---------|
| 1 | `tests/test1_alive` | Nano works | LED blinks, numbers count up |
| 2 | `tests/test2_pca` | Nano talks to PCA | prints `Found device at 0x40` |
| 3 | `tests/test3_servos` | each servo | type `0`..`5`, that servo wiggles. `c` = center all, `x` = all limp |
| 4 | `tests/test4_feedback` | feedback wire on last servo | type an angle, feedback number changes with angle |

## Control

`arm_control`: type `joint angle`, e.g. `2 45`. All joints go to 90 on power-up.

## Wiring

| Nano | PCA9685 |
|------|---------|
| 5V   | VCC     |
| GND  | GND     |
| A4   | SDA     |
| A5   | SCL     |

- Servos on PCA channels 0..5.
- Servo power: separate 5V supply on the PCA's V+ / GND terminal (not from the Nano).
- Feedback wire of the last servo -> Nano **A0**.

## Things to change if your arm is different

Constants at the top of the sketches:
- `NUM_SERVOS` / `NUM_JOINTS` (default 6)
- `FEEDBACK_CHANNEL` (default 5) and `FEEDBACK_PIN` (default A0)
- Pulse range `500, 2400` in `moveServo` if servos buzz at 0 or 180.
