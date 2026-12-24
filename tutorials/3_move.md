# 3. Move

Every program shows the simulated arm. Add `--real` and the real one does the same thing.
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

You need three blocks, **12 mm high and 12 mm wide**, and 36, 27 and 18 mm long.
Stack them where the simulation shows them: 112 mm from the middle of the base, 34° to the left, longest at the bottom.

## Stay still

```
build/steady --real
```

The arm moves around, its fingertips don't.

## Options

| | |
|---|---|
| `--real` | move the real arm too |
| `--real /dev/ttyUSB1` | on another port |
| `--video arm.mp4` | record a video instead of opening a window |
| `--headless` | no window |
