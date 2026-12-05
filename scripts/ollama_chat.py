#!/usr/bin/env python3
"""Minimal test client for a local Qwen model served by Ollama.

Usage:
  python3 scripts/ollama_chat.py "Your question here"        # one question
  python3 scripts/ollama_chat.py                         # interactive chat (exit with Ctrl-D)
  python3 scripts/ollama_chat.py --tools                 # tool-calling demo
  python3 scripts/ollama_chat.py --think "Question"         # let the model reason first

Talks to Ollama's OpenAI-compatible API, so the same code works against
any OpenAI-compatible endpoint by changing BASE_URL / MODEL.
"""
import json
import os
import sys
import time
import urllib.request

BASE_URL = os.environ.get("BASE_URL", "http://localhost:11434/v1")
MODEL = os.environ.get("MODEL", "qwen3:8b")


def chat(messages, tools=None, think=False):
    body = {"model": MODEL, "messages": messages}
    if not think:
        body["reasoning_effort"] = "none"  # turns off Qwen3's hidden reasoning
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(
        f"{BASE_URL}/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    start = time.time()
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.load(resp)
    elapsed = time.time() - start
    toks = data["usage"]["completion_tokens"]
    print(f"  [{toks} tokens, {elapsed:.1f}s, {toks / elapsed:.1f} tok/s]", file=sys.stderr)
    return data["choices"][0]["message"]


# --- Tool-calling demo -------------------------------------------------------
def get_weather(city):
    return {"city": city, "temp_c": 3, "conditions": "overcast"}  # fake data


TOOLS = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get the current weather for a city.",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
        },
    },
}]


def tools_demo(think):
    messages = [{"role": "user", "content": "What is the weather like in Gothenburg?"}]
    msg = chat(messages, TOOLS, think)
    calls = msg.get("tool_calls") or []
    if not calls:
        print("The model did not call a tool:", msg.get("content"))
        return
    messages.append(msg)
    for call in calls:
        args = json.loads(call["function"]["arguments"])
        print(f"-> The model calls {call['function']['name']}({args})")
        result = get_weather(**args)
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})
    print(chat(messages, TOOLS, think)["content"].strip())


# --- Main --------------------------------------------------------------------
def main():
    args = sys.argv[1:]
    think = "--think" in args
    args = [a for a in args if a != "--think"]

    if "--tools" in args:
        tools_demo(think)
    elif args:
        print(chat([{"role": "user", "content": " ".join(args)}], think=think)["content"].strip())
    else:
        history = []
        print(f"Chatting with {MODEL}. Exit with Ctrl-D.")
        while True:
            try:
                q = input("\n> ")
            except EOFError:
                break
            history.append({"role": "user", "content": q})
            reply = chat(history, think=think)
            history.append(reply)
            print(reply["content"].strip())


if __name__ == "__main__":
    main()
