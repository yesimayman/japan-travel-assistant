"""Step 1 - Data collection.

Downloads travel guides for the destinations in config.py from Wikivoyage
(free, open-licensed travel guide) and saves each one as JSON in data/.

Run:  python fetch_data.py
"""

from __future__ import annotations

import json
import os
import time

import requests

import config

API_URL = "https://en.wikivoyage.org/w/api.php"


def fetch_article(title: str) -> str | None:
    """Return the plain-text content of a Wikivoyage page, or None if missing."""
    params = {
        "action": "query",
        "prop": "extracts",
        "explaintext": 1,          # plain text instead of HTML
        "redirects": 1,            # follow redirects (e.g. "Mt Fuji" -> "Mount Fuji")
        "titles": title,
        "format": "json",
    }
    response = requests.get(
        API_URL, params=params, headers={"User-Agent": config.USER_AGENT}, timeout=30
    )
    response.raise_for_status()
    pages = response.json()["query"]["pages"]
    page = next(iter(pages.values()))
    return page.get("extract") or None


def main() -> None:
    os.makedirs(config.DATA_DIR, exist_ok=True)

    for title in config.DESTINATIONS:
        text = fetch_article(title)
        if text is None:
            print(f"  ! not found: {title}")
            continue

        path = os.path.join(config.DATA_DIR, f"{title.replace(' ', '_')}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"city": title, "text": text}, f, ensure_ascii=False)
        print(f"  saved {title} ({len(text):,} characters)")

        time.sleep(0.5)  # be polite to the Wikimedia servers

    print("Done. Next step: python build_index.py")


if __name__ == "__main__":
    main()
