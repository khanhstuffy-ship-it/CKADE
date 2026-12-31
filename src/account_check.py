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
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from src.config import Settings
from src.login import login, logout
from src.main import read_mst_list
from src.utils import get_logger, random_delay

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


def check_logins(settings: Settings) -> list[AccountStatus]:
    """Chạy kiểm tra đăng nhập cho toàn bộ MST trong danh sách. Không cào gì."""
    mst_list = read_mst_list(settings.mst_input_path)
    results: list[AccountStatus] = []

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.error(
            "Thiếu playwright. Cài: pip install -r requirements.txt && playwright install chromium"
        )
        return results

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

        for mst in mst_list:
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            try:
                res = login(page, mst, settings)
                if res.ok:
                    results.append(AccountStatus(mst, STATUS_ACTIVE, now))
                    logout(page)  # thoát ngay, không đụng trang hồ sơ
                elif res.reason == "login_fail":
                    results.append(AccountStatus(mst, STATUS_EXPIRED, now))
                else:
                    results.append(AccountStatus(mst, STATUS_ERROR, now, res.reason))
            except Exception as exc:  # noqa: BLE001
                logger.warning("MST %s: lỗi khi kiểm tra đăng nhập: %s", mst, exc)
                results.append(AccountStatus(mst, STATUS_ERROR, now, "exception"))
            random_delay(settings.delay_min_seconds, settings.delay_max_seconds)

        browser.close()

    return results


def write_status_excel(rows: list[AccountStatus], path: Path) -> None:
    """Xuất bảng trạng thái 1 sheet, tô màu: xanh=còn vào được, hồng=hết hiệu lực."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "KiemTraDangNhap"
    ws.append(["MST", "Trạng thái", "Thời điểm kiểm tra", "Ghi chú"])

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
        ws.append([r.mst, r.status, r.checked_at, r.note])
        fill = fills.get(r.status)
        if fill:
            ws.cell(row=ws.max_row, column=2).fill = fill

    for col, width in zip("ABCD", (16, 26, 22, 32)):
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
