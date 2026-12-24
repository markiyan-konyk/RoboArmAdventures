# Any broken body

Unplug a servo and the arm still gets there, in simulation at least.

`touch` brings the hand to a point in a webcam picture. The policy isn't told where the webcam stands,
how long the bones are, how crooked the horns are or which servos work. It finds out by moving, within a second or two.

## How it works

The idea is from [RAPTOR](https://arxiv.org/abs/2509.11481) (2025), where one small recurrent policy flies many different quadrotors.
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
It has a memory (a GRU with 64 cells) to keep what it found out about its body.

RAPTOR distils a thousand teachers. This problem is simpler: reaching is only geometry, and geometry can be
differentiated. So there's no reinforcement learning and no teacher. The error at the end of an attempt
flows back through the kinematics, the webcam and the memory.

## Does it work?

How many of 1000 simulated arms have the hand within 10 mm of the goal, after 2 seconds and after 5:

| broken | IK | servoing | least squares | **learned** | no memory |
|---|---|---|---|---|---|
| nothing | 100, 100% | 100, 100% | 55, 90% | **100, 100%** | 99, 100% |
| crooked horns | 27, 27% | 97, 100% | 56, 88% | **100, 100%** | 98, 99% |
| longer or shorter bones | 22, 22% | 93, 100% | 55, 86% | **100, 100%** | 98, 100% |
| one dead servo | 53, 53% | 90, 90% | 60, 89% | **92, 99%** | 83, 99% |
| two dead servos | 28, 28% | 80, 79% | 61, 90% | **83, 99%** | 68, 97% |
| all of it | 9, 9% | 84, 89% | 55, 85% | **91, 99%** | 84, 97% |

- **IK** knows the blueprint of the arm and where the webcam is. It never looks.
- **Servoing** knows the same, and looks: visual servoing with the Jacobian from the blueprint.
- **Least squares** knows nothing. It wiggles every joint and keeps fitting what each of them does.
- **Learned** knows nothing either. **No memory** is the same policy without the GRU.

The memory makes it quicker. Given enough time, the policy without one gets there too.

On the full physics simulation, with any one joint dead, the hand usually ends 1 or 2 mm away.

Repeat it with `python learning/adapt_test.py`.
