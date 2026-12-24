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

## Straight pictures

`vision/grab.py` doesn't look for cubes at all. A network gets the picture and moves the joints ([how](pixels.md)).
It always sees the table from straight above: with the map, any picture can be warped to that view.

## Without a webcam

Any program with `--webcam` draws what a webcam would see. The programs in `vision/` read that with `--camera sim`.

## Messages

The programs in `vision/` talk to the ones in `demos/` over UDP on port 5005, one line each:

| Line | Who listens |
|---|---|
| `cubes red 0.11 0.02 0.3 blue …` | `sort`, `friend` |
| `look 0.2 0.1` | `alive`, `friend` |
| `mood happy` | `alive`, `friend` |
| `hand 0.13 0 0.12 0.4 0 0.3` | `follow` |
| `joints 0 1.7 -1.5 0 -0.6 0 0.3` | `follow` |
| `touch 0.1 0.2 -0.3 0.4` | `touch` |
| `do nod`, `do give red`, `do put red left` | `friend` |

The first two after the name are always sideways and up in the picture, or forward and left on the table.
