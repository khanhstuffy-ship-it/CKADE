"""Test chế độ "chỉ kiểm tra đăng nhập" trên COVCCI GIẢ LẬP (local, dữ liệu bịa).

0000000001/0002/0004 đăng nhập OK (còn vào được); 0000000003 không tồn tại ->
hết hiệu lực. KHÔNG đụng site thật, KHÔNG cào PII.
"""
from __future__ import annotations

import os
import threading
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


def test_check_logins_against_mock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _chromium_or_skip: str) -> None:
    with MockCovciServer() as server:
        input_csv = tmp_path / "tk.csv"
        input_csv.write_text(
            "MST,Tên công ty\n0000000001,Công ty Một\n0000000002,Công ty Hai\n"
            "0000000003,Công ty Ba\n0000000004,Công ty Bốn\n",
            encoding="utf-8",
        )
        output_xlsx = tmp_path / "trang_thai.xlsx"

        monkeypatch.setenv("CKADE_BASE_URL", server.base_url)
        monkeypatch.setenv("CKADE_MST_INPUT", str(input_csv))
        monkeypatch.setenv("CKADE_OUTPUT_XLSX", str(output_xlsx))
        monkeypatch.setenv("CKADE_DELAY_MIN_S", "0")
        monkeypatch.setenv("CKADE_DELAY_MAX_S", "0")
        monkeypatch.setenv("CKADE_HEADLESS", "true")

        from src.account_check import STATUS_ACTIVE, STATUS_EXPIRED, main as check_main
        from src.config import get_settings

        # Chạy trong thread riêng (sync Playwright không lồng cùng thread với conftest).
        result: dict = {}

        def _worker() -> None:
            result["summary"] = check_main(get_settings())

        t = threading.Thread(target=_worker)
        t.start()
        t.join(timeout=120)
        assert not t.is_alive(), "check_logins quá thời gian"
        summary = result["summary"]

    assert summary == {"total": 4, "active": 3, "expired": 1, "error": 0}
    assert output_xlsx.exists()

    wb = load_workbook(output_xlsx)
    ws = wb["KiemTraDangNhap"]
    # Cột: A=MST, B=Tên công ty, C=Trạng thái, D=Thời điểm, E=Ghi chú.
    rows = {r[0].value: r for r in ws.iter_rows(min_row=2)}
    assert rows["0000000001"][2].value == STATUS_ACTIVE
    assert rows["0000000002"][2].value == STATUS_ACTIVE
    assert rows["0000000004"][2].value == STATUS_ACTIVE
    assert rows["0000000003"][2].value == STATUS_EXPIRED
    # Cột Tên công ty lấy từ file input.
    assert rows["0000000001"][1].value == "Công ty Một"
    assert rows["0000000003"][1].value == "Công ty Ba"
