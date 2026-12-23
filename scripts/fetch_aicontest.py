"""Read NietzSci's CC BY 4.0 daily list, linked at aicontest.nietzsci.com/about/."""
import html
import re
from datetime import date
from urllib.parse import urlsplit

from common import classify_type, fetch, write_source
from contest_filters import TECHNICAL, excluded

URL = "https://raw.githubusercontent.com/nietzsci/AiContestInfo/main/README.zh-CN.md"
ROW = re.compile(
    r"^\| (\d+)月(\d+)日 (\d\d:\d\d) \| \*\*\[(.*?)\]"
    r"\((https://aicontest\.nietzsci\.com/contest/([^/]+)/)\)\*\*<br\s*/?>(.*?)"
    r" \| (.*?) \| \[(.*?)\]\((https?://.+)\) \| (.*?) \|$"
)


def parse(markdown: str) -> list[dict]:
    stamp = re.search(r"(\d{4}) 年 (\d+) 月 (\d+) 日更新", markdown)
    if not stamp:
        raise ValueError("NietzSci list has no publication date")
    published = date(*map(int, stamp.groups()))
    year = None
    items = []
    parsed = 0
    for line in markdown.splitlines():
        if line.startswith("## "):
            heading = re.match(r"## (\d{4}) 年", line)
            year = int(heading[1]) if heading else None
        match = ROW.fullmatch(line)
        if not match:
            continue
        parsed += 1
        month, day, time, name, page, slug, task, prize, organizer, official, eligibility = (
            html.unescape(s.replace(r"\|", "|")) for s in match.groups()
        )
        if excluded(name, task, prize):
            continue
        # The first section spans seven days and may cross New Year.
        rollover = published.month == 12 and int(month) == 1
        end = date(year or published.year + int(rollover), int(month), int(day))
        host = urlsplit(official).hostname or ""
        platform = next((v for k, v in {
            "kaggle.com": "Kaggle", "devpost.com": "Devpost", "tianchi.aliyun.com": "天池",
            "zindi.world": "Zindi", "zindi.africa": "Zindi", "drivendata.org": "DrivenData",
            "codabench.org": "Codabench",
        }.items() if host == k or host.endswith("." + k)), None)
        tags = [platform] if platform else []
        kind = classify_type(name, None, tags, task)
        if kind == "AI创作赛":
            if not TECHNICAL.search(name + task):
                continue
            kind = "数据算法赛"
        mode = "待确认"
        if re.search(r"线下|现场(?:参赛|比赛|做|决赛)|决赛.{0,10}现场", task):
            mode = "混合" if re.search("线上|决赛|入围", task) else "线下"
        elif re.search("线上|远程", task) or platform in ("Kaggle", "Zindi", "DrivenData", "Codabench"):
            mode = "线上"
        items.append({
            "id": f"aicontest-{slug}", "name": name, "official_url": official,
            "organizer": organizer, "type": kind, "tags": tags, "mode": mode,
            "description": f"{task}。中国大陆参赛资格：{eligibility}。提交截止（北京时间）：{end} {time}。",
            "prize": prize, "end": end.isoformat(), "signup": "open",
            "sources": [{"name": "全球AI大赛", "url": page}],
        })
    if not items or parsed < markdown.count("](https://aicontest.nietzsci.com/contest/") * 0.9:
        raise ValueError("Unexpected NietzSci table format, retaining previous data")
    return items


if __name__ == "__main__":
    write_source("aicontest", parse(fetch(URL)))
