"""Collect public competition facts from CheckAgent, without copying article bodies."""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor

from common import SOURCES, clean_html, fetch, iso_date, write_source

BASE = "https://www.checkagent.cn"
SIGNUP = {"可报名": "open", "报名已截止": "closed", "未开始": "upcoming"}
INTERNATIONAL = {"kaggle", "zindi", "codabench", "drivendata", "aicrowd", "evalai",
                 "ieee", "acm", "semeval", "itu", "frontieror"}


def get(path: str) -> str:
    return fetch(BASE + path, timeout=10, retries=1)


def field(pattern: str, body: str) -> str:
    match = re.search(pattern, body, re.S)
    return clean_html(match[1]) if match else ""


def notices() -> dict[str, str]:
    rows = {}
    page = 1
    while True:
        body = get(f"/content/notice?page={page}")
        matches = re.findall(r'<a class="notice-row" href="/article/(\d+)">(.*?)</a>', body, re.S)
        if not matches or all(key in rows for key, _ in matches):
            raise ValueError(f"Unexpected CheckAgent listing on page {page}")
        rows.update(matches)
        page += 1
        if not re.search(fr'href="/content/notice\?page={page}(?:&|")', body):
            return rows


def article(key: str, row: str) -> dict:
    path = f"/article/{key}"
    body = get(path)
    name = field(r"<h3>(.*?)</h3>", row)
    labels = [clean_html(s) for s in re.findall(r"<span[^>]*>(.*?)</span>", row.split("notice-labels")[-1])]
    platform = labels[0] if labels else ""
    status = field(r'notice-facts"[^>]*>\s*<span[^>]*>(.*?)</span>', row)
    dates = {clean_html(k): iso_date(v) for k, v in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", body, re.S)}
    official = field(r'<a [^>]*href="(https?://[^"]+)"[^>]*>\s*查看赛事链接', body)
    if not official:
        # Older notices sometimes link the competition only inside the article.
        prose = body.partition('class="prose"')[2].split('class="share-footer"')[0]
        official = field(
            r'<a [^>]*href="(https?://(?:zindi\.world/competitions/|tianchi\.aliyun\.com/competition/entrance/|'
            r'(?:www\.)?kaggle\.com/competitions/|(?:www\.)?codabench\.org/competitions/)[^"]+)"', prose
        ) or field(r'赛事官网[：:]?\s*<a [^>]*href="(https?://[^"]+)"', prose)
    if not name or not (dates or official):
        raise ValueError(f"Unrecognized contest: {path}")
    return {
        "id": f"checkagent-{key}", "name": name, "official_url": official or None,
        "type": "数据算法赛", "tags": labels[:-1], "city": "线上",
        "region": "国际" if platform.lower().split(" ")[0] in INTERNATIONAL else "国内",
        "prize": field(r"奖金\s*·\s*([^<]+)", row) or None,
        "start": dates.get("报名开始") or dates.get("开赛时间"),
        "deadline": dates.get("报名截止"), "end": dates.get("比赛结束"),
        "signup": SIGNUP.get(status),
        "sources": [{"name": "CheckAgent", "url": BASE + path}],
    }


def hosted() -> list[dict]:
    body = get("/contests")
    if 'class="contest-directory"' not in body:
        raise ValueError("Unexpected CheckAgent contest directory")
    items = []
    for card in re.findall(r'<article class="card contest-card".*?</article>', body, re.S):
        key = field(r'href="/contest/(\d+)"', card)
        name = field(r'<a href="/contest/\d+">(.*?)</a>', card)
        if not key or not name:
            raise ValueError("Unexpected hosted contest card")
        url = f"{BASE}/contest/{key}"
        end = field(r'class="contest-dates".*?(\d{4}\.\d{2}\.\d{2})', card)
        items.append({
            "id": f"checkagent-hosted-{key}", "name": name, "official_url": url,
            "organizer": "CheckAgent", "type": "数据算法赛", "city": "线上",
            "end": iso_date(end.replace(".", "-")),
            "signup": "ended" if "已结束" in card else None,
            "sources": [{"name": "CheckAgent", "url": url}],
        })
    return items


def main():
    rows = notices()
    items = hosted()
    cache = SOURCES / "checkagent.json"
    previous = {}
    if cache.exists():
        previous = {c["id"]: c for c in json.loads(cache.read_text(encoding="utf-8"))["competitions"]}
    failures = 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        tasks = {key: pool.submit(article, key, row) for key, row in rows.items()}
        for key, task in tasks.items():
            try:
                items.append(task.result())
            except Exception as exc:
                failures += 1
                print(f"[warning] CheckAgent article {key}: {exc}")
                if cached := previous.get(f"checkagent-{key}"):
                    items.append(cached)
    if failures == len(rows):
        raise RuntimeError("All CheckAgent articles failed, keeping previous cache")
    write_source("checkagent", items)


if __name__ == "__main__":
    main()
