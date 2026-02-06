import json
from datetime import datetime
from typing import Any, Dict, List

import requests

from ..data.models import Video
from ..utils.config import config
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class WeComClient:
    def __init__(self):
        self.webhook_url = config.get("wecom", {}).get("webhook_url")
        if not self.webhook_url:
            # 也许它直接在环境变量中，但不在配置对象结构中？
            # 配置加载器将环境变量放入配置对象中。
            logger.warning("未配置企业微信 Webhook URL。将跳过通知。")

    def _get_chinese_weekday(self, date_str: str) -> str:
        """根据日期字符串计算中文星期"""
        week_map = {
            0: "周一",
            1: "周二",
            2: "周三",
            3: "周四",
            4: "周五",
            5: "周六",
            6: "周日",
        }
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            return week_map.get(dt.weekday(), "")
        except ValueError:
            return ""

    def send_schedule_notification(self, videos: List[Video]):
        """
        发送排期通知到企业微信。
        按天拆分消息以避免字符限制。
        """
        if not self.webhook_url or not videos:
            return

        logger.info(f"正在为 {len(videos)} 个视频发送企业微信通知...")

        # 1. 发送概览
        overview_md = (
            f"# 📅 AI 周计划已就绪\n"
            f"> **总计**: {len(videos)} 个视频\n"
            f"> **来源**: YouTube AI 推荐助手\n"
            f"> **时间**: {videos[0].schedule_date} 至 {videos[-1].schedule_date}"
        )
        self._send_markdown(overview_md)

        # 2. 按天分组
        videos_by_day = {}
        for v in videos:
            # 使用计算出的中文星期，而不是依赖 LLM 返回的排期
            weekday = self._get_chinese_weekday(v.schedule_date)
            # 如果计算失败（空字符串），回退到原始值或空
            display_weekday = weekday if weekday else getattr(v, "schedule_weekday", "")

            key = f"{v.schedule_date} ({display_weekday})"
            if key not in videos_by_day:
                videos_by_day[key] = []
            videos_by_day[key].append(v)

        # 3. 发送每日消息
        # 按日期排序
        sorted_days = sorted(videos_by_day.keys())

        for day in sorted_days:
            day_videos = videos_by_day[day]
            content = [f"## {day}"]

            for v in day_videos:
                content.append(f"### [{v.title}]({v.url})")

                # 尝试安全地获取频道信息
                channel_title = getattr(v, "channel_title", "未知频道")
                channel_url = getattr(v, "channel_url", None)

                if channel_url:
                    content.append(
                        f"> 📺 [{channel_title}]({channel_url}) | ⏱️ {v.duration_minutes}m | ⭐ {v.score}"
                    )
                else:
                    content.append(
                        f"> 📺 {channel_title} | ⏱️ {v.duration_minutes}m | ⭐ {v.score}"
                    )

                content.append(f"> 💡 {v.reason}")
                content.append("")

            self._send_markdown("\n".join(content))

    def _send_markdown(self, content: str):
        """
        底层发送函数。
        """
        headers = {"Content-Type": "application/json"}
        payload = {"msgtype": "markdown", "markdown": {"content": content}}

        try:
            response = requests.post(
                self.webhook_url, json=payload, headers=headers, timeout=10
            )
            response.raise_for_status()
            logger.debug("企业微信消息发送成功。")
        except Exception as e:
            logger.error(f"发送企业微信消息失败：{e}")
