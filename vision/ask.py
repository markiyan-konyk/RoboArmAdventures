"""Talk to the arm: python vision/ask.py "give me the red cube, you look sad"

A language model on this computer turns what you say into things the arm can do. Start build/friend first, and
Ollama (ollama.com) with: ollama pull qwen3:8b. For real cubes, keep python vision/cubes.py running too."""
import argparse
import json
import socket
import urllib.request

import link

MOODS = ["calm", "happy", "sad", "angry", "tired", "proud", "shy", "playful", "lively", "musical", "old", "giant", "dancing"]
COLOURS = ["red", "orange", "yellow", "green", "blue", "purple"]
RULES = """You are a small, friendly robot arm on a desk. You can't speak, only move. Answer what the person says with
a list of steps. Nod for yes, shake for no, and pick the mood that fits. You can give a cube to the person or put
it to the left, to the right or in the middle of the table. Never do anything with a cube unless they ask."""


def step(what, **fields):
    properties = {"do": {"const": what}} | {name: {"enum": options} for name, options in fields.items()}
    return {"type": "object", "properties": properties, "required": list(properties)}


STEPS = {"type": "object", "required": ["steps"], "properties": {"steps": {"type": "array", "items": {"anyOf": [
    step("mood", mood=MOODS), step("nod"), step("shake"), step("give", colour=COLOURS),
    step("put", colour=COLOURS, place=["left", "right", "middle"])]}}}}


def think(messages, options):
    request = {"model": options.model, "messages": messages, "format": STEPS, "stream": False, "think": False,
               "options": {"temperature": 0.3}}
    call = urllib.request.Request(options.server + "/api/chat", json.dumps(request).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(call, timeout=120) as answer:
        return json.load(answer)["message"]["content"]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("say", nargs="?", help="without this it's a conversation")
    parser.add_argument("--model", default="qwen3:8b")
    parser.add_argument("--server", default="http://localhost:11434")
    options = parser.parse_args()
    ears = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ears.bind(("127.0.0.1", 5006))
    ears.settimeout(90)

    messages = [{"role": "system", "content": RULES}]
    while True:
        messages.append({"role": "user", "content": options.say or input("> ")})
        plan = think(messages, options)
        messages.append({"role": "assistant", "content": plan})
        for todo in json.loads(plan)["steps"]:
            print(" ", *todo.values())
            if todo["do"] == "mood":
                link.tell("mood", todo["mood"])
                continue
            link.tell("do", *todo.values())
            answer = ears.recv(200).decode()
            if answer != "done":
                print("  " + answer)
                messages.append({"role": "user", "content": f"(It didn't work: {answer})"})
                break
        if options.say:
            return


if __name__ == "__main__":
    main()
