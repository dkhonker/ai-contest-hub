"""Fetch DataFountain (CCF/DF) competitions via public JSON API."""
import json
from datetime import date, datetime, timedelta, timezone

from common import classify_type, fetch, write_source

API = "https://www.datafountain.cn/api/competitions?page={page}&per_page=20"
CST = timezone(timedelta(hours=8))


def day(s: str | None) -> str | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(CST).date().isoformat()
    except ValueError:
        return s[:10]


def format_prize(s: str) -> str | None:
    if s.isdigit():
        return f"¥{int(s):,}" if int(s) > 100 else None
    return None if s in ("", "其他", "0") else s


def normalize(c: dict) -> dict:
    race = c.get("race") or {}
    title = c["title"].strip()
    parent = (race.get("title") or "").strip()
    name = title if not parent or parent == title else f"{parent} · {title}"
    orgs = [o["name"].strip() for o in (c.get("organizers") or []) if o.get("role") == 1 and o.get("name")]
    tags = ["DataFountain"] + [t["nameCn"] for t in (c.get("tags") or []) if t.get("nameCn")][:4]
    raw_type = "数据算法赛" if c.get("typeLabel") == "智能算法" else "创意应用赛"
    desc = f"DataFountain 赛题，所属大赛：{parent}" if parent and parent != title else "DataFountain 人工智能与数据科学竞赛"
    return {
        "id": f"datafountain-{c['id']}",
        "name": name,
        "organizer": "、".join(orgs) or "DataFountain",
        "official_url": f"https://www.datafountain.cn/competitions/{c['id']}",
        "type": classify_type(name, raw_type, tags, desc),
        "tags": tags,
        "city": "线上",
        "region": "国内",
        "prize": format_prize((c.get("reward") or "").strip()),
        "start": day(c.get("startTime")),
        "deadline": None,
        "end": day(c.get("endTime")),
        "participants": c.get("teamCount") or c.get("userCount") or None,
        "description": desc,
        "sources": [{"name": "DataFountain", "url": "https://www.datafountain.cn/competitions"}],
    }


def main():
    today = date.today()
    floor = (today - timedelta(days=365)).isoformat()
    comps = []
    for page in range(1, 20):
        items = json.loads(fetch(API.format(page=page))).get("cmpt", {}).get("competitions") or []
        comps += [normalize(c) for c in items if c.get("typeLabel") != "入门赛"]
        if not items or all((day(c.get("startTime")) or "") < floor for c in items):
            break
    write_source("datafountain", [c for c in comps if (c["end"] or "") >= today.isoformat()])


if __name__ == "__main__":
    main()
