---
name: ai-contest-hub
description: Query, filter, and refresh global & Chinese AI competitions, hackathons, LLM/Agent challenges, and enterprise contests with prize pools, organizers, types, and deadlines.
---

# AI Contest Hub Skill

Use this skill whenever the user asks to find upcoming AI competitions, hackathons, high-prize challenges, or enterprise AI contests (domestic China & international).

## Data Source

- **Live JSON feed**: `https://nhdzTVlxb.github.io/ai-contest-hub/data/competitions.json`
- **Local dataset** (when inside repo): `data/competitions.json`
- **Refresh locally** (zero third-party dependencies, Python 3.10+):
  ```bash
  python3 scripts/run_all.py
  ```

## Schema Fields

Each item in `competitions` contains:
- `name`: Competition title
- `organizer`: Sponsor / host organization
- `type`: Normalized track (`黑客松`, `数据算法赛`, `AI大模型赛`, `AI Agent赛`, `创意应用赛`, `AI创作赛`)
- `region`: `国内` or `国际`
- `mode`: `线上`, `线下`, or `混合`
- `prize`: Original prize description
- `prize_cny`: Estimated cash value in RMB (integer, for sorting/filtering)
- `prize_tiers`: Structured per-rank breakdown `[{rank, amount, slots}]` (when publicly stated)
- `compute`: Compute provision assessment `{status: "provided"|"low"|"self"|"unknown", label, note}`
- `start` / `deadline` / `end`: ISO dates (`YYYY-MM-DD`)
- `official_url`: Official registration URL
- `sources`: Aggregated source platforms

## Workflow

1. Fetch `data/competitions.json` (or run `python3 scripts/run_all.py` for fresh data).
2. Filter according to the user's criteria (`region`, `type`, `mode`, `prize_cny`, upcoming `deadline`).
3. Present a concise markdown table sorted by `prize_cny` or nearest `deadline`, including clickable official links.
