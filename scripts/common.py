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
    if raw_type == "算子优化赛" or re.search(r"算子|Ascend\s*C|CANNJudge|\bCANN\b|\bHCCL\b|\bCUDA\b|Triton|Kernel优化|FlagOS|异构计算", blob, re.I):
        return "算子优化赛"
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


def extract_prize_tiers(prize: str | None, detail: str | None = None, desc: str | None = None) -> list[dict]:
    """Extract structured per-rank prize breakdown [{rank, amount, slots}] from real text.

    Strictly parses explicitly stated prize tiers (never invents or guesses numbers).
    """
    sources = [s for s in (prize, detail, desc) if s]
    if not sources:
        return []
    text = "\n".join(sources)

    tiers: list[dict] = []
    seen: set[tuple[str, str]] = set()

    # 1. Chinese structured tier patterns:
    # e.g. "一等奖100万元（1名）", "一等奖2名：各3000元", "金奖1万美元", "银奖每位5000美元",
    # "全场大奖50万元×1", "二等奖 3名 每名5万元", "第1名 ¥50,000"
    cn_rank = (
        r"(?:组委会特别大奖|全场大奖|特等奖|冠军|亚军|季军|"
        r"一等奖|二等奖|三等奖|金奖|银奖|铜奖|优胜奖|优秀奖|入围奖|"
        r"最佳[\u4e00-\u9fff]{1,6}奖|专项奖|单项奖|第[1-9一二三四五六七八九十](?:[-—~至到]\d+)?名)"
    )
    cn_amount = (
        r"(?:(?:US\$|HK\$|USD|RMB|CNY|[$€£¥])\s*[\d,]+(?:\.\d+)?\s*(?:万|[kKwW])?"
        r"|[\d,]+(?:\.\d+)?\s*(?:万元|万港元|万美元|万人民币|元|美元|美金|港元|港币|欧元|英镑|w|W))"
    )
    cn_slots = r"(?:(?:共|最多|限|全场)?\s*\d+\s*(?:名|个|位|人|队|支|组)|[×xX]\s*\d+)"

    # Pattern A: rank [slots?] ... amount [slots?]
    pat_cn = re.compile(
        rf"(?P<rank>{cn_rank})\s*"
        rf"(?:[（(]\s*(?P<s1>{cn_slots})[^）)]*[）)]|(?P<s2>{cn_slots}))?\s*"
        rf"[:：为各每名位奖金现金税前最高奖励设约达\s]{{0,14}}"
        rf"(?P<amt>{cn_amount})\s*"
        rf"(?:[（(]\s*(?P<s3>{cn_slots})[^）)]*[）)]|(?P<s4>{cn_slots}))?",
        re.I,
    )

    for m in pat_cn.finditer(text):
        rank = m.group("rank").strip()
        amt = re.sub(r"\s+", "", m.group("amt").strip())
        slots_raw = m.group("s1") or m.group("s2") or m.group("s3") or m.group("s4")
        slots = re.sub(r"\s+", "", slots_raw).replace("×", "×").replace("x", "×").replace("X", "×") if slots_raw else None
        key = (rank, estimate_prize_cny(amt) or amt)
        if key in seen:
            continue
        seen.add(key)
        tiers.append({"rank": rank, "amount": amt, "slots": slots})
        if len(tiers) >= 6:
            break

    # 2. English structured tier patterns (e.g. "1st Place: $50,000", "Grand Prize - $25,000 (2 winners)")
    if len(tiers) < 3:
        en_rank = (
            r"(?:Grand Prize|1st Place|First Place|2nd Place|Second Place|"
            r"3rd Place|Third Place|4th Place|5th Place|Top Winner|Runner[- ]?Up|Best Overall|\b1st\b|\b2nd\b|\b3rd\b)"
        )
        en_amt = r"(?:(?:US\$|USD|EUR|GBP|[$€£¥])\s*[\d,]+(?:\.\d+)?\s*[kKmM]?)"
        pat_en = re.compile(
            rf"(?P<rank>{en_rank})[:\-\s—]{{1,18}}(?P<amt>{en_amt})"
            rf"(?:\s*[（(]?\s*(?P<slots>\d+\s*(?:winners?|teams?|prizes?)))?",
            re.I,
        )
        en_map = {
            "grand prize": "全场大奖",
            "1st place": "第1名",
            "first place": "第1名",
            "1st": "第1名",
            "2nd place": "第2名",
            "second place": "第2名",
            "2nd": "第2名",
            "3rd place": "第3名",
            "third place": "第3名",
            "3rd": "第3名",
            "4th place": "第4名",
            "5th place": "第5名",
            "best overall": "综合最佳",
            "top winner": "冠军",
            "runner-up": "亚军",
            "runner up": "亚军",
        }
        for m in pat_en.finditer(text):
            raw_r = m.group("rank").strip()
            rank = en_map.get(raw_r.lower(), raw_r)
            amt = re.sub(r"\s+", "", m.group("amt").strip())
            slots = m.group("slots").strip() if m.group("slots") else None
            key = (rank, estimate_prize_cny(amt) or amt)
            if key in seen:
                continue
            seen.add(key)
            tiers.append({"rank": rank, "amount": amt, "slots": slots})
            if len(tiers) >= 6:
                break

    return tiers


