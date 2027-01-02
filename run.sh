#!/usr/bin/env bash
# CKADE - chạy thu thập (macOS/Linux). Đọc data/mst_input.csv -> data/output/covcci_data.xlsx
# Truyền thêm tham số nếu cần, vd: bash run.sh --check-logins
set -euo pipefail
cd "$(dirname "$0")"
# shellcheck disable=SC1091
. .venv/bin/activate
export PYTHONPATH="$(pwd)"
python -m src.main "$@"
