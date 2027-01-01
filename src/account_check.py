"""Chế độ "CHỈ KIỂM TRA ĐĂNG NHẬP" — thống kê tài khoản nào còn vào được.

Mục đích: với danh sách tài khoản COVCCI mà công ty bạn SỞ HỮU / được uỷ quyền
quản trị (vd khách hàng C/O của công ty, bàn giao từ nhân viên cũ), kiểm tra tài
khoản nào còn đăng nhập được và tài khoản nào đã hết hiệu lực (sai mật khẩu /
bị khoá).

Khác với luồng cào đầy đủ (src/main.py): ở đây mỗi MST chỉ:
    login (Username=Password=MST) -> ghi trạng thái -> logout NGAY.
KHÔNG mở trang hồ sơ, KHÔNG đọc bất kỳ field dữ liệu cá nhân nào. Đầu ra chỉ là
bảng `MST | trạng thái | thời điểm`. Đây là việc quản trị tài khoản của chính
mình, nhẹ và không thu thập PII.

Chạy: python -m src.main --check-logins --input tk.csv --output trang_thai.xlsx
"""
from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from src.config import Settings
from src.login import login, logout
from src.main import read_mst_entries
from src.utils import ResultStore, get_logger, random_delay

logger = get_logger(__name__)

STATUS_ACTIVE = "Còn vào được"
STATUS_EXPIRED = "Hết hiệu lực / sai mật khẩu"
STATUS_ERROR = "Lỗi khác (mạng/bất thường)"


@dataclass
class AccountStatus:
    mst: str
    status: str
    checked_at: str = ""
    note: str = ""
    company: str = ""


def _status_from_record(d: dict) -> AccountStatus:
    return AccountStatus(
        mst=d.get("mst", ""),
        status=d.get("status", ""),
        checked_at=d.get("checked_at", ""),
        note=d.get("note", ""),
        company=d.get("company", ""),
    )


def check_logins(settings: Settings) -> list[AccountStatus]:
    """Kiểm tra đăng nhập cho toàn bộ MST. Không cào gì.

    Resume: lưu trạng thái từng MST vào checkpoint riêng (KHÁC file checkpoint
    của luồng cào), để chạy nhiều đợt mà không kiểm lại cái đã xong và report
    cuối vẫn đầy đủ. STATUS_ERROR được kiểm lại ở lần sau.
    """
    entries = read_mst_entries(settings.mst_input_path)
    store = ResultStore(settings.checkpoint_path.with_name("checkpoint_logincheck.json"))

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.error(
            "Thiếu playwright. Cài: pip install -r requirements.txt && playwright install chromium"
        )
        return [_status_from_record(store.get(m)) for m, _ in entries if store.get(m) is not None]

    with sync_playwright() as pw:
        launch_kwargs: dict = {"headless": settings.headless}
        exe = os.environ.get("CKADE_CHROMIUM_EXECUTABLE")
        if exe:
            launch_kwargs["executable_path"] = exe
        browser = pw.chromium.launch(**launch_kwargs)
        page = browser.new_page()
        page.set_default_timeout(settings.browser_timeout_ms)

        if settings.block_resources:
            def _block(route):  # type: ignore[no-untyped-def]
                if route.request.resource_type in ("image", "media", "font"):
                    route.abort()
                else:
                    route.continue_()

            page.route("**/*", _block)

        for mst, name in entries:
            rec = store.get(mst)
            # Đã kiểm xong (active/expired) -> bỏ qua. STATUS_ERROR kiểm lại.
            if rec is not None and rec.get("status") != STATUS_ERROR:
                logger.info("Bỏ qua %s (đã kiểm ở lần trước)", mst)
                continue
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            try:
                res = login(page, mst, settings)
                if res.ok:
                    st = AccountStatus(mst, STATUS_ACTIVE, now, company=name)
                    logout(page)  # thoát ngay, không đụng trang hồ sơ
                elif res.reason == "login_fail":
                    st = AccountStatus(mst, STATUS_EXPIRED, now, company=name)
                else:
                    st = AccountStatus(mst, STATUS_ERROR, now, res.reason, company=name)
            except Exception as exc:  # noqa: BLE001
                logger.warning("MST %s: lỗi khi kiểm tra đăng nhập: %s", mst, exc)
                st = AccountStatus(mst, STATUS_ERROR, now, "exception", company=name)
            store.put(mst, asdict(st))
            random_delay(settings.delay_min_seconds, settings.delay_max_seconds)

        browser.close()

    # Trả về theo đúng thứ tự input, gồm cả bản ghi các đợt trước (resume).
    return [_status_from_record(store.get(m)) for m, _ in entries if store.get(m) is not None]


def write_status_excel(rows: list[AccountStatus], path: Path) -> None:
    """Xuất bảng trạng thái 1 sheet, tô màu: xanh=còn vào được, hồng=hết hiệu lực."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "KiemTraDangNhap"
    ws.append(["MST", "Tên công ty", "Trạng thái", "Thời điểm kiểm tra", "Ghi chú"])

    header_fill = PatternFill("solid", fgColor="2F5496")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    fills = {
        STATUS_ACTIVE: PatternFill("solid", fgColor="C6EFCE"),   # xanh
        STATUS_EXPIRED: PatternFill("solid", fgColor="FFC7CE"),  # hồng
        STATUS_ERROR: PatternFill("solid", fgColor="FFEB9C"),    # vàng
    }
    for r in rows:
        ws.append([r.mst, r.company, r.status, r.checked_at, r.note])
        fill = fills.get(r.status)
        if fill:
            ws.cell(row=ws.max_row, column=3).fill = fill  # tô cột Trạng thái

    for col, width in zip("ABCDE", (16, 30, 26, 22, 32)):
        ws.column_dimensions[col].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(path)


def main(settings: Settings) -> dict:
    """Chạy kiểm tra + xuất Excel; trả về tóm tắt số lượng theo trạng thái."""
    rows = check_logins(settings)
    write_status_excel(rows, settings.output_xlsx_path)
    summary = {
        "total": len(rows),
        "active": sum(1 for r in rows if r.status == STATUS_ACTIVE),
        "expired": sum(1 for r in rows if r.status == STATUS_EXPIRED),
        "error": sum(1 for r in rows if r.status == STATUS_ERROR),
    }
    logger.info(
        "Kiểm tra xong %d tài khoản: %d còn vào được, %d hết hiệu lực, %d lỗi khác.",
        summary["total"], summary["active"], summary["expired"], summary["error"],
    )
    return summary
