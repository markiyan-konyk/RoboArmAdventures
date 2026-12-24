# Control

Every program does the same thing: 50 times a second, it says where the seven joints should be.
`Arm::step` gives that to the MuJoCo simulation and, with `--real`, to the Nano as well.
So everything can be tried on the screen first, and the real arm gets exactly the same commands.

```
program ── joint angles, every 20 ms ──┬── MuJoCo ── window or video
                                       └── USB ── Nano ── PCA9685 ── nine servos
```

The servos don't report back. The program knows what it asked for, never what it got.
That one fact shapes everything else in this project.

## The parts

| File | What it does |
|---|---|
| `src/arm` | the simulation, the real arm, the window, the options |
| `src/ik` | inverse kinematics |
| `src/hand` | straight lines, picking things up and putting them down |
| `src/nano` | the USB link |
| `src/network` | runs the trained networks: linear layers and a GRU, no library |
| `src/picker` | the learned grasp ([how](pick.md)) |
| `src/mood`, `src/creature` | the learned moods ([how](moods.md)) |
| `src/table`, `src/messages` | what the webcam sees ([how](camera.md)) |

## Inverse kinematics

Damped least squares on MuJoCo's Jacobian: take the smallest joint move that brings the hand closer, repeat.

- A joint at the end of its range is taken out, and the others make up for it.
- If it gets stuck, it starts again from three other poses and keeps the best result.
- `follow` takes one soft step per tick instead. It's less exact, but it stays smooth near singularities.

`build/check` compares the model with the CAD, solves a thousand random poses and tries the learned grasp.

## Coming to rest

Ctrl-C, closing the window and the end of a program all do the same: go home, then switch the servos off.
