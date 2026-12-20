"""Fetch MLH (Major League Hacking) global season hackathons via public schema.org microdata."""
import re
import sys
from datetime import date

from common import fetch, write_source

SEASONS = [date.today().year, date.today().year + 1]


def meta(card: str, prop: str) -> str | None:
    m = re.search(r'itemProp="%s" content="([^"]*)"' % prop, card)
    return m.group(1) if m else None


def scan(url: str, today: str, comps: list, seen: set):
    page = fetch(url)
    for m in re.finditer(r'itemType="https://schema.org/Event"', page):
        card = page[m.start() : page.find("</a>", m.start())]
        event_url = meta(card, "url")
        start = meta(card, "startDate")
        end = meta(card, "endDate")
        name_m = re.search(r"<h4[^>]*>([^<]+)<", card)
        if not (event_url and start and end and name_m) or end[:10] < today:
            continue
        online = "OnlineEventAttendanceMode" in card
        loc = re.search(r'itemProp="addressLocality" content="([^"]*)"', card)
        country = re.search(r'itemProp="addressCountry" content="([^"]*)"', card)
        cid = "mlh-" + re.sub(r"\W+", "-", event_url.split("//")[-1]).strip("-")
        if cid in seen:
            continue
        seen.add(cid)
        city = "线上" if online else ", ".join(
            x.group(1).strip(" ,") for x in (loc, country) if x and x.group(1).strip(" ,")
        )
        comps.append({
            "id": cid,
            "name": name_m.group(1).strip(),
            "organizer": "MLH 认证",
            "official_url": event_url,
            "type": "黑客松",
            "tags": ["MLH", "黑客松"],
            "city": city or "海外线下",
            "region": "国际",
            "prize": None,
            "start": start[:10],
            "deadline": None,
            "end": end[:10],
            "description": "MLH（Major League Hacking）官方认证黑客松，支持全球开发者/高校学生参与。",
            "sources": [{"name": "MLH", "url": url}],
        })


def main():
    today, comps, seen = date.today().isoformat(), [], set()
    for season in SEASONS:
        try:
            scan(f"https://www.mlh.com/seasons/{season}/events", today, comps, seen)
        except Exception as e:
            print(f"[warn] mlh season {season}: {e}", file=sys.stderr)
    write_source("mlh", comps)


if __name__ == "__main__":
    main()
