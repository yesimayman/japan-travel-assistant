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

# Regions shown to the traveller, and used to understand "Kansai", "Tokyo area"...
REGIONS = {
    "Tokyo area": ["Tokyo", "Kamakura", "Hakone", "Nikko", "Mount Fuji"],
    "Kansai": ["Kyoto", "Osaka", "Nara"],
    "Hiroshima area": ["Hiroshima", "Miyajima"],
    "Central Japan": ["Kanazawa", "Takayama"],
    "Hokkaido": ["Sapporo"],
    "Kyushu & Okinawa": ["Fukuoka", "Okinawa"],
}

# Classic routes used when the traveller says "you choose": (max days, cities)
SUGGESTED_ROUTES = [
    (4, ["Kyoto", "Nara", "Osaka"]),
    (7, ["Tokyo", "Kyoto", "Nara"]),
    (99, ["Tokyo", "Hakone", "Kyoto", "Nara", "Hiroshima", "Miyajima"]),
]

# Used when the traveller does not mention any interest
DEFAULT_INTERESTS = ["main sights", "local food"]

# Folders
DATA_DIR = "data"        # raw downloaded articles (JSON)
DB_DIR = "chroma_db"     # local vector database
COLLECTION_NAME = "japan_travel"

# Chunking: how many characters per text chunk stored in the vector database
CHUNK_SIZE = 800

# Retrieval: chunks fetched for every (city, interest) pair
CHUNKS_PER_QUERY = 2
MAX_INTERESTS = 4

# LLM settings (Google Gemini). Model ids are listed in AI Studio > Rate Limit.
# A light model with high free limits is the main one; the others are backups
# tried in order when it is busy.
GEMINI_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODELS = ["gemini-4-hydrogen", "gemini-3.8-flash"]

# Stop waiting for an answer after this many seconds
TIMEOUT_SECONDS = 20

# Wikimedia asks every script to identify itself with a User-Agent.
# Put your own name/e-mail here.
USER_AGENT = "JapanTravelAssistant/0.1 (student project; yesimayman35@gmail.com)"
