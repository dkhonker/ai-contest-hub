"""Merge manual.json + data/sources/*.json + previous live data into data/data.js & data/competitions.json.

Accumulative pipeline:
- Prioritizes first-party sources over secondary aggregators when deduplicating.
- Enriches normalized region, mode (线上/线下/混合), track type, and estimated RMB prize value.
- Archives contests more than 14 days past their end/deadline into data/archive.json.
- Outputs both `data/data.js` (for zero-backend static web) and `data/competitions.json` (for Agents/APIs).
"""
from __future__ import annotations

import json
import re
from datetime import date, timedelta
from pathlib import Path

from common import (
    DATA,
    SOURCES,
    analyze_compute,
    classify_type,
    estimate_prize_cny,
    extract_prize_tiers,
    is_ai_related,
)

CONTEST_RE = re.compile(r"黑客|hack|马拉松|挑战|竞赛|比赛|大赛|buildathon|ideathon|创客松|jam|cup|杯", re.I)
NOT_CONTEST_RE = re.compile(
    r"办公时间|office hours|聚会|见面会|交流会|讲座|分享会|研讨会|招待|派对|欢乐时光|happy hour|"
    r"networking|meetup|演示日|演示之夜|demo day|获奖者展示|共工作|协同办公|圆桌|"
    r"沙龙|训练营|实战营|创作营|集训营|论坛|会议|webinar",
    re.I,
)
CHINESE_RE = re.compile(r"[\u4e00-\u9fff]")

# Secondary aggregators rank after first-party official platforms during deduplication
SECONDARY_SOURCES = ("modelscope", "competehub", "checkagent")

SOURCE_LABELS = {
    "cannjudge": "CANNJudge",
    "aicomp": "全球校园AI算法精英大赛",
    "mgtv": "芒果TV算法大赛",
    "tianchi": "阿里云天池",
    "datafountain": "DataFountain",
    "modelscope": "魔搭社区",
    "aistudio": "百度 AI Studio",
    "tencent": "腾讯云黑客松",
    "aibetas": "AIBetas",
    "devpost": "Devpost",
    "mlcontests": "ML Contests",
    "mlh": "MLH",
    "devfolio": "Devfolio",
    "hack2skill": "Hack2Skill",
    "hackerearth": "HackerEarth",
    "competehub": "AI赛事通",
    "checkagent": "CheckAgent",
}


def norm_name(name: str) -> str:
    return re.sub(r"[\s\u3000·・「」『』“”\"'（）()【】\[\]，,。.：:；;—\-|]+", "", name or "").lower()


def url_key(url: str | None) -> str | None:
    if not url:
        return None
    u = re.sub(r"[?&](ref|utm_\w+|live_from|from)=[^&]*", "", url.lower())
    return re.sub(r"^https?://(www\.)?|[/?&#]+$", "", u)


def off_topic(c: dict) -> bool:
    """Filter non-contest noise (meetups/salons/webinars) and off-topic events from secondary aggregators."""
    src_name = (c.get("sources") or [{}])[0].get("name", "")
    name = c.get("name") or ""
    url = c.get("official_url") or ""
    tags = c.get("tags") or []
    desc = c.get("description") or ""

    if NOT_CONTEST_RE.search(name) and not CONTEST_RE.search(name):
        return True

    if src_name == "AI赛事通":
        ai = ("机器学习/AI" in tags) or is_ai_related(name, desc, " ".join(tags)) or ("lablab.ai" in url)
        if "luma.com" in url or "lu.ma" in url:
            return not (CONTEST_RE.search(name) and not NOT_CONTEST_RE.search(name) and ai)
        return not ai
    return False


def infer_region(c: dict) -> str:
    if c.get("region") in ("国内", "国际"):
        return c["region"]
    tags = c.get("tags") or []
    if any(t in ("MLH", "国际", "Devpost", "Devfolio", "Hack2Skill", "HackerEarth") for t in tags):
        return "国际"
    city = c.get("city") or ""
    if re.search(r",\s*[A-Z]{2}$", city):
        return "国际"
    return "国内" if CHINESE_RE.search(c.get("organizer") or c.get("name") or "") else "国际"


def infer_mode(c: dict) -> str:
    city = (c.get("city") or "").strip()
    if not city:
        return "线上"
    has_online = bool(re.search(r"线上|online|virtual|远程", city, re.I))
    has_offline = bool(re.search(r"线下|hybrid|混合|in.?person|\+", city, re.I))
    if has_online and has_offline:
        return "混合"
    if has_online:
        return "线上"
    return "线下"


