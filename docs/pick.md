# The learned grasp

A cube of 15 mm is easy to grasp for an arm that's exactly where it thinks it is. A hobby arm isn't.
Crooked horns, soft plastic and gear play can put the hand a centimetre off, and nothing reports it.
So the grasp is learned, in a simulation full of arms that are wrong in different ways.

## How it works

Proximal policy optimisation ([Schulman et al., 2017](https://arxiv.org/abs/1707.06347)) on 512 simulated arms at once.

**It sees** its own last commands, where that should put the hand, and where the webcam saw the cube.
**It does** one small move of all seven joints, 16 times a second.
**It gets points** for being close, for holding the cube, for lifting it and for bringing it to the middle.

Each attempt lasts 4 seconds and has its own faults:

| | |
|---|---|
| joints | off by up to 2.5° |
| servos | stiffness ±50%, strength ±25%, friction up to double, 0 to 40 ms late |
| cube | 13 to 18 mm, more or less slippery |
| webcam | 2 mm and 4° off, late, and often blind once the hand is in the way |
| table | 1.5 mm too high or too low |

The critic, which only exists in training, sees all of this. The policy doesn't
([asymmetric actor-critic](https://arxiv.org/abs/1710.06542)).

What it came up with: go down until the table pushes back, and close while still moving. That works at any height error.

## Does it work?

How often the cube is lifted, of 1000 simulated arms. "Scripted" is the usual way: above, down, close, up.

| | scripted | learned |
|---|---|---|
| a perfect arm | 95% | 99% |
| a careful build | 85% | 99% |
| **a normal build** | **65%** | **96%** |
| a bad build | 49% | 85% |
| a terrible build | 38% | 70% |

A normal build is what it trained on. The bad ones are worse than anything it has seen.

Repeat it with `python learning/pick_test.py`. `build/pick 100` runs the policy in C++ on the finer simulation.

## On the arm

The policy is 22,000 numbers in `policies/pick.net`. `src/picker.cpp` runs it, without any library.
