# 터지는 영상 탐색기

키워드로 유튜브 쇼츠를 검색해서, **채널 크기 대비 조회수가 비정상적으로 높은("아웃라이어")** 영상을 우선순위로 찾아주는 도구입니다.

아웃라이어 점수 = `조회수 ÷ 구독자수`. 구독자가 적은데 조회수가 크게 터진 영상일수록 점수가 높습니다. 콘텐츠 자체의 힘으로 터진 영상을 찾는 데 씁니다.

## 0. 터미널 없이 웹 화면으로 쓰기 (가장 쉬운 방법)

`.env`에 `YOUTUBE_API_KEY`, `NOTION_TOKEN`, `NOTION_PAGE_ID`가 이미 설정되어 있다면:

1. Finder에서 **`영상탐색기_실행.command`** 파일을 더블클릭
   - macOS가 "확인되지 않은 개발자" 경고를 띄우면, 파일을 우클릭(또는 control+클릭) → "열기"로 한 번만 허용하면 이후엔 그냥 더블클릭으로 실행됩니다.
2. 터미널 창이 뜨고 자동으로 필요한 패키지를 설치한 뒤, 브라우저가 `http://127.0.0.1:5050`으로 자동으로 열립니다.
3. 브라우저 화면에서 키워드 입력 → "검색하기" → 결과 확인 → "이 결과 전체를 노션에 업로드" 버튼만 누르면 끝입니다.
4. 다 쓰셨으면 터미널 창을 닫으면 서버가 종료됩니다.

아래 1~5번은 터미널 명령어로 직접 실행하고 싶을 때(CLI) 보는 내용입니다.

## 1. 설치

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. YouTube Data API 키 준비

1. [Google Cloud Console](https://console.cloud.google.com/)에서 새 프로젝트 생성
2. "API 및 서비스 > 라이브러리"에서 **YouTube Data API v3** 사용 설정
3. "사용자 인증 정보 > API 키 만들기"로 키 발급
4. 프로젝트 루트에 `.env` 파일을 만들고 아래처럼 입력

```bash
cp .env.example .env
# .env 파일을 열어 YOUTUBE_API_KEY=발급받은_키 로 수정
```

무료 할당량은 하루 10,000 유닛이며, 검색(search.list) 1회당 100유닛이 소모됩니다. 키워드 개수를 너무 많이 넣지 않도록 주의하세요.

## 3. 사용법

```bash
python main.py --keywords "다이소 주방템,신박한 주방꿀템" --max-duration 180 --shopping-only
```

### 주요 옵션

| 옵션 | 설명 | 기본값 |
|---|---|---|
| `--keywords` | 쉼표로 구분된 검색 키워드 (필수) | - |
| `--max-duration` | 최대 영상 길이(초). 유튜브 쇼츠 최대 길이는 180초 | 180 |
| `--min-views` | 최소 조회수 필터 | 100000 |
| `--max-results` | 키워드당 검색 결과 수 (최대 50) | 25 |
| `--shopping-only` | 쇼핑/제품 리뷰 관련 영상만 필터링 | off |
| `--shopping-keywords` | `--shopping-only` 판정에 쓸 커스텀 키워드 (쉼표 구분) | 내장 목록 |
| `--published-within-days` | 최근 N일 이내 게시된 영상만 검색 | 제한 없음 |
| `--region-code` | 검색 지역 코드 | KR |
| `--lang` | 검색 언어 | ko |
| `--output-dir` | 결과 저장 폴더 | ./output |
| `--format` | `csv` / `json` / `both` | both |
| `--top` | 콘솔 미리보기로 보여줄 상위 개수 | 10 |

### 예시

```bash
python main.py \
  --shopping-only \
  --max-duration 180 \
  --keywords "없으면 후회하는 꿀템,품절대란 꿀템,사야하는 신박템,삶의질 올려주는 추천템" \
  --min-views 100000 \
  --published-within-days 30
```

실행하면 `output/` 폴더에 `results_YYYYMMDD_HHMMSS.csv` / `.json` 파일이 생성됩니다. 컬럼은 아웃라이어 점수 순으로 정렬되며 조회수, 구독자수, 제목, 채널명, 키워드, 영상 길이, 게시일, URL 등을 포함합니다.

## 4. 다른 플랫폼(틱톡/인스타 릴스/샤오홍슈) 확장

현재는 공식 검색 API가 있는 유튜브만 구현되어 있습니다. 다른 플랫폼은 공식 API가 없거나(틱톡, 샤오홍슈) 접근이 제한적(인스타그램 릴스)이라 안정적인 자동화가 어렵습니다.

확장하려면 `explorer/base.py`의 `VideoResult`와 동일한 형태를 반환하는 어댑터 클래스를 `explorer/` 아래 새로 만들고, `search(keyword, ...)` 메서드를 구현한 뒤 `explorer/cli.py`에서 `--platform` 옵션으로 선택할 수 있게 연결하면 됩니다. (`YouTubeAdapter`가 참고할 수 있는 기준 구현입니다.)

## 5. 노션에 업로드하기

`main.py`로 만든 `results_*.json`을 노션 페이지 아래에 데이터베이스로 올릴 수 있습니다. 썸네일은 각 페이지의 커버 이미지로 들어가서, 노션에서 갤러리 뷰로 바꾸면 원본 스크린샷처럼 썸네일을 훑어보며 고를 수 있습니다.

### 5-1. Notion Integration 토큰 발급

1. https://www.notion.so/my-integrations 접속 → "New integration" 생성
2. 이름 아무거나 입력, 연결할 워크스페이스 선택 → "Submit"
3. 생성된 **Internal Integration Secret**을 복사

### 5-2. 대상 페이지에 Integration 연결

업로드하려는 노션 페이지를 열고 우측 상단 `•••` → "Connections"(또는 "Add connections") → 방금 만든 Integration 선택해서 연결. 이 단계를 빼먹으면 API가 페이지를 찾지 못합니다.

### 5-3. 토큰 저장 후 업로드

```bash
# .env에 NOTION_TOKEN=발급받은_토큰 추가
python notion_sync.py --input output/results_20260810_190759.json --notion-page-id 3b8e23dcefba809890e8dbb8ce4d72f7
```

페이지 ID는 노션 URL 마지막의 32자리 문자열입니다 (하이픈 있어도/없어도 됨). 실행하면 해당 페이지 아래에 새 데이터베이스가 생성되고, 결과가 전부 행으로 채워집니다. 이미 만들어둔 데이터베이스에 이어서 추가하려면 `--database-id`를 넘기세요.

## 6. 다음 단계 (스크린샷 워크플로 기준)

원본 아이디어에는 아래 단계가 더 있었습니다. 필요하면 이어서 만들 수 있습니다.

1. **`producer.py`**: 발굴된 영상 중 Top N을 골라 성공 공식 분석 + 기획안/제목/썸네일 초안 생성 + 원본 다운로드
