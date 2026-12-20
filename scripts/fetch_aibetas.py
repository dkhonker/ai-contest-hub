"""Fetch AIBetas 竞赛日历 (国内 AI 视频 / 绘画 / AIGC 创作赛) via WordPress REST API."""
import json
import re
import urllib.error
from datetime import date

from common import classify_type, clean_html, fetch, write_source

API = "https://www.aibetas.com/wp-json/wp/v2/competition?per_page=100&page={page}&_fields=id,link,title,excerpt,content,acf"
TYPES = {"AI应用": "创意应用赛"}


def html_to_markdown(raw: str | None) -> str | None:
    if not raw:
        return None
    s = re.sub(r"<h[1-4][^>]*>(.*?)</h[1-4]>", r"\n### \1\n", raw, flags=re.S | re.I)
    s = re.sub(r"<li[^>]*>(.*?)</li>", r"\n- \1", s, flags=re.S | re.I)
    s = re.sub(r"<(?:p|br|div|tr)[^>]*>", "\n", s, flags=re.I)
    s = clean_html(s)
    lines = [re.sub(r"[ \t]+", " ", l).strip() for l in s.splitlines()]
    out = "\n".join(l for l in lines if l)
    return out[:2800] or None


def normalize(d: dict) -> dict:
    acf = d.get("acf") or {}
    dl = acf.get("deadline") or ""
    kind = (acf.get("competition_type") or "").strip()
    name = re.split(r"[｜|]", clean_html(d.get("title", {}).get("rendered")))[0].strip()
    desc = clean_html(d.get("excerpt", {}).get("rendered"))[:320]
    detail = html_to_markdown((d.get("content") or {}).get("rendered"))
    raw_type = TYPES.get(kind, "AI创作赛")
    return {
        "id": f"aibetas-{d['id']}",
        "name": name,
        "organizer": (acf.get("organizer") or "").strip() or None,
        "official_url": acf.get("registration_url") or d["link"],
        "type": classify_type(name, raw_type, [kind, "AIGC"], desc),
        "tags": [t for t in (kind, "AIGC", "AIBetas") if t],
        "city": "线上",
        "region": "国内",
        "prize": (acf.get("prize_info") or "").strip() or None,
        "start": None,
        "deadline": f"{dl[:4]}-{dl[4:6]}-{dl[6:8]}" if re.fullmatch(r"\d{8}", dl) else None,
        "end": None,
        "description": desc,
        "detail": detail,
        "sources": [{"name": "AIBetas", "url": d["link"]}],
    }


def main():
    comps = []
    for page in range(1, 15):
        try:
            items = json.loads(fetch(API.format(page=page)))
        except urllib.error.HTTPError as e:
            if e.code == 400:
                break
            raise
        comps += [normalize(d) for d in items]
        if len(items) < 100:
            break
    today = date.today().isoformat()
    write_source("aibetas", [c for c in comps if c["deadline"] and c["deadline"] >= today])


if __name__ == "__main__":
    main()
