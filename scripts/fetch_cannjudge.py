"""Fetch Huawei Ascend CANNJudge (cannjudge.cn) multi-season operator optimization competitions.

Uses CANNJudge's public JSON APIs:
- /api/groups/public -> resolves public group ID dynamically
- /api/contests/group/{group_id} -> fetches all public AscendC / CANN / HCCL contests & seasons
- /api/contests/featured -> identifies current flagship featured contests
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone

from common import fetch, write_source

BASE = "https://cannjudge.cn"
CST = timezone(timedelta(hours=8))

# Verified official prize & compute metadata published on HiAscend / GCC for flagship CANNJudge series
KNOWN_SERIES_META = [
    (
        re.compile(r"asic-op-s10|算子挑战赛.*S10", re.I),
        {
            "organizer": "华为技术有限公司、人工智能与数字经济广东省实验室（深圳）",
            "prize": "总奖池 ¥120,000（含税）；一等奖5名各1万元、二等奖5名各5000元、三等奖5名各2000元、优秀奖35名各1000元",
            "prize_tiers": [
                {"rank": "一等奖", "amount": "¥10,000", "slots": "5名"},
                {"rank": "二等奖", "amount": "¥5,000", "slots": "5名"},
                {"rank": "三等奖", "amount": "¥2,000", "slots": "5名"},
                {"rank": "优秀奖", "amount": "¥1,000", "slots": "35名"},
            ],
            "prize_tiers_manual": True,
            "compute": {
                "status": "provided",
                "label": "官方提供算力",
                "note": "官方提供昇腾云算力代金券（每队最多申请 5 次 × 300 元华为云代金券）及 CANNJudge 在线 NPU 评测（Atlas A2 / CANN 9.1.0）。",
            },
            "compute_manual": True,
        },
    ),
    (
        re.compile(r"gcc_2026_mfg|制造行业算子专场", re.I),
        {
            "organizer": "粤港澳大湾区国家技术创新中心、华为技术有限公司、全球计算联盟（GCC）",
            "prize": "总奖池 ¥250,000（含税）；决赛一等奖2.5万元（1队）、二等奖1.5万元（2队）、三等奖1万元（3队）；预赛单题最高4000元",
            "prize_tiers": [
                {"rank": "决赛一等奖", "amount": "¥25,000", "slots": "1队"},
                {"rank": "决赛二等奖", "amount": "¥15,000", "slots": "2队"},
                {"rank": "决赛三等奖", "amount": "¥10,000", "slots": "3队"},
                {"rank": "预赛单题冠军", "amount": "¥4,000", "slots": "每题1队"},
            ],
            "prize_tiers_manual": True,
            "compute": {
                "status": "provided",
                "label": "官方提供算力",
                "note": "基于昇腾 910B 算力与 CANN 开源社区，官方提供云端算力环境及 CANNJudge 在线性能评测。",
            },
            "compute_manual": True,
        },
    ),
    (
        re.compile(r"2026_electronic|电力行业算子专场", re.I),
        {
            "organizer": "国家人工智能应用中试基地（电力）、南方电网超高压输电公司、华为技术有限公司、全球计算联盟",
            "prize": "总奖池 ¥190,000（含税）；决赛一等奖2万元、二等奖1.5万元（2队）、三等奖1万元（3队）；预赛每题一等奖5000元",
            "prize_tiers": [
                {"rank": "决赛一等奖", "amount": "¥20,000", "slots": "1队"},
                {"rank": "决赛二等奖", "amount": "¥15,000", "slots": "2队"},
                {"rank": "决赛三等奖", "amount": "¥10,000", "slots": "3队"},
                {"rank": "预赛单题一等奖", "amount": "¥5,000", "slots": "10题各1队"},
            ],
            "prize_tiers_manual": True,
            "compute": {
                "status": "provided",
                "label": "官方提供算力",
                "note": "提供昇腾 NPU 云算力支持与 CANNJudge 在线精度/性能判题评测。",
            },
            "compute_manual": True,
        },
    ),
    (
        re.compile(r"ladder|算子天梯赛", re.I),
        {
            "organizer": "华为昇腾 · CANN 开源社区",
            "prize": "月度结算奖励性能榜首（具体激励及年度总决赛奖项见 GitCode 官方页面）",
            "compute": {
                "status": "provided",
                "label": "官方提供算力",
                "note": "CANNJudge 提供昇腾 NPU 实时在线编译评测与性能打榜，配合 CANNLab 云端开发环境即可参赛。",
            },
            "compute_manual": True,
        },
    ),
]


def iso_cst(ts: str | None) -> str | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(CST).date().isoformat()
    except ValueError:
        return ts[:10]


def parse_organizer(desc: str) -> str:
    m = re.search(r"主办[:：]\s*([^\n]{2,90})", desc)
    if m:
        return m.group(1).strip()
    m2 = re.search(r"由([^，。\n]{2,30})主办", desc)
    if m2:
        return f"{m2.group(1).strip()}、华为技术有限公司"
    return "华为昇腾 · CANN 开源社区"


def build_tags(name: str, title: str, probs: int, ongoing: bool) -> list[str]:
    tags = ["华为昇腾", "CANNJudge", "Ascend C"]
    blob = f"{name} {title}"
    if "HCCL" in blob or "通信库" in blob:
        tags.append("HCCL通信库")
    elif "天梯赛" in blob or "ladder" in name:
        tags.append("月度天梯赛")
    elif re.search(r"S\d+|算子挑战赛", blob, re.I):
        tags.append("算子挑战赛")
    elif "ICT" in blob:
        tags.append("华为ICT大赛")
    elif "行业" in blob or "石化" in blob or "电力" in blob or "制造" in blob:
        tags.append("行业算子专场")
    if ongoing:
        tags.append("长期题库")
    if probs:
        tags.append(f"{probs}道算子题")
    return tags[:6]


def normalize(c: dict, featured_ids: set[str]) -> dict:
    cid = str(c.get("_id") or c.get("name") or "")
    slug = (c.get("name") or cid).strip()
    title = (c.get("title") or slug).strip()
    desc = (c.get("desc") or "").strip()
    probs = int(c.get("problemCount") or 0)
    ongoing = bool(c.get("ongoing"))
    start = iso_cst(c.get("start_time"))
    end = iso_cst(c.get("end_time"))
    signup_dl = iso_cst(c.get("signup_end_time"))

    contest_url = f"{BASE}/contests/{slug}"
    signup_url = (c.get("signup_url") or "").strip()
    official_url = signup_url if signup_url.startswith("http") else contest_url

    today = date.today().isoformat()
    if ongoing:
        signup_status = "open"
    elif end and end < today:
        signup_status = "ended"
    elif start and start > today:
        signup_status = "upcoming"
    else:
        signup_status = "open"

    item: dict = {
        "id": f"cannjudge-{slug}",
        "name": title,
        "organizer": parse_organizer(desc),
        "official_url": official_url,
        "type": "算子优化赛",
        "tags": build_tags(slug, title, probs, ongoing),
        "city": "线上",
        "region": "国内",
        "prize": None,
        "start": start,
        "deadline": signup_dl or (end if not ongoing else None),
        "end": end,
        "signup": signup_status,
        "featured": (cid in featured_ids) or (slug in ("asic-op-s10", "ladder_december", "gcc_2026_mfg_final")),
        "keep_season": True,
        "description": (
            (desc.replace("\n", " ")[:280])
            if desc
            else f"华为昇腾 CANNJudge 公开算子评测赛场（含 {probs} 道 Ascend C 算子优化赛题，支持实时功能与性能打榜）。"
        ),
        "detail": (
            f"### 赛场概况\n- 评测平台：华为昇腾 CANNJudge (`{contest_url}`)\n"
            f"- 算子题目数：{probs} 道\n"
            f"- 赛季属性：{'常驻开放算子题库' if ongoing else '赛季限时挑战'}\n\n"
            + (f"### 赛事简介\n{desc}" if desc else "")
        )[:2500],
        "compute": {
            "status": "provided",
            "label": "官方提供算力",
            "note": "CANNJudge 在线判题平台提供昇腾 NPU 硬件自动编译、精度校验与性能打榜，配合华为云昇腾算力券或 CANNLab 即可开发。",
        },
        "compute_manual": True,
        "sources": [
            {"name": "华为 CANNJudge", "url": contest_url},
        ],
    }

    if signup_url and signup_url != contest_url:
        src_label = "GitCode 大赛" if "gitcode.com" in signup_url else "昇腾社区" if "hiascend.com" in signup_url else "官方报名页"
        item["sources"].append({"name": src_label, "url": signup_url})

    match_key = f"{slug} {title}"
    for rx, meta in KNOWN_SERIES_META:
        if rx.search(match_key):
            item.update(meta)
            break

    return item


def main():
    pub_group = json.loads(fetch(f"{BASE}/api/groups/public"))
    gid = str(pub_group.get("_id") or pub_group.get("id") or "").strip()
    if not gid:
        write_source("cannjudge", [])
        return

    contests = json.loads(fetch(f"{BASE}/api/contests/group/{gid}"))
    featured_ids: set[str] = set()
    try:
        feat = json.loads(fetch(f"{BASE}/api/contests/featured"))
        featured_ids = {str(x.get("_id")) for x in feat if x.get("_id")}
    except Exception:
        pass

    # Keep all ongoing evergreen arenas + active/upcoming contests + 2026+ multi-season series
    comps = []
    for c in contests:
        end = iso_cst(c.get("end_time"))
        if c.get("ongoing") or not end or end >= "2026-04-01":
            comps.append(normalize(c, featured_ids))

    write_source("cannjudge", comps)


if __name__ == "__main__":
    main()
