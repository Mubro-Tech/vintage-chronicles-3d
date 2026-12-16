#!/usr/bin/env python3
"""
Live Anti-Crowded Topic Scout for Vintage Chronicles 3D.
Pulls fresh historical/engineering events from Wikimedia & Reddit public feeds (zero API keys)
and outputs candidate leads for AI web-saturation filtering + 30-point scoring.
"""
import argparse
import datetime
import json
import urllib.request

HEADERS = {"User-Agent": "VintageChronicles3D-TopicScout/1.0 (educational research)"}
DISASTER_KEYWORDS = (
    "train", "bridge", "ship", "steam", "explosion", "collapse", "fire", "mine",
    "lighthouse", "dam", "tunnel", "flood", "invent", "rail", "accident", "vanish",
    "wreck", "boiler", "tower", "factory", "submarine", "airship", "engineer", "law"
)


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def scout_wikimedia_onthisday(month: int, day: int) -> list:
    url = f"https://en.wikipedia.org/api/rest_v1/feed/onthisday/events/{month:02d}/{day:02d}"
    leads = []
    try:
        data = fetch_json(url)
        for ev in data.get("events", []):
            txt = ev.get("text", "")
            low = txt.lower()
            if any(k in low for k in DISASTER_KEYWORDS):
                pages = [p.get("titles", {}).get("normalized", "") for p in ev.get("pages", [])[:2]]
                leads.append({
                    "source": "wikipedia_onthisday",
                    "year": ev.get("year"),
                    "summary": txt,
                    "pages": pages,
                })
    except Exception as e:
        leads.append({"source": "wikipedia_onthisday", "error": str(e)})
    return leads[:15]


def scout_reddit_sub(sub: str, limit: int = 12) -> list:
    url = f"https://www.reddit.com/r/{sub}/top.json?t=month&limit={limit}"
    leads = []
    try:
        data = fetch_json(url)
        for child in data.get("data", {}).get("children", []):
            d = child.get("data", {})
            leads.append({
                "source": f"reddit_r/{sub}",
                "score": d.get("score", 0),
                "title": d.get("title", ""),
                "url": d.get("url", ""),
            })
    except Exception as e:
        leads.append({"source": f"reddit_r/{sub}", "error": str(e)})
    return leads


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--date", help="MM-DD override (defaults to today)")
    args = p.parse_args()

    now = datetime.datetime.utcnow()
    if args.date:
        m, d = map(int, args.date.split("-"))
    else:
        m, d = now.month, now.day

    bundle = {
        "scouted_utc": now.isoformat(),
        "date_mm_dd": f"{m:02d}-{d:02d}",
        "wikimedia_on_this_day": scout_wikimedia_onthisday(m, d),
        "reddit_weird_history": scout_reddit_sub("WeirdHistory", 10),
        "reddit_catastrophic_failure": scout_reddit_sub("CatastrophicFailure", 10),
        "next_ai_step": (
            "Pick 8 intriguing items above (or search Atlas Obscura / Chronicling America), "
            "run web saturation checks ('<topic> youtube shorts'), score on the 30-pt rubric, "
            "verify facts, and pitch the top 5 with <24/30 rejected."
        ),
    }
    print(json.dumps(bundle, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()