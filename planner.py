"""Core logic of the travel planner, shared by the terminal (assistant.py)
and the web app (app.py).

One conversation turn:
  1. Understand: an LLM call with structured (JSON) output turns the message
     into trip preferences: days, cities, interests.
  2. Ask: if something essential is missing, ask a follow-up question
     instead of guessing.
  3. Retrieve: search the vector database city by city and interest by
     interest, so every part of the request gets relevant context.
  4. Generate: ask the LLM for an itinerary grounded in that context only.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import chromadb
from google import genai
from google.genai import types
from pydantic import BaseModel

import config


class TripPreferences(BaseModel):
    """What we know about the trip so far (filled in by the LLM)."""

    days: int | None = None
    cities: list[str] = []
    interests: list[str] = []
    open_to_suggestions: bool = False


@dataclass
class Conversation:
    prefs: TripPreferences = field(default_factory=TripPreferences)
    history: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class Reply:
    text: str
    sources: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- setup

def connect():
    """Open the vector database and create the Gemini client."""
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
    return collection, llm


def call_llm(llm, prompt: str, generation_config=None):
    """Ask the main model; if it is busy or too slow, fall back to the next one."""
    for model in [config.GEMINI_MODEL, *config.FALLBACK_MODELS]:
        try:
            return llm.models.generate_content(
                model=model, contents=prompt, config=generation_config
            )
        except Exception as error:  # busy server, timeout, unknown model...
            print(f"  [{model} failed: {type(error).__name__}] trying next model...")
    return None


def short_history(history: list[tuple[str, str]], max_chars: int = 400) -> str:
    """Last few turns, with long answers shortened to save tokens."""
    lines = []
    for question, answer in history[-3:]:
        lines.append(f"Traveller: {question}")
        lines.append(f"Assistant: {answer[:max_chars]}")
    return "\n".join(lines) or "(none)"


# --------------------------------------------------- 1. understand the request

EXTRACTION_PROMPT = """You keep track of the preferences of a traveller planning a trip to Japan.

Available cities (use these exact names): {cities}
Regions and their cities: {regions}

Current preferences (JSON): {current}
Conversation so far:
{history}
New message: {message}

Return the UPDATED preferences as JSON:
- days: length of the trip in days, or null if it was never mentioned
- cities: cities the traveller wants to visit, only from the available list.
  If they name a region, use its cities. Leave out places we have no guide for.
- interests: short keywords, e.g. "temples", "food", "nature", "nightlife",
  "shopping", "history", "art", "onsen"
