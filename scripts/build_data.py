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
from urllib.parse import urlsplit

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
SECONDARY_SOURCES = ("modelscope", "competehub", "checkagent", "aicontest", "openmlcomp")
FILTERED_FEEDS = ("aicontest-", "openmlcomp-")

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
    "aicontest": "全球AI大赛",
    "openmlcomp": "Open ML Competitions",
}


def norm_name(name: str) -> str:
    return re.sub(r"[\s\u3000·・「」『』“”\"'（）()【】\[\]，,。.：:；;—\-|]+", "", name or "").lower()


def url_key(url: str | None) -> str | None:
    if not url:
        return None
    u = re.sub(r"[?&](ref|utm_\w+|live_from|from)=[^&]*", "", url.lower())
    return re.sub(r"^https?://(www\.)?|[/?&#]+$", "", u)


# Only recognize competition routes on the actual platform host. Other links
# (including project sites and registration forms) retain legacy matching.
PLATFORMS = {
    "kaggle.com": ("kaggle", r"/(?:c|competitions)/([\w-]+)", "https://www.kaggle.com/competitions/{}"),
    "codabench.org": ("codabench", r"/competitions/(\d+)", "https://www.codabench.org/competitions/{}/"),
    "tianchi.aliyun.com": ("tianchi", r"/competition/entrance/(\d+)", "https://tianchi.aliyun.com/competition/entrance/{}"),
    "zindi.world": ("zindi", r"/competitions/([\w-]+)", "https://zindi.world/competitions/{}"),
    "drivendata.org": ("drivendata", r"/competitions/(\d+)", "https://www.drivendata.org/competitions/{}/"),
    "datafountain.cn": ("datafountain", r"/competitions/(\d+)", "https://www.datafountain.cn/competitions/{}"),
}


def platform_link(url: str | None) -> tuple[str, str] | None:
    try:
        parts = urlsplit(url or "")
    except ValueError:
        return None
    host = (parts.hostname or "").removeprefix("www.")
    rule = PLATFORMS.get("zindi.world" if host == "zindi.africa" else host)
    if not rule or parts.scheme not in ("http", "https"):
        return None
    platform, route, homepage = rule
    match = re.match(route + r"(?:/|$)", parts.path, re.ASCII | re.I)
    if not match:
        return None
    slug = match[1]
    return f"{platform}:{slug.lower()}", homepage.format(slug)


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
    if c.get("id", "").startswith("aicontest-") and c.get("mode"):
        return c["mode"]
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
    item["sources"] = list(c.get("sources") or [])
    item["tags"] = list(dict.fromkeys(t.strip() for t in (item.get("tags") or []) if t and t.strip()))
    if link := platform_link(item.get("official_url")):
        item["platform_id"], item["official_url"] = link
    if item.get("prize"):
        item["prize"] = re.sub(r"^US\$\s*", "$", item["prize"])
    item["type"] = classify_type(item.get("name", ""), item.get("type"), item["tags"], item.get("description"))
    item["region"] = infer_region(item)
    item["mode"] = infer_mode(item)
    item["prize_cny"] = estimate_prize_cny(item.get("prize"))
    # The generic estimator treats unrecognized currencies as CNY. Keep the
    # original reward text without ranking e.g. Korean won as Chinese yuan.
    if item.get("id", "").startswith(FILTERED_FEEDS):
        reward = item.get("prize") or ""
        if not re.search(r"(?<![A-Za-z])[$¥€£]|HK\$|USD\b|CNY\b|人民币|美元", reward) or "USDC" in reward:
            item["prize_cny"] = 0
    if not item.get("prize_tiers_manual"):
        item["prize_tiers"] = extract_prize_tiers(item.get("prize"), item.get("detail"), item.get("description"))
    if not item.get("compute_manual"):
        item["compute"] = analyze_compute(item)
    return item


def load_prev() -> list[dict]:
    json_f = DATA / "competitions.json"
    if json_f.exists():
        try:
            return json.loads(json_f.read_text(encoding="utf-8")).get("competitions", [])
        except Exception:
            pass
    return []


