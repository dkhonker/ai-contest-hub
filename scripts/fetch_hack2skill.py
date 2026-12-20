"""Fetch Hack2Skill public corporate & flagship hackathons via public REST API."""
import json
from datetime import date, timedelta

from common import classify_type, fetch, is_ai_related, write_source

API = (
    "https://vision.hack2skill.com/api/v1/innovator/public/event/public-list"
    "?page={page}&records=50&search=&start={start}&end={end}"
)
EXTRA_HEADERS = {
    "Referer": "https://vision.hack2skill.com/hackathons-listing",
    "Origin": "https://vision.hack2skill.com",
}

MODE_MAP = {"ONLINE": "线上", "VIRTUAL": "线上", "HYBRID": "线上 + 线下", "IN_PERSON": "线下"}


def normalize(item: dict) -> dict | None:
    title = (item.get("title") or "").strip()
    slug = (item.get("eventUrl") or "").strip()
    if not (title and slug):
        return None
    mode = (item.get("mode") or "").upper()
    flag = (item.get("flag") or "").upper()
    # Keep flagship corporate events, online hackathons, or AI-related events
    if not (flag == "FLAGSHIP" or mode in ("ONLINE", "VIRTUAL", "HYBRID") or is_ai_related(title)):
        return None
    reg_start = (item.get("registrationStart") or "")[:10] or None
    reg_end = (item.get("registrationEnd") or "")[:10] or None
    sub_end = (item.get("submissionEnd") or "")[:10] or None
    end = sub_end or reg_end
    city = MODE_MAP.get(mode, "线上")
    tags = ["Hack2Skill"]
    if flag == "FLAGSHIP":
        tags.append("企业旗舰赛")
    if item.get("ticket") == "FREE":
        tags.append("免费参赛")
    url = slug if slug.startswith("http") else f"https://vision.hack2skill.com/event/{slug}"
    return {
        "id": f"h2s-{item.get('_id') or slug}",
        "name": title,
        "organizer": "Hack2Skill 合作企业",
        "official_url": url,
        "type": classify_type(title, "黑客松", tags, ""),
        "tags": tags,
        "city": city,
        "region": "国际",
        "prize": None,
        "start": reg_start,
        "deadline": reg_end,
        "end": end,
        "description": f"Hack2Skill 企业/开发者黑客松（形式：{city}，参赛方式：{item.get('participation') or '团队/个人'}）。",
        "sources": [{"name": "Hack2Skill", "url": "https://vision.hack2skill.com/hackathons-listing"}],
    }


def main():
    today = date.today()
    start_s = (today - timedelta(days=30)).isoformat() + "T00:00:00.000Z"
    end_s = (today + timedelta(days=365)).isoformat() + "T23:59:59.000Z"
    comps, seen = [], set()
    for page in range(1, 5):
        raw = json.loads(fetch(API.format(page=page, start=start_s, end=end_s), EXTRA_HEADERS))
        docs = raw.get("data")
        if isinstance(docs, dict):
            docs = docs.get("docs") or []
        if not docs:
            break
        for item in docs:
            c = normalize(item)
            if not c or c["id"] in seen:
                continue
            seen.add(c["id"])
            if (c["end"] or c["deadline"] or today.isoformat()) >= today.isoformat():
                comps.append(c)
        if len(docs) < 50:
            break
    write_source("hack2skill", comps)


if __name__ == "__main__":
    main()
