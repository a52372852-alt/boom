from __future__ import annotations

import time
import urllib.parse
import urllib.request
import json

from .base import VideoResult
from .filters import parse_iso8601_duration, is_shopping_related

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"
CHANNELS_URL = "https://www.googleapis.com/youtube/v3/channels"


class YouTubeAPIError(RuntimeError):
    pass


def _get(url: str, params: dict) -> dict:
    query = urllib.parse.urlencode(params)
    full_url = f"{url}?{query}"
    req = urllib.request.Request(full_url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        raise YouTubeAPIError(f"YouTube API error {e.code}: {body}") from e


class YouTubeAdapter:
    platform = "youtube_shorts"

    def __init__(self, api_key: str, region_code: str = "KR", lang: str = "ko"):
        if not api_key:
            raise YouTubeAPIError(
                "YOUTUBE_API_KEY가 설정되지 않았습니다. .env 파일을 확인하세요."
            )
        self.api_key = api_key
        self.region_code = region_code
        self.lang = lang
        self._channel_cache: dict[str, int] = {}

    def search(
        self,
        keyword: str,
        max_results: int = 25,
        max_duration: int = 180,
        min_views: int = 100_000,
        shopping_only: bool = False,
        shopping_keywords: list[str] | None = None,
        published_after: str | None = None,
    ) -> list[VideoResult]:
        video_ids = self._search_video_ids(
            keyword, max_results=max_results, published_after=published_after
        )
        if not video_ids:
            return []

        details = self._fetch_video_details(video_ids)
        channel_ids = list({d["snippet"]["channelId"] for d in details})
        subscriber_map = self._fetch_subscriber_counts(channel_ids)

        results: list[VideoResult] = []
        for item in details:
            duration_seconds = parse_iso8601_duration(
                item["contentDetails"]["duration"]
            )
            if duration_seconds > max_duration:
                continue

            stats = item.get("statistics", {})
            view_count = int(stats.get("viewCount", 0))
            if view_count < min_views:
                continue

            snippet = item["snippet"]
            title = snippet.get("title", "")
            description = snippet.get("description", "")
            if shopping_only and not is_shopping_related(
                title, description, shopping_keywords
            ):
                continue

            channel_id = snippet["channelId"]
            subscriber_count = subscriber_map.get(channel_id, 0)
            outlier_score = round(view_count / max(subscriber_count, 1), 2)

            results.append(
                VideoResult(
                    platform=self.platform,
                    video_id=item["id"],
                    title=title,
                    url=f"https://www.youtube.com/shorts/{item['id']}",
                    channel_title=snippet.get("channelTitle", ""),
                    channel_id=channel_id,
                    subscriber_count=subscriber_count,
                    view_count=view_count,
                    like_count=int(stats.get("likeCount", 0)),
                    comment_count=int(stats.get("commentCount", 0)),
                    duration_seconds=duration_seconds,
                    published_at=snippet.get("publishedAt", ""),
                    keyword=keyword,
                    thumbnail_url=snippet.get("thumbnails", {})
                    .get("high", {})
                    .get("url", ""),
                    outlier_score=outlier_score,
                )
            )

        results.sort(key=lambda r: r.outlier_score, reverse=True)
        return results

    def _search_video_ids(
        self, keyword: str, max_results: int, published_after: str | None
    ) -> list[str]:
        params = {
            "part": "id",
            "q": keyword,
            "type": "video",
            "videoDuration": "short",
            "order": "viewCount",
            "maxResults": min(max_results, 50),
            "regionCode": self.region_code,
            "relevanceLanguage": self.lang,
            "key": self.api_key,
        }
        if published_after:
            params["publishedAfter"] = published_after

        data = _get(SEARCH_URL, params)
        return [item["id"]["videoId"] for item in data.get("items", [])]

    def _fetch_video_details(self, video_ids: list[str]) -> list[dict]:
        items: list[dict] = []
        for i in range(0, len(video_ids), 50):
            chunk = video_ids[i : i + 50]
            data = _get(
                VIDEOS_URL,
                {
                    "part": "snippet,statistics,contentDetails",
                    "id": ",".join(chunk),
                    "key": self.api_key,
                },
            )
            items.extend(data.get("items", []))
        return items

    def _fetch_subscriber_counts(self, channel_ids: list[str]) -> dict[str, int]:
        result: dict[str, int] = {}
        uncached = [c for c in channel_ids if c not in self._channel_cache]
        for i in range(0, len(uncached), 50):
            chunk = uncached[i : i + 50]
            data = _get(
                CHANNELS_URL,
                {
                    "part": "statistics",
                    "id": ",".join(chunk),
                    "key": self.api_key,
                },
            )
            for item in data.get("items", []):
                stats = item.get("statistics", {})
                if stats.get("hiddenSubscriberCount"):
                    count = 0
                else:
                    count = int(stats.get("subscriberCount", 0))
                self._channel_cache[item["id"]] = count
            time.sleep(0)  # placeholder for future rate-limit backoff

        for cid in channel_ids:
            result[cid] = self._channel_cache.get(cid, 0)
        return result