def primary_source(c: dict) -> str:
    return (c.get("sources") or [{}])[0].get("name", "")


def merge_fields(target: dict, other: dict):
    """Keep the primary record's ID and enrich it with secondary evidence."""
    for source in other["sources"]:
        if source not in target["sources"]:
            target["sources"].append(source)
    if other.get("platform_id") and not target.get("platform_id"):
        target["platform_id"] = other["platform_id"]
        target["official_url"] = other["official_url"]

    names = list(dict.fromkeys([target["name"], *target.get("aliases", []),
                                other["name"], *other.get("aliases", [])]))
    target["name"] = next((name for name in names if CHINESE_RE.search(name)), names[0])
    if len(names) > 1:
        target["aliases"] = [name for name in names if name != target["name"]]
    ids = [*target.get("merged_ids", []), other["id"], *other.get("merged_ids", [])]
    target["merged_ids"] = [key for key in dict.fromkeys(ids) if key != target["id"]]
    target["tags"] = list(dict.fromkeys(target["tags"] + other["tags"]))

    # CheckAgent publishes Beijing dates. ML Contests often gives only a
    # calendar day without a timezone. Never shift a date-only value by guesswork.
    use_beijing = primary_source(target) == "ML Contests" and primary_source(other) == "CheckAgent"
    for key in ("start", "deadline", "end"):
        if other.get(key) and (not target.get(key) or use_beijing):
            target[key] = other[key]
    for key in ("organizer", "official_url", "detail", "description", "prize_tiers"):
        if not target.get(key) and other.get(key):
            target[key] = other[key]
    if not target.get("prize") and other.get("prize"):
        target["prize"], target["prize_cny"] = other["prize"], other["prize_cny"]
    if not target.get("compute_manual"):
        if other.get("compute_manual"):
            target["compute"], target["compute_manual"] = other["compute"], True
        else:
            # Explicit compute statements outrank platform defaults.
            evidence = [target.get("detail"), *(other.get(k) for k in ("name", "detail", "description", "prize"))]
            target["compute"] = analyze_compute(dict(target, detail="\n".join(filter(None, evidence))))


def deduplicate(candidates: list[dict]) -> list[dict]:
    merged = []
    by_platform = {}
    by_url = {}
    names = []
    seen_ids = set()
    for raw in candidates:
        cid = raw.get("id")
        if not cid or cid in seen_ids:
            continue
        seen_ids.add(cid)
        c = enrich(raw)
        pid = c.get("platform_id")
        name = norm_name(c["name"])
        url = url_key(c.get("official_url"))
        match = by_platform.get(pid)

        # A known platform ID always beats a title, even an exact match.
        if not match:
            for existing_name, existing in names:
                if pid and existing.get("platform_id"):
                    continue
                # Separate editions or cities often share a title prefix.
                if (cid.startswith(FILTERED_FEEDS) and
                        primary_source(c) == primary_source(existing) and url != url_key(existing.get("official_url"))):
                    continue
                if name == existing_name:
                    match = existing
                    break
                if not match and min(len(name), len(existing_name)) > 8:
                    if name in existing_name or existing_name in name:
                        match = existing
        if not match and url in by_url:
            existing = by_url[url]
            if not (pid and existing.get("platform_id")) and primary_source(existing) != primary_source(c):
                match = existing
        if match:
            merge_fields(match, c)
        else:
            merged.append(c)
            match = c
            names.append((name, match))
        if pid:
            by_platform[pid] = match
        if url:
            by_url.setdefault(url, match)
    return merged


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

    # These two feeds are snapshots. Do not resurrect removed/filtered rows
    # from yesterday's merged output. Failed fetches retain the source cache.
    history = [x for x in prev if not x["id"].startswith(FILTERED_FEEDS)]
    candidates = [x for x in manual if alive(x)] + [x for x in scraped + history if alive(x) and not off_topic(x)]
    merged = deduplicate(candidates)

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
