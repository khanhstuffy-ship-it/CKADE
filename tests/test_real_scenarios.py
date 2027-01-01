"""Test kịch bản THỰC TẾ (mô phỏng, dữ liệu BỊA) do QA bổ sung sau khi quan sát
một đợt chạy thật: danh sách lớn với NHIỀU tài khoản hết hạn + vài tài khoản còn
hạn, resume qua ResultStore, cột Tên công ty, và login_fail hàng loạt KHÔNG làm
hỏng cả lô.

Toàn bộ chạy trên COVCCI GIẢ LẬP local (tests/mock_covcci), KHÔNG đụng site thật,
KHÔNG dùng MST/công ty/PII thật. MST active hợp lệ trong mock: 0000000001,
0000000002, 0000000004 (xem FAKE_COMPANIES). Mọi MST khác -> login thất bại.
"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

import pytest
from openpyxl import load_workbook

from tests.mock_covcci.server import MockCovciServer


# ---------------------------------------------------------------------------
# Phần A — unit (KHÔNG cần trình duyệt): đọc CSV 2 cột + ResultStore resume.
# ---------------------------------------------------------------------------
def test_read_mst_entries_two_columns(tmp_path: Path) -> None:
    from src.main import read_mst_entries, read_mst_list

    csv_path = tmp_path / "tk.csv"
    csv_path.write_text(
        "MST,Tên công ty\n"
        "0000000001,Công ty Một\n"
        "\n"                       # dòng trống -> bỏ
        "0000000009\n"            # chỉ 1 cột -> name rỗng
        "0000000004,  Công ty Bốn  \n",  # khoảng trắng thừa -> strip
        encoding="utf-8",
    )

    entries = read_mst_entries(csv_path)
    assert entries == [
        ("0000000001", "Công ty Một"),
        ("0000000009", ""),
        ("0000000004", "Công ty Bốn"),
    ]
    # read_mst_list cũ vẫn tương thích (chỉ MST).
    assert read_mst_list(csv_path) == ["0000000001", "0000000009", "0000000004"]


def test_resultstore_resume_keeps_prior_records(tmp_path: Path) -> None:
    """ResultStore nạp lại bản ghi từ đợt trước -> report cuối đầy đủ."""
    from src.utils import ResultStore

    path = tmp_path / "store.json"
    s1 = ResultStore(path)
    s1.put("0000000001", {"mst": "0000000001", "status": "ok"})
    s1.put("0000000009", {"mst": "0000000009", "status": "login_fail"})

    # Đợt sau: mở store MỚI trên cùng file -> thấy lại bản ghi cũ.
    s2 = ResultStore(path)
    assert s2.get("0000000001") == {"mst": "0000000001", "status": "ok"}
    assert {r["mst"] for r in s2.records()} == {"0000000001", "0000000009"}
    s2.put("0000000004", {"mst": "0000000004", "status": "ok"})
    assert len(s2.records()) == 3

    # File JSON hợp lệ, không rác.
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert set(raw["records"].keys()) == {"0000000001", "0000000009", "0000000004"}


# ---------------------------------------------------------------------------
# Phần B — tích hợp (cần Chromium; tự skip nếu không có).
# ---------------------------------------------------------------------------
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


def _run_in_thread(fn, timeout: int = 180):
    """Chạy fn() trong thread riêng (sync Playwright không lồng cùng thread với
    conftest._browser). Trả về giá trị fn()."""
    box: dict = {}

    def _worker() -> None:
        try:
            box["val"] = fn()
        except BaseException as exc:  # noqa: BLE001 - chuyển lỗi về thread chính
            box["exc"] = exc

    t = threading.Thread(target=_worker)
    t.start()
    t.join(timeout=timeout)
    assert not t.is_alive(), "tác vụ quá thời gian"
    if "exc" in box:
        raise box["exc"]
    return box["val"]


def _base_env(monkeypatch, server, input_csv, output_xlsx, checkpoint) -> None:
    monkeypatch.setenv("CKADE_BASE_URL", server.base_url)
    monkeypatch.setenv("CKADE_MST_INPUT", str(input_csv))
    monkeypatch.setenv("CKADE_OUTPUT_XLSX", str(output_xlsx))
    monkeypatch.setenv("CKADE_CHECKPOINT_PATH", str(checkpoint))
    monkeypatch.setenv("CKADE_DELAY_MIN_S", "0")
    monkeypatch.setenv("CKADE_DELAY_MAX_S", "0")
    monkeypatch.setenv("CKADE_HEADLESS", "true")


def test_check_logins_many_expired_few_active(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _chromium_or_skip: str
) -> None:
    """Danh sách lớn: 2 active (0001, 0004) + 18 hết hạn (không có trong mock)."""
    expired = [f"00000001{n:02d}" for n in range(18)]  # 18 MST không tồn tại
    lines = ["MST,Tên công ty", "0000000001,Công ty Một", "0000000004,Công ty Bốn"]
    lines += [f"{m},Cty Hết Hạn {i}" for i, m in enumerate(expired)]
    input_csv = tmp_path / "tk.csv"
    input_csv.write_text("\n".join(lines) + "\n", encoding="utf-8")
    output_xlsx = tmp_path / "trang_thai.xlsx"

    with MockCovciServer() as server:
        _base_env(monkeypatch, server, input_csv, output_xlsx, tmp_path / "cp.json")
        from src.account_check import STATUS_ACTIVE, STATUS_EXPIRED, main as check_main
        from src.config import get_settings

        summary = _run_in_thread(lambda: check_main(get_settings()))

    assert summary == {"total": 20, "active": 2, "expired": 18, "error": 0}

    wb = load_workbook(output_xlsx)
    ws = wb["KiemTraDangNhap"]
    # A=MST, B=Tên công ty, C=Trạng thái.
    rows = {r[0].value: r for r in ws.iter_rows(min_row=2)}
    assert len(rows) == 20
    assert rows["0000000001"][2].value == STATUS_ACTIVE
    assert rows["0000000004"][2].value == STATUS_ACTIVE
    assert rows["0000000001"][1].value == "Công ty Một"           # cột tên
    assert rows["0000000100"][2].value == STATUS_EXPIRED
    assert rows["0000000100"][1].value == "Cty Hết Hạn 0"         # cột tên cho hết hạn
    # Thứ tự đầu ra bám đúng thứ tự input.
    order = [r[0].value for r in ws.iter_rows(min_row=2)]
    assert order[:2] == ["0000000001", "0000000004"]


def test_check_logins_resume_skips_done_and_rechecks_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _chromium_or_skip: str
) -> None:
    """Resume: MST đã 'xong' (active/expired) KHÔNG kiểm lại; STATUS_ERROR kiểm lại.

    Mẹo kiểm: gieo sẵn store đợt trước với note sentinel. Sau khi chạy:
      - 0000000001 (đã active, sentinel) -> note sentinel CÒN NGUYÊN (bị bỏ qua).
      - 0000000004 (gieo STATUS_ERROR) -> bị kiểm lại -> thành active, mất sentinel.
      - 0000000002 (chưa có trong store) -> kiểm mới -> active.
    """
    from src.account_check import STATUS_ACTIVE, STATUS_ERROR, main as check_main
    from src.config import get_settings

    input_csv = tmp_path / "tk.csv"
    input_csv.write_text(
        "MST,Tên công ty\n0000000001,Một\n0000000004,Bốn\n0000000002,Hai\n",
        encoding="utf-8",
    )
    output_xlsx = tmp_path / "trang_thai.xlsx"
    checkpoint = tmp_path / "cp.json"
    # check_logins dùng file kế bên: checkpoint_logincheck.json
    store_path = checkpoint.with_name("checkpoint_logincheck.json")
    store_path.write_text(
        json.dumps({"records": {
            "0000000001": {"mst": "0000000001", "status": STATUS_ACTIVE,
                           "checked_at": "2020-01-01 00:00:00", "note": "SENTINEL", "company": "Một"},
            "0000000004": {"mst": "0000000004", "status": STATUS_ERROR,
                           "checked_at": "2020-01-01 00:00:00", "note": "SENTINEL", "company": "Bốn"},
        }}, ensure_ascii=False),
        encoding="utf-8",
    )

    with MockCovciServer() as server:
        _base_env(monkeypatch, server, input_csv, output_xlsx, checkpoint)
        summary = _run_in_thread(lambda: check_main(get_settings()))

    # 3 tổng: 0001 (skip, giữ active), 0004 (error->re-check->active), 0002 (mới->active).
    assert summary == {"total": 3, "active": 3, "expired": 0, "error": 0}

    data = json.loads(store_path.read_text(encoding="utf-8"))["records"]
    assert data["0000000001"]["note"] == "SENTINEL"        # BỎ QUA, không kiểm lại
    assert data["0000000001"]["checked_at"] == "2020-01-01 00:00:00"
    assert data["0000000004"]["note"] != "SENTINEL"        # ĐÃ kiểm lại
    assert data["0000000004"]["status"] == STATUS_ACTIVE
    assert data["0000000002"]["status"] == STATUS_ACTIVE    # kiểm mới


def test_collect_mass_login_fail_does_not_break_batch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _chromium_or_skip: str
) -> None:
    """Luồng CÀO: nhiều login_fail xen kẽ vài công ty OK -> 1 MST lỗi không làm
    hỏng cả lô; Excel vẫn có đủ dòng, dòng login_fail giữ Tên công ty từ input."""
    # Xen kẽ: fail, ok, fail..., để chứng minh fail không chặn ok phía sau.
    lines = ["MST,Tên công ty"]
    fails = [f"00000002{n:02d}" for n in range(10)]  # 10 MST không tồn tại
    order = []
    for i, f in enumerate(fails):
        lines.append(f"{f},Cty Fail {i}")
        order.append(f)
        if i == 2:
            lines.append("0000000001,Cty Một Input")
            order.append("0000000001")
        if i == 6:
            lines.append("0000000004,Cty Bốn Input")
            order.append("0000000004")
    input_csv = tmp_path / "mst.csv"
    input_csv.write_text("\n".join(lines) + "\n", encoding="utf-8")
    output_xlsx = tmp_path / "out.xlsx"

    with MockCovciServer() as server:
        _base_env(monkeypatch, server, input_csv, output_xlsx, tmp_path / "cp.json")
        from src.config import get_settings
        from src.main import run

        processed = _run_in_thread(lambda: run(get_settings()))

    assert processed == 2  # chỉ 0001 + 0004 cào được

    wb = load_workbook(output_xlsx)
    ws = wb["TongHop"]
    rows = {r[0].value: r for r in ws.iter_rows(min_row=2)}
    assert len(rows) == 12  # 10 fail + 2 ok, KHÔNG thiếu dòng nào
    # Dòng login_fail giữ tên công ty lấy từ input (cột B = Tên tiếng Việt).
    assert rows["0000000200"][9].value == "Hết hạn"
    assert rows["0000000200"][1].value == "Cty Fail 0"
    # Dòng ok: tên cào được từ trang (ưu tiên hơn tên input).
    assert rows["0000000001"][9].value == "Còn hạn"
    assert "Mô Phỏng Một" in str(rows["0000000001"][1].value)

    # DanhBa_PIC chỉ chứa liên hệ của 2 công ty OK (fail không sinh contact).
    pic = wb["DanhBa_PIC"]
    pic_emails = {row[5] for row in pic.iter_rows(min_row=2, values_only=True)}
    assert "pic4@mophongbon.test" in pic_emails
    assert {"a@mophongmot.test", "b@mophongmot.test"} <= pic_emails
