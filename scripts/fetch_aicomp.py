"""Fetch 全球校园人工智能算法精英大赛 (aicomp.cn) via WordPress REST API.

Strict inclusion criteria:
- Only includes 算法挑战赛 (categories 4 / 48) OR tracks with explicit cash prizes (奖金设置 / 现金奖励).
- Excludes overview summary posts ("赛题一览") and registration-fee-only notices.
"""
from __future__ import annotations

import json
import re
from datetime import date

from common import classify_type, clean_html, estimate_prize_cny, extract_prize_tiers, fetch, iso_date, write_source

API = (
    "https://www.aicomp.cn/wp-json/wp/v2/posts"
    "?categories=4,48,3,24,36,23,5,6&per_page=100&_fields=id,date,link,title,categories,content"
)
CHALLENGE_CATS = {4, 48}


def html_to_md(raw: str | None) -> str:
    if not raw:
        return ""
    s = re.sub(r"<h[1-4][^>]*>(.*?)</h[1-4]>", r"\n### \1\n", raw, flags=re.S | re.I)
    s = re.sub(r"<li[^>]*>(.*?)</li>", r"\n- \1", s, flags=re.S | re.I)
    s = re.sub(r"<(?:p|br|div|tr)[^>]*>", "\n", s, flags=re.I)
    s = clean_html(s)
    return "\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in s.splitlines() if l.strip())


def extract_prize_summary(text: str) -> str | None:
    # Remove registration fee mentions so they never match as prizes
    cleaned = re.sub(r"(?:报名费|参赛费|评审费|缴费)[^。；\n]{0,40}", "", text)
    m = re.search(r"奖金设置[\s：:]*([^\n]{6,220}(?:\n[^\n]{2,120}){0,3})", cleaned)
    if m:
        snippet = re.sub(r"\s+", " ", m.group(1)).strip()
        if estimate_prize_cny(snippet) >= 1000 or re.search(r"万元|千元|现金|奖金", snippet):
            return snippet[:180]
    m2 = re.search(r"((?:总奖金|奖金池|一等奖|特等奖|现金奖励)[^。\n]{4,120})", cleaned)
    if m2 and estimate_prize_cny(m2.group(1)) >= 1000:
        return m2.group(1).strip()[:160]
    return None


def extract_dates(text: str, pub_date: str) -> tuple[str | None, str | None, str | None]:
    dl_m = re.search(r"报名(?:截止|结束)[^0-9\n]{0,12}(20\d\d[年/-]\d{1,2}[月/-]\d{1,2}日?)", text)
    end_m = re.search(r"(?:总决赛|提交截止|比赛结束|作品提交)[^0-9\n]{0,16}(20\d\d[年/-]\d{1,2}[月/-]\d{1,2}日?)", text)
    start = pub_date[:10] if pub_date else None
    dl = iso_date(dl_m.group(1)) if dl_m else None
    end = iso_date(end_m.group(1)) if end_m else dl
    return start, dl, end


def normalize(p: dict) -> dict | None:
    raw_title = clean_html(p.get("title", {}).get("rendered"))
    if not raw_title or "赛题一览" in raw_title or "指南" in raw_title or "获奖名单" in raw_title:
        return None
    pub = (p.get("date") or "")[:10]
    if pub < "2026-01-01":
        return None

    cats = set(p.get("categories") or [])
    is_challenge = bool(cats & CHALLENGE_CATS)
    detail = html_to_md((p.get("content") or {}).get("rendered"))
    prize = extract_prize_summary(detail)
    tiers = extract_prize_tiers(prize, detail) if prize else []

    # Strictly keep ONLY 算法挑战赛 OR tracks with verifiable cash prizes
    if not is_challenge and not (prize and (estimate_prize_cny(prize) >= 1000 or tiers)):
        return None

    closed_flag = "已截止" in raw_title or "已结束" in raw_title
    clean_name = re.sub(r"[（(]\s*报名已截止\s*[）)]", "", raw_title).strip()
    if not clean_name.startswith("2026") and not clean_name.startswith("全球校园"):
        clean_name = f"全球校园AI算法精英大赛 · {clean_name}"

    start, dl, end = extract_dates(detail, pub)
    today = date.today().isoformat()
    if closed_flag or (end and end < today):
        signup = "ended"
    elif dl and dl < today:
        signup = "closed"
    else:
        signup = "open"

    tags = ["全球校园AI算法精英大赛", "算法挑战赛" if is_challenge else "有奖专项赛"]
    if "钢铁" in clean_name:
        tags.append("AI+工业")
    elif "6G" in clean_name:
        tags.append("AI+6G")
    elif "视频" in clean_name or "视觉" in clean_name or "图像" in clean_name:
        tags.append("多模态/CV")

    return {
        "id": f"aicomp-{p['id']}",
        "name": clean_name,
        "organizer": "全球校园人工智能算法精英大赛组委会",
        "official_url": p["link"],
        "type": classify_type(clean_name, "数据算法赛", tags, detail[:240]),
        "tags": tags,
        "city": "线上 + 全国总决赛",
        "region": "国内",
        "prize": prize,
        "start": start,
        "deadline": dl,
        "end": end or (f"{pub[:4]}-12-15" if closed_flag else None),
        "signup": signup,
        "keep_season": True,
        "description": detail.replace("\n", " ")[:300],
        "detail": detail[:2500] or None,
        "sources": [{"name": "全球校园AI算法精英大赛", "url": "https://www.aicomp.cn/"}],
    }


def main():
    items = json.loads(fetch(API))
    comps, seen = [], set()
    for p in items:
        c = normalize(p)
        if not c or c["id"] in seen:
            continue
        seen.add(c["id"])
        comps.append(c)
    write_source("aicomp", comps)


if __name__ == "__main__":
    main()
