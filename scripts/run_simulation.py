"""Chạy CKADE end-to-end trên COVCCI GIẢ LẬP (local, dữ liệu bịa).

Mục đích: kiểm tra toàn bộ luồng login -> cào -> logout -> Excel hoạt động đúng,
mà KHÔNG đụng site thật và KHÔNG dùng MST/công ty thật của ai.

Chạy:
  CKADE_CHROMIUM_EXECUTABLE=/opt/pw-browsers/chromium python3 scripts/run_simulation.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.mock_covcci.server import DEMO_MST_LIST, MockCovciServer  # noqa: E402


def main() -> int:
    with MockCovciServer() as server:
        print(f"[sim] COVCCI giả lập chạy tại {server.base_url} (local, dữ liệu bịa)")

        tmpdir = Path(tempfile.mkdtemp(prefix="ckade_sim_"))
        input_csv = tmpdir / "mst_input.csv"
        input_csv.write_text("MST\n" + "\n".join(DEMO_MST_LIST) + "\n", encoding="utf-8")
        output_xlsx = tmpdir / "ket_qua_mo_phong.xlsx"

        # Trỏ CKADE vào server giả + tắt delay cho nhanh.
        os.environ["CKADE_BASE_URL"] = server.base_url
        os.environ["CKADE_MST_INPUT"] = str(input_csv)
        os.environ["CKADE_OUTPUT_XLSX"] = str(output_xlsx)
        os.environ["CKADE_CHECKPOINT_PATH"] = str(tmpdir / "checkpoint.json")
        os.environ["CKADE_DELAY_MIN_S"] = "0"
        os.environ["CKADE_DELAY_MAX_S"] = "0"
        os.environ["CKADE_HEADLESS"] = "true"

        # Import SAU khi set env để Settings đọc đúng giá trị.
        from src.config import get_settings
        from src.main import run

        settings = get_settings()
        print(f"[sim] Danh sách MST demo: {DEMO_MST_LIST}")
        print(f"[sim] (0000000003 cố ý KHÔNG tồn tại -> phải login_fail)\n")

        processed = run(settings)

        print(f"\n[sim] run() xong: {processed} công ty cào thành công.")
        print(f"[sim] File Excel: {output_xlsx}")

        # In tóm tắt nội dung để kiểm tra bằng mắt.
        from openpyxl import load_workbook

        wb = load_workbook(output_xlsx)
        for name in wb.sheetnames:
            ws = wb[name]
            print(f"\n=== sheet '{name}' ({ws.max_row - 1} dòng dữ liệu) ===")
            for i, row in enumerate(ws.iter_rows(values_only=True)):
                cells = [str(c) if c is not None else "" for c in row]
                print(("HDR " if i == 0 else f"{i:>3} ") + " | ".join(cells))

        print(f"\n[sim] OUTPUT_XLSX={output_xlsx}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