def enrich(c: dict) -> dict:
    item = dict(c)
    item["tags"] = list(dict.fromkeys(t.strip() for t in (item.get("tags") or []) if t and t.strip()))[:6]
    item["type"] = classify_type(item.get("name", ""), item.get("type"), item["tags"], item.get("description"))
    item["region"] = infer_region(item)
    item["mode"] = infer_mode(item)
    item["prize_cny"] = estimate_prize_cny(item.get("prize"))
    if not item.get("prize_tiers_manual"):
        item["prize_tiers"] = extract_prize_tiers(item.get("prize"), item.get("detail"), item.get("description"))
    if not item.get("compute_manual"):
        item["compute"] = analyze_compute(item)
    return item


def load_prev() -> list[dict]:
    json_f = DATA / "competitions.json"
    if json_f.exists():
        try:
            prev = json.loads(json_f.read_text(encoding="utf-8")).get("competitions", [])
            for c in prev:
                if c.get("sources"):
                    c["sources"] = c["sources"][:1]
            return prev
        except Exception:
            pass
    return []


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    manual_f = DATA / "manual.json"
    manual = json.loads(manual_f.read_text(encoding="utf-8")) if manual_f.exists() else []

    scraped: list[dict] = []
    source_stats: list[dict] = []

    source_files = sorted(
        SOURCES.glob("*.json"),
        key=lambda f: (SECONDARY_SOURCES.index(f.stem) if f.stem in SECONDARY_SOURCES else -1, f.stem),
    )
    for f in source_files:
        try:
            raw = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        comps = raw.get("competitions") or []
        scraped.extend(comps)
        source_stats.append({
            "key": f.stem,
            "name": SOURCE_LABELS.get(f.stem, f.stem),
            "count": len(comps),
            "updated": raw.get("updated") or date.today().isoformat(),
        })

    prev = load_prev()
    cutoff = (date.today() - timedelta(days=14)).isoformat()

    def alive(c: dict) -> bool:
        if c.get("keep_season"):
            return True
        final = c.get("end") or c.get("deadline")
        return not final or final >= cutoff

    merged: list[dict] = []
    by_name: dict[str, dict] = {}
    by_url: dict[str, dict] = {}
    seen_ids: set[str] = set()

    candidates = [x for x in manual if alive(x)] + [x for x in scraped + prev if alive(x) and not off_topic(x)]
    for raw_c in candidates:
        c = enrich(raw_c)
        cid = c.get("id")
        if not cid or cid in seen_ids:
            continue
        seen_ids.add(cid)

        k = norm_name(c["name"])
        u = url_key(c.get("official_url"))
        dup = by_name.get(k) or next(
            (by_name[e] for e in by_name if len(k) > 8 and len(e) > 8 and (k in e or e in k)),
            None,
        )
        if not dup and u and u in by_url:
            src_a = (by_url[u].get("sources") or [{}])[0].get("name")
            src_b = (c.get("sources") or [{}])[0].get("name")
            if src_a != src_b:
                dup = by_url[u]

        if dup:
            for s in c.get("sources") or []:
                if s not in dup["sources"]:
                    dup["sources"].append(s)
            # Backfill missing prize / deadline / organizer from secondary source if primary lacked it
            if not dup.get("prize") and c.get("prize"):
                dup["prize"] = c["prize"]
                dup["prize_cny"] = c["prize_cny"]
            if not dup.get("deadline") and c.get("deadline"):
                dup["deadline"] = c["deadline"]
            if not dup.get("organizer") and c.get("organizer"):
                dup["organizer"] = c["organizer"]
            if not dup.get("detail") and c.get("detail"):
                dup["detail"] = c["detail"]
            continue

        by_name[k] = c
        if u:
            by_url.setdefault(u, c)
        merged.append(c)

    # Archive expired items (>14 days past deadline/end)
    archive_f = DATA / "archive.json"
    archive = json.loads(archive_f.read_text(encoding="utf-8")) if archive_f.exists() else []
    known_archived = {c["id"] for c in archive if c.get("id")}
    expired = [p for p in prev if not alive(p) and p.get("id") not in known_archived]
    if expired or not archive_f.exists():
        items = archive + expired
        archive_f.write_text(
            "[\n" + ",\n".join(json.dumps(c, ensure_ascii=False, separators=(",", ":")) for c in items) + "\n]\n",
            encoding="utf-8",
        )

    source_stats.sort(key=lambda s: -s["count"])
    payload = {
        "updated": date.today().isoformat(),
        "total": len(merged),
        "sources": source_stats,
        "competitions": merged,
    }

    (DATA / "competitions.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (DATA / "data.js").write_text(
        "window.__DATA__ = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    print(
        f"[build] manual={len(manual)} + sources={len(scraped)} + prev={len(prev)} "
        f"-> {len(merged)} live ({len(source_stats)} sources), +{len(expired)} archived"
    )


if __name__ == "__main__":
    main()
