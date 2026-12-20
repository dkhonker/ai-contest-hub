"""Fetch CompeteHub (AI赛事通) public pages via standard HTTP GET only.

NOTE: Uses plain standard HTTP GET without any anti-bot/CAPTCHA bypass.
If the remote site returns 403/rate-limit, exits cleanly and preserves previous cache.
"""
import json
import re
import sys
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from common import DATA, balanced_objects, classify_type, fetch, iso_date, rsc_payload, write_source

BASE = "https://www.competehub.dev"
WORKERS = 5
SIGNUP = {1: "upcoming", 2: "open", 3: "closed", 4: "ended"}

_D = r"(?:(20\d\d)\s*年\s*)?(\d{1,2})\s*月\s*(\d{1,2})\s*日?|(20\d\d)[-/](\d{1,2})[-/](\d{1,2})"
REG_CLOSE = re.compile(r"报名(?:截止|结束)[^\n]{0,10}?[:：至到]\s*\**\s*(?:" + _D + ")")
REG_RANGE = re.compile(
    r"报名(?:时间|阶段|期间|日期)[^\n]{0,12}?[:：]?\s*\**\s*(?:" + _D +
    r")\s*\**\s*[-—–~～至到]+\s*\**\s*(?:" + _D + ")"
)


def _iso(g: tuple, end: str) -> str | None:
    y, m, d = (g[0], g[1], g[2]) if g[1] else (g[3], g[4], g[5])
    if not m:
        return None
    if y:
        return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
    for yy in (int(end[:4]), int(end[:4]) - 1):
        s = f"{yy:04d}-{int(m):02d}-{int(d):02d}"
        if s <= end:
            return s
    return None


def reg_deadline(text: str | None, end: str | None) -> str | None:
    if not (text and end):
        return None
    floor = f"{int(end[:4]) - 1}{end[4:]}"
    for rx, off in ((REG_CLOSE, 0), (REG_RANGE, 6)):
        m = rx.search(text)
        if m:
            s = _iso(m.groups()[off : off + 6], end)
            if s and floor <= s <= end:
                return s
    return None


def normalize(d: dict) -> dict:
    providers = [
        (p["name"] if isinstance(p, dict) else str(p)).strip()
        for p in (d.get("providers") or [])
        if (isinstance(p, dict) and p.get("name")) or (isinstance(p, str) and p.strip())
    ]
    prize = (d.get("prize") or "").strip()
    detail = "\n\n".join(
        t.get("content", "") for t in (d.get("tagContents") or []) if isinstance(t, dict)
    )
    end = iso_date(d.get("closeDate"))
    name = (d.get("title") or "").strip()
    tags = [
        (t["name"] if isinstance(t, dict) else str(t)).strip()
        for t in (d.get("tags") or [])
        if (isinstance(t, dict) and t.get("name")) or (isinstance(t, str) and t.strip())
    ]
    raw_type_obj = d.get("type")
    raw_type = (raw_type_obj.get("name") if isinstance(raw_type_obj, dict) else str(raw_type_obj or ""))
    desc = (d.get("summary") or "").strip()[:320]
    return {
        "id": f"ch-{d['id']}",
        "name": name,
        "organizer": "、".join(providers) or None,
        "official_url": d.get("signupUrl") or None,
        "type": classify_type(name, raw_type, tags, desc),
        "tags": tags[:5],
        "city": (d.get("location") or "").strip() or "线上",
        "prize": None if prize in ("", "¥0", "$0", "0") else prize,
        "start": iso_date(d.get("startDate")),
        "deadline": reg_deadline(detail, end),
        "end": end,
        "signup": SIGNUP.get(d.get("signupStatus")),
        "description": desc,
        "detail": detail[:2500] or None,
        "sources": [{"name": "AI赛事通", "url": f"{BASE}/zh/competitions/{d['id']}"}],
    }


def fetch_detail(cid: str) -> dict | None:
    url = f"{BASE}/zh/competitions/{cid}"
    try:
        payload = rsc_payload(fetch(url))
    except Exception:
        return None
    for obj in balanced_objects(payload, '"competition":'):
        if obj.get("id") == cid:
            return normalize(obj)
    return None


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 45
    try:
        listing = rsc_payload(fetch(f"{BASE}/zh"))
    except urllib.error.HTTPError as e:
        print(f"[skip] competehub returned HTTP {e.code}, keeping cached file")
        return
    except Exception as e:
        print(f"[skip] competehub unavailable ({e}), keeping cached file")
        return

    ids = list(dict.fromkeys(re.findall(r'"id":"([a-zA-Z0-9_-]{8,120})","title":', listing)))[:limit]
    if not ids:
        print("[skip] competehub: no IDs parsed")
        return

    old_file = DATA / "sources" / "competehub.json"
    cached = {}
    if old_file.exists():
        try:
            cached = {c["id"].removeprefix("ch-"): c for c in json.loads(old_file.read_text(encoding="utf-8")).get("competitions", [])}
        except Exception:
            pass

    fresh = [i for i in ids if i not in cached]
    print(f"[info] competehub: {len(ids)} listed, {len(fresh)} new to fetch")
    if fresh:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            for cid, item in zip(fresh, pool.map(fetch_detail, fresh)):
                if item:
                    cached[cid] = item

    today = date.today().isoformat()
    live = [c for c in cached.values() if (c.get("end") or c.get("deadline") or today) >= today]
    write_source("competehub", live)


if __name__ == "__main__":
    main()
