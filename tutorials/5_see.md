# 5. See and grab

You need the webcam on something steady, 40 to 60 cm in front of the arm and about as high, looking down at the table
between them. And cubes: print `robot/cube.stl` a few times in bright colours.

Everything here also works without a webcam or the arm: add `--webcam` to the C++ program instead of `--real`,
and `--camera sim` to the Python one.

## Show it the table

Once, and again whenever the webcam moves. In two terminals:

```
source venv/bin/activate
python vision/cubes.py --learn
```
```
build/spots --real
```

Put a cube between the fingers when it asks, and clear the rest of the table.
The arm puts the cube on nine spots. It takes a minute. At the end the first program says how well it went.
Under 3 mm is good.

## Pick up a cube

Without a webcam, the arm believes you. 110 mm ahead, 0 to the left, not turned:

```
build/pick 110 0 0 --real
```

## Sort by colour

```
python vision/cubes.py
```
```
build/sort --real
```

Throw some cubes in front of the arm, at least 3 cm apart. Red, orange and yellow go left. Green, blue and purple go right.

## Straight from the picture

No cube finder this time. A network looks at the picture and moves the joints:

```
build/follow --real
```
```
python vision/grab.py
```

One cube at a time, any colour.

## Draw your face

```
python vision/portrait.py
build/draw portrait.txt --real
```

Look at the webcam and press space. Or give it a photo: `python vision/portrait.py me.jpg`.
`portrait.txt.png` shows what it's going to draw. It takes about five minutes.
