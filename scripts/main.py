import argparse
import sys
from typing import List

# 如果从根目录运行，将 src 添加到路径
sys.path.append("src")

from src.core.history_manager import HistoryManager
from src.core.keyword_expander import KeywordExpander
from src.core.report_generator import ReportGenerator
from src.core.video_analyzer import VideoAnalyzer
from src.core.youtube_client import YouTubeClient
from src.utils.config import config
from src.utils.logger import setup_logger
from src.utils.wecom_client import WeComClient

logger = setup_logger("main")


def parse_args():
    parser = argparse.ArgumentParser(description="YouTube AI 推荐助手")
    parser.add_argument("--keywords", nargs="+", help="自定义搜索关键词")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="空跑模式（不保存历史记录或发送通知）",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    logger.info("正在启动 YouTube AI 推荐助手...")

    # 1. 关键词
    base_keywords = (
        args.keywords if args.keywords else config.youtube.get("default_keywords", [])
    )
    if not base_keywords:
        logger.error("未提供关键词且未找到默认关键词。")
        return

    keyword_expander = KeywordExpander()
    # 如果提供了自定义关键词，也许我们仍然想要扩展它们？
    # 还是严格搜索？PRD 说如果存在则 "使用自定义关键词"。
    # 但 "关键词扩展器" 是核心功能。让我们扩展它们以获得更好的结果。
    search_keywords = keyword_expander.expand_keywords(base_keywords)
    logger.info(f"最终搜索关键词：{search_keywords}")

    # 2. 搜索
    youtube_client = YouTubeClient()
    candidates = youtube_client.search_videos(search_keywords)
    if not candidates:
        logger.warning("未找到候选视频。")
        return

    # 3. 历史过滤器
    history_manager = HistoryManager()
    new_videos = history_manager.filter_new_videos(candidates)
    if not new_videos:
        logger.warning("所有找到的视频此前均已推荐过。")
        return

    # 4. 分析与选择
    video_analyzer = VideoAnalyzer()
    selected_videos = video_analyzer.analyze_and_schedule(new_videos)

    if not selected_videos:
        logger.warning("AI 分析后未选出任何视频。")
        return

    # 5. 报告与通知
    report_generator = ReportGenerator()
    report_path = report_generator.generate_markdown_report(selected_videos)
    logger.info(f"报告已生成：{report_path}")

    if not args.dry_run:
        wecom_client = WeComClient()
        wecom_client.send_schedule_notification(selected_videos)

        # 6. 更新历史记录
        history_manager.add_to_history(selected_videos)
        logger.info("历史记录已更新。")
    else:
        logger.info("空跑模式：跳过通知和历史记录更新。")

    logger.info("流程执行成功。")


if __name__ == "__main__":
    main()