- open_to_suggestions: true if they ask you to choose the destinations
Keep earlier values unless the new message changes them."""


def update_preferences(llm, conv: Conversation, message: str) -> TripPreferences:
    regions = "; ".join(f"{r}: {', '.join(c)}" for r, c in config.REGIONS.items())
    prompt = EXTRACTION_PROMPT.format(
        cities=", ".join(config.DESTINATIONS),
        regions=regions,
        current=conv.prefs.model_dump_json(),
        history=short_history(conv.history),
        message=message,
    )
    response = call_llm(
        llm,
        prompt,
        types.GenerateContentConfig(
            response_mime_type="application/json", response_schema=TripPreferences
        ),
    )
    if response is None:
        return conv.prefs
    try:
        prefs = response.parsed
        if not isinstance(prefs, TripPreferences):
            prefs = TripPreferences.model_validate_json(response.text)
    except Exception:
        return conv.prefs  # keep what we had rather than crash

    # Never trust the LLM blindly: keep only cities we actually have guides for
    known = {city.lower(): city for city in config.DESTINATIONS}
    prefs.cities = list(dict.fromkeys(known[c.lower()] for c in prefs.cities if c.lower() in known))
    prefs.interests = list(dict.fromkeys(i.lower() for i in prefs.interests))
    return prefs


# ------------------------------------------------------ 2. ask what is missing

def follow_up_question(prefs: TripPreferences) -> str | None:
    if prefs.days is None:
        return "How many days will you spend in Japan?"
    if not prefs.cities and not prefs.open_to_suggestions:
        regions = "\n".join(f"- **{r}**: {', '.join(c)}" for r, c in config.REGIONS.items())
        return (
            "Which area would you like to visit? I have travel guides for:\n\n"
            f"{regions}\n\nYou can also say \"you choose\"."
        )
    return None


def choose_cities(prefs: TripPreferences) -> list[str]:
    if prefs.cities:
        return prefs.cities
    for max_days, route in config.SUGGESTED_ROUTES:
        if prefs.days <= max_days:
            return route
    return config.SUGGESTED_ROUTES[-1][1]


# ------------------------------------------------------------- 3. retrieve

def retrieve(collection, cities: list[str], interests: list[str]) -> list[dict]:
    """Search each city separately, once per interest, plus once for transport.

    A single search for "temples and food" tends to return only food chunks,
    or only chunks from one city. Splitting the query and filtering by city
    metadata makes sure every city and every interest gets some context.
    """
    queries = (interests or config.DEFAULT_INTERESTS)[: config.MAX_INTERESTS]
    chunks, seen = [], set()
    for city in cities:
        searches = [(q, config.CHUNKS_PER_QUERY) for q in queries]
        searches.append(("getting there and getting around by train", 1))
        for query, k in searches:
            result = collection.query(query_texts=[query], n_results=k, where={"city": city})
            for doc_id, text, meta in zip(
                result["ids"][0], result["documents"][0], result["metadatas"][0]
            ):
                if doc_id not in seen:
                    seen.add(doc_id)
                    chunks.append({"text": text, "city": meta["city"], "section": meta["section"]})
    return chunks


# ------------------------------------------------------------- 4. generate

PLANNER_INSTRUCTIONS = """You are a friendly travel planner specialised in Japan.
Write a day-by-day itinerary for this trip:
- Length: {days} days
- Cities: {cities}{chosen_note}
- Interests: {interests}

Rules:
- Use ONLY the travel-guide excerpts in CONTEXT for places, prices and tips.
  If something is missing from the context, say so instead of inventing it.
- Keep the route realistic: group consecutive days by city, never go back and
  forth, and mention the transfer between cities when the context explains it.
- If there are too many cities for the number of days, drop some and say why.
- For every day, say which city it is in.
- End with one short question offering to adjust the plan."""


def build_prompt(prefs, cities, chunks, history, message) -> str:
    chosen_note = "" if prefs.cities else " (classic route chosen by you, say so)"
    instructions = PLANNER_INSTRUCTIONS.format(
        days=prefs.days,
        cities=", ".join(cities),
        chosen_note=chosen_note,
        interests=", ".join(prefs.interests or config.DEFAULT_INTERESTS),
    )
    context = "\n\n---\n\n".join(c["text"] for c in chunks)
    return (
        f"{instructions}\n\nCONTEXT:\n{context}\n\n"
        f"CONVERSATION SO FAR:\n{short_history(history, max_chars=1500)}\n\n"
        f"LATEST MESSAGE:\n{message}"
    )


# ----------------------------------------------------------------- one turn

def respond(collection, llm, conv: Conversation, message: str) -> Reply:
    conv.prefs = update_preferences(llm, conv, message)

    question = follow_up_question(conv.prefs)
    if question:
        conv.history.append((message, question))
        return Reply(question)

    cities = choose_cities(conv.prefs)
    chunks = retrieve(collection, cities, conv.prefs.interests)
    prompt = build_prompt(conv.prefs, cities, chunks, conv.history, message)
    response = call_llm(llm, prompt)
    if response is None or not response.text:
        return Reply("All models are busy right now, please try again in a minute.")

    conv.history.append((message, response.text))
    sources = sorted({f"{c['city']} ({c['section']})" for c in chunks})
    return Reply(response.text, sources)
