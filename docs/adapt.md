# Any broken body

Unplug a servo and the arm still gets there.

`touch` brings the hand to a point in a webcam picture. The policy isn't told where the webcam stands,
how long the bones are, how crooked the horns are or which servos work. It finds out by moving, within a second or two.

## How it works

The idea is from [RAPTOR](https://arxiv.org/abs/2509.11481) (2025), where one small recurrent policy flies any quadrotor.
Here it's one policy for any version of this arm.

Every training attempt is a new body in front of a new webcam:

| | |
|---|---|
| horns | up to 15° off, each joint |
| bones | 18% shorter to 35% longer |
| servos | none, one or two dead. Half of them die on the way |
| webcam | anywhere in front, 35 to 70 cm away |
| delay | 60 to 180 ms |

The policy sees where the hand and the goal are in the picture, and its own last commands.
It has a memory (a GRU with 64 cells), and that's where the knowledge about its body ends up.

RAPTOR distils a thousand teachers. This problem is simpler: reaching is only geometry, and geometry can be
differentiated. So there's no reinforcement learning and no teacher. The error at the end of an attempt
flows back through the kinematics, the webcam and the memory.

## Does it work?

1000 broken arms each, hand within 10 mm of the goal after 2 and after 5 seconds.
IK and servoing know the arm's blueprint and exactly where the webcam is. The other two know nothing.

RESULTS

On the full physics simulation, with any one joint dead, the hand usually ends 1 or 2 mm away.

Repeat it with `python learning/adapt_test.py`.
