# 🗾 Japan Travel Planner (RAG + LLM)

![Japan Travel Planner screenshot](screenshot.png)

A conversational **Retrieval-Augmented Generation (RAG)** app that plans personalised trips to Japan.

It chats with the traveller to collect their preferences (trip length, area, interests), retrieves matching passages from a travel-guide knowledge base stored in a **vector database**, and asks an LLM to write a realistic day-by-day itinerary **grounded only in that context**, with the sources it used. Available as a web app (Streamlit) and in the terminal.

## How it works

```
 Wikivoyage API ──► fetch_data.py ──► build_index.py
                                      split by guide section ("See", "Eat", "Get in"...)
                                      → chunks → embeddings → ChromaDB (+ city/section metadata)

 Traveller message
   │
   ▼
 1. Understand   LLM with structured JSON output → {days, cities, interests}
   │             (regions like "Kansai" are mapped to cities; unknown places are dropped)
   ▼
 2. Ask          something essential missing? → ask a follow-up question
   │
   ▼
 3. Retrieve     one vector search per (city × interest), filtered by city metadata,
   │             plus one transport search per city
   ▼
 4. Generate     grounded prompt + chat history → Gemini → itinerary + sources
```

| File | What it does |
|---|---|
| `fetch_data.py` | Downloads travel guides for 15 Japanese destinations from the Wikivoyage API |
| `build_index.py` | Section-aware chunking, embeddings and storage in ChromaDB with `city` / `section` metadata |
| `planner.py` | Core logic: preference extraction, follow-up questions, retrieval, grounded generation, model fallback |
| `app.py` | Streamlit chat interface with a live "trip profile" sidebar |
| `assistant.py` | Same assistant in the terminal |
| `config.py` | Destinations, regions, retrieval and model settings |

## Tech stack

Python · ChromaDB (vector database, `all-MiniLM-L6-v2` embeddings) · Google Gemini API (`google-genai`, structured outputs) · Streamlit · Pydantic · Wikivoyage / MediaWiki API

## Run it

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

export GEMINI_API_KEY="your-key"     # free key from https://aistudio.google.com

python fetch_data.py                 # 1. download data
python build_index.py                # 2. build the vector database
streamlit run app.py                 # 3. web app  (or: python assistant.py)
```

Example conversation:

```
You:        I love temples and street food
Assistant:  How many days will you spend in Japan?
You:        5 days, Kansai
Assistant:  Day 1 – Kyoto ... Day 4 – Nara ... Day 5 – Osaka ...
```

## What I learned while building it

| Problem I observed | What I did |
|---|---|
| A single search for "temples and local food" returned mostly food chunks, so the plan had no temples | Split retrieval into one search per **city × interest** (query decomposition) |
| Itineraries jumped across far-apart cities (5 cities in 5 days) | The assistant now **asks for the area first** and filters the vector search by city metadata; the prompt enforces a realistic route |
| Too few retrieved chunks left gaps in the answer (tested top-k 6 vs 12) | More context per city, balanced against prompt length, latency and cost |
| The main LLM was often overloaded (HTTP 503) and requests hung | Added a request **timeout**, retries and **automatic fallback** to backup models; picked a light model with higher free-tier limits as the main one |
| A new `tokenizers` 1.0 release broke ChromaDB's embedding function | Found it from the stack trace and **pinned the version** in `requirements.txt` |
| An LLM may return cities we have no data for | Its JSON output is **validated** against the list of available destinations |

## Possible improvements

- Evaluate retrieval quality (e.g. precision@k on a small set of test questions)
- Hybrid (keyword + vector) search and a re-ranking step
- A structured itinerary database (past trips) next to the travel guides
- Deploy the web app (e.g. Streamlit Community Cloud)

## Data & license

Travel content from [Wikivoyage](https://en.wikivoyage.org), available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

---
*Personal project by Yeşim Ayman – MSc Data Science and Engineering, Politecnico di Torino.*
