
import os
import json
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus, urlparse

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

STATE_FILE = "state.json"

STORES = [
    "nike.com",
    "travisscott.com",
    "oneblockdown.it",
    "slamjam.com",
    "endclothing.com",
    "bstn.com",
    "afew-store.com",
    "overkillshop.com",
    "footdistrict.com",
    "sivasdescalzo.com",
    "sns.com",
    "footpatrol.com",
    "sevenstore.com",
    "solebox.com",
    "asphaltgold.com",
    "footshop.com",
    "oqium.com",
    "back-door.it",
    "kith.com",
    "nakedcph.com",
    "43einhalb.com",
]

BLOCKED = [
    "stockx", "goat.com", "klekt", "flightclub",
    "stadiumgoods", "alias.org", "ebay.", "vinted",
    "grailed", "depop", "resell", "marketplace",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
}

SEARCH_TERMS = [
    '"Travis Scott" "Jordan 1 High"',
    '"Travis Scott" "Jordan 1 Low"',
    '"Cactus Jack" "Air Jordan 1"',
    '"Travis Scott" "Air Jordan 1"',
]

def telegram(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    r = requests.post(
        url,
        data={"chat_id": CHAT_ID, "text": message},
        timeout=20
    )
    r.raise_for_status()

def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()

def save_state(seen):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, indent=2)

def search_bing(store, term):
    query = f"site:{store} {term} (buy OR shop OR release OR raffle OR available)"
    url = "https://www.bing.com/search?q=" + quote_plus(query)

    response = requests.get(url, headers=HEADERS, timeout=25)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    found = []

    for result in soup.select("li.b_algo"):
        link = result.select_one("h2 a")
        if not link:
            continue

        title = link.get_text(" ", strip=True)
        href = link.get("href", "")
        snippet = result.get_text(" ", strip=True)
        text = f"{title} {href} {snippet}".lower()

        if not href.startswith("http"):
            continue

        if any(word in text for word in BLOCKED):
            continue

        if not any(word in text for word in ["travis", "cactus jack"]):
            continue

        if not any(word in text for word in ["jordan 1", "air jordan 1"]):
            continue

        # Scarta pagine chiaramente editoriali o informative
        excluded = [
            "news", "blog", "review", "history",
            "release date", "rumor", "rumour"
        ]
        if any(word in text for word in excluded):
            continue

        found.append((title, href))

    return found

def main():
    seen = load_state()
    updated = set(seen)
    alerts = []

    for store in STORES:
        for term in SEARCH_TERMS:
            try:
                results = search_bing(store, term)

                for title, link in results:
                    if link not in seen:
                        alerts.append((store, title, link))
                        updated.add(link)

                print(f"Controllato: {store} - {term}")
                time.sleep(2)

            except Exception as error:
                print(f"Errore {store}: {error}")

    for store, title, link in alerts:
        message = (
            "👟 POSSIBILE RETAIL TRAVIS SCOTT x JORDAN 1\n\n"
            f"Negozio: {store}\n"
            f"Prodotto: {title}\n\n"
            f"{link}\n\n"
            "Controlla prezzo, venditore e taglie sul sito ufficiale."
        )

        try:
            telegram(message)
            print(f"Telegram inviato: {link}")
        except Exception as error:
            print(f"Errore Telegram: {error}")

    save_state(updated)
    print(f"Controllo terminato. Nuovi risultati: {len(alerts)}")

if __name__ == "__main__":
    main()

