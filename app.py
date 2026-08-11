from __future__ import annotations

import os
import threading
import webbrowser

from flask import Flask, flash, redirect, render_template, request, url_for

from explorer.notion import NotionAPIError, NotionClient
from explorer.storage import save_csv, save_json
from explorer.youtube import YouTubeAdapter, YouTubeAPIError

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", "local-only-dev-secret")

# 단일 사용자용 로컬 앱이라 메모리에 마지막 검색 결과만 들고 있음
STATE = {"results": []}


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", results=STATE["results"])


@app.route("/search", methods=["POST"])
def search():
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        flash("YOUTUBE_API_KEY가 .env에 없습니다.", "error")
        return redirect(url_for("index"))

    keywords = [k.strip() for k in request.form.get("keywords", "").split(",") if k.strip()]
    if not keywords:
        flash("키워드를 입력해주세요.", "error")
        return redirect(url_for("index"))

    try:
        max_duration = int(request.form.get("max_duration") or 180)
        min_views = int(request.form.get("min_views") or 100_000)
        max_results = int(request.form.get("max_results") or 25)
    except ValueError:
        flash("숫자 항목에 숫자가 아닌 값이 들어갔습니다.", "error")
        return redirect(url_for("index"))

    shopping_only = request.form.get("shopping_only") == "on"

    adapter = YouTubeAdapter(api_key=api_key)
    all_results = []
    for keyword in keywords:
        try:
            all_results.extend(
                adapter.search(
                    keyword=keyword,
                    max_results=max_results,
                    max_duration=max_duration,
                    min_views=min_views,
                    shopping_only=shopping_only,
                )
            )
        except YouTubeAPIError as e:
            flash(f"'{keyword}' 검색 실패: {e}", "error")

    dedup = {}
    for r in all_results:
        existing = dedup.get(r.video_id)
        if existing is None or r.outlier_score > existing.outlier_score:
            dedup[r.video_id] = r
    results = sorted(dedup.values(), key=lambda r: r.outlier_score, reverse=True)

    STATE["results"] = results

    if results:
        csv_path = save_csv(results, "./output")
        json_path = save_json(results, "./output")
        flash(f"{len(results)}건 발견. 저장됨: {csv_path}, {json_path}", "success")
    else:
        flash("조건에 맞는 영상을 찾지 못했습니다.", "error")

    return redirect(url_for("index"))


@app.route("/upload_notion", methods=["POST"])
def upload_notion():
    token = os.environ.get("NOTION_TOKEN")
    page_id = os.environ.get("NOTION_PAGE_ID")
    database_id = os.environ.get("NOTION_DATABASE_ID") or None

    if not token or not page_id:
        flash(
            "NOTION_TOKEN / NOTION_PAGE_ID가 .env에 필요합니다.", "error"
        )
        return redirect(url_for("index"))

    if not STATE["results"]:
        flash("먼저 검색을 실행해주세요.", "error")
        return redirect(url_for("index"))

    client = NotionClient(token)
    try:
        db_id, page_ids = client.upload_results(
            parent_page_id=page_id,
            results=STATE["results"],
            database_title="터지는 영상 탐색기 웹 업로드",
            database_id=database_id,
        )
        flash(f"{len(page_ids)}건 노션 업로드 완료 (database_id={db_id})", "success")
    except NotionAPIError as e:
        flash(f"노션 업로드 실패: {e}", "error")

    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    if os.environ.get("NO_BROWSER") != "1":
        threading.Timer(1.0, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    app.run(host="127.0.0.1", port=port, debug=False)
