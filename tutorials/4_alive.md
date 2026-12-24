# 4. Make it alive

```
build/alive --real
```

The arm goes through all 13 moods. The left and right arrows change it. Or pick one:

```
build/alive happy --real
```

calm, happy, sad, angry, tired, proud, shy, playful, lively, musical, old, giant, dancing

Glue two googly eyes on the hand. It really helps.

## It looks at you

You need the webcam next to the arm, facing you like the arm does. Install the Python side once:

```
sudo apt install python3-venv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Then, in two terminals:

```
build/alive --real
```
```
source venv/bin/activate
python vision/look.py
```

Press q in the picture to stop. It's the same for everything in `vision/`.

If the webcam isn't right behind the arm, say where it is from the middle of the base,
in metres forward, left and up: `--at 0 0.3 0.2`.

## It copies your hand

```
build/follow --real
```
```
python vision/mimic.py
```

Hold up one hand, palm to the webcam. Move it, tilt it, pinch to close the gripper.
Low down, the gripper points at the table, so you can pick things up.
