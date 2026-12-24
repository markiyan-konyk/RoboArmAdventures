# Robo Arm Adventures

![The simulated arm in different moods](media/alive.gif)

A small 3D-printed arm with nine hobby servos, an Arduino Nano and a webcam. The joints have no sensors:
the arm knows what it asked for, never what it got.

**Status:** the arm is built. Everything on this page works in simulation, and all pictures and numbers are from there.
The programs have been tested against a simulated Arduino, not yet on the real arm.

## Demos

| | |
|---|---|
| ![](media/pick.gif) | ![](media/touch.gif) |
| **A learned grasp.** Reinforcement learning on arms that are all built a little wrong. [How](docs/pick.md) | **Any broken body.** With dead servos and an unknown webcam, it still reaches the ball. [How](docs/adapt.md) |
| ![](media/toss.gif) | ![](media/sort.gif) |
| **Throwing** into a mug that's out of reach. [How](docs/toss.md) | **Sorting** by colour, with a webcam that finds out by itself where the table is. [How](docs/camera.md) |
| ![](media/moods.gif) | ![](media/draw.gif) |
| **Moods**, learned from motion capture of actors. [How](docs/moods.md) | **Drawing** words, or a portrait from a photo |
| ![](media/hanoi.gif) | ![](media/steady.gif) |
| **Towers of Hanoi** | **Still fingertips** while the arm moves around them |

There are also programs to [pick up whatever you name](tutorials/5_see.md) with a pretrained model,
to [look at your face and copy your hand](tutorials/4_alive.md),
to [play rock paper scissors and ask for things](tutorials/9_talk.md), to [measure its crooked joints](docs/camera.md)
with the webcam, and to make datasets for [LeRobot](tutorials/8_lerobot.md).

## Results

In simulation, 1000 arms with random faults each:

| | textbook method | learned |
|---|---|---|
| lifts a cube, joints up to 2.5° off | 65% | **96%** |
| reaches a point within 5 seconds, two servos dead | 79% to 90% | **99%** |

How they were measured is in [pick](docs/pick.md) and [adapt](docs/adapt.md).

## Try it

You don't need the arm. On Ubuntu 24.04:

```
sudo apt install build-essential cmake git ffmpeg libgl-dev xorg-dev libwayland-dev libxkbcommon-dev
git clone https://github.com/markiyan-konyk/RoboArmAdventures
cd RoboArmAdventures
cmake -B build && cmake --build build -j
build/alive
```

## Tutorials

1. [Connect the arm](tutorials/1_connect.md)
2. [Calibrate](tutorials/2_calibrate.md)
3. [Move](tutorials/3_move.md): drive, write, throw, Hanoi
4. [Make it alive](tutorials/4_alive.md): moods, your face, your hand
5. [See and grab](tutorials/5_see.md): webcam, picking, sorting, portraits
6. [Break it](tutorials/6_break.md)
7. [Train your own](tutorials/7_train.md)
8. [Train with LeRobot](tutorials/8_lerobot.md)
9. [Play and talk](tutorials/9_talk.md): rock paper scissors, and asking for things

## Inside

| | |
|---|---|
| `firmware/` | the Arduino: angles in, servo pulses out ([how](docs/firmware.md)) |
| `src/` | the C++ library: simulation, kinematics, networks, USB ([how](docs/control.md)) |
| `demos/`, `tools/` | the programs |
| `learning/` | training, in Python with PyTorch and MuJoCo |
| `vision/` | the webcam, in Python with OpenCV |
| `robot/` | the arm as MuJoCo and URDF models, and parts to print |
| `policies/` | the trained networks |
| `archive/` | the first sketches |

C++ runs the arm. Python is only for learning and seeing.
