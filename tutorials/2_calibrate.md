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
If a joint goes the wrong way, nudge it all the way back to the right pose. The Nano remembers the direction too.

## Try it

Lift the arm into its home pose by hand: upper arm up, forearm level, hand down a little.
Nothing tells the servos where they are, so when they switch on they snap to the last pose they know.

```
build/steady --real
```

The arm moves around while its fingertips stay in one place.
Ctrl-C brings it home and switches it off. So does closing the window. Without power it sinks, so catch it the first time.

Next: [move](3_move.md).
