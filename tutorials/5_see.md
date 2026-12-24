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

```
python vision/cubes.py
```
```
build/pick 20 --real
```

Put one cube in front of the arm. It picks it up, puts it down somewhere else, looks if that worked, and counts.

Is the colour hard to see? Then let the network look: `python vision/cubes.py --network`.

No webcam yet? Say where the cube is: `build/pick 110 0 0 --real` means 110 mm ahead, 0 to the left, not turned.

## Pick up whatever you name

```
pip install ultralytics
python vision/anything.py "yellow eraser"
```
```
build/pick 5 --real
```

The first time it downloads a pretrained model, about 300 MB. The grasp only knows small cubes, so try things
that are 1 to 3 cm wide and about as long.

## Sort by colour

```
build/sort --real
```

Throw some cubes in front of the arm, at least 3 cm apart. Red, orange and yellow go left. Green, blue and purple go right.

## Straighten the arm

The webcam can measure how crooked the horns are:

```
python vision/measure.py
```
```
build/poses --real
```

Give it a green cube, or say which colour: `--colour blue`. Nothing else in the picture should have that colour.
The Nano remembers the result. Then show it the table again.

## Draw your face

```
python vision/portrait.py
build/draw portrait.txt --real
```

Look at the webcam and press space. Or give it a photo: `python vision/portrait.py me.jpg`.
`portrait.txt.png` shows what it's going to draw. It takes about five minutes.
