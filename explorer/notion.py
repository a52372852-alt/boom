from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from datetime import datetime

from .base import VideoResult

NOTION_VERSION = "2022-06-28"
API_BASE = "https://api.notion.com/v1"


class NotionAPIError(RuntimeError):
    pass


def normalize_page_id(raw_id: str) -> str:
    """'3b8e23dcefba809890e8dbb8ce4d72f7' -> '3b8e23dc-efba-8098-90e8-dbb8ce4d72f7'"""
    compact = raw_id.replace("-", "").strip()
    if len(compact) != 32:
        return raw_id  # already formatted or unexpected shape; let the API validate
    return f"{compact[0:8]}-{compact[8:12]}-{compact[12:16]}-{compact[16:20]}-{compact[20:32]}"


class NotionClient:
    def __init__(self, token: str):
        if not token:
            raise NotionAPIError("NOTION_TOKEN이 설정되지 않았습니다.")
        self.token = token

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        url = f"{API_BASE}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Notion-Version": NOTION_VERSION,
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")
            raise NotionAPIError(f"Notion API error {e.code}: {body}") from e

    def create_database(self, parent_page_id: str, title: str) -> str:
        payload = {
            "parent": {"type": "page_id", "page_id": normalize_page_id(parent_page_id)},
            "title": [{"type": "text", "text": {"content": title}}],
            "properties": {
                "제목": {"title": {}},
                "아웃라이어점수": {"number": {"format": "number"}},
                "조회수": {"number": {"format": "number"}},
                "구독자수": {"number": {"format": "number"}},
                "채널명": {"rich_text": {}},
                "키워드": {"rich_text": {}},
                "길이(초)": {"number": {"format": "number"}},
                "게시일": {"date": {}},
                "URL": {"url": {}},
                "플랫폼": {"select": {"options": [{"name": "youtube_shorts"}]}},
            },
        }
        data = self._request("POST", "/databases", payload)
        return data["id"]

    def create_page(self, database_id: str, result: VideoResult) -> str:
        today = datetime.now().strftime("%Y-%m-%d")
        dated_title = f"[{today}] {result.title}"[:2000]
        properties = {
            "제목": {"title": [{"text": {"content": dated_title}}]},
            "아웃라이어점수": {"number": result.outlier_score},
            "조회수": {"number": result.view_count},
            "구독자수": {"number": result.subscriber_count},
            "채널명": {"rich_text": [{"text": {"content": result.channel_title}}]},
            "키워드": {"rich_text": [{"text": {"content": result.keyword}}]},
            "길이(초)": {"number": result.duration_seconds},
            "URL": {"url": result.url},
            "플랫폼": {"select": {"name": result.platform}},
        }
        if result.published_at:
            properties["게시일"] = {"date": {"start": result.published_at}}

        payload = {
            "parent": {"database_id": database_id},
            "properties": properties,
        }
        if result.thumbnail_url:
            payload["cover"] = {
                "type": "external",
                "external": {"url": result.thumbnail_url},
            }

        data = self._request("POST", "/pages", payload)
        return data["id"]

    def upload_results(
        self,
        parent_page_id: str,
        results: list[VideoResult],
        database_title: str,
        database_id: str | None = None,
        rate_limit_sleep: float = 0.35,
    ) -> tuple[str, list[str]]:
        if database_id is None:
            database_id = self.create_database(parent_page_id, database_title)

        page_ids = []
        for result in results:
            page_id = self.create_page(database_id, result)
            page_ids.append(page_id)
            time.sleep(rate_limit_sleep)  # Notion API는 초당 약 3요청 제한
        return database_id, page_ids
