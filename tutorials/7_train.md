# 7. Train your own

All the networks are already in `policies/`. This is how to make them again, or better ones.

```
source venv/bin/activate
cd learning
```

| | Command | Time on 2 CPU cores |
|---|---|---|
| the grasp | `python pick.py --minutes 60` | 60 min |
| the broken arm | `python adapt.py --minutes 16` | 16 min |
| the moods | `python moods.py --minutes 15` | 15 min |
| finding cubes | `python eyes.py --minutes 28` | 35 min |
| the throw | `python toss.py` | 20 min |

Each one prints how it's doing and writes to `policies/` by itself. The C++ programs use the new file right away.

## Check it

```
python pick_test.py       # the learned grasp against a scripted one
python adapt_test.py      # the learned reach against textbook controllers
../build/pick 100
```

## Change it

| Want | Change |
|---|---|
| an arm that's more crooked | `offset` in `Pick.restart`, `pick.py` |
| a bigger cube | `size` in the same place |
| a grasp that's more careful | the last lines of the reward in `Pick.step` |
| a longer forearm in `adapt` | `stretch` in `Bodies` |
| other moods | `NAMES` in `moods.py` |
| go on from the last grasp | `python pick.py --start ../policies/pick.pt` |
