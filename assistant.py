"""Step 3 - The assistant (Retrieval-Augmented Generation).

For every user message:
  1. Retrieve: find the most relevant chunks in the vector database.
  2. Augment: put those chunks into the prompt as context.
  3. Generate: ask the LLM to write an itinerary using ONLY that context.

Run:  python assistant.py
Needs the environment variable GEMINI_API_KEY (see README).
"""

from __future__ import annotations

import chromadb
from google import genai
from google.genai import types

import config

SYSTEM_INSTRUCTIONS = """You are a friendly travel planner specialised in Japan.
Use ONLY the travel-guide excerpts given in CONTEXT to make suggestions.
If the context does not contain enough information, say so honestly instead of
inventing places. When you propose an itinerary, organise it day by day and
mention which city each suggestion comes from."""


def retrieve(collection, question: str, k: int = config.TOP_K) -> list[dict]:
    """Return the k chunks most similar to the question, with their metadata."""
    result = collection.query(query_texts=[question], n_results=k)
    return [
        {"text": text, "city": meta["city"], "section": meta["section"]}
        for text, meta in zip(result["documents"][0], result["metadatas"][0])
    ]


def build_prompt(question: str, chunks: list[dict], history: list[tuple[str, str]]) -> str:
    """Combine instructions, retrieved context, short chat history and the question."""
    context = "\n\n---\n\n".join(c["text"] for c in chunks)
    past = "\n".join(f"User: {q}\nAssistant: {a}" for q, a in history[-3:])
    return (
        f"{SYSTEM_INSTRUCTIONS}\n\n"
        f"CONTEXT:\n{context}\n\n"
        f"CONVERSATION SO FAR:\n{past or '(none)'}\n\n"
        f"USER REQUEST:\n{question}"
    )


def generate(llm, prompt: str) -> str | None:
    """Ask the main model; if it is busy or too slow, fall back to the next one."""
    for model in [config.GEMINI_MODEL, *config.FALLBACK_MODELS]:
        try:
            response = llm.models.generate_content(model=model, contents=prompt)
            return response.text
        except Exception as error:  # busy server, timeout, unknown model...
            print(f"  [{model} failed: {type(error).__name__}] trying next model...")
    return None


def main() -> None:
    db = chromadb.PersistentClient(path=config.DB_DIR)
    collection = db.get_collection(config.COLLECTION_NAME)
    # Reads GEMINI_API_KEY from the environment. Give up on a request after
    # TIMEOUT_SECONDS and retry at most twice, instead of waiting forever.
    llm = genai.Client(
        http_options=types.HttpOptions(
            timeout=config.TIMEOUT_SECONDS * 1000,  # milliseconds
            retry_options=types.HttpRetryOptions(attempts=2),
        )
    )

    history: list[tuple[str, str]] = []
    print("Japan Travel Assistant - describe your trip (type 'quit' to exit)\n")

    while True:
        question = input("You: ").strip()
        if question.lower() in {"quit", "exit", "q"}:
            break
        if not question:
            continue

        chunks = retrieve(collection, question)
        prompt = build_prompt(question, chunks, history)
        answer = generate(llm, prompt)
        if answer is None:
            print("\nAll models are busy right now, please try again in a minute.\n")
            continue

        print(f"\nAssistant: {answer}\n")
        sources = sorted({f"{c['city']} ({c['section']})" for c in chunks})
        print("Sources: " + ", ".join(sources) + "\n")
        history.append((question, answer))


if __name__ == "__main__":
    main()