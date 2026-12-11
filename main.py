
import os
import json
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

STORES = [
    "nike.com/it",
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
]

BLOCKED = [
    "stockx", "goat.com", "klekt", "flight club",
    "stadium goods", "alias.org", "ebay.", "vinted",
    "grailed", "marketplace", "resell"
]

STATE_FILE = "state.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
}

def send_telegram(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    response = requests.post(
        url,
        data={"chat_id": CHAT_ID, "text": message, "disable_web_page_preview": False},
        timeout=20
    )
    response.raise_for_status()

def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()

def save_state(seen):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, indent=2)

def search_store(domain):
    query = f'site:{domain} ("Travis Scott" OR "Cactus Jack") ("Jordan 1" OR "Air Jordan 1")'
    url = "https://www.bing.com/search?q=" + quote(query)
    response = requests.get(url, headers=HEADERS, timeout=25)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    results = []

    for item in soup.select("li.b_algo"):
        link = item.select_one("h2 a")
        if not link:
            continue

        title = link.get_text(" ", strip=True)
        href = link.get("href", "")
        snippet = item.get_text(" ", strip=True)
        combined = f"{title} {href} {snippet}".lower()

        if not href.startswith("http"):
            continue
        if any(word in combined for word in BLOCKED):
            continue
        if not any(word in combined for word in ["travis", "cactus jack"]):
            continue
        if not any(word in combined for word in ["jordan 1", "jordan 1 high", "jordan 1 low", "air jordan 1"]):
            continue

        results.append((title, href))

    return results

def main():
    seen = load_state()
    new_seen = set(seen)
    alerts = []

    for store in STORES:
        try:
            for title, link in search_store(store):
                if link not in seen:
                    alerts.append((store, title, link))
                    new_seen.add(link)
            time.sleep(2)
        except Exception as error:
            print(f"Errore su {store}: {error}")

    for store, title, link in alerts:
        message = (
            "👟 POSSIBILE OCCASIONE RETAIL – TRAVIS SCOTT JORDAN 1\n\n"
            f"Negozio: {store}\n"
            f"Risultato: {title}\n"
            f"{link}\n\n"
            "⚠️ Verifica manualmente prezzo retail, taglie e disponibilità."
        )
        try:
            send_telegram(message)
            print(f"Avviso inviato: {link}")
        except Exception as error:
            print(f"Errore Telegram: {error}")

    save_state(new_seen)
    print(f"Controllo terminato. Nuovi risultati: {len(alerts)}")

if __name__ == "__main__":
    main()
