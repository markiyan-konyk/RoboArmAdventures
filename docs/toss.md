# Throwing

`toss` throws a cube into a mug 24 to 36 cm away. The arm itself reaches 22 cm at most.

A throw is ten numbers: where the shoulder, elbow and wrist start and end, how long the swing takes,
when the elbow and the wrist follow, and when the fingers open.

`learning/toss.py` finds them with the cross-entropy method: try 64 throws, keep the best 8, try more like those.
Every throw is tried on 16 arms with other joint errors, servos, delays and grips, so a throw that only works
on a perfect arm loses. Four distances are learned, and the ones in between are blended.

In the mug, of 1024 throws on simulated arms that are a little wrong:

| 24 cm | 28 cm | 32 cm | 36 cm |
|---|---|---|---|
| 100% | 100% | 88% | 88% |

An arm that misses, misses the same way every time. So on the real arm, turn the mug or change the number until it lands,
and it should keep landing.

There's no network here. For one motion with one goal, ten numbers are enough.
