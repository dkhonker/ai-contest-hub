"""Shared helpers for AI Contest Hub source fetchers (pure Python stdlib, zero external deps)."""
from __future__ import annotations

import html
import json
import re
import ssl
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SOURCES = DATA / "sources"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/html, application/xhtml+xml, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

CN_DATE = re.compile(r"(20\d\d)\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日?")
ISO_DATE = re.compile(r"(20\d\d)[-/](\d{1,2})[-/](\d{1,2})")

AI_KEYWORDS = re.compile(
    r"\bAI\b|\bML\b|\bLLM\b|\bGPT\b|\bAGI\b|\bNLP\b|\bCV\b|\bRAG\b|\bMCP\b|"
    r"agent|machine learning|deep learning|generative|gen\s?ai|neural|foundation model|"
    r"robotics|autonomous|vla|multimodal|copilot|claude|gemini|openai|deepseek|qwen|"
    r"人工智能|大模型|智能体|深度学习|机器学习|具身|算法|千问|混元|文心|多模态|AIGC|智算",
    re.I,
)


def fetch(url: str, extra_headers: dict | None = None, timeout: int = 22, retries: int = 2) -> str:
    """Clean HTTP GET with gentle retry on transient network/5xx failures."""
    hdrs = {**HEADERS, **(extra_headers or {})}
    ctx = ssl.create_default_context()
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                return resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404, 410):
                raise
            last_err = e
        except Exception as e:
            last_err = e
        if attempt < retries:
            time.sleep(1.2 * (attempt + 1))
    assert last_err is not None
    raise last_err


def rsc_payload(html_text: str) -> str:
    """Extract and join Next.js App Router streamed RSC flight chunks."""
    chunks = re.findall(r'self\.__next_f\.push\(\[1,\s*"((?:[^"\\]|\\.)*)"\]\)', html_text)
    out = []
    for c in chunks:
        try:
            out.append(json.loads(f'"{c}"'))
        except json.JSONDecodeError:
            pass
    return "".join(out)


def balanced_objects(payload: str, marker: str):
    """Yield balanced JSON objects starting right after each `marker` occurrence."""
    for m in re.finditer(re.escape(marker), payload):
        start = m.end()
        depth = 0
        in_str = False
        esc = False
        for i in range(start, len(payload)):
            ch = payload[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        yield json.loads(payload[start : i + 1])
                    except json.JSONDecodeError:
                        pass
                    break


def clean_html(s: str | None) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).replace("\xa0", " ").strip()


def iso_date(s: str | None) -> str | None:
    if not s:
        return None
    m = CN_DATE.search(s)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = ISO_DATE.search(s)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return None


def estimate_prize_cny(prize: str | None) -> int:
    """Estimate cash RMB value of a prize string for sorting and tier filtering."""
    if not prize:
        return 0
    s = prize.strip()
    # Ignore non-cash points/likes/tokens/credits quantities like "500万奇想AI积分" or "100万有效赞"
    cleaned = re.sub(
        r"[\d,]+(?:\.\d+)?\s*(?:万|亿|[kKmMwW])?\s*(?:奇想AI|平台|社区)?(?:积分|灵感值|算力券|算力点|点券|有效赞|点赞|播放|曝光|流量|tokens?|credits?)",
        "",
        s,
        flags=re.I,
    )

    best = 0.0
    # Match currency-tagged amounts individually so mixed currencies (e.g. 1万美元 + 2万元) parse accurately
    pattern = re.compile(
        r"(?P<pre>USD|US\$|HK\$|HKD|EUR|GBP|RMB|CNY|[$€£¥])?\s*"
        r"(?P<num>[\d,]+(?:\.\d+)?)\s*"
        r"(?P<unit>万|亿|[kKmMwW])?\s*"
        r"(?P<post>美元|美金|USD|欧元|EUR|英镑|GBP|港元|港币|HKD|人民币|元|RMB|CNY)?",
        re.I,
    )
    default_mult = 7.2 if re.search(r"USD|US\$|\$|美元|美金", cleaned, re.I) and not re.search(r"¥|元|RMB|CNY", cleaned, re.I) else 1.0

    for m in pattern.finditer(cleaned):
        try:
            val = float(m.group("num").replace(",", ""))
        except ValueError:
            continue
        unit = (m.group("unit") or "").lower()
        pre = (m.group("pre") or "").upper()
        post = (m.group("post") or "").upper()
        # Skip bare small integers without unit or currency (e.g. "S2", "×1", "10人", "第1名")
        if not (pre or post or unit) and val < 500:
            continue
        if unit in ("万", "w"):
            val *= 10_000
        elif unit == "亿":
            val *= 100_000_000
        elif unit == "k":
            val *= 1_000
        elif unit == "m":
            val *= 1_000_000

        cur = pre or post
        if cur in ("$", "USD", "US$", "美元", "美金"):
            mult = 7.2
        elif cur in ("€", "EUR", "欧元"):
            mult = 7.8
        elif cur in ("£", "GBP", "英镑"):
            mult = 9.1
        elif cur in ("HK$", "HKD", "港元", "港币"):
            mult = 0.92
        elif cur in ("¥", "元", "人民币", "RMB", "CNY"):
            mult = 1.0
        else:
            mult = default_mult

        cny = val * mult
        if cny > best:
            best = cny
    return int(round(best))


def is_ai_related(*texts: str | None) -> bool:
    combined = " ".join(t for t in texts if t)
    return bool(AI_KEYWORDS.search(combined))


def classify_type(name: str, raw_type: str | None = None, tags: list[str] | None = None, desc: str | None = None) -> str:
    """Normalize diverse platform competition types into unified tracks."""
    blob = " ".join([name or "", raw_type or "", " ".join(tags or []), (desc or "")[:200]])
    if raw_type in ("黑客松", "数据算法赛", "AI大模型赛", "AI Agent赛", "创意应用赛", "AI创作赛"):
        if raw_type == "黑客松" and re.search(r"agent|智能体|mcp", name, re.I):
            return "黑客松"
        return raw_type
    if re.search(r"黑客松|黑客马拉松|hackathon|buildathon|ideathon|创客松", blob, re.I):
        return "黑客松"
    if re.search(r"\bAI\s*Agent\b|智能体|multi-agent|mcp", blob, re.I):
        return "AI Agent赛"
    if re.search(r"AI视频|AI绘画|短片|漫剧|AIGC创作|微电影|图像生成|音乐生成", blob, re.I):
        return "AI创作赛"
    if re.search(r"大模型|\bLLM\b|微调|推理|评测|对齐|RAG|语言模型", blob, re.I):
        return "AI大模型赛"
    if re.search(r"算法|数据科学|kaggle|天池|datafountain|机器学习|cv|nlp|预测|分割|检测|竞赛赛道", blob, re.I):
        return "数据算法赛"
    if re.search(r"创意|应用|零代码|产品|开发赛|创新赛|创业", blob, re.I):
        return "创意应用赛"
    return "AI综合赛"


def write_source(name: str, competitions: list[dict]):
    SOURCES.mkdir(parents=True, exist_ok=True)
    ordered = sorted(competitions, key=lambda c: c.get("id") or "")
    target = SOURCES / f"{name}.json"
    if target.exists():
        try:
            if json.loads(target.read_text(encoding="utf-8")).get("competitions") == ordered:
                print(f"[unchanged] {name}: {len(ordered)} competitions")
                return
        except Exception:
            pass
    out = {"updated": date.today().isoformat(), "source": name, "count": len(ordered), "competitions": ordered}
    target.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[updated]   {name}: {len(ordered)} competitions")
