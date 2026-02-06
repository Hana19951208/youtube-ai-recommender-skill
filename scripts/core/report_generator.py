import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Union

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Markdown 报告生成器"""

    def generate_markdown_report(
        self, schedule: Union[List[Any], Dict[str, List[Dict]]]
    ) -> str:
        """生成 Markdown 报告文件并返回路径"""
        # 处理 List[Video] 输入，按日期分组以生成报告
        if isinstance(schedule, list):
            logger.info(
                f"收到 {len(schedule)} 个视频的列表。正在按日期分组以生成报告。"
            )
            grouped_schedule = {}
            for item in schedule:
                # 如果可能，将 Video 对象转换为字典
                video_data = item.to_dict() if hasattr(item, "to_dict") else item

                # 提取日期或默认为今天/未知
                date_key = video_data.get("schedule_date")
                if not date_key:
                    date_key = "Unscheduled"

                if date_key not in grouped_schedule:
                    grouped_schedule[date_key] = []
                grouped_schedule[date_key].append(video_data)

            schedule = grouped_schedule

        report_content = self.generate_weekly_report(schedule)

        # 保存到文件
        output_dir = Path("reports")
        output_dir.mkdir(exist_ok=True)

        # 使用每日文件名（例如：weekly_plan_2026-02-06.md）
        filename = f"weekly_plan_{datetime.now().strftime('%Y-%m-%d')}.md"
        file_path = output_dir / filename

        # 检查文件是否存在以确定写入模式和分隔符
        mode = "a" if file_path.exists() else "w"

        with open(file_path, mode, encoding="utf-8") as f:
            if mode == "a":
                f.write("\n\n---\n\n")  # 为追加的内容添加分隔符
            f.write(report_content)

        return str(file_path)

    def generate_weekly_report(self, schedule: Dict[str, List[Dict]]) -> str:
        """生成按日期分组的完整周报（用于本地归档）"""
        if not schedule:
            return "本周没有推荐的视频。"

        report = "# 📅 下周 AI 视频观看计划\n\n"
        report += f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"

        # 星期映射
        week_map = {
            0: "周一",
            1: "周二",
            2: "周三",
            3: "周四",
            4: "周五",
            5: "周六",
            6: "周日",
        }

        # 按日期排序
        sorted_dates = sorted(schedule.keys())

        has_content = False
        for date_str in sorted_dates:
            videos = schedule[date_str]
            if not videos:
                continue

            has_content = True
            try:
                dt = datetime.strptime(date_str, "%Y-%m-%d")
                weekday = week_map.get(dt.weekday(), "")
            except ValueError:
                weekday = ""

            report += f"## {date_str} : {weekday}\n\n"
            report += self._format_video_list(videos)

        if not has_content:
            return "本周没有符合筛选条件的视频。"

        report += "---\n*🤖 由 YouTube AI Recommender Skill 生成*"
        return report

    def generate_daily_report(self, date_str: str, videos: List[Dict]) -> str:
        """生成每日推送消息"""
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
            weekday = week_map.get(dt.weekday(), "")
        except ValueError:
            weekday = ""

        report = f"## 📅 {date_str} {weekday} 观看计划\n\n"
        report += self._format_video_list(videos)
        return report

    def _format_video_list(self, videos: List[Dict]) -> str:
        """格式化视频列表"""
        content = ""
        for v in videos:
            title = v.get("title", "未知标题")
            url = v.get("url", "#")
            duration = v.get("duration_minutes", 0)
            channel = v.get("channel_title", "未知频道")
            channel_url = v.get("channel_url", "")  # 获取频道 URL
            level = v.get("tech_level", "未知")
            score = v.get("score", 0)
            reason = v.get("reason", "无")
            tags = v.get("tags", [])

            # 简单转义以防止 Markdown 破坏
            title = title.replace("[", "").replace("]", "")

            content += f"- 🎬 **[{title}]({url})**\n"
            content += f"  - ⏱️ 时长: {duration} 分钟\n"

            # 添加频道链接
            if channel_url:
                content += f"  - 📺 频道: [{channel}]({channel_url})\n"
            else:
                content += f"  - 📺 频道: {channel}\n"

            content += f"  - 🎓 难度: {level}\n"
            content += f"  - ⭐ 评分: {score}/10\n"
            content += f"  - 💡 推荐理由: {reason}\n"
            content += f"  - 🏷️ 标签: {', '.join(tags)}\n\n"

        return content
