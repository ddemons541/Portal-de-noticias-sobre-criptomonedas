
import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from urllib.request import Request, urlopen

FEEDS = [
    {
        "name": "Google News",
        "url": "https://news.google.com/rss/search?q=criptomonedas+OR+bitcoin+OR+ethereum&hl=es-419&gl=AR&ceid=AR:es-419",
    },
    {
        "name": "Cointelegraph",
        "url": "https://cointelegraph.com/rss",
    },
    {
        "name": "CoinDesk",
        "url": "https://www.coindesk.com/arc/outboundfeeds/rss/",
    },
]

OUTPUT = Path("news.json")
MAX_NEWS = 40


def clean_text(value):
    value = unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def categorize(title, description):
    text = f"{title} {description}".lower()

    if any(word in text for word in [
        "ethereum", "ether", "vitalik", "eth "
    ]):
        return "Ethereum"

    if any(word in text for word in [
        "bitcoin", "btc", "satoshi"
    ]):
        return "Bitcoin"

    if any(word in text for word in [
        "regulación", "regulacion", "ley cripto",
        "gobierno", "sec ", "comisión de valores",
        "comision de valores", "regulator"
    ]):
        return "Regulación"

    if any(word in text for word in [
        "mercado", "precio", "cotización", "cotizacion",
        "inversión", "inversion", "trading", "etf"
    ]):
        return "Mercados"

    return "Altcoins"


def parse_date(value):
    if not value:
        return datetime.now(timezone.utc).isoformat()

    try:
        return parsedate_to_datetime(value).astimezone(
            timezone.utc
        ).isoformat()
    except Exception:
        return datetime.now(timezone.utc).isoformat()


def read_feed(feed):
    request = Request(
        feed["url"],
        headers={"User-Agent": "CryptoNewsAR/1.0"}
    )

    with urlopen(request, timeout=25) as response:
        content = response.read()

    root = ET.fromstring(content)
    articles = []

    for item in root.findall(".//item"):
        title = clean_text(item.findtext("title"))
        link = (item.findtext("link") or "").strip()
        description = clean_text(item.findtext("description"))
        pub_date = item.findtext("pubDate")

        source_element = item.find("source")
        source = (
            clean_text(source_element.text)
            if source_element is not None and source_element.text
            else feed["name"]
        )

        if not title or not link:
            continue

        articles.append({
            "title": title,
            "description": description[:300],
            "url": link,
            "source": source,
            "category": categorize(title, description),
            "date": parse_date(pub_date),
        })

    return articles


def main():
    all_news = []
    failed_feeds = []

    for feed in FEEDS:
        try:
            articles = read_feed(feed)
            print(f'{feed["name"]}: {len(articles)} noticias')
            all_news.extend(articles)
        except Exception as error:
            print(f'Error en {feed["name"]}: {error}')
            failed_feeds.append(feed["name"])

        time.sleep(1)

    if not all_news:
        raise RuntimeError(
            "No se pudo obtener ninguna noticia. "
            "No se modificó news.json."
        )

    unique = {}
    for article in all_news:
        unique[article["url"]] = article

    news = sorted(
        unique.values(),
        key=lambda item: item["date"],
        reverse=True
    )[:MAX_NEWS]

    OUTPUT.write_text(
        json.dumps(news, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Se guardaron {len(news)} noticias en news.json")

    if failed_feeds:
        print("Fuentes con errores:", ", ".join(failed_feeds))


if __name__ == "__main__":
    main()
