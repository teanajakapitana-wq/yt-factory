import json
import time
from pathlib import Path
from typing import Any, Dict, List

import yt_dlp

from config import LOGS_DIR, NICHE_CONFIG

TOPICS_FILE = LOGS_DIR / "topics.json"
USED_TOPICS_FILE = LOGS_DIR / "used_topics.json"

SEED_TOPICS = [
    {
        "topic": "Why WeWork Burned $47 Billion in 6 Weeks",
        "angle": "Expose the hidden lease-liability trap and governance loophole that wiped out a $47B valuation.",
        "outlier_score": 95.0,
        "source": "seed",
    },
    {
        "topic": "How Toys R Us Was Killed From the Inside",
        "angle": "Break down how a leveraged buyout loaded $5 billion of debt onto a profitable retail giant.",
        "outlier_score": 92.0,
        "source": "seed",
    },
    {
        "topic": "The $200 Billion Airport Pricing Illusion",
        "angle": "Why airport food, parking, and duty-free are engineered to extract maximum margin from captive travelers.",
        "outlier_score": 89.0,
        "source": "seed",
    },
    {
        "topic": "How Costco Makes Billions While Losing Money on Its Most Famous Products",
        "angle": "The membership-fee flywheel and SKU psychology that beats traditional supermarkets.",
        "outlier_score": 88.0,
        "source": "seed",
    },
]


def load_used_topics() -> List[str]:
    if not USED_TOPICS_FILE.exists():
        return []
    try:
        return json.loads(USED_TOPICS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def mark_topic_used(topic: str) -> None:
    used = load_used_topics()
    if topic not in used:
        used.append(topic)
        USED_TOPICS_FILE.write_text(json.dumps(used, indent=2), encoding="utf-8")


def scout_youtube_outliers(max_per_query: int = 8) -> List[Dict[str, Any]]:
    """Scrape high-performing video topics in the niche using yt-dlp search."""
    results: List[Dict[str, Any]] = []
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "skip_download": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        for query in NICHE_CONFIG["search_queries"]:
            try:
                data = ydl.extract_info(f"ytsearch{max_per_query}:{query}", download=False)
                for entry in (data or {}).get("entries") or []:
                    if not entry or not entry.get("title"):
                        continue
                    views = entry.get("view_count") or 0
                    duration = entry.get("duration") or 0
                    # Filter for long-form documentary style (>= 4 min)
                    if duration and duration < 240:
                        continue
                    results.append({
                        "topic": entry["title"],
                        "angle": f"Original analytical breakdown inspired by trending interest in: {entry['title']}",
                        "views": views,
                        "duration": duration,
                        "outlier_score": round(views / 10000.0, 2) if views else 10.0,
                        "source_url": entry.get("url") or f"https://youtube.com/watch?v={entry.get('id', '')}",
                        "source": "youtube_search",
                        "scraped_at": int(time.time()),
                    })
            except Exception:
                continue

    if not results:
        results = list(SEED_TOPICS)

    # Deduplicate & sort by outlier score
    seen = set()
    unique: List[Dict[str, Any]] = []
    for item in sorted(results, key=lambda x: x.get("outlier_score", 0), reverse=True):
        key = item["topic"].strip().lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)

    TOPICS_FILE.write_text(json.dumps(unique[:40], indent=2), encoding="utf-8")
    return unique[:40]


def pick_next_topic() -> Dict[str, Any]:
    used = set(t.lower() for t in load_used_topics())
    topics: List[Dict[str, Any]] = []
    if TOPICS_FILE.exists():
        try:
            topics = json.loads(TOPICS_FILE.read_text(encoding="utf-8"))
        except Exception:
            topics = []

    if not topics:
        topics = SEED_TOPICS

    for t in topics:
        if t["topic"].lower() not in used:
            return t
    return SEED_TOPICS[0]
