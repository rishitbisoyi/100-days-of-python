import argparse
import json
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

DEFAULT_CITY = "Chennai"
NEWS_RSS_URL = "https://feeds.bbci.co.uk/news/world/rss.xml"
HN_TOP_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
HN_ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{}.json"
TIMEOUT = 10


def fetch_json(url: str) -> dict | list:
    """Fetch and parse JSON from a URL."""
    req = urllib.request.Request(url, headers={"User-Agent": "MorningBriefing/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_weather(city: str) -> str:
    """Fetch current weather and today's forecast from wttr.in."""
    url = f"https://wttr.in/{urllib.request.quote(city)}?format=j1"
    try:
        data = fetch_json(url)
        current = data["current_condition"][0]
        today = data["weather"][0]
        desc = current["weatherDesc"][0]["value"]
        temp_c = current["temp_C"]
        feels_c = current["FeelsLikeC"]
        min_c = today["mintempC"]
        max_c = today["maxtempC"]
        humidity = current["humidity"]
        return (
            f"  Location : {city}\n"
            f"  Condition: {desc}\n"
            f"  Temp     : {temp_c}°C (feels like {feels_c}°C)\n"
            f"  Range    : {min_c}°C – {max_c}°C | Humidity: {humidity}%"
        )
    except Exception as exc:
        return f"  Could not fetch weather for {city}: {exc}"


def get_world_news(limit: int = 5) -> list[str]:
    """Fetch top world news headlines from BBC RSS."""
    try:
        req = urllib.request.Request(NEWS_RSS_URL, headers={"User-Agent": "MorningBriefing/1.0"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        items = root.findall("./channel/item")[:limit]
        headlines = []
        for idx, item in enumerate(items, 1):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            headlines.append(f"  {idx}. {title}\n     {link}")
        return headlines
    except Exception as exc:
        return [f"  Could not fetch world news: {exc}"]


def get_tech_news(limit: int = 5) -> list[str]:
    """Fetch top stories from Hacker News."""
    try:
        story_ids = fetch_json(HN_TOP_URL)[:limit]
        stories = []
        for idx, sid in enumerate(story_ids, 1):
            item = fetch_json(HN_ITEM_URL.format(sid))
            title = item.get("title", "Untitled")
            url = item.get("url", f"https://news.ycombinator.com/item?id={sid}")
            stories.append(f"  {idx}. {title}\n     {url}")
        return stories
    except Exception as exc:
        return [f"  Could not fetch tech news: {exc}"]


def build_briefing(city: str, news_count: int) -> str:
    """Assemble the full morning briefing text."""
    now = datetime.now()
    header = f"DAILY MORNING BRIEFING — {now.strftime('%A, %B %d, %Y (%I:%M %p)')}"
    divider = "=" * len(header)

    sections = [
        divider,
        header,
        divider,
        "",
        "WEATHER",
        "-------",
        get_weather(city),
        "",
        f"WORLD NEWS (Top {news_count})",
        "-" * (17 + len(str(news_count))),
        *get_world_news(news_count),
        "",
        f"TECH NEWS (Top {news_count})",
        "-" * (16 + len(str(news_count))),
        *get_tech_news(news_count),
        "",
        divider,
    ]
    return "\n".join(sections)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate your daily morning briefing.")
    parser.add_argument("--city", default=DEFAULT_CITY, help=f"City for weather (default: {DEFAULT_CITY})")
    parser.add_argument("--count", type=int, default=5, help="Number of headlines per section (default: 5)")
    parser.add_argument("--save", action="store_true", help="Save briefing to a dated text file")
    args = parser.parse_args()

    briefing = build_briefing(args.city, args.count)
    print(briefing)

    if args.save:
        filename = Path(f"briefing_{datetime.now().strftime('%Y-%m-%d')}.txt")
        filename.write_text(briefing + "\n", encoding="utf-8")
        print(f"\nSaved to {filename.resolve()}")


if __name__ == "__main__":
    main()
