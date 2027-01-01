"""Test tích hợp end-to-end trên COVCCI GIẢ LẬP (local, dữ liệu bịa).

Khởi động mock server trong process, trỏ CKADE vào đó, chạy đúng src.main.run()
thật (Playwright + Chromium thật), rồi kiểm tra Excel đầu ra. KHÔNG đụng site
thật, KHÔNG dùng MST/công ty thật.

Bỏ qua tự động nếu không có Chromium (xem conftest).
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest
from openpyxl import load_workbook

from tests.mock_covcci.server import MockCovciServer


@pytest.fixture()
def _chromium_or_skip() -> str:
    exe = os.environ.get("CKADE_CHROMIUM_EXECUTABLE", "")
    if exe and not Path(exe).exists():
        pytest.skip("CKADE_CHROMIUM_EXECUTABLE trỏ tới file không tồn tại")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        pytest.skip("Chưa cài playwright")
    return exe


def test_full_pipeline_against_mock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _chromium_or_skip: str) -> None:
    with MockCovciServer() as server:
        input_csv = tmp_path / "mst_input.csv"
        input_csv.write_text(
            "MST\n0000000001\n0000000002\n0000000003\n0000000004\n", encoding="utf-8"
        )
        output_xlsx = tmp_path / "out.xlsx"

        monkeypatch.setenv("CKADE_BASE_URL", server.base_url)
        monkeypatch.setenv("CKADE_MST_INPUT", str(input_csv))
        monkeypatch.setenv("CKADE_OUTPUT_XLSX", str(output_xlsx))
        monkeypatch.setenv("CKADE_CHECKPOINT_PATH", str(tmp_path / "checkpoint.json"))
        monkeypatch.setenv("CKADE_DELAY_MIN_S", "0")
        monkeypatch.setenv("CKADE_DELAY_MAX_S", "0")
        monkeypatch.setenv("CKADE_HEADLESS", "true")

        from src.config import get_settings
        from src.main import run

        # Chạy run() trong thread riêng: conftest đã giữ 1 sync Playwright cho cả
        # session, mà sync Playwright không cho mở lồng trong cùng thread.
        import threading

        result: dict[str, int] = {}

        def _worker() -> None:
            result["processed"] = run(get_settings())

        t = threading.Thread(target=_worker)
        t.start()
        t.join(timeout=120)
        assert not t.is_alive(), "run() quá thời gian trong mô phỏng"
        processed = result["processed"]

    # 3 công ty login OK (0001,0002,0004); 0003 login_fail.
    assert processed == 3
    assert output_xlsx.exists()

    wb = load_workbook(output_xlsx)
    ws = wb["TongHop"]
    rows = {r[0].value: r for r in ws.iter_rows(min_row=2)}

    # Công ty 1: đủ field + PIC/C-O.
    r1 = rows["0000000001"]
    assert "Mô Phỏng Một" in str(r1[1].value)          # Tên tiếng Việt
    assert r1[4].value == "lienhe@mophongmot.test"      # Email công ty (section-scoped)
    assert r1[5].value == "Nguyễn Văn Mô Phỏng"         # Người phụ trách C/O
    assert r1[7].value == "pic1@mophongmot.test"        # Email C/O
    assert r1[9].value == "Còn hạn"                          # Trạng thái

    # Công ty 3: login thất bại.
    assert rows["0000000003"][9].value == "Hết hạn"

    # Danh bạ PIC: gộp tab1 + tab2 + cơ sở SX của công ty 1, + giám đốc công ty 4.
    pic = wb["DanhBa_PIC"]
    pic_rows = list(pic.iter_rows(min_row=2, values_only=True))
    emails = {row[5] for row in pic_rows}
    assert {"a@mophongmot.test", "b@mophongmot.test", "c@mophongmot.test",
            "pic4@mophongbon.test"} <= emails

    # Cơ sở SX: company lấy theo từng dòng, không phải công ty mẹ.
    co_names = {row[1] for row in pic_rows if row[5] == "c@mophongmot.test"}
    assert "Cơ sở SX Mô Phỏng 1" in co_names
