# 2. Calibrate

The horns never sit at exactly the right angle, so the Nano has to learn where each servo really is.
You do this once. Do it again if you take a horn off.

Have the 5 V supply within reach: **unplugging it stops the arm.**

## First pass, 5 minutes

```
build/calibrate
```

It goes through the servos one by one. For each one:

1. Hold the arm in the pose it asks for.
2. Press Enter. The servo switches on and may jump a little.
3. Nudge with `a` and `d` (one degree) or `A` and `D` (five) until the pose matches.
4. Press Enter.

If the wrong joint moves, that servo is plugged into the wrong channel.

The shoulder and elbow have two servos each. When the second one switches on, listen:
if they hum, they're fighting. Nudge until it's quiet.

## Fine pass, 5 minutes

```
build/calibrate fine
```

Now each joint moves to a second pose, 45° away. Nudge it there the same way.
A level app on a phone, held against the part, shows the angle.

## Try it

```
build/steady --real
```

The arm goes to its home pose, then moves around while its fingertips stay in one place.
Ctrl-C brings it home and switches it off. So does closing the window.

Next: [move](3_move.md).
