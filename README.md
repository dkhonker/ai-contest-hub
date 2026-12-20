<div align="center">

# AI 赛事雷达 · AI Contest Hub

**聚合国内外 13 大主流平台的 AI 竞赛 / 黑客松 / 企业挑战赛 / 大模型与 AIGC 创作赛，零依赖纯静态部署，每日自动更新。**

[![Live Demo](https://img.shields.io/badge/在线访问-GitHub%20Pages-D9381E?style=flat-square)](https://nhdzTVlxb.github.io/ai-contest-hub/)
[![Auto Sync](https://img.shields.io/github/actions/workflow/status/nhdzTVlxb/ai-contest-hub/update-data.yml?label=每日数据更新&style=flat-square)](https://github.com/nhdzTVlxb/ai-contest-hub/actions/workflows/update-data.yml)
[![Sources](https://img.shields.io/badge/数据源-13%20大平台-191612?style=flat-square)](#覆盖数据源)
[![Zero Deps](https://img.shields.io/badge/采集引擎-纯%20Python%20标准库-1B7F4B?style=flat-square)](#本地运行)
[![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)

**[立即打开在线网页 → https://nhdzTVlxb.github.io/ai-contest-hub/](https://nhdzTVlxb.github.io/ai-contest-hub/)**

</div>

## 界面预览

| 浅色 · 纸质情报室主题 | 深色 · 黑曜石雷达主题 |
| :---: | :---: |
| ![浅色主题预览](docs/preview-light.png) | ![深色主题预览](docs/preview-dark.png) |

---

## 核心特性

- **13 大国内外公开数据源并发抓取**：融合多款优秀开源赛事聚合器架构，纯 Python 标准库实现（**零第三方依赖、无需浏览器/驱动**），30 秒完成全网增量同步与跨源去重。
- **精细化结构字段与现金奖池换算**：自动归一化主办方、赛道类型（黑客松 / 数据算法赛 / AI大模型赛 / AI Agent赛 / 创意应用赛 / AI创作赛）、地区（国内/国际）、形式（线上/线下/混合），并智能剔除积分/灵感值等干扰估算现金奖池（`prize_cny`），支持一键筛选 `💰 有奖金` 与 `🏆 ≥5万高奖`。
- **升级版情报室 UI（深色/浅色双主题）**：
  - **顶部交互式 KPI 看板**：点击「活跃赛事 / 开放报名中 / 7 天内急截 / 现金奖池」即时联动筛选。
  - **三视图无缝切换**：**卡片视图**（含高额奖池精选区 + 左侧状态色条）、**紧凑数据表视图**（横向快速对比奖金/截止日）、**月历视图**（支持展开单日全部赛事）。
  - **效率工具**：快捷键 `/` 秒搜、按数据源筛选、数据源健康面板、本地收藏、一键导出 `.ics` 日历文件、一键复制分享文案。
- **开箱即用的 JSON API 与 Agent Skill**：每次更新同步产出 [`data/competitions.json`](data/competitions.json)，并内置 [`skills/ai-contest-hub/SKILL.md`](skills/ai-contest-hub/SKILL.md)，可供 Claude Code / Antigravity / Cursor 直接调用查询最新赛事。

---

## 覆盖数据源

| 类别 | 数据源 | 覆盖范围 | 采集方式 |
| :--- | :--- | :--- | :--- |
| **国内平台** | **阿里云天池** | 国内企业 AI 算法 / 大模型 / 黑客松（含报名截止与奖金） | 公开 JSON API |
| **国内平台** | **DataFountain (CCF/DF)** | 国内政企与高校数据科学 / 智能算法大赛 | 公开 JSON API |
| **国内平台** | **魔搭社区 ModelScope** | 魔搭官方及生态合作大模型与 AI 应用赛 | 公开 JSON API |
| **国内平台** | **百度飞桨 AI Studio** | 百度星河社区限时 AI 竞赛与黑客松（自动过滤常驻练习赛） | 公开 JSON API |
| **国内平台** | **腾讯云黑客松** | 腾讯云官方 AI / 游戏 / Agent 黑客松 | 官网 RSC 数据解析 |
| **国内平台** | **AIBetas 竞赛日历** | 国内 AI 视频 / 绘画 / AIGC 创作赛与字节/B站/可灵等企业赛 | WordPress REST API |
| **国际平台** | **Devpost** | 全球 AI / ML 黑客松（含主办方、美元奖池与提交截止） | 公开 JSON API |
| **国际平台** | **ML Contests** | Kaggle / Zindi / Codabench / DrivenData / NeurIPS / ICRA 竞赛 | 官网 + GitHub 开源 JSON |
| **国际平台** | **MLH (Major League Hacking)** | 全球高校与开发者官方认证黑客松 | schema.org 结构化数据 |
| **国际平台** | **Devfolio** | 全球及亚太线上/AI 黑客松 | Next.js 公开数据解析 |
| **国际平台** | **Hack2Skill** | 国际企业旗舰黑客松与开发者挑战赛 | 公开 REST API |
| **国际平台** | **HackerEarth** | 企业级在线黑客松与算法挑战 | 公开 JSON API |
| **综合补充** | **AI 赛事通 (CompeteHub)** | 国内外 AI 赛事与黑客松补充聚合（自动过滤非比赛沙龙） | 公开页面解析（失败自动降级） |

> 此外支持在 [`data/manual.json`](data/manual.json) 中手工补充官方重点赛事（`featured: true`），欢迎提交 PR！

---

## 本地运行

无需 `pip install` 任何第三方依赖，Python 3.10+ 开箱即跑：

```bash
# 1. 并发抓取 13 个数据源并生成 data/data.js + data/competitions.json
python3 scripts/run_all.py

# 2. 启动本地静态服务预览
python3 -m http.server 8080
# 浏览器打开 http://localhost:8080
```

### 飞书截止提醒（可选）

在 GitHub 仓库 `Settings → Secrets and variables → Actions` 中添加 `FEISHU_WEBHOOK`（飞书群自定义机器人 Webhook），每天定时同步后会自动推送 **7 / 3 / 1 / 0 天内截止** 的赛事清单。未配置则自动跳过。

---

## 致谢与灵感来源

本项目在数据源与架构设计上参考并融合了以下优秀开源社区项目：
- [ye4wzp/ai-contest-radar](https://github.com/ye4wzp/ai-contest-radar)
- [mlcontests/mlcontests.github.io](https://github.com/mlcontests/mlcontests.github.io)
- [0xarchit/hackathon-api](https://github.com/0xarchit/hackathon-api)
- [yaswanthme007/Hackathon-Hub](https://github.com/yaswanthme007/Hackathon-Hub)
- [tobyberry666/competition-calendar](https://github.com/tobyberry666/competition-calendar)
- [Just-Agent/hackathon-ddl](https://github.com/Just-Agent/hackathon-ddl)
