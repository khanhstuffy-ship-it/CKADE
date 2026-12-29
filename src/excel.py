"""Ghi kết quả ra Excel (.xlsx) đẹp, nhấn mạnh PIC — xem docs/02 mục H.

Dùng openpyxl (miễn phí). Mục tiêu cuối: lấy PIC (người phụ trách / liên hệ)
của khách hàng, chấp nhận một số hồ sơ lỗi → dòng lỗi được tô màu để dễ lọc.

Hai sheet:
  - "TongHop": mỗi công ty 1 dòng; nhóm cột PIC (C/O) được tô màu nổi bật.
  - "DanhBa_PIC": toàn bộ danh bạ liên hệ/nhân sự gộp lại (đây là đích chính).
"""
from __future__ import annotations

from pathlib import Path

from src.scrape import CompanyProfile
from src.utils import get_logger

logger = get_logger(__name__)

# Cột sheet TongHop. Ba cột PIC (C/O) để liền nhau và được tô nổi bật.
TONGHOP_HEADERS = [
    "MST",
    "Tên tiếng Việt",
    "Địa chỉ",
    "SĐT",
    "Email",
    "Người phụ trách C/O",  # ── nhóm PIC ──
    "SĐT C/O",
    "Email C/O",
    "Ngành nghề KD",
    "Trạng thái",
]
# Vị trí (1-based) nhóm cột PIC trong TongHop để tô màu riêng.
_TONGHOP_PIC_COLS = (6, 7, 8)
_TONGHOP_STATUS_COL = 10

LIENHE_HEADERS = [
    "MST",
    "Tên công ty",
    "Chức vụ/Phòng",
    "Họ và tên",
    "Điện thoại",
    "Email",
]

# Màu (ARGB, không có dấu #).
_HEADER_FILL = "1F4E78"       # xanh đậm
_HEADER_PIC_FILL = "C55A11"   # cam đậm cho nhóm PIC
_HEADER_FONT = "FFFFFF"
_FAIL_ROW_FILL = "FCE4E4"     # đỏ nhạt cho dòng lỗi/không lấy được
_ZEBRA_FILL = "F2F6FC"        # xanh rất nhạt cho dòng chẵn


def _col_width_for(header: str) -> int:
    """Độ rộng cột gợi ý theo loại dữ liệu (đọc được, không quá rộng)."""
    wide = {"Địa chỉ": 42, "Email": 28, "Email C/O": 28, "Ngành nghề KD": 40,
            "Tên tiếng Việt": 34, "Tên công ty": 34, "Người phụ trách C/O": 24,
            "Họ và tên": 22, "Chức vụ/Phòng": 22}
    return wide.get(header, 16)


def _style_sheet(ws, headers: list[str], n_rows: int, pic_cols: tuple[int, ...] = ()) -> None:
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    thin = Side(style="thin", color="D9D9D9")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # Header
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col)
        fill_color = _HEADER_PIC_FILL if col in pic_cols else _HEADER_FILL
        cell.fill = PatternFill("solid", fgColor=fill_color)
        cell.font = Font(bold=True, color=_HEADER_FONT)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
        ws.column_dimensions[get_column_letter(col)].width = _col_width_for(header)

    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "A2"  # giữ hàng tiêu đề khi cuộn
    if n_rows >= 1:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{n_rows + 1}"

    # In ra cho vừa khổ ngang (tiện khi xuất PDF/in giấy).
    from openpyxl.worksheet.properties import PageSetupProperties

    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.print_title_rows = "1:1"  # lặp hàng tiêu đề ở mỗi trang in

    # Viền + căn trên cho vùng dữ liệu
    for row in ws.iter_rows(min_row=2, max_row=n_rows + 1, max_col=len(headers)):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def _highlight_status_rows(ws, n_rows: int, headers: list[str], status_col: int) -> None:
    """Tô đỏ nhạt dòng có Trạng thái != ok; zebra nhẹ cho dòng còn lại."""
    from openpyxl.styles import PatternFill
    from openpyxl.utils import get_column_letter

    last_col = get_column_letter(len(headers))
    for r in range(2, n_rows + 2):
        status = ws.cell(row=r, column=status_col).value
        if status and str(status) != "ok":
            fill = PatternFill("solid", fgColor=_FAIL_ROW_FILL)
        elif r % 2 == 0:
            fill = PatternFill("solid", fgColor=_ZEBRA_FILL)
        else:
            continue
        for c in range(1, len(headers) + 1):
            ws[f"{get_column_letter(c)}{r}"].fill = fill


def write_excel(profiles: list[CompanyProfile], output_path: Path) -> None:
    """Ghi danh sách CompanyProfile ra 1 file .xlsx đẹp với 2 sheet.

    Không raise khi rỗng — luôn tạo file có header để dễ kiểm tra bằng mắt.
    """
    try:
        from openpyxl import Workbook
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "Thiếu thư viện openpyxl. Cài bằng: pip install -r requirements.txt"
        ) from exc

    wb = Workbook()

    # --- Sheet 1: TongHop ---
    ws = wb.active
    ws.title = "TongHop"
    ws.append(TONGHOP_HEADERS)
    for p in profiles:
        ws.append([
            p.mst, p.company_name_vi, p.address, p.phone, p.email,
            p.co_name, p.co_phone, p.co_email, p.business_lines, p.status,
        ])
    _style_sheet(ws, TONGHOP_HEADERS, len(profiles), pic_cols=_TONGHOP_PIC_COLS)
    _highlight_status_rows(ws, len(profiles), TONGHOP_HEADERS, _TONGHOP_STATUS_COL)

    # --- Sheet 2: DanhBa_PIC (đích chính) ---
    ws2 = wb.create_sheet("DanhBa_PIC")
    ws2.append(LIENHE_HEADERS)
    n_contacts = 0
    for p in profiles:
        for c in p.contacts:
            ws2.append([c.mst, c.company, c.role, c.name, c.phone, c.email])
            n_contacts += 1
    _style_sheet(ws2, LIENHE_HEADERS, n_contacts)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    logger.info(
        "Đã ghi %d công ty / %d liên hệ (PIC) vào %s",
        len(profiles), n_contacts, output_path,
    )
