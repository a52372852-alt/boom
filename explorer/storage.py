from __future__ import annotations

import csv
import json
import os
from datetime import datetime

from .base import VideoResult

FIELDNAMES = [
    "outlier_score",
    "view_count",
    "subscriber_count",
    "title",
    "channel_title",
    "keyword",
    "duration_seconds",
    "published_at",
    "url",
    "platform",
    "video_id",
    "channel_id",
    "like_count",
    "comment_count",
    "thumbnail_url",
]


def _timestamped_path(output_dir: str, prefix: str, ext: str) -> str:
    os.makedirs(output_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(output_dir, f"{prefix}_{stamp}.{ext}")


def save_csv(results: list[VideoResult], output_dir: str, prefix: str = "results") -> str:
    path = _timestamped_path(output_dir, prefix, "csv")
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for r in results:
            writer.writerow(r.to_dict())
    return path


def save_json(results: list[VideoResult], output_dir: str, prefix: str = "results") -> str:
    path = _timestamped_path(output_dir, prefix, "json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump([r.to_dict() for r in results], f, ensure_ascii=False, indent=2)
    return path
