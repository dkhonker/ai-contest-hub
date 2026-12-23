<div align="center">

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand-square-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/brand-square.png">
    <img src="assets/brand-square.png" alt="加速科学 Accelerated Science" width="160">
  </picture>
</p>

# 加速科学 · 算法空间站

**全球 AI 赛事观测台 — 聚合国内外主流竞赛、黑客松、顶会赛题与算子优化挑战，自动拆解分名次奖金明细与算力供给门槛，每日自动同步。**

[![Live Demo](https://img.shields.io/badge/在线访问-算法空间站-2563EB?style=flat-square)](https://nhdztvlxb.github.io/ai-contest-hub/)
[![Auto Sync](https://img.shields.io/github/actions/workflow/status/nhdzTVlxb/ai-contest-hub/update-data.yml?label=每日自动同步&style=flat-square)](https://github.com/nhdzTVlxb/ai-contest-hub/actions/workflows/update-data.yml)
[![Sources](https://img.shields.io/badge/采集节点-16%20大平台-0F172A?style=flat-square)](#覆盖采集平台)
[![Zero Deps](https://img.shields.io/badge/采集引擎-纯%20Python%20标准库-059669?style=flat-square)](#本地运行)
[![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)

**[立即进入在线观测台 → https://nhdztvlxb.github.io/ai-contest-hub/](https://nhdztvlxb.github.io/ai-contest-hub/)**

</div>

## 界面预览

| 实验白 · 浅色观测台 | 深空黑 · 暗色观测台 |
| :---: | :---: |
| ![浅色主题预览](docs/preview-light.png) | ![深色主题预览](docs/preview-dark.png) |

---

## 核心特性

- **分名次奖金自动拆解（`prize_tiers`）**：自动从公开赛事公告与详情页中解析一/二/三等奖、金/银/铜奖、冠军/亚军/季军及获奖名额与金额，在卡片、对比表与详情弹窗中一目了然；未公开分档的赛事诚实标注并保留官方赛制直达入口。
- **算力供给与门槛评估（`compute`）**：结合公告原文中的算力/GPU/积分条款与各平台规则，自动区分 **⚡ 官方提供算力**、**💻 轻量 / API 即可** 与 **🖥️ 需自备算力**，支持左侧过滤栏一键筛选「免自备算力」赛题。
- **「加速科学 · 算法空间站」原创双栏观测台布局**：
  - **非对称观测台 Hero + 2×2 实时遥测看板**：点击「在轨活跃赛事 / 开放报名通道 / 7天内紧急截止 / 现金奖池赛事」即刻联动过滤。
  - **左侧固定多维过滤控制台 + 右侧三视图舞台**：支持 **赛事看板**、**名次奖金与算力对比表**、**截止月历** 三视图无缝切换，并提供实验白 / 深空黑双主题。
  - **效率工具**：快捷键 `/` 秒搜、一键导出 `.ics` 日程文件、一键复制含名次奖金与算力说明的情报卡片、本地追踪列表。
- **19 个公开数据源**。用 Python 3 标准库并发采集，每日由 GitHub Actions 自动同步并输出 [`data/competitions.json`](data/competitions.json)。仓库还包含 [AI Agent 检索说明](skills/ai-contest-hub/SKILL.md)。

---

## 覆盖采集平台

| 区域 | 平台 | 覆盖赛道与特色 | 采集方式 |
| :--- | :--- | :--- | :--- |
| **国内** | **阿里云天池** | 企业 AI 算法赛 / 大模型赛 / 黑客松（含报名截止与奖金） | 公开 JSON API |
| **国内** | **DataFountain (CCF/DF)** | 政企与高校数据科学 / 智能算法大赛 | 公开 JSON API |
| **国内** | **魔搭社区 ModelScope** | 开源社区大模型 / 应用创新赛（提供免费 GPU 额度） | 公开 JSON API |
| **国内** | **百度飞桨 AI Studio** | 限时 AI 竞赛（自动过滤常驻练习赛，提供免费算力卡点） | 公开 JSON API |
| **国内** | **腾讯云黑客松** | AI / 游戏 / Agent 黑客松 | 官网公开数据解析 |
| **国内** | **CANNJudge** | 算子优化多赛季挑战赛、月度天梯赛与行业专场 | 公开 JSON API |
| **国内** | **全球校园AI算法精英大赛** | 算法挑战赛与有现金奖金的专项赛道 | WordPress REST API |
| **国内** | **芒果TV算法大赛** | 音视频算法与 AIGC 创新大赛 | 公开 JSON API |
| **国内** | **AIBetas 竞赛日历** | 国内 AIGC 视频/绘画/应用赛（含正文与分名次奖金解析） | WordPress REST API |
| **国际** | **Devpost** | 全球 AI / ML 黑客松（含主办方、美元奖池与提交截止） | 公开 JSON API |
| **国际** | **ML Contests** | Kaggle / Zindi / Codabench / DrivenData / NeurIPS / ICRA 竞赛 | 官网 + 开源 JSON 兜底 |
| **国际** | **MLH** | 全球高校与开发者官方认证黑客松 | schema.org 结构化数据 |
| **国际** | **Devfolio** | 全球及亚太线上/AI 黑客松 | 公开页面数据解析 |
| **国际** | **Hack2Skill** | 国际企业旗舰黑客松与创新挑战赛 | 公开 REST API |
| **国际** | **HackerEarth** | 企业级在线黑客松与技术挑战 | 公开 JSON API |
| **综合** | **AI 赛事通 (CompeteHub)** | 国内外 AI 赛事补充聚合（自动过滤非赛事沙龙，失败自动降级） | 公开页面解析 |
| 综合 | [CheckAgent](https://www.checkagent.cn/content/notice) | 算法竞赛公告及自办赛 | 公开页面解析 |
| 综合 | [全球AI大赛](https://aicontest.nietzsci.com/) | 赛事官网、主办方、参赛资格和提交截止时间 | 官方每日清单 |
| 国际 | [Open ML Competitions](https://alexchilton.github.io/ml-competitions/) | 机器学习、医学影像和数据科学挑战 | 公开赛事表格 |

全球AI大赛和 Open ML Competitions 在合并前过滤艺术创作赛、练习赛和课程任务，保留视频理解、目标检测、音频识别等技术赛。其余来源沿用各自的收录规则。两个新增来源提供的结束日期写入 `end`，不替代报名截止日期 `deadline`。

NietzSci 发布的[全球AI大赛清单](https://github.com/nietzsci/AiContestInfo/blob/main/README.zh-CN.md)采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可。本站对清单进行了筛选、格式转换和跨来源合并，并在赛事详情保留来源链接。

> 支持在 [`data/manual.json`](data/manual.json) 中手动补充官方重点赛事（可自定义 `prize_tiers` 与 `compute` 字段），欢迎提 PR。

---

## 本地运行

无需 `pip install`，Python 3.10+ 直接运行：

```bash
# 1. 并发抓取 19 个数据源并生成 data/data.js 与 data/competitions.json
python3 scripts/run_all.py

# 2. 启动本地静态服务预览
python3 -m http.server 8080
# 打开 http://localhost:8080
```

### 飞书截止提醒（可选）

在 GitHub 仓库 `Settings → Secrets and variables → Actions` 添加 `FEISHU_WEBHOOK`，每日自动同步后将推送 **7 / 3 / 1 / 0 天内截止** 的赛事清单。

---

## 开源致谢

数据源采集思路与社区灵感参考自 [ye4wzp/ai-contest-radar](https://github.com/ye4wzp/ai-contest-radar)、[mlcontests/mlcontests.github.io](https://github.com/mlcontests/mlcontests.github.io)、[0xarchit/hackathon-api](https://github.com/0xarchit/hackathon-api)、[yaswanthme007/Hackathon-Hub](https://github.com/yaswanthme007/Hackathon-Hub)、[tobyberry666/competition-calendar](https://github.com/tobyberry666/competition-calendar) 与 [Just-Agent/hackathon-ddl](https://github.com/Just-Agent/hackathon-ddl)。
