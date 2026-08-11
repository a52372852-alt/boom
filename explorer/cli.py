from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone

from .youtube import YouTubeAdapter, YouTubeAPIError
from .storage import save_csv, save_json

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="터지는 영상 탐색기",
        description="키워드로 유튜브 쇼츠를 검색해 '아웃라이어 점수(조회수/구독자수)' 기준으로 터진 영상을 찾아냅니다.",
    )
    parser.add_argument(
        "--keywords",
        required=True,
        help='쉼표로 구분된 검색 키워드 (예: "쇼핑몰 추천 상품,쿠팡파트너스 후킹")',
    )
    parser.add_argument(
        "--max-duration",
        type=int,
        default=180,
        help="최대 영상 길이(초). 유튜브 쇼츠 최대 길이는 180초 (기본값: 180)",
    )
    parser.add_argument(
        "--min-views",
        type=int,
        default=100_000,
        help="최소 조회수 필터 (기본값: 100000)",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=25,
        help="키워드당 검색 결과 수, 최대 50 (기본값: 25)",
    )
    parser.add_argument(
        "--shopping-only",
        action="store_true",
        help="쇼핑/제품 리뷰 관련 영상만 필터링",
    )
    parser.add_argument(
        "--shopping-keywords",
        default=None,
        help="--shopping-only 필터에 사용할 커스텀 키워드 (쉼표 구분, 미지정 시 기본 목록 사용)",
    )
    parser.add_argument(
        "--published-within-days",
        type=int,
        default=None,
        help="최근 N일 이내 게시된 영상만 검색 (미지정 시 기간 제한 없음)",
    )
    parser.add_argument("--region-code", default="KR")
    parser.add_argument("--lang", default="ko")
    parser.add_argument("--output-dir", default="./output")
    parser.add_argument(
        "--format", choices=["csv", "json", "both"], default="both"
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="콘솔에 미리보기로 출력할 상위 결과 수 (기본값: 10)",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="YouTube Data API 키. 미지정 시 환경변수 YOUTUBE_API_KEY 사용",
    )
    return parser


def _print_preview(results, top: int) -> None:
    if not results:
        print("조건에 맞는 영상을 찾지 못했습니다.")
        return

    print(f"\n총 {len(results)}건 발견. 아웃라이어 점수 상위 {min(top, len(results))}건:\n")
    for i, r in enumerate(results[:top], start=1):
        print(
            f"{i:2d}. [x{r.outlier_score:>8,.1f}] "
            f"조회수 {r.view_count:>10,} / 구독자 {r.subscriber_count:>8,} "
            f"| {r.title[:40]}"
        )
        print(f"     {r.url}  (키워드: {r.keyword})")


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    api_key = args.api_key or os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        print(
            "오류: YouTube API 키가 없습니다. --api-key로 넘기거나 .env 파일에 "
            "YOUTUBE_API_KEY=... 를 설정하세요.",
            file=sys.stderr,
        )
        return 1

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    if not keywords:
        print("오류: --keywords에 유효한 키워드가 없습니다.", file=sys.stderr)
        return 1

    shopping_keywords = None
    if args.shopping_keywords:
        shopping_keywords = [
            k.strip() for k in args.shopping_keywords.split(",") if k.strip()
        ]

    published_after = None
    if args.published_within_days:
        published_after = (
            datetime.now(timezone.utc) - timedelta(days=args.published_within_days)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")

    adapter = YouTubeAdapter(
        api_key=api_key, region_code=args.region_code, lang=args.lang
    )

    all_results = []
    for keyword in keywords:
        print(f"검색 중: '{keyword}' ...")
        try:
            results = adapter.search(
                keyword=keyword,
                max_results=args.max_results,
                max_duration=args.max_duration,
                min_views=args.min_views,
                shopping_only=args.shopping_only,
                shopping_keywords=shopping_keywords,
                published_after=published_after,
            )
        except YouTubeAPIError as e:
            print(f"  경고: '{keyword}' 검색 실패 - {e}", file=sys.stderr)
            continue
        print(f"  -> {len(results)}건 (필터 통과)")
        all_results.extend(results)

    # 중복 영상(여러 키워드에 동시 매칭) 제거, 아웃라이어 점수 기준 재정렬
    dedup = {}
    for r in all_results:
        existing = dedup.get(r.video_id)
        if existing is None or r.outlier_score > existing.outlier_score:
            dedup[r.video_id] = r
    all_results = sorted(dedup.values(), key=lambda r: r.outlier_score, reverse=True)

    _print_preview(all_results, args.top)

    if not all_results:
        return 0

    if args.format in ("csv", "both"):
        path = save_csv(all_results, args.output_dir)
        print(f"\nCSV 저장됨: {path}")
    if args.format in ("json", "both"):
        path = save_json(all_results, args.output_dir)
        print(f"JSON 저장됨: {path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
