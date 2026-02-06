import json
from datetime import datetime
from pathlib import Path
from typing import List, Set

from ..data.models import HistoryEntry, Video
from ..utils.config import config
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class HistoryManager:
    def __init__(self):
        self.history_file = Path(config.paths.get("history_file", "data/history.json"))
        self.history_data = self._load_history()

    def _load_history(self) -> dict:
        """从 JSON 文件加载历史记录。"""
        default_data = {"history": [], "last_updated": None}
        if not self.history_file.exists():
            return default_data

        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    return default_data
                # 确保必要的键存在，防止后续操作 KeyError
                data.setdefault("history", [])
                data.setdefault("last_updated", None)
                return data
        except Exception as e:
            logger.error(f"加载历史文件失败：{e}")
            return default_data

    def save_history(self):
        """将当前历史记录保存到 JSON 文件。"""
        self.history_data["last_updated"] = datetime.now().isoformat()

        # 确保目录存在
        self.history_file.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self.history_data, f, indent=2, ensure_ascii=False)
            logger.info("历史记录保存成功。")
        except Exception as e:
            logger.error(f"保存历史记录失败：{e}")

    def get_history_ids(self) -> Set[str]:
        """返回已推荐的视频 ID 集合。"""
        return {item["id"] for item in self.history_data.get("history", [])}

    def filter_new_videos(self, videos: List[Video]) -> List[Video]:
        """
        过滤掉历史记录中已有的视频。
        """
        history_ids = self.get_history_ids()
        new_videos = [v for v in videos if v.id not in history_ids]

        logger.info(
            f"历史过滤：{len(videos)} -> {len(new_videos)} （移除 {len(videos) - len(new_videos)}）"
        )
        return new_videos

    def add_to_history(self, videos: List[Video]):
        """
        将选定的视频添加到历史记录。
        """
        for v in videos:
            entry = HistoryEntry.from_video(v)
            self.history_data["history"].append(entry.to_dict())

        self.save_history()
