#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime

from explorer.base import VideoResult
from explorer.notion import NotionClient, NotionAPIError

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="main.py로 저장한 results_*.json을 노션 페이지 아래 데이터베이스로 업로드합니다."
    )
    parser.add_argument("--input", required=True, help="업로드할 results_*.json 경로")
    parser.add_argument(
        "--notion-page-id",
        required=True,
        help="업로드 대상 노션 페이지 ID (URL의 마지막 32자리, 예: 3b8e23dcefba809890e8dbb8ce4d72f7)",
    )
    parser.add_argument(
        "--database-title",
        default=None,
        help="새로 만들 데이터베이스 제목 (기본값: '터지는 영상 탐색기 YYYY-MM-DD HH:MM')",
    )
    parser.add_argument(
        "--database-id",
        default=None,
        help="이미 만들어둔 데이터베이스에 추가하려면 ID 지정 (미지정 시 새로 생성)",
    )
    parser.add_argument(
        "--notion-token",
        default=None,
        help="Notion Integration 토큰. 미지정 시 환경변수 NOTION_TOKEN 사용",
    )
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    token = args.notion_token or os.environ.get("NOTION_TOKEN")
    if not token:
        print(
            "오류: Notion 토큰이 없습니다. --notion-token으로 넘기거나 .env에 "
            "NOTION_TOKEN=... 을 설정하세요.",
            file=sys.stderr,
        )
        return 1

    if not os.path.exists(args.input):
        print(f"오류: 입력 파일을 찾을 수 없습니다: {args.input}", file=sys.stderr)
        return 1

    with open(args.input, "r", encoding="utf-8") as f:
        raw_items = json.load(f)
    results = [VideoResult(**item) for item in raw_items]

    if not results:
        print("업로드할 데이터가 없습니다.")
        return 0

    database_title = (
        args.database_title
        or f"터지는 영상 탐색기 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )

    client = NotionClient(token)
    print(f"'{args.notion_page_id}' 페이지 아래로 {len(results)}건 업로드 중...")
    try:
        database_id, page_ids = client.upload_results(
            parent_page_id=args.notion_page_id,
            results=results,
            database_title=database_title,
            database_id=args.database_id,
        )
    except NotionAPIError as e:
        print(f"오류: {e}", file=sys.stderr)
        return 1

    print(f"완료: {len(page_ids)}건 업로드됨 (database_id={database_id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
