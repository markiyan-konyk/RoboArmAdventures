# 9. Talk to it

A language model on your own computer turns what you type into things the arm can do.

1. Install [Ollama](https://ollama.com), then `ollama pull qwen3:8b`. It fits on an 8 GB graphics card.
2. In two terminals:

   ```
   build/friend --real
   ```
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
It can look at you at the same time: `python vision/look.py --camera 1` with a second webcam.
