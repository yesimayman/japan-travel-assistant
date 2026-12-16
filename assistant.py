"""Terminal version of the Japan Travel Planner.

Run:  python assistant.py
(For the web version run:  streamlit run app.py)
Needs the environment variable GEMINI_API_KEY (see README).
"""

from __future__ import annotations

import planner


def main() -> None:
    collection, llm = planner.connect()
    conversation = planner.Conversation()
    print("Japan Travel Planner - tell me about your trip (type 'quit' to exit)\n")

    while True:
        message = input("You: ").strip()
        if message.lower() in {"quit", "exit", "q"}:
            break
        if not message:
            continue

        reply = planner.respond(collection, llm, conversation, message)
        print(f"\nAssistant: {reply.text}\n")
        if reply.sources:
            print("Sources: " + ", ".join(reply.sources) + "\n")


if __name__ == "__main__":
    main()
