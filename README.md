# YouTube AI 视频智能推荐专家 (Skill 版)

这是一个专为 Claude Code 设计的智能技能，由 `youtube-ai-recommender` 项目转换而来。它集成了 YouTube 视频抓取、双模型 AI 分析（ModelScope + Gemini）以及企业微信实时推送功能。

## 🌟 核心功能

- **双模型降级机制**：主选 ModelScope (GLM-4.7-Flash)，备选 Gemini 2.0 Flash。
- **智能评分系统**：多维度评估视频质量与推荐度。
- **自动化流**：关键词扩展 -> 搜索 -> 去重 -> 分析 -> 推送。

## 🚀 快速开始

### 安装环境
```bash
cd scripts
pip install -r requirements.txt
```

### 配置环境变量
创建 `scripts/.env` 并填入必要的 API Key（参考 `.env.example`）。

### 运行
- **默认模式**: `python main.py`
- **自定义搜索**: `python main.py --keywords "AI" "LLM"`
- **空跑调试**: `python main.py --dry-run`

## 📂 项目结构

- `SKILL.md`: Claude Code 技能指令。
- `scripts/`: 核心业务代码。
- `data/`: 历史记录与频道配置。
- `config/`: 基础 YAML 配置。
- `prompts/`: LLM 提示词模板。
