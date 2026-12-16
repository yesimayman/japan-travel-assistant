# 🗾 Japan Travel Assistant (RAG + LLM)

A small **Retrieval-Augmented Generation (RAG)** application that suggests personalised travel itineraries for Japan through a chat interface.

Instead of letting the LLM answer from its general knowledge (and possibly invent places), the assistant first **retrieves** relevant passages from a travel-guide knowledge base stored in a **vector database**, then asks the LLM to build the itinerary **only from that context**, and shows which sources it used.

## How it works

```
 Wikivoyage articles ──► fetch_data.py ──► data/*.json
                                              │
                                              ▼
                     build_index.py: split by guide section ("See", "Do", "Eat"...)
                                     → chunks → embeddings → ChromaDB (chroma_db/)
                                              │
 User request ──► assistant.py ──► retrieve top-k similar chunks
                                              │
                                              ▼
                     prompt = instructions + retrieved context + chat history
                                              │
                                              ▼
                                  Gemini LLM → itinerary + sources
```

| Step | File | What it does |
|---|---|---|
| 1. Data collection | `fetch_data.py` | Downloads travel guides for 15 Japanese destinations from the Wikivoyage API |
| 2. Indexing | `build_index.py` | Splits articles by section, chunks them, embeds them and stores them in ChromaDB with `city` / `section` metadata |
| 3. Assistant | `assistant.py` | Chat loop: semantic retrieval → prompt construction → LLM generation → cited sources |
| Settings | `config.py` | Destinations, chunk size, top-k, model name |

## Tech stack

- **Python**
- **ChromaDB** – local vector database (embeddings with its built-in `all-MiniLM-L6-v2` model)
- **Google Gemini API** (`google-genai`) – LLM for generation
- **Wikivoyage / MediaWiki API** – open travel-guide data

## Run it

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

export GEMINI_API_KEY="your-key"     # free key from https://aistudio.google.com

python fetch_data.py                 # 1. download data
python build_index.py                # 2. build the vector database
python assistant.py                  # 3. chat
```

Example request:

```
You: I have 5 days, I love temples and gardens and I want to try local food. Where should I go?
```

## Design choices

- **Section-aware chunking:** chunks never mix sections (e.g. "Eat" with "See"), and each chunk is prefixed with its city and section, which makes retrieval more precise.
- **Grounded answers:** the prompt tells the model to use only the retrieved context and to say when information is missing, which reduces hallucinations.
- **Transparency:** every answer lists the guide sections it was based on.

## Possible improvements

- Evaluate retrieval quality (e.g. precision@k on a small set of test questions)
- Metadata filtering (e.g. only search the cities the user mentions)
- Better embedding model or hybrid (keyword + vector) search
- Web interface (Streamlit / Gradio)

## Data & license

Travel content from [Wikivoyage](https://en.wikivoyage.org), available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

---
*Personal project by Yeşim Ayman – MSc Data Science and Engineering, Politecnico di Torino.*
