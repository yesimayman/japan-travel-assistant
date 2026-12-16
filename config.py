"""Central settings for the Japan Travel Assistant.

Everything you may want to tweak lives here, so the other scripts stay clean.
"""

# Destinations to download from Wikivoyage (page titles on en.wikivoyage.org).
# Add or remove places freely, then re-run fetch_data.py and build_index.py.
DESTINATIONS = [
    "Tokyo",
    "Kyoto",
    "Osaka",
    "Nara",
    "Hiroshima",
    "Miyajima",
    "Hakone",
    "Nikko",
    "Kanazawa",
    "Takayama",
    "Sapporo",
    "Fukuoka",
    "Okinawa",
    "Kamakura",
    "Mount Fuji",
]

# Folders
DATA_DIR = "data"        # raw downloaded articles (JSON)
DB_DIR = "chroma_db"     # local vector database
COLLECTION_NAME = "japan_travel"

# Chunking: how many characters per text chunk stored in the vector database
CHUNK_SIZE = 800

# Retrieval: how many chunks to give the LLM as context for each question
TOP_K = 12

# LLM settings (Google Gemini). Model names change often: if this one is not
# available, pick a current "flash" model from https://aistudio.google.com
GEMINI_MODEL = "gemini-3.5-flash-lite"

# Backup models tried in order if the main one is busy
FALLBACK_MODELS = ["gemini-4-hydrogen", "gemini-3.8-flash"]

# Stop waiting for an answer after this many seconds
TIMEOUT_SECONDS = 60

# Wikimedia asks every script to identify itself with a User-Agent.
# Put your own name/e-mail here.
USER_AGENT = "JapanTravelAssistant/0.1 (student project; yesimayman35@gmail.com)"
