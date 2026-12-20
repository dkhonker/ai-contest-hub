"""Fetch 芒果TV 马栏山杯国际音视频算法大赛 (challenge.ai.mgtv.com) via public JSON API."""
from __future__ import annotations

import json
import ssl
import urllib.request
from datetime import date

from common import HEADERS, classify_type, clean_html, write_source

API = "https://challenge.ai.mgtv.com/contest/getContestsByCateId"
BASE = "https://challenge.ai.mgtv.com"


def post_json(url: str, body: dict) -> dict:
    ctx = ssl.create_default_context()
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={**HEADERS, "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def normalize(r: dict, cate_id: int) -> dict | None:
    title = (r.get("title") or "").strip()
    if not title:
        return None
    end = (r.get("end_time") or "")[:10] or None
    start = (r.get("start_time") or "")[:10] or None
    bonus = r.get("bonus") or 0
    try:
        bonus_num = int(float(str(bonus).replace(",", "")))
    except ValueError:
        bonus_num = 0

    # For ended archive category (8), keep 2026+ prize-bearing contests
    if cate_id == 8 and (not end or end < "2026-01-01" or bonus_num < 10000):
        return None

    desc = clean_html(r.get("description") or "")[:320]
    name = title if ("芒果" in title or "马栏山" in title) else f"马栏山杯 · {title}"
    signup = {6: "open", 7: "upcoming", 8: "ended"}.get(cate_id, "ended")
    raw_type = "AI创作赛" if any(k in title for k in ("AIGC", "MV", "影像", "短剧", "动漫", "创意")) else "数据算法赛"
    tags = ["马栏山杯", "芒果TV", "音视频AI"]
    return {
        "id": f"mgtv-{r['id']}",
        "name": name,
        "organizer": "芒果TV、湖南马栏山集团",
        "official_url": f"{BASE}/contest/{r['id']}",
        "type": classify_type(name, raw_type, tags, desc),
        "tags": tags,
        "city": "线上",
        "region": "国内",
        "prize": f"¥{bonus_num:,}" if bonus_num > 0 else None,
        "start": start,
        "deadline": end,
        "end": end,
        "signup": signup,
        "keep_season": True,
        "description": desc or "马栏山杯国际音视频算法与 AIGC 创新大赛赛道。",
        "sources": [{"name": "芒果TV算法大赛", "url": BASE}],
    }


def main():
    comps, seen = [], set()
    for cate_id in (6, 7, 8):
        res = post_json(API, {"cateId": cate_id, "page": 1, "perPage": 20})
        for r in res.get("data") or []:
            c = normalize(r, cate_id)
            if c and c["id"] not in seen:
                seen.add(c["id"])
                comps.append(c)
    write_source("mgtv", comps)


if __name__ == "__main__":
    main()
