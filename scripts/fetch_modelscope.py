"""Fetch 魔搭社区 (ModelScope) AI competitions via public JSON API."""
import json
from datetime import date, datetime, timedelta, timezone

from common import classify_type, fetch, write_source

API = "https://www.modelscope.cn/api/v1/competitions?PageSize=50&PageNumber={page}"
CST = timezone(timedelta(hours=8))
TYPES = {"hackathon": "黑客松", "llm": "AI大模型赛", "application": "创意应用赛"}


def day(ts: int | None) -> str | None:
    return datetime.fromtimestamp(ts, CST).date().isoformat() if ts else None


def normalize(r: dict) -> dict:
    organizers = [o["Name"].strip() for o in (r.get("OrganizerInfo") or []) if o.get("Name")]
    bonus = r.get("Bonus") or 0
    bonus_desc = (r.get("BonusDesc") or "").strip()
    name = r["Title"].strip()
    desc = (r.get("Brief") or "").strip()[:320]
    raw_type = TYPES.get(r.get("Category"), "AI创作赛")
    return {
        "id": f"modelscope-{r['Id']}",
        "name": name,
        "organizer": "、".join(organizers) or "魔搭社区",
        "official_url": f"https://modelscope.cn/events/{r['Id']}",
        "type": classify_type(name, raw_type, ["魔搭"], desc),
        "tags": ["魔搭", r.get("Category") or "AI"],
        "city": (r.get("EventLocation") or "").strip() or "线上",
        "region": "国内",
        "prize": bonus_desc if bonus_desc.strip("0") else (f"¥{bonus:,}" if bonus else None),
        "start": day(r.get("SignUpStart")),
        "deadline": day(r.get("RegistrationDeadline")),
        "end": day(r.get("EndTime")),
        "description": desc,
        "sources": [{"name": "魔搭社区", "url": "https://modelscope.cn/active"}],
    }


def main():
    races = []
    for page in range(1, 20):
        items = json.loads(fetch(API.format(page=page))).get("Data", {}).get("Races") or []
        races += [r for r in items if r.get("EventType") == "competition" and r.get("PublishStatus") == 1]
        if len(items) < 50:
            break
    today = date.today().isoformat()
    comps = [normalize(r) for r in races]
    write_source("modelscope", [c for c in comps if (c["end"] or c["deadline"] or today) >= today])


if __name__ == "__main__":
    main()
