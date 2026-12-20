"""Fetch HackerEarth ongoing & upcoming corporate hackathons via public JSON API."""
import json
from datetime import date

from common import classify_type, fetch, write_source

API = "https://www.hackerearth.com/api/community/challenges/compete/?limit=100&status={status}"
EXTRA_HEADERS = {"Referer": "https://www.hackerearth.com/challenges/hackathon/"}


def normalize(item: dict) -> dict | None:
    if (item.get("type") or "").lower() != "hackathon":
        return None
    title = (item.get("title") or "").strip()
    slug = (item.get("slug") or "").strip()
    if not (title and slug):
        return None
    start = (item.get("start") or "")[:10] or None
    end = (item.get("end") or "")[:10] or None
    url = item.get("url") or ""
    if not url.startswith("http"):
        url = f"https://www.hackerearth.com/challenges/hackathon/{slug}/"
    company = (item.get("company_name") or "").strip()
    return {
        "id": f"he-{slug}",
        "name": title,
        "organizer": company or "HackerEarth",
        "official_url": url,
        "type": classify_type(title, "黑客松", ["HackerEarth", "企业黑客松"], ""),
        "tags": ["HackerEarth", "企业赛"],
        "city": "线上",
        "region": "国际",
        "prize": None,
        "start": start,
        "deadline": end,
        "end": end,
        "participants": item.get("subscription_count") or None,
        "description": f"HackerEarth 企业/开发者在线黑客松（团队规模 {item.get('min_team_size', 1)}-{item.get('max_team_size', 4)} 人）。",
        "sources": [{"name": "HackerEarth", "url": "https://www.hackerearth.com/challenges/hackathon/"}],
    }


def main():
    today = date.today().isoformat()
    comps, seen = [], set()
    for status in ("ONGOING", "UPCOMING"):
        data = json.loads(fetch(API.format(status=status), EXTRA_HEADERS)).get("data") or []
        for item in data:
            c = normalize(item)
            if not c or c["id"] in seen:
                continue
            if c["end"] and c["end"] >= today:
                seen.add(c["id"])
                comps.append(c)
    write_source("hackerearth", comps)


if __name__ == "__main__":
    main()
