---
name: youtube-ai-recommender
description: YouTube AI 视频智能分析与推荐专家。适用于用户请求"获取 AI 动态"、"分析 YouTube 视频"、"生成 AI 频道报告"或"搜索前沿 AI 话题"的场景。该技能具备双模型自动降级能力（ModelScope + Gemini），支持 LLM 多维度评分、历史去重及企业微信实时推送。
---

# YouTube AI 视频推荐专家

这是一个专为 AI 开发者和研究者设计的技能，通过 YouTube Data API 和国产/国际顶级大模型（GLM-4.7-Flash / Gemini-2.0-Flash）的协作，实现 AI 资讯的高质量筛选与推送。

## 🌟 核心能力

*   **双引擎驱动**：主选 **ModelScope (ZhipuAI/GLM-4.7-Flash)** 保证速度与性价比，自动检测额度；失败时自动切换至 **Gemini 2.0 Flash** 备份，确保流程永不断线。
*   **智能评分系统**：利用 LLM 针对视频标题、描述进行深度理解，生成多维度评分（JSON 格式）。
*   **自动化流水线**：自动监控顶级 AI 频道，去重后生成推荐报告并推送到企业微信。

## 🚀 快速开始 (main.py 使用指南)

技能的核心入口是 `scripts/main.py`。你可以通过命令行参数灵活控制任务类型：

### 1. 自动执行监控 (默认模式)
扫描预设频道（`data/ai_channels.json`），分析新视频并推送报告：
```bash
cd scripts
python main.py
```

### 2. 特定话题搜索与分析
使用 `--action search` 对特定关键词进行全网搜索并分析推荐：
```bash
python main.py --action search --query "LLM Agentic Workflow" --limit 5
```

### 3. 生成频道汇总报告
仅生成现有关注频道的当日深度分析报告：
```bash
python main.py --action report
```

## ⚙️ 环境配置 (前置要求)

请在 `scripts/.env` 文件中配置以下变量，以启用 API 访问（可参考 `scripts/.env.example`）：

```ini
# YouTube API 配置
YOUTUBE_API_KEY=your_youtube_api_key

# 主选模型 (ModelScope)
MODELSCOPE_API_KEY=your_modelscope_api_key

# 备选模型 (Gemini)
GEMINI_API_KEY=your_gemini_api_key

# 企业微信推送配置
WECOM_WEBHOOK_URL=https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=your_key
```

## 📂 技能结构

```
youtube-ai-recommender-skill/
├── SKILL.md             # 本指南
├── data/                # 频道配置与历史数据库 (history.json)
├── config/              # 基础配置文件 (config.yaml)
├── prompts/             # LLM 评分与总结提示词模板
└── scripts/             # 核心 Python 逻辑
    ├── main.py          # 启动脚本 (支持 action/query 参数)
    ├── core/            # 抓取、分析、报告核心模块
    └── utils/           # LLM/YouTube/WeCom 客户端封装
```
