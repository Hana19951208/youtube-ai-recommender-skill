from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

import isodate
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from ..data.models import Video
from ..utils.config import config
from ..utils.logger import log_execution, setup_logger

logger = setup_logger(__name__)


class YouTubeClient:
    def __init__(self):
        self.api_key = config.youtube.get("api_key")
        if not self.api_key:
            raise ValueError("在配置中未找到 YOUTUBE_API_KEY。")

        self.youtube = build("youtube", "v3", developerKey=self.api_key)

        self.search_period_days = config.youtube.get("search_period_days", 180)
        self.max_results = config.youtube.get("max_search_results", 50)
        self.min_duration_minutes = config.youtube.get("min_duration_minutes", 15)
        self.max_duration_minutes = config.youtube.get("max_duration_minutes", 120)

    def search_videos(self, keywords: List[str]) -> List[Video]:
        """
        搜索与关键词匹配的视频。
        1. search.list 获取 ID
        2. videos.list 获取详情（时长等）
        3. 本地过滤
        """
        logger.info("开始 YouTube 搜索...")

        # 构建查询：(keyword1) OR (keyword2) ...
        # YouTube 搜索查询长度受限（通常约为 500 字符的安全限制），
        # 所以如果列表太长我们需要小心。
        # fix: 移除 f'"{k}"' 强制引号，避免长尾关键词无法精确匹配导致结果为 0
        query = " OR ".join(keywords)
        logger.info(f"构造的搜索查询: {query}")

        # 计算 publishedAfter 日期
        published_after = (
            datetime.now(timezone.utc) - timedelta(days=self.search_period_days)
        ).isoformat()

        candidate_videos = []
        next_page_token = None

        # 获取 2 页以获得足够的候选项（约 100 项）
        # 我们每页请求 50 项（允许的最大值）
        pages_to_fetch = 2

        try:
            for page in range(pages_to_fetch):
                logger.debug(f"正在获取搜索页面 {page + 1}...")

                search_response = (
                    self.youtube.search()
                    .list(
                        q=query,
                        part="id,snippet",
                        maxResults=50,
                        type="video",
                        order="relevance",
                        publishedAfter=published_after,
                        relevanceLanguage="en",  # 通常偏好 "AI" 的英文内容，可配置
                        pageToken=next_page_token,
                    )
                    .execute()
                )

                items = search_response.get("items", [])
                video_ids = [
                    item["id"]["videoId"]
                    for item in items
                    if item["id"]["kind"] == "youtube#video"
                ]

                if not video_ids:
                    break

                # 获取这些 ID 的详情以获得时长
                details = self._get_video_details(video_ids)
                candidate_videos.extend(details)

                next_page_token = search_response.get("nextPageToken")
                if not next_page_token:
                    break

            logger.info(f"获取了 {len(candidate_videos)} 个原始视频。正在应用过滤器...")
            filtered_videos = self._filter_videos(candidate_videos)
            logger.info(f"过滤后保留了 {len(filtered_videos)} 个视频。")

            return filtered_videos

        except HttpError as e:
            logger.error(f"YouTube API 错误：{e}")
            return []
        except Exception as e:
            logger.error(f"YouTube 搜索期间发生意外错误：{e}")
            return []

    def _get_video_details(self, video_ids: List[str]) -> List[Video]:
        """
        批量调用 videos.list 以获取 contentDetails（时长）和统计信息。
        """
        if not video_ids:
            return []

        videos = []
        # videos.list 最多允许 50 个 ID
        chunk_size = 50
        for i in range(0, len(video_ids), chunk_size):
            chunk_ids = video_ids[i : i + chunk_size]
            try:
                response = (
                    self.youtube.videos()
                    .list(
                        part="snippet,contentDetails,statistics", id=",".join(chunk_ids)
                    )
                    .execute()
                )

                for item in response.get("items", []):
                    try:
                        # 解析时长
                        duration_iso = item["contentDetails"]["duration"]
                        duration_obj = isodate.parse_duration(duration_iso)
                        duration_minutes = int(duration_obj.total_seconds() / 60)

                        channel_id = item["snippet"]["channelId"]
                        video = Video(
                            id=item["id"],
                            title=item["snippet"]["title"],
                            url=f"https://www.youtube.com/watch?v={item['id']}",
                            channel_title=item["snippet"]["channelTitle"],
                            channel_id=channel_id,
                            channel_url=f"https://www.youtube.com/channel/{channel_id}",
                            published_at=item["snippet"]["publishedAt"],
                            duration_minutes=duration_minutes,
                            view_count=int(item["statistics"].get("viewCount", 0)),
                            description=item["snippet"].get("description", ""),
                        )
                        videos.append(video)
                    except Exception as e:
                        logger.warning(f"解析视频项出错 {item.get('id')}: {e}")
                        continue
            except HttpError as e:
                logger.error(f"videos.list 中的 YouTube API 错误：{e}")

        return videos

    def _filter_videos(self, videos: List[Video]) -> List[Video]:
        """
        根据配置标准（时长）过滤视频。
        """
        filtered = []
        for v in videos:
            if (
                self.min_duration_minutes
                <= v.duration_minutes
                <= self.max_duration_minutes
            ):
                filtered.append(v)
        return filtered
