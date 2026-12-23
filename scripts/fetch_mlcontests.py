"""Fetch ML Contests (Kaggle / Zindi / Codabench / DrivenData / NeurIPS / ICRA) competitions.

Primary source: mlcontests.com data-competitions JSON.
Fallback source: raw mlcontests/mlcontests.github.io competitions.json on GitHub.
"""
import html
import json
import re
from datetime import date, datetime, timedelta, timezone

from common import classify_type, fetch, write_source

BASE = "https://mlcontests.com/"
RAW_JSON = "https://raw.githubusercontent.com/mlcontests/mlcontests.github.io/master/competitions.json"


def parse_date(s: str | None) -> str | None:
    if not s:
        return None
    s = s.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s
    if "T" in s:
        try:
            stamp = datetime.fromisoformat(s.replace("Z", "+00:00"))
            if stamp.tzinfo:
                stamp = stamp.astimezone(timezone(timedelta(hours=8)))
            return stamp.date().isoformat()
        except ValueError:
            return None
    for fmt in ("%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def clean_url(url: str) -> str:
    return re.sub(r"[?&](ref|utm_\w+)=[^&]*", "", url).rstrip("?&")


def load_items() -> list[dict]:
    try:
        page = fetch(BASE)
        m = re.search(r'data-competitions="([^"]+)"', page)
        if m:
            return json.loads(html.unescape(m.group(1)))
    except Exception:
        pass
    data = json.loads(fetch(RAW_JSON))
    return data.get("data") if isinstance(data, dict) else data


def normalize(d: dict) -> dict:
    url = clean_url(d["url"])
    conf = d.get("conference")
    plat = d.get("platform")
    prize = d.get("prize")
    if isinstance(prize, (int, float)) and prize > 0:
        prize = f"${int(prize):,}"
    tags_raw = d.get("tags") if isinstance(d.get("tags"), list) else []
    tags = [t for t in ([plat, conf] + tags_raw[:3]) if t]
    name = d["name"].strip()
    desc_parts = [
        f"{plat} 平台赛事" if plat else "",
        f"（{conf} 竞赛赛道）" if conf else "",
        d.get("note") or "",
    ]
    desc = " ".join(p for p in desc_parts if p)[:320]
    return {
        "id": "mlc-" + re.sub(r"\W+", "-", url.split("//")[-1]).strip("-"),
        "name": name,
        "organizer": d.get("sponsor") or plat or "ML Contests",
        "official_url": url,
        "type": classify_type(name, "数据算法赛", tags, desc),
        "tags": tags[:5] or ["ML Contests"],
        "city": "线上",
        "region": "国际",
        "prize": str(prize) if prize else None,
        "start": parse_date(d.get("launched")),
        "deadline": parse_date(d.get("registration-deadline") or d.get("registration_deadline")),
        "end": parse_date(d.get("deadline")),
        "description": desc,
        "sources": [{"name": "ML Contests", "url": BASE}],
    }


def main():
    today = date.today().isoformat()
    items = load_items()
    comps = [normalize(d) for d in items if d.get("url") and d.get("name")]
    write_source("mlcontests", [c for c in comps if c["end"] and c["end"] >= today])


if __name__ == "__main__":
    main()
