"""Fetch 腾讯云黑客松官网 (tch.cloud.tencent.com) events from public RSC payload."""
import json
import re
from datetime import date

from common import classify_type, fetch, iso_date, rsc_payload, write_source

BASE = "https://tch.cloud.tencent.com"


def parse_object(payload: str, start: int) -> dict | None:
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(payload)):
        ch = payload[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(payload[start : i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def normalize(d: dict) -> dict:
    name = d["name"].strip()
    intro = (d.get("introduce") or "").strip()
    return {
        "id": f"tch-{d['id']}",
        "name": name,
        "organizer": d.get("sponsor") or "腾讯云",
        "official_url": d.get("detailUrl") or d.get("signUrl") or BASE,
        "type": classify_type(name, "黑客松", ["腾讯云", "官方赛事"], intro),
        "tags": ["腾讯云", "官方赛事", "黑客松"],
        "city": "线上",
        "region": "国内",
        "prize": d.get("prize") or None,
        "start": iso_date(d.get("signStartTime")),
        "deadline": iso_date(d.get("signEndTime")),
        "end": iso_date(d.get("endTime")),
        "description": intro.replace("\n", " ")[:320],
        "detail": intro[:2500] or None,
        "sources": [{"name": "腾讯云黑客松", "url": BASE}],
    }


def main():
    payload = rsc_payload(fetch(BASE))
    today = date.today().isoformat()
    seen, comps = set(), []
    for m in re.finditer(r'\{"id":\d+,"status"', payload):
        obj = parse_object(payload, m.start())
        if obj and "signEndTime" in obj and obj.get("name") and obj["id"] not in seen:
            seen.add(obj["id"])
            c = normalize(obj)
            if (c["end"] or c["deadline"] or today) >= today:
                comps.append(c)
    write_source("tencent", comps)


if __name__ == "__main__":
    main()
