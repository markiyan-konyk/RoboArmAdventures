# 1. Connect the arm

You need the arm, the Nano, the PCA9685, a USB cable and a **5 V supply of at least 4 A**.

## Wire it

With everything unplugged:

| From | To |
|---|---|
| Nano 5V | PCA VCC |
| Nano GND | PCA GND |
| Nano A4 | PCA SDA |
| Nano A5 | PCA SCL |
| Supply + | PCA V+ (screw terminal) |
| Supply − | PCA GND (screw terminal) |

Never power the servos from the Nano.

Plug the servos into the PCA, brown wire towards the edge of the board:

| Joint | Channel |
|---|---|
| base | 3 |
| shoulder, left and right | 4, 5 |
| elbow, left and right | 6, 7 |
| forearm | 8 |
| wrist | 9 |
| tool | 10 |
| gripper | 11 |

Left and right are as the arm sees them.

## Load the Nano

1. Open `firmware/arm/arm.ino` in the Arduino IDE.
2. Pick the board **Arduino Nano** and its port, then Upload.
   If the upload fails, pick Processor → **ATmega328P (Old Bootloader)** and try again.
3. Open the Serial Monitor at **115200**. It should say `arm ready` and some numbers.
   `arm no-pca` means one of the four thin wires is wrong.
4. Close the Serial Monitor.

No port at all? Run `sudo apt remove brltty`, then plug the cable in again.

## Build the programs

```
sudo apt install build-essential cmake git ffmpeg libgl-dev xorg-dev libwayland-dev libxkbcommon-dev
sudo usermod -aG dialout $USER    # then log out and in again
git clone https://github.com/markiyan-konyk/RoboArmAdventures
cd RoboArmAdventures
cmake -B build && cmake --build build -j
build/check
```

`check` should say `ok` five times. The first build takes about five minutes.

## Check the wiring

Switch on the 5 V supply, then:

```
build/wiggle
```

It swings one servo at a time and says which one it should be. If another joint moves, swap the plugs.

Next: [calibrate](2_calibrate.md).
