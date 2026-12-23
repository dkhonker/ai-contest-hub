"""Read Alex Chilton's public competition table, not the personal Kaggle board."""
import hashlib
import html
import re
from datetime import datetime

from common import clean_html, fetch, write_source
from contest_filters import excluded

URL = "https://alexchilton.github.io/ml-competitions/"


def parse(page: str) -> list[dict]:
    table = re.search(r'<tbody\b[^>]*\bid="tb"[^>]*>(.*?)</tbody>', page, re.S)
    if not table:
        raise ValueError("Open ML competition table missing")
    items = {}
    for topic, row in re.findall(r'<tr data-t="([^"]*)"[^>]*>(.*?)</tr>', table[1], re.S):
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 4:
            continue
        link = re.search(r'<a\b[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', cells[1], re.S)
        if not link:
            continue
        url, name = html.unescape(link[1]), clean_html(link[2])
        platform, prize = clean_html(cells[0]), clean_html(cells[2])
        if not name or excluded(name, reward=prize) or "/playground-series-" in url:
            continue
        # This column is a competition end date, not a registration deadline.
        date_match = re.search(r"\b\d{1,2} [A-Za-z]{3} \d{4}\b", clean_html(cells[3]))
        end = datetime.strptime(date_match[0], "%d %b %Y").date().isoformat() if date_match else None
        if not end and "ongoing" not in cells[3].lower():
            continue
        prize = re.sub(r"(?<=\d) (?=\d{3}\b)", ",", prize.replace("￥", "¥"))
        prize = re.sub(r"^([\d,]+) USD$", r"$\1", prize, flags=re.I)
        prize = re.sub(r"([€$])([\d,]+) (?:USD|EUR)$", r"\1\2", prize, flags=re.I)
        key = hashlib.sha256(url.rstrip("/").encode()).hexdigest()[:20]
        items[key] = {
            "id": f"openmlcomp-{key}", "name": name, "official_url": url,
            "type": "数据算法赛", "tags": [platform, html.unescape(topic)],
            "city": "线上", "region": "国内" if platform == "Tianchi" else "国际",
            "end": end, "prize": prize or None,
            "sources": [{"name": "Open ML Competitions", "url": URL}],
        }
    if not items:
        raise ValueError("No Open ML contests parsed, retaining previous data")
    return list(items.values())


if __name__ == "__main__":
    write_source("openmlcomp", parse(fetch(URL)))
