# 3. Move

Every program shows the simulated arm. Add `--real` and the real one gets the same commands.
Try it without first.

## Drive it

```
build/drive --real
```

| Keys | |
|---|---|
| W S | forward, back |
| A D | left, right |
| R F | up, down |
| ↑ ↓ | tilt |
| ← → | turn |
| Q E | roll |
| space | open or close the gripper |
| H | home |

## Write

```
build/draw HELLO --real
```

1. Tape paper in front of the arm.
2. The arm goes to the first letter and waits. Put a pen between the fingers with its tip on the paper.
3. Press Enter.

## Towers of Hanoi

```
build/hanoi --real
```

Print `robot/hanoi.stl`. The arm asks for the blocks one by one and stacks them itself before it starts.

## Stay still

```
build/steady --real
```

The arm moves around, its fingertips don't.

## Throw

```
build/toss 280 --real
```

Put a mug 280 mm ahead of the middle of the base. The arm asks for a cube (`robot/cube.stl`) and throws it in.
Too short or too far? Change the number and leave the mug where it is.

## Options

| | |
|---|---|
| `--real` | move the real arm too |
| `--real /dev/ttyUSB1` | on another port |
| `--video arm.mp4` | record a video instead of opening a window |
| `--headless` | no window |
| `--crooked` | pretend that every horn is up to 2.5° off |
| `--webcam` | draw what a webcam would see ([why](../docs/camera.md)) |
