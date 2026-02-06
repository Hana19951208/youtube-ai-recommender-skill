import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List

from google import genai
from google.genai import types

from ..data.models import Video
from ..utils.config import config
from ..utils.logger import log_execution, setup_logger
from ..utils.prompt_loader import prompt_loader
from ..utils.llm_client import llm_client

logger = setup_logger(__name__)


class VideoAnalyzer:
    def __init__(self):
        self.favorite_channels = self._load_favorite_channels()

    def _load_favorite_channels(self) -> Dict[str, Dict[str, str]]:
        """加载特别关注的频道列表"""
        channels_file = config.paths.get("ai_channels_file", "data/ai_channels.json")
        path = Path(channels_file)
        if not path.is_absolute():
            # 假设相对于项目根目录
            # config.py 位于 src/utils, parent->src, parent->root
            # 但这里我们最好依赖 config 的加载逻辑或者直接寻找
            # 简单起见，假设 config 中配置的是相对于运行目录或绝对路径
            # 如果是相对路径，我们尝试相对于项目根目录查找
            root_dir = Path(__file__).parent.parent.parent
            path = root_dir / channels_file

        if not path.exists():
            logger.warning(f"未找到关注频道文件: {path}")
            return {}

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                # 构建映射表: channel_id -> info, channel_name -> info
                mapping = {}
                for item in data:
                    c_id = item.get("id")
                    c_name = item.get("name")
                    if c_id:
                        mapping[c_id] = item
                    if c_name:
                        mapping[c_name] = item
                return mapping
        except Exception as e:
            logger.error(f"加载关注频道失败: {e}")
            return {}

    def analyze_and_schedule(self, videos: List[Video]) -> List[Video]:
        """
        分析视频列表，选择最佳视频，并分配日程。
        """
        if not videos:
            logger.warning("未提供用于分析的视频。")
            return []

        logger.info(f"正在使用 LLM 分析 {len(videos)} 个视频...")

        # 为 LLM 准备上下文：特定字段以节省 Token
        videos_json_list = []
        for v in videos:
            is_fav = False
            fav_category = ""

            # 检查 ID 或 Title 是否匹配
            if v.channel_id in self.favorite_channels:
                is_fav = True
                fav_category = self.favorite_channels[v.channel_id].get("category", "")
            elif v.channel_title in self.favorite_channels:
                is_fav = True
                fav_category = self.favorite_channels[v.channel_title].get(
                    "category", ""
                )

            videos_json_list.append(
                {
                    "id": v.id,
                    "title": v.title,
                    "channel": v.channel_title,
                    "duration": f"{v.duration_minutes} mins",
                    "description": v.description[:200] + "..."
                    if v.description
                    else "",  # 截断描述
                    "is_favorite_channel": is_fav,
                    "channel_category": fav_category,
                }
            )

        videos_json_str = json.dumps(videos_json_list, ensure_ascii=False)

        # 计算下周一
        today = datetime.now()
        days_ahead = (
            0 - today.weekday()
        )  # 如果今天是周一(0)，则是0。如果是周二(1)，则是-1... 等等，我们通常想要下周一，或者如果是本周初？
        # PRD 说明 "用户在周五运行 -> 获取下周日程"。
        # 让我们假设开始日期是下周一。
        if today.weekday() >= 4:  # 周五，周六，周日
            days_until_monday = 7 - today.weekday()
            start_date = today + timedelta(days=days_until_monday)
        else:
            # 如果周一至周四运行，也许安排在本周或下周？
            # 让我们默认为 "下周一" 以便安全地进行每周计划，
            # 或者是 "明天" 如果我们想要即时的？
            # 逻辑是：开始日期 = 下周一。
            days_until_monday = (7 - today.weekday()) % 7
            if days_until_monday == 0:
                days_until_monday = 7  # 如果今天是周一，安排在下周一
            start_date = today + timedelta(days=days_until_monday)

        start_date_str = start_date.strftime("%Y-%m-%d")

        # 加载提示
        prompt_data = prompt_loader.render(
            "video_curation", videos_json=videos_json_str, start_date=start_date_str
        )

        try:
            # 记录输入
            log_execution(
                logger,
                "LLM_VIDEO_ANALYSIS",
                input_data={
                    "video_count": len(videos),
                    "context_len": len(videos_json_str),
                    "start_date": start_date_str,
                },
            )

            response_text = llm_client.generate_content(
                prompt=prompt_data["user_message"],
                system_instruction=prompt_data["system_instruction"],
                temperature=0.2,
                json_mode=True
            )

            # 记录输出
            log_execution(logger, "LLM_VIDEO_ANALYSIS", output_data=response_text)

            # 解析输出
            selected_data = self._parse_response(response_text)

            if not selected_data:
                logger.warning("LLM 未返回有效的日程。")
                return []

            # 映射回 Video 对象
            selected_videos = []
            video_map = {v.id: v for v in videos}

            for item in selected_data.get("schedule", []):
                vid = item.get("id")
                if vid in video_map:
                    original_video = video_map[vid]
                    # 更新字段
                    original_video.score = item.get("score", 0)
                    original_video.reason = item.get("reason", "")
                    original_video.tags = item.get("tags", [])
                    original_video.tech_level = item.get("tech_level", "Unknown")
                    original_video.schedule_date = item.get("schedule_date")
                    original_video.schedule_weekday = item.get("schedule_weekday")
                    original_video.is_relevant = True

                    selected_videos.append(original_video)

            logger.info(f"为日程选择了 {len(selected_videos)} 个视频。")
            return selected_videos

        except Exception as e:
            logger.error(f"视频分析期间出错：{e}")
            return []

    def _parse_response(self, text: str) -> Dict[str, Any]:
        """
        解析 LLM 响应，带有正则回退。
        """
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            logger.warning("JSON 解析失败。尝试正则提取。")
            # 尝试查找 JSON 对象结构
            match = re.search(r'\{.*"schedule":\s*\[.*\]\s*\}', text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(0))
                except:
                    pass
            return {}
