"""Fetch Devfolio open hackathons from public Next.js __NEXT_DATA__."""
import json
import re
from datetime import date

from common import classify_type, fetch, is_ai_related, write_source

URL = "https://devfolio.co/hackathons"


def normalize(h: dict) -> dict | None:
    slug = h.get("slug")
    name = (h.get("name") or "").strip()
    if not (slug and name):
        return None
    themes = [t.get("theme", {}).get("name", "") for t in (h.get("themes") or []) if isinstance(t, dict)]
    tagline = (h.get("tagline") or "").strip()
    is_online = bool(h.get("is_online"))
    # Include AI-related hackathons or global online hackathons
    if not (is_online or is_ai_related(name, tagline, " ".join(themes))):
        return None
    start = (h.get("starts_at") or "")[:10] or None
    end = (h.get("ends_at") or "")[:10] or None
    city = "线上" if is_online else (h.get("location") or h.get("city") or "海外线下")
    tags = ["Devfolio"] + [t for t in themes[:3] if t]
    desc = tagline or "Devfolio 国际黑客松"
    return {
        "id": f"devfolio-{slug}",
        "name": name,
        "organizer": (h.get("organizer") or "Devfolio 社区").strip() if isinstance(h.get("organizer"), str) else "Devfolio 社区",
        "official_url": f"https://{slug}.devfolio.co/",
        "type": classify_type(name, "黑客松", tags, desc),
        "tags": tags[:5],
        "city": city,
        "region": "国际",
        "prize": None,
        "start": start,
        "deadline": start or end,
        "end": end,
        "signup": "open",
        "participants": h.get("participants_count") or None,
        "description": desc[:320],
        "sources": [{"name": "Devfolio", "url": URL}],
    }


def main():
    page = fetch(URL)
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        write_source("devfolio", [])
        return
    nd = json.loads(m.group(1))
    queries = nd.get("props", {}).get("pageProps", {}).get("dehydratedState", {}).get("queries", [])
    today = date.today().isoformat()
    comps, seen = [], set()
    for q in queries:
        data = (q.get("state") or {}).get("data") or {}
        for key in ("open_hackathons", "upcoming_hackathons"):
            for h in data.get(key) or []:
                slug = h.get("slug")
                if not slug or slug in seen:
                    continue
                seen.add(slug)
                c = normalize(h)
                if c and (c["end"] or c["deadline"] or today) >= today:
                    comps.append(c)
    write_source("devfolio", comps)


if __name__ == "__main__":
    main()
