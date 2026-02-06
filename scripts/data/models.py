from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class Video:
    id: str
    title: str
    url: str
    channel_title: str
    channel_id: str
    published_at: str
    duration_minutes: int
    view_count: Optional[int] = 0
    description: Optional[str] = ""
    channel_url: Optional[str] = ""

    # 分析字段（由 LLM 填充）
    score: Optional[float] = 0.0
    reason: Optional[str] = ""
    tech_level: Optional[str] = "Unknown"
    tags: List[str] = field(default_factory=list)
    is_relevant: bool = False

    # 排期字段
    schedule_date: Optional[str] = None
    schedule_weekday: Optional[str] = None

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict):
        # 过滤未知字段，防止架构演变导致初始化错误
        valid_keys = cls.__dataclass_fields__.keys()
        filtered_data = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered_data)


@dataclass
class HistoryEntry:
    id: str
    title: str
    recommended_date: str
    schedule_date: Optional[str]
    score: float

    @classmethod
    def from_video(cls, video: Video):
        return cls(
            id=video.id,
            title=video.title,
            recommended_date=datetime.now().strftime("%Y-%m-%d"),
            schedule_date=video.schedule_date,
            score=video.score or 0.0,
        )

    def to_dict(self):
        return asdict(self)