def analyze_compute(c: dict) -> dict:
    """Assess compute provision / GPU requirements based on explicit competition text & verified platform rules."""
    name = c.get("name") or ""
    desc = c.get("description") or ""
    detail = c.get("detail") or ""
    prize = c.get("prize") or ""
    url = (c.get("official_url") or "").lower()
    src = ((c.get("sources") or [{}])[0].get("name") or "")
    ctype = c.get("type") or ""
    blob = " ".join([name, desc, detail, prize])

    # 1. Explicit self-compute mentions
    if re.search(r"自备算力|自行准备算力|自带\s*GPU|不提供算力|自备硬件|bring your own (?:gpu|compute)", blob, re.I):
        return {
            "status": "self",
            "label": "需自备算力",
            "note": "官方赛制注明需选手自备算力或本地硬件环境，参赛前请确认资源预算。",
        }

    # 2. Explicit official compute / credits / GPU support mentions
    if re.search(
        r"提供(?:免费)?算力|免费\s*(?:GPU|算力|NPU|云资源)|算力(?:支持|补贴|券|额度|配额|资源)|"
        r"PAI[-\s]?DSW|云算力|API\s*credits?|free\s*(?:gpu|compute|credits)|cloud\s*credits|"
        r"GPU\s*credits|赠送.*?(?:算力|积分|灵感值|额度)",
        blob,
        re.I,
    ):
        return {
            "status": "provided",
            "label": "官方提供算力",
            "note": "赛事公告明确提及提供官方算力、GPU 额度、云资源或创作/API 积分支持。",
        }

    # 3. Verified platform-hosted free compute environments
    if "kaggle.com" in url or "Kaggle" in (c.get("tags") or []):
        return {
            "status": "provided",
            "label": "官方提供算力",
            "note": "Kaggle 平台提供免费云端 Notebook（每周含 T4×2 / P100 GPU 与 TPU 额度）；冲榜大规模训练可按需补充自备算力。",
        }
    if src == "百度 AI Studio" or "aistudio.baidu.com" in url:
        return {
            "status": "provided",
            "label": "官方提供算力",
            "note": "百度飞桨 AI Studio 星河社区通常为参赛者提供免费 V100/A100 算力卡点。",
        }
    if src == "魔搭社区" or "modelscope.cn" in url:
        return {
            "status": "provided",
            "label": "官方提供算力",
            "note": "魔搭社区提供免费 Notebook GPU 算力额度，具体以对应赛题说明为准。",
        }
    if src == "阿里云天池" or "tianchi.aliyun.com" in url:
        return {
            "status": "self",
            "label": "部分自备算力",
            "note": "天池部分赛题提供 PAI-DSW 试用算力，但主流大模型/视觉算法赛冲榜通常需要自备 GPU 或云算力。",
        }

    # 4. Track-level practical guidance
    if ctype == "AI创作赛":
        return {
            "status": "low",
            "label": "云端工具/低算力",
            "note": "AIGC 视频/绘画创作赛多使用官方或在线生成平台（部分赠送创作积分），通常无需自备本地高端 GPU。",
        }
    if ctype in ("黑客松", "创意应用赛", "AI Agent赛"):
        return {
            "status": "low",
            "label": "轻量 / API 即可",
            "note": "应用开发与 Agent 黑客松以调用大模型 API 与快速原型构建为主，普通笔记本即可参赛，无需重型训练算力。",
        }
    if ctype in ("数据算法赛", "AI大模型赛"):
        return {
            "status": "self",
            "label": "建议自备算力",
            "note": "外部算法建模或大模型微调/评测类赛事一般不统一提供免费 GPU，建议提前准备本地或云端算力。",
        }

    return {
        "status": "unknown",
        "label": "以官方赛制为准",
        "note": "公开摘要暂未披露算力供给细则，请点击官方页面确认是否提供算力或 API 额度。",
    }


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
