# The webcam

The webcam stands anywhere it can see the table in front of the arm. Nothing has to be measured.

## Learning where the table is

`build/spots` puts a cube on nine spots and steps aside each time. `vision/cubes.py --learn` compares the picture
with the one of the empty table and finds what's new. Nine spots on the table and nine points in the picture
give the position, the direction and the focal length of the webcam.

The arm shows its own idea of the table, not the true one. If a joint is a degree off, the map is off the same way,
and the two mistakes cancel.

In simulation the map is 0.3 mm off on average.

## Finding cubes

1. Take the colourful pixels in reach of the arm and sort them by hue.
2. The middle of each blob, sent back through the map, is where the cube is.
3. Draw a cube there at 30 angles and keep the angle that covers the blob best.

## The network

Colours are fragile: a warm lamp, a wooden table or a grey cube, and hue doesn't help. `vision/cubes.py --network`
uses a small network instead. It never saw a real picture.

`learning/studio.py` draws 16,000 tables that all look different: colours, light, shadows, clutter, noise, the arm in
the way and the webcam somewhere else ([domain randomisation](https://arxiv.org/abs/1703.06907)).
Pictures are straightened first, as if the table was seen from right above. The map makes that easy, and then the
network doesn't care where the webcam stands.

![Some of the pictures it learned from](../media/pictures.png)

The network makes a map of where the cube could be. The centre of mass is the answer.
It also says how sure it is, and unsure answers are dropped.

On 1000 new tables it's 1.5 mm and 2° off in the middle case, and 98% of its answers are within 5 mm.
That's on simulated pictures. Real ones will be harder.

## Anything you name

`vision/anything.py "yellow eraser"` uses a pretrained model, [YOLOE](https://arxiv.org/abs/2503.07465), that finds things from their name.
The outline goes through the map to the table, and the learned grasp gets the middle and the direction, as if it was a cube.
In simulation it picked up the "orange cube" three times out of three. That's all the testing it has had.

## Measuring the arm

`vision/measure.py` finds out how crooked the horns are. The arm holds a cube and goes through thirty
poses. The joint errors, the position of the webcam and the way the cube is held are all unknown, 14 numbers.
Thirty pictures give 60 measurements, so there's only one answer that fits (Levenberg-Marquardt finds it).
The correction goes straight into the Nano's calibration.

Three crooked arms in front of the simulated webcam came out 0.4° off on average and 0.9° at worst, from up to 2.5° before.
The fingers hide a part of the cube, and that's most of what's left. The base and the tool can't be measured this way:
turning them looks the same as moving the webcam or the cube.

## Without a webcam

Any program with `--webcam` draws what a webcam would see. The programs in `vision/` read that with `--camera sim`.

## Messages

The programs in `vision/` talk to the ones in `demos/` over UDP on port 5005, one line each:

| Line | Numbers | Who listens |
|---|---|---|
| `cubes red 0.11 0.02 0.3 blue …` | for each cube: forward, left, turned | `pick`, `sort`, `friend` |
| `look 0.2 0.1` | how far to the left and up to look | `alive`, `friend` |
| `mood happy` | | `alive`, `friend` |
| `hand 0.13 0 0.12 0.4 0 0.3` | forward, left, up, pitch, roll, opening | `follow` |
| `joints 0 1.7 -1.5 0 -0.6 0 0.3` | the seven joints | `follow` |
| `touch 0.1 0.2 -0.3 0.4` | the cube and the goal, right and up from the middle of the picture, in half heights | `touch` |
| `do nod`, `do give red`, `do put red left` | | `friend` |

Metres and radians.
