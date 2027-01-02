#!/usr/bin/env bash
# CKADE - cài 1 lệnh trên máy mới (macOS/Linux). Chạy: bash setup.sh
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
echo "[1/4] Tạo môi trường ảo .venv ..."
"$PY" -m venv .venv
# shellcheck disable=SC1091
. .venv/bin/activate
echo "[2/4] Nâng cấp pip ..."
python -m pip install --upgrade pip -q
echo "[3/4] Cài thư viện (playwright, openpyxl, dotenv) ..."
python -m pip install -r requirements.txt -q
echo "[4/4] Tải trình duyệt Chromium cho Playwright ..."
python -m playwright install chromium
echo
echo "XONG. Sửa danh sách MST ở data/mst_input.csv rồi chạy:  bash run.sh"
