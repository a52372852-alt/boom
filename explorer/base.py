from dataclasses import dataclass, asdict


@dataclass
class VideoResult:
    platform: str
    video_id: str
    title: str
    url: str
    channel_title: str
    channel_id: str
    subscriber_count: int
    view_count: int
    like_count: int
    comment_count: int
    duration_seconds: int
    published_at: str
    keyword: str
    thumbnail_url: str
    outlier_score: float

    def to_dict(self):
        return asdict(self)
