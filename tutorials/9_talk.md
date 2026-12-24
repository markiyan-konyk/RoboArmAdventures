# 9. Play and talk

For both, start the arm first and give the other program its own terminal:

```
build/friend --real
```

## Rock, paper, scissors

```
source venv/bin/activate
python vision/game.py
```

Hold your hand up in front of the webcam. The arm swings three times, then both show.
Closed is rock, open is paper, half open is scissors. It takes winning and losing personally.

## Ask for things

A language model on your own computer turns what you type into things the arm can do.

1. Install [Ollama](https://ollama.com), then `ollama pull qwen3:8b` (about 5 GB).
2. Start it:

   ```
   source venv/bin/activate
   python vision/ask.py
   ```
3. Say something:

   ```
   > hi, how was your day?
   > give me the blue cube
   > put the red one on the left and be proud of it
   ```

For real cubes, keep `python vision/cubes.py` running in a third terminal ([see and grab](5_see.md) comes first).

This has only been tested with a stand-in for the language model, so expect to change a word or two in `RULES`.
