"""Fetch 阿里云天池 competitions via public JSON API."""
import json
from datetime import date

from common import classify_type, fetch, write_source

API = "https://tianchi.aliyun.com/v3/proxy/competition/api/race/page?pageNum={page}&pageSize=50"
URL = "https://tianchi.aliyun.com/competition/entrance/{id}"
SIGNUP = {0: "open", 1: "upcoming", 2: "closed", 4: "ended"}


def normalize(r: dict) -> dict:
    bonus = r.get("bonus") or 0
    tags = [t["tagNameCn"].replace("\u200c", "").strip() for t in (r.get("tagsList") or []) if t.get("tagNameCn")]
    name = r["name"].strip()
    desc = (r.get("introduction") or r.get("highlight") or "").strip()[:320]
    raw_type = "黑客松" if "黑客松" in name else "数据算法赛"
    return {
        "id": f"tianchi-{r['raceId']}",
        "name": name,
        "organizer": r.get("sponsorName") or "阿里云天池",
        "official_url": URL.format(id=r["raceId"]),
        "type": classify_type(name, raw_type, tags, desc),
        "tags": ["天池"] + tags[:5],
        "city": "线上",
        "region": "国内",
        "prize": f"{'$' if r.get('currency') == 1 else '¥'}{bonus:,}" if bonus else None,
        "start": (r.get("signupStartTime") or r.get("raceStartTime") or "")[:10] or None,
        "deadline": (r.get("signupEndTime") or "")[:10] or None,
        "end": (r.get("raceEndTime") or "")[:10] or None,
        "signup": SIGNUP.get(r.get("raceListStatus")),
        "participants": r.get("teamCount") or r.get("userCount") or None,
        "description": desc,
        "sources": [{"name": "阿里云天池", "url": "https://tianchi.aliyun.com/competition/activeList"}],
    }


def main():
    races, seen = [], set()
    for page in range(1, 20):
        items = json.loads(fetch(API.format(page=page))).get("data", {}).get("list") or []
        flat = [t for r in items for t in ((r.get("trackList") or []) if r.get("isSeries") else [r])]
        live = [r for r in flat if r.get("raceListStatus") != 4]
        for r in live:
            rid = r.get("raceId")
            if rid and rid not in seen:
                seen.add(rid)
                races.append(r)
        if not items or not live:
            break
    today = date.today().isoformat()
    comps = [normalize(r) for r in races]
    write_source("tianchi", [c for c in comps if (c["end"] or c["deadline"] or today) >= today])


if __name__ == "__main__":
    main()
