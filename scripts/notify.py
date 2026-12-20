"""Optional Feishu webhook notifier for upcoming deadlines (7 / 3 / 1 / 0 days) and CI alerts."""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import date

from common import DATA


def send_feishu(webhook: str, title: str, lines: list[str]):
    payload = {
        "msg_type": "post",
        "content": {
            "post": {
                "zh_cn": {
                    "title": title,
                    "content": [[{"tag": "text", "text": line}] for line in lines],
                }
            }
        },
    }
    req = urllib.request.Request(
        webhook,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        r.read()


def main():
    webhook = os.environ.get("FEISHU_WEBHOOK", "").strip()
    if not webhook:
        print("[notify] FEISHU_WEBHOOK not set, skipping.")
        return

    if len(sys.argv) >= 3 and sys.argv[1] == "--fail":
        send_feishu(webhook, "⚠️ AI 赛事雷达数据更新异常", [sys.argv[2]])
        return

    comp_f = DATA / "competitions.json"
    if not comp_f.exists():
        return
    comps = json.loads(comp_f.read_text(encoding="utf-8")).get("competitions", [])
    today = date.today()
    alerts = []
    for c in comps:
        dl = c.get("deadline")
        if not dl:
            continue
        try:
            days = (date.fromisoformat(dl) - today).days
        except ValueError:
            continue
        if days in (0, 1, 3, 7):
            tag = "今天截止" if days == 0 else f"{days} 天后截止"
            prize = f" | 奖金: {c['prize']}" if c.get("prize") else ""
            alerts.append((days, f"• [{tag}] {c['name']}{prize}\n  {c.get('official_url') or ''}"))

    if not alerts:
        print("[notify] No 0/1/3/7-day deadline alerts today.")
        return

    alerts.sort(key=lambda x: x[0])
    lines = [line for _, line in alerts[:20]]
    send_feishu(webhook, f"🔥 AI 赛事雷达 · 今日截止提醒 ({len(alerts)} 场)", lines)
    print(f"[notify] Sent {len(lines)} alerts to Feishu.")


if __name__ == "__main__":
    main()
