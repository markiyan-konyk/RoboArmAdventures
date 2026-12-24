# Firmware

The Nano does one thing: it turns joint angles into servo pulses, 50 times a second.

- No joint ever leaves its range or moves faster than 300° a second.
- The calibration and the last pose are kept in EEPROM, so the arm doesn't jump when it's switched on.
- The servos switch on one at a time, so the supply doesn't dip.

## Protocol

USB serial, 115200 baud, one command per line.

| Command | What it does |
|---|---|
| `q 0 980 -880 0 -350 0 200` | go to these joint angles, in tenths of a degree. No answer |
| `1` | switch on |
| `0` | switch off and remember the pose |
| `?` | answer `arm ready`, the 7 joint angles and the 18 calibration pulses |
| `u 0 1500` | send servo 0 a pulse of 1500 µs |
| `c 0 1500 2000` | set the pulses of servo 0 at its two reference angles |
| `s` | save the calibration |
| `d` | back to the default calibration |

Everything except `q` and `?` answers `ok`. A command it doesn't know answers `?`.

## Joints and servos

The order is base, shoulder, elbow, forearm, wrist, tool, gripper.

| Servo | Joint | Channel | Reference angles |
|---|---|---|---|
| 0 | base | 3 | 0, 45 |
| 1, 2 | shoulder, left and right | 4, 5 | 90, 45 |
| 3, 4 | elbow, left and right | 6, 7 | −90, −45 |
| 5 | forearm | 8 | 0, 45 |
| 6 | wrist | 9 | 0, −45 |
| 7 | tool | 10 | 0, 45 |
| 8 | gripper | 11 | 0, 45 |

The left and right servos face each other, so one turns forwards while the other turns backwards.
