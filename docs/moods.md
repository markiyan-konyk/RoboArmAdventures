# Moods

`alive` doesn't play recordings. A network makes up new motion all the time, in the mood you ask for.

## Where it comes from

People. The [Bandai Namco motion dataset](https://github.com/BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset)
has actors who walk, run, bow and wave in 15 moods. `learning/people.py` keeps only this:

- where the head is and how it's turned, as if the body stood still
- how far the hands are from the chest

The head becomes the arm's hand, scaled down and a little exaggerated. The hands open the gripper.
Sad people let their head hang by 38°, proud ones lift it by 12°. That survives the change of body.

## How it works

Flow matching ([Lipman et al., 2022](https://arxiv.org/abs/2210.02747)), the method behind robot policies like π0.
The network sees noise, the last 0.6 s of motion and the mood, and learns which way to push the noise
so that it becomes the next 1.3 s. In use, ten small pushes make a piece of motion.
Each push is one 20 ms tick, so the arm thinks while it moves.

Halfway through a piece it makes the next one. That's why the mood can change at any moment.

It leans twice as far towards the mood as it learned to (classifier-free guidance,
[Ho and Salimans, 2022](https://arxiv.org/abs/2207.12598)).

## Does it work?

A second network learned to tell the moods apart on recordings of people. Then it had to judge.

| | recognised |
|---|---|
| the arm | 85% |
| people, in recordings it hasn't seen | 30% |
| by chance | 8% |

So the arm moves like the people it learned from, but the judge isn't a good one yet: with about a minute of data per mood,
it knows the recordings better than the moods. It's surest about angry, proud and shy, and least about calm and lively.

The motion itself is new. The nearest recording is about as far away as two different recordings are from each other.

| | |
|---|---|
| data | 20 minutes of motion |
| network | 3 layers of 512, 0.7 million weights |
| training | 15 minutes on two CPU cores |

The dataset may only be used for non-commercial work (CC BY-NC 4.0), so this goes for `policies/moods.net` too.
