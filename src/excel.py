"""Ghi kết quả ra Excel (.xlsx) đẹp, nhấn mạnh PIC — xem docs/02 mục H.

Dùng openpyxl (miễn phí). Mục tiêu cuối: lấy PIC (người phụ trách / liên hệ)
của khách hàng, chấp nhận một số hồ sơ lỗi → dòng lỗi được tô màu để dễ lọc.

Ba sheet (thứ tự để sếp mở ra thấy tổng quan trước):
  - "TongQuan":   dashboard — số công ty, còn hạn / hết hạn / lỗi (kèm %),
                  tổng PIC, trung bình PIC/công ty, + biểu đồ cột trạng thái.
  - "TongHop":    mỗi công ty 1 dòng; nhóm cột PIC (C/O) tô màu nổi bật,
                  cả dòng tô theo trạng thái (còn hạn / hết hạn / lỗi).
  - "DanhBa_PIC": toàn bộ danh bạ liên hệ/nhân sự gộp lại (đích chính).

Ngoài .xlsx, module còn xuất JSON (write_json) cùng dữ liệu + khối summary,
để report viewer HTML / test / tích hợp khác đọc mà không cần mở Excel.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from src.scrape import CompanyProfile
from src.utils import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Quy ước TRẠNG THÁI (đồng bộ với src/account_check.py để sếp đọc nhất quán).
# CompanyProfile.status ∈ {"ok" | "login_fail" | "scrape_error"} là HỢP ĐỒNG
# với Backend — ở đây chỉ DỊCH sang nhãn dễ đọc + màu, không đổi giá trị gốc.
# ---------------------------------------------------------------------------
STATUS_OK = "ok"
STATUS_LOGIN_FAIL = "login_fail"
STATUS_SCRAPE_ERROR = "scrape_error"

# Nhãn hiển thị cho con người (sếp).
STATUS_LABELS = {
    STATUS_OK: "Còn hạn",
    STATUS_LOGIN_FAIL: "Hết hạn",
    STATUS_SCRAPE_ERROR: "Lỗi lấy hồ sơ",
}
_STATUS_ORDER = (STATUS_OK, STATUS_LOGIN_FAIL, STATUS_SCRAPE_ERROR)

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
    "Nguồn",  # Contact.source: "C/O chính" | "Lưới danh bạ" | "Cơ sở SX"
]
# Cột "Cảnh báo" (self-check của Backend) thêm sau "Trạng thái" trong TongHop.
_TONGHOP_WARN_COL = len(TONGHOP_HEADERS) + 1
TONGHOP_HEADERS = TONGHOP_HEADERS + ["Cảnh báo"]

DASHBOARD_SHEET = "TongQuan"

# Ghi chú ranh giới pháp lý — BẮT BUỘC hiện ở cuối sheet TongQuan (docs/06).
AUTHORIZATION_NOTE = (
    "PHẠM VI UỶ QUYỀN: Dữ liệu chỉ thu thập từ tài khoản doanh nghiệp do công ty "
    "SỞ HỮU hoặc đã UỶ QUYỀN dịch vụ C/O (đăng nhập bằng MST của chính họ). "
    "KHÔNG dùng danh sách dò, KHÔNG bao gồm GACC. Công cụ chỉ phục vụ tài khoản hợp pháp."
)

# Màu (ARGB, không có dấu #).
_HEADER_FILL = "1F4E78"       # xanh đậm
_HEADER_PIC_FILL = "C55A11"   # cam đậm cho nhóm PIC
_HEADER_FONT = "FFFFFF"
_ZEBRA_FILL = "F2F6FC"        # xanh rất nhạt cho dòng chẵn

# Màu theo trạng thái (đồng bộ account_check): xanh=còn hạn, hồng=hết hạn, vàng=lỗi.
_STATUS_FILL = {
    STATUS_OK: "E2EFDA",           # xanh lá nhạt
    STATUS_LOGIN_FAIL: "FCE4E4",   # đỏ/hồng nhạt
    STATUS_SCRAPE_ERROR: "FFF2CC",  # vàng nhạt
}
# Màu đậm cho ô số liệu trên dashboard.
_STATUS_ACCENT = {
    STATUS_OK: "C6EFCE",
    STATUS_LOGIN_FAIL: "FFC7CE",
    STATUS_SCRAPE_ERROR: "FFEB9C",
}


# ---------------------------------------------------------------------------
# Đọc field MỚI của Backend một cách PHÒNG THỦ: contract có thể chưa merge.
#   - Contact.source (str): gốc lưới của liên hệ.
#   - CompanyProfile.warnings (list[str]) hoặc .warning (str): self-check.
# getattr + fallback -> tool chạy được cả trước lẫn sau khi Backend thêm field.
# ---------------------------------------------------------------------------
def _source_of(contact) -> str:
    return (getattr(contact, "source", "") or "").strip()


def _warnings_of(profile) -> list[str]:
    w = getattr(profile, "warnings", None)
    if w is None:
        s = getattr(profile, "warning", "") or ""
        return [s.strip()] if s.strip() else []
    if isinstance(w, str):
        return [w.strip()] if w.strip() else []
    return [str(x).strip() for x in w if str(x).strip()]


def _col_width_for(header: str) -> int:
    """Độ rộng cột gợi ý theo loại dữ liệu (đọc được, không quá rộng)."""
    wide = {"Địa chỉ": 42, "Email": 28, "Email C/O": 28, "Ngành nghề KD": 40,
            "Tên tiếng Việt": 34, "Tên công ty": 34, "Người phụ trách C/O": 24,
            "Họ và tên": 22, "Chức vụ/Phòng": 22, "Nguồn": 16, "Cảnh báo": 44}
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


def _highlight_status_rows(ws, statuses: list[str], headers: list[str]) -> None:
    """Tô cả dòng theo trạng thái: xanh=còn hạn, hồng=hết hạn, vàng=lỗi.

    `statuses[i]` là trạng thái GỐC (giá trị hợp đồng) của công ty ở dòng i+2.
    Dòng "còn hạn" dùng zebra nhẹ để bảng không bị chói khi đa số đều OK.
    """
    from openpyxl.styles import PatternFill
    from openpyxl.utils import get_column_letter

    for i, status in enumerate(statuses):
        r = i + 2
        if status == STATUS_OK:
            # Còn hạn: chỉ zebra nhẹ cho dòng chẵn, giữ bảng thoáng.
            if r % 2 != 0:
                continue
            color = _ZEBRA_FILL
        else:
            color = _STATUS_FILL.get(status, _STATUS_FILL[STATUS_SCRAPE_ERROR])
        fill = PatternFill("solid", fgColor=color)
        for c in range(1, len(headers) + 1):
            ws[f"{get_column_letter(c)}{r}"].fill = fill


def _mark_warning_cells(ws, warn_rows: list[int], col: int) -> None:
    """Tô nổi bật ô 'Cảnh báo' (vàng + chữ nâu đậm) cho dòng có self-check warning."""
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    letter = get_column_letter(col)
    for r in warn_rows:
        cell = ws[f"{letter}{r}"]
        cell.fill = PatternFill("solid", fgColor="FFEB9C")
        cell.font = Font(bold=True, color="8a6d00")


# ---------------------------------------------------------------------------
# Sheet 0 — TongQuan (dashboard cho sếp)
# ---------------------------------------------------------------------------
def _compute_stats(profiles: list[CompanyProfile]) -> dict:
    """Thống kê phục vụ dashboard. Không phụ thuộc field thật nào ngoài status."""
    total = len(profiles)
    by_status = {s: 0 for s in _STATUS_ORDER}
    for p in profiles:
        key = p.status if p.status in by_status else STATUS_SCRAPE_ERROR
        by_status[key] += 1
    n_ok = by_status[STATUS_OK]
    total_pic = sum(len(p.contacts) for p in profiles)
    avg_pic = (total_pic / n_ok) if n_ok else 0.0
    n_warn = sum(1 for p in profiles if _warnings_of(p))
    return {
        "total": total,
        "by_status": by_status,
        "total_pic": total_pic,
        "avg_pic_per_ok": avg_pic,
        "n_warn": n_warn,
    }


def _write_dashboard(ws, profiles: list[CompanyProfile]) -> None:
    from openpyxl.chart import BarChart, Reference
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    stats = _compute_stats(profiles)
    total = stats["total"]
    by_status = stats["by_status"]

    def pct(n: int) -> str:
        return f"{(n / total * 100):.1f}%" if total else "—"

    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 44
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 12
    ws.sheet_view.showGridLines = False

    thin = Side(style="thin", color="D9D9D9")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    title_font = Font(bold=True, size=16, color="FFFFFF")
    sub_font = Font(italic=True, size=9, color="808080")
    label_font = Font(bold=True, color="1F4E78")
    big_font = Font(bold=True, size=14)

    # Tiêu đề
    ws.merge_cells("B2:D2")
    t = ws["B2"]
    t.value = "BÁO CÁO THU THẬP DỮ LIỆU C/O — VCCI"
    t.font = title_font
    t.alignment = Alignment(horizontal="center", vertical="center")
    t.fill = PatternFill("solid", fgColor=_HEADER_FILL)
    ws.row_dimensions[2].height = 30
    ws.merge_cells("B3:D3")
    ws["B3"].value = "Tạo lúc: " + datetime.now().strftime("%d/%m/%Y %H:%M")
    ws["B3"].font = sub_font
    ws["B3"].alignment = Alignment(horizontal="center")

    # Khối KPI chính (label | value)
    rows = [
        ("Số công ty (MST) đã xử lý", total, None),
        ("  • Còn hạn (đăng nhập & lấy được hồ sơ)", by_status[STATUS_OK], pct(by_status[STATUS_OK])),
        ("  • Hết hạn (không đăng nhập được)", by_status[STATUS_LOGIN_FAIL], pct(by_status[STATUS_LOGIN_FAIL])),
        ("  • Lỗi khi lấy hồ sơ", by_status[STATUS_SCRAPE_ERROR], pct(by_status[STATUS_SCRAPE_ERROR])),
        ("Tỉ lệ còn hạn", pct(by_status[STATUS_OK]), None),
        ("Tổng số PIC (người phụ trách / liên hệ)", stats["total_pic"], None),
        ("TB số PIC / công ty còn hạn", round(stats["avg_pic_per_ok"], 1), None),
        ("Số công ty có cảnh báo (self-check)", stats["n_warn"], None),
    ]
    r0 = 5
    ws.merge_cells(f"B{r0}:D{r0}")
    hdr = ws[f"B{r0}"]
    hdr.value = "TỔNG QUAN"
    hdr.font = Font(bold=True, color="FFFFFF")
    hdr.fill = PatternFill("solid", fgColor=_HEADER_FILL)
    hdr.alignment = Alignment(horizontal="left", vertical="center")
    for k in ("C", "D"):
        ws[f"{k}{r0}"].fill = PatternFill("solid", fgColor=_HEADER_FILL)

    for i, (label, value, percent) in enumerate(rows):
        r = r0 + 1 + i
        ws[f"B{r}"].value = label
        ws[f"B{r}"].font = label_font if not label.startswith("  ") else Font(color="404040")
        ws[f"B{r}"].alignment = Alignment(vertical="center")
        vcell = ws[f"C{r}"]
        vcell.value = value
        vcell.font = big_font if not label.startswith("  ") else Font(bold=True)
        vcell.alignment = Alignment(horizontal="center", vertical="center")
        if percent is not None:
            ws[f"D{r}"].value = percent
            ws[f"D{r}"].alignment = Alignment(horizontal="center", vertical="center")
        # Tô màu accent cho 3 dòng trạng thái.
        accent = None
        if label.strip().startswith("• Còn hạn"):
            accent = _STATUS_ACCENT[STATUS_OK]
        elif label.strip().startswith("• Hết hạn"):
            accent = _STATUS_ACCENT[STATUS_LOGIN_FAIL]
        elif label.strip().startswith("• Lỗi"):
            accent = _STATUS_ACCENT[STATUS_SCRAPE_ERROR]
        if accent:
            for k in ("B", "C", "D"):
                ws[f"{k}{r}"].fill = PatternFill("solid", fgColor=accent)
        for k in ("B", "C", "D"):
            ws[f"{k}{r}"].border = border

    # Bảng dữ liệu cho biểu đồ (đặt lệch sang phải cho gọn).
    chart_hdr_row = r0
    ws[f"F{chart_hdr_row}"] = "Trạng thái"
    ws[f"G{chart_hdr_row}"] = "Số công ty"
    for j, s in enumerate(_STATUS_ORDER, start=1):
        ws[f"F{chart_hdr_row + j}"] = STATUS_LABELS[s]
        ws[f"G{chart_hdr_row + j}"] = by_status[s]
    ws.column_dimensions["F"].width = 16

    # Biểu đồ cột
    chart = BarChart()
    chart.type = "col"
    chart.title = "Phân bố trạng thái công ty"
    chart.legend = None
    chart.height = 6.5
    chart.width = 12
    data = Reference(ws, min_col=7, min_row=chart_hdr_row, max_row=chart_hdr_row + len(_STATUS_ORDER))
    cats = Reference(ws, min_col=6, min_row=chart_hdr_row + 1, max_row=chart_hdr_row + len(_STATUS_ORDER))
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.y_axis.majorGridlines = None
    ws.add_chart(chart, f"F{chart_hdr_row + len(_STATUS_ORDER) + 2}")

    # Ghi chú phạm vi uỷ quyền (loại trừ GACC) — BẮT BUỘC, cuối sheet.
    note_row = r0 + len(rows) + 2
    ws.merge_cells(f"B{note_row}:D{note_row + 2}")
    nc = ws[f"B{note_row}"]
    nc.value = AUTHORIZATION_NOTE
    nc.font = Font(bold=True, color="8a6d00", size=10)
    nc.fill = PatternFill("solid", fgColor="FFF2CC")
    nc.alignment = Alignment(wrap_text=True, vertical="top", horizontal="left")
    for rr in range(note_row, note_row + 3):
        for k in ("B", "C", "D"):
            ws[f"{k}{rr}"].fill = PatternFill("solid", fgColor="FFF2CC")
            ws[f"{k}{rr}"].border = border

    ws.sheet_properties.pageSetUpPr = None
    ws.print_area = f"A1:D{note_row + 2}"


def write_excel(profiles: list[CompanyProfile], output_path: Path) -> None:
    """Ghi danh sách CompanyProfile ra 1 file .xlsx đẹp với 3 sheet.

    Không raise khi rỗng — luôn tạo file có header để dễ kiểm tra bằng mắt.
    """
    try:
        from openpyxl import Workbook
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "Thiếu thư viện openpyxl. Cài bằng: pip install -r requirements.txt"
        ) from exc

    wb = Workbook()

    # --- Sheet 0: TongQuan (dashboard) — để đầu tiên cho sếp ---
    ws_dash = wb.active
    ws_dash.title = DASHBOARD_SHEET
    _write_dashboard(ws_dash, profiles)

    # --- Sheet 1: TongHop ---
    ws = wb.create_sheet("TongHop")
    ws.append(TONGHOP_HEADERS)
    statuses: list[str] = []
    warn_rows: list[int] = []  # dòng (1-based) có cảnh báo, để tô nổi bật
    for i, p in enumerate(profiles):
        warnings = _warnings_of(p)
        ws.append([
            p.mst, p.company_name_vi, p.address, p.phone, p.email,
            p.co_name, p.co_phone, p.co_email, p.business_lines,
            STATUS_LABELS.get(p.status, p.status),
            " • ".join(warnings),
        ])
        statuses.append(p.status)
        if warnings:
            warn_rows.append(i + 2)
    _style_sheet(ws, TONGHOP_HEADERS, len(profiles), pic_cols=_TONGHOP_PIC_COLS)
    _highlight_status_rows(ws, statuses, TONGHOP_HEADERS)
    _mark_warning_cells(ws, warn_rows, _TONGHOP_WARN_COL)

    # --- Sheet 2: DanhBa_PIC (đích chính) ---
    ws2 = wb.create_sheet("DanhBa_PIC")
    ws2.append(LIENHE_HEADERS)
    n_contacts = 0
    for p in profiles:
        for c in p.contacts:
            ws2.append([c.mst, c.company, c.role, c.name, c.phone, c.email, _source_of(c)])
            n_contacts += 1
    _style_sheet(ws2, LIENHE_HEADERS, n_contacts)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    logger.info(
        "Đã ghi %d công ty / %d liên hệ (PIC) vào %s",
        len(profiles), n_contacts, output_path,
    )


# ---------------------------------------------------------------------------
# JSON export — cùng dữ liệu, cho report viewer HTML / test / tích hợp khác.
# Schema BÁM theo CompanyProfile/Contact (hợp đồng Backend) — không thêm field
# ngoài hợp đồng; chỉ bổ sung status_label (nhãn dễ đọc) + khối summary.
# ---------------------------------------------------------------------------
def build_report_dict(profiles: list[CompanyProfile]) -> dict:
    """Dựng dict báo cáo (summary + companies + contacts phẳng) từ profiles."""
    from dataclasses import asdict

    stats = _compute_stats(profiles)
    by = stats["by_status"]
    total = stats["total"]

    def _pct(n: int) -> float:
        return round(n / total * 100, 1) if total else 0.0

    def _contact_dict(c) -> dict:
        d = asdict(c)
        d["source"] = _source_of(c)  # đảm bảo luôn có khoá, kể cả khi chưa merge
        return d

    companies: list[dict] = []
    contacts_flat: list[dict] = []
    for p in profiles:
        cds = [_contact_dict(c) for c in p.contacts]
        companies.append({
            "mst": p.mst,
            "company_name_vi": p.company_name_vi,
            "address": p.address,
            "phone": p.phone,
            "email": p.email,
            "co_name": p.co_name,
            "co_phone": p.co_phone,
            "co_email": p.co_email,
            "business_lines": p.business_lines,
            "status": p.status,
            "status_label": STATUS_LABELS.get(p.status, p.status),
            "warnings": _warnings_of(p),
            "contacts": cds,
        })
        contacts_flat.extend(cds)

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "summary": {
            "total_companies": total,
            "con_han": by[STATUS_OK],
            "het_han": by[STATUS_LOGIN_FAIL],
            "loi": by[STATUS_SCRAPE_ERROR],
            "con_han_pct": _pct(by[STATUS_OK]),
            "total_pic": stats["total_pic"],
            "avg_pic_per_con_han": round(stats["avg_pic_per_ok"], 1),
            "n_warnings": stats["n_warn"],
        },
        "companies": companies,
        "contacts": contacts_flat,
    }


def write_json(profiles: list[CompanyProfile], output_path: Path) -> None:
    """Ghi báo cáo ra JSON (UTF-8, giữ nguyên tiếng Việt, indent 2)."""
    import json

    data = build_report_dict(profiles)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    logger.info(
        "Đã ghi JSON %d công ty / %d liên hệ vào %s",
        data["summary"]["total_companies"], len(data["contacts"]), output_path,
    )
