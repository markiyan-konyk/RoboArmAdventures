# 8. Train with LeRobot

[LeRobot](https://github.com/huggingface/lerobot) trains the policies everyone talks about: ACT, diffusion, SmolVLA, π0.
They need demonstrations. Here the simulation makes them, so nobody has to.

You need a graphics card for this. The ACT part has been run for a few steps to check that it works,
the SmolVLA part not at all yet. LeRobot wants its own environment:

```
python3 -m venv lerobot
source lerobot/bin/activate
pip install "lerobot[training,smolvla]" mujoco==4.2.0
cd learning
```

## ACT, from nothing

```
python to_lerobot.py --episodes 500 --alone --save cube
lerobot-train --dataset.repo_id=roboarm/cube --dataset.root=cube \
    --policy.type=act --policy.chunk_size=32 --policy.n_action_steps=16 --policy.push_to_hub=false \
    --batch_size=16 --steps=50000 --output_dir=outputs/act --trackio.enable=false
```

Try it in the simulation:

```
python lerobot_test.py outputs/act/checkpoints/last/pretrained_model --alone
```

## SmolVLA, pretrained

[SmolVLA](https://huggingface.co/docs/lerobot/smolvla) has already seen many robots, and it reads.
These episodes have three cubes and say which one to take: "pick up the red cube".

```
python to_lerobot.py --episodes 1000 --save cubes
lerobot-train --dataset.repo_id=roboarm/cubes --dataset.root=cubes \
    --policy.path=lerobot/smolvla_base --policy.empty_cameras=2 --policy.n_action_steps=16 --policy.push_to_hub=false \
    --rename_map='{"observation.images.above": "observation.images.camera1"}' \
    --batch_size=8 --steps=20000 --output_dir=outputs/smolvla --trackio.enable=false
python lerobot_test.py outputs/smolvla/checkpoints/last/pretrained_model
```

Out of memory? Halve the batch size.

## On the arm

Show the webcam the table first ([see and grab](5_see.md)). Then, in two terminals:

```
build/follow --real
```
```
source lerobot/bin/activate
python vision/policy.py learning/outputs/smolvla/checkpoints/last/pretrained_model --task "pick up the red cube"
```
