"""Fetch 百度飞桨 AI Studio (星河社区) live AI competitions via public JSON API.

Filters out permanent practice/learning tracks (end year >= 2029 or 飞桨学习赛) so only
real timed competitions & hackathons remain.
"""
import json
import re
from datetime import date

from common import classify_type, fetch, iso_date, write_source

API = "https://aistudio.baidu.com/studio/match/list?p={page}&pageSize=30&matchStatus=1"


def format_prize(raw: str | None) -> str | None:
    s = (raw or "").strip()
    if not s or s in ("奖励积分", "荣誉证书", "无", "0"):
        return None
    if s.isdigit():
        val = int(s)
        return f"¥{val:,}" if val >= 500 else None
    return s


def normalize(r: dict) -> dict | None:
    name = (r.get("matchName") or "").strip()
    if not name or "飞桨学习赛" in name or "常规赛" in name:
        return None
    end = iso_date(r.get("endTime"))
    if end and int(end[:4]) >= 2029:
        return None
    start = iso_date(r.get("startTime"))
    deadline = None
    for proc in r.get("processList") or []:
        dl = iso_date(proc.get("signupDeadline"))
        if dl and (not deadline or dl > deadline):
            deadline = dl
    raw_tags = [t.strip() for t in re.split(r"[,，、/\s]+", r.get("tags") or "") if t.strip()]
    tags = ["飞桨 AI Studio"] + raw_tags[:4]
    desc = (r.get("matchAbs") or "").strip()[:320]
    return {
        "id": f"aistudio-{r['id']}",
        "name": name,
        "organizer": "百度飞桨 AI Studio",
        "official_url": f"https://aistudio.baidu.com/competition/detail/{r['id']}/0/introduction",
        "type": classify_type(name, None, tags, desc),
        "tags": tags,
        "city": "线上",
        "region": "国内",
        "prize": format_prize(r.get("reward")),
        "start": start,
        "deadline": deadline or end,
        "end": end,
        "signup": "open",
        "participants": r.get("signupCount") or None,
        "description": desc,
        "sources": [{"name": "百度 AI Studio", "url": "https://aistudio.baidu.com/competition"}],
    }


def main():
    today = date.today().isoformat()
    comps, seen = [], set()
    for page in range(1, 8):
        data = json.loads(fetch(API.format(page=page)))
        items = data.get("result", {}).get("data") or []
        if not items:
            break
        for r in items:
            rid = r.get("id")
            if not rid or rid in seen:
                continue
            seen.add(rid)
            c = normalize(r)
            if c and (c["end"] or c["deadline"] or today) >= today:
                comps.append(c)
        if len(items) < 30:
            break
    write_source("aistudio", comps)


if __name__ == "__main__":
    main()
