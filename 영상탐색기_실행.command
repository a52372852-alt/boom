#!/bin/bash
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "처음 실행이라 필요한 프로그램을 설치합니다. 잠시만 기다려주세요..."
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -q -r requirements.txt

echo ""
echo "터지는 영상 탐색기를 실행합니다. 잠시 후 브라우저가 자동으로 열립니다."
echo "종료하려면 이 창을 닫거나 Ctrl+C를 누르세요."
echo ""

python3 app.py
