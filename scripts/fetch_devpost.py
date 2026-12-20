"""Fetch Devpost open/upcoming AI & ML hackathons via public JSON API."""
import json
import re
from datetime import datetime

from common import classify_type, fetch, is_ai_related, write_source

API = "https://devpost.com/api/hackathons?status[]={status}&page={page}"


def parse_period(s: str) -> tuple[str | None, str | None]:
    left, _, right = s.partition(" - ")
    right = right or left
    if right[:1].isdigit():
        right = f"{left.split()[0]} {right}"
    try:
        end = datetime.strptime(right.strip(), "%b %d, %Y").date()
        if "," in left:
            start = datetime.strptime(left.strip(), "%b %d, %Y").date()
        else:
            start = datetime.strptime(f"{left.strip()} {end.year}", "%b %d %Y").date()
            if start > end:
                start = start.replace(year=end.year - 1)
    except ValueError:
        return None, None
    return start.isoformat(), end.isoformat()


def clean_prize(raw: str | None) -> str | None:
    text = re.sub(r"<[^>]+>", "", raw or "").strip()
    amount = re.sub(r"\D", "", text)
    if not amount or int(amount) == 0 or not re.match(r"\D", text):
        return None
    return text


def is_ai(h: dict) -> bool:
    themes = [t.get("name", "") for t in (h.get("themes") or [])]
    return any("Machine Learning/AI" in t or "AI" in t for t in themes) or is_ai_related(h.get("title"))


def normalize(h: dict) -> dict:
    start, end = parse_period(h.get("submission_period_dates") or "")
    loc = ((h.get("displayed_location") or {}).get("location") or "").strip()
    themes = [t["name"] for t in (h.get("themes") or []) if t.get("name")]
    name = h["title"].strip()
    desc = f"Devpost 黑客松，主题：{'、'.join(themes)}" if themes else "Devpost 国际黑客松"
    tags = ["Devpost"] + [t for t in themes[:3] if t != "Machine Learning/AI"]
    if any("Machine Learning/AI" in t for t in themes):
        tags.insert(1, "AI/ML")
    return {
        "id": f"devpost-{h['id']}",
        "name": name,
        "organizer": (h.get("organization_name") or "").strip() or None,
        "official_url": h["url"],
        "type": classify_type(name, "黑客松", tags, desc),
        "tags": tags[:5],
        "city": "线上" if loc.lower() == "online" else (loc or "线上"),
        "region": "国际",
        "prize": clean_prize(h.get("prize_amount")),
        "start": start,
        "deadline": end,
        "end": end,
        "signup": "open" if h.get("open_state") == "open" else "upcoming",
        "participants": h.get("registrations_count") or None,
        "description": desc,
        "sources": [{"name": "Devpost", "url": "https://devpost.com/hackathons"}],
    }


def main():
    comps, seen = [], set()
    for status in ("open", "upcoming"):
        for page in range(1, 35):
            data = json.loads(fetch(API.format(status=status, page=page)))
            hs = data.get("hackathons") or []
            if not hs:
                break
            for h in hs:
                if h["id"] not in seen and not h.get("invite_only") and is_ai(h):
                    seen.add(h["id"])
                    comps.append(normalize(h))
    write_source("devpost", comps)


if __name__ == "__main__":
    main()
