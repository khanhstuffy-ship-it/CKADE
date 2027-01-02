"""Test không cần tài khoản/mạng thật: chỉ kiểm tra việc ghi Excel đúng cấu trúc.

Chạy: pytest
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

import json

from src.excel import (
    DASHBOARD_SHEET,
    LIENHE_HEADERS,
    STATUS_LABELS,
    TONGHOP_HEADERS,
    build_report_dict,
    write_excel,
    write_json,
)
from src.scrape import CompanyProfile, Contact


def test_write_excel_creates_two_sheets_with_headers(tmp_path: Path) -> None:
    profiles = [
        CompanyProfile(
            mst="0000000000",
            company_name_vi="Công ty TNHH Ví Dụ",
            address="123 Đường ABC",
            phone="0281234567",
            email="info@example.test",
            co_name="Nguyễn Văn A",
            co_phone="0909000000",
            co_email="a@example.test",
            business_lines="Sản xuất, thương mại",
            status="ok",
            contacts=[
                Contact(
                    mst="0000000000",
                    company="Công ty TNHH Ví Dụ",
                    role="Trưởng phòng",
                    name="Trần Thị B",
                    phone="0912000000",
                    email="b@example.test",
                )
            ],
        ),
        CompanyProfile(mst="0000000001", status="login_fail"),
    ]

    output_path = tmp_path / "out.xlsx"
    write_excel(profiles, output_path)

    assert output_path.exists()
    wb = load_workbook(output_path)
    assert wb.sheetnames == [DASHBOARD_SHEET, "TongHop", "DanhBa_PIC"]

    ws_tonghop = wb["TongHop"]
    assert [c.value for c in ws_tonghop[1]] == TONGHOP_HEADERS
    assert ws_tonghop.max_row == 3  # header + 2 công ty
    assert ws_tonghop.freeze_panes == "A2"  # giữ hàng tiêu đề

    ws_pic = wb["DanhBa_PIC"]
    assert [c.value for c in ws_pic[1]] == LIENHE_HEADERS
    assert ws_pic.max_row == 2  # header + 1 liên hệ (MST thứ hai không có contact)


def test_write_excel_with_empty_list_still_creates_valid_file(tmp_path: Path) -> None:
    output_path = tmp_path / "empty.xlsx"
    write_excel([], output_path)
    wb = load_workbook(output_path)
    assert wb["TongHop"].max_row == 1  # chỉ có header
    assert wb.sheetnames == [DASHBOARD_SHEET, "TongHop", "DanhBa_PIC"]


def test_dashboard_sheet_counts_status_and_pic(tmp_path: Path) -> None:
    # TongQuan phải đếm đúng còn hạn / hết hạn / lỗi + tổng PIC.
    profiles = [
        CompanyProfile(
            mst="0000000000", company_name_vi="Co A", status="ok",
            contacts=[Contact(mst="0000000000"), Contact(mst="0000000000")],
        ),
        CompanyProfile(mst="0000000001", company_name_vi="Co B", status="ok",
                       contacts=[Contact(mst="0000000001")]),
        CompanyProfile(mst="0000000002", status="login_fail"),
        CompanyProfile(mst="0000000003", status="scrape_error"),
    ]
    output_path = tmp_path / "dash.xlsx"
    write_excel(profiles, output_path)
    wb = load_workbook(output_path)
    assert wb.sheetnames[0] == DASHBOARD_SHEET  # dashboard ở đầu

    ws = wb[DASHBOARD_SHEET]
    flat = [c.value for row in ws.iter_rows() for c in row if c.value is not None]
    # Tổng công ty = 4, còn hạn = 2, hết hạn = 1, lỗi = 1, tổng PIC = 3.
    assert 4 in flat and 3 in flat
    # Nhãn trạng thái dễ đọc xuất hiện trong bảng biểu đồ.
    assert STATUS_LABELS["ok"] in flat
    assert STATUS_LABELS["login_fail"] in flat


def test_write_json_has_summary_and_companies(tmp_path: Path) -> None:
    profiles = [
        CompanyProfile(
            mst="0000000000", company_name_vi="Co A", status="ok",
            contacts=[Contact(mst="0000000000", name="X"), Contact(mst="0000000000", name="Y")],
        ),
        CompanyProfile(mst="0000000001", status="login_fail"),
        CompanyProfile(mst="0000000002", status="scrape_error"),
    ]
    out = tmp_path / "report.json"
    write_json(profiles, out)
    data = json.loads(out.read_text(encoding="utf-8"))

    s = data["summary"]
    assert s["total_companies"] == 3
    assert s["con_han"] == 1 and s["het_han"] == 1 and s["loi"] == 1
    assert s["total_pic"] == 2
    assert s["avg_pic_per_con_han"] == 2.0
    assert len(data["companies"]) == 3
    assert len(data["contacts"]) == 2  # danh bạ phẳng
    # status_label dễ đọc + contacts lồng trong company.
    assert data["companies"][0]["status_label"] == STATUS_LABELS["ok"]
    assert data["companies"][0]["contacts"][0]["name"] == "X"


def test_build_report_dict_empty_is_valid(tmp_path: Path) -> None:
    data = build_report_dict([])
    assert data["summary"]["total_companies"] == 0
    assert data["summary"]["con_han_pct"] == 0.0
    assert data["companies"] == [] and data["contacts"] == []


def test_tonghop_status_shows_friendly_label(tmp_path: Path) -> None:
    profiles = [CompanyProfile(mst="0000000000", company_name_vi="Co", status="login_fail")]
    output_path = tmp_path / "label.xlsx"
    write_excel(profiles, output_path)
    wb = load_workbook(output_path)
    ws = wb["TongHop"]
    assert ws.cell(row=2, column=10).value == STATUS_LABELS["login_fail"]


def test_danhba_has_source_column(tmp_path: Path) -> None:
    # Cột "Nguồn" (Contact.source) — đọc phòng thủ qua getattr.
    assert LIENHE_HEADERS[-1] == "Nguồn"
    c = Contact(mst="0000000000", name="A", role="NV C/O")
    c.source = "Lưới danh bạ"  # Backend sẽ cấp; ở test gán động
    p = CompanyProfile(mst="0000000000", company_name_vi="Co", status="ok", contacts=[c])
    out = tmp_path / "src.xlsx"
    write_excel([p], out)
    ws = load_workbook(out)["DanhBa_PIC"]
    assert ws.cell(row=1, column=7).value == "Nguồn"
    assert ws.cell(row=2, column=7).value == "Lưới danh bạ"


def test_danhba_source_missing_is_blank(tmp_path: Path) -> None:
    # Chưa có Contact.source (contract cũ) vẫn chạy, ô Nguồn rỗng.
    p = CompanyProfile(mst="0", status="ok", contacts=[Contact(mst="0", name="A")])
    out = tmp_path / "nosrc.xlsx"
    write_excel([p], out)
    ws = load_workbook(out)["DanhBa_PIC"]
    assert (ws.cell(row=2, column=7).value or "") == ""


def test_tonghop_has_warning_column(tmp_path: Path) -> None:
    assert TONGHOP_HEADERS[-1] == "Cảnh báo"
    p = CompanyProfile(mst="0", company_name_vi="Co", status="ok")
    p.warnings = ["Chỉ có 1 PIC", "Thiếu email"]
    out = tmp_path / "warn.xlsx"
    write_excel([p], out)
    ws = load_workbook(out)["TongHop"]
    assert ws.cell(row=1, column=11).value == "Cảnh báo"
    assert "Chỉ có 1 PIC" in (ws.cell(row=2, column=11).value or "")


def test_dashboard_has_authorization_note_and_warn_count(tmp_path: Path) -> None:
    from src.excel import AUTHORIZATION_NOTE

    p1 = CompanyProfile(mst="0", status="ok")
    p1.warnings = ["x"]
    p2 = CompanyProfile(mst="1", status="login_fail")
    out = tmp_path / "dash2.xlsx"
    write_excel([p1, p2], out)
    ws = load_workbook(out)[DASHBOARD_SHEET]
    joined = " ".join(str(c.value) for row in ws.iter_rows() for c in row if c.value)
    assert "GACC" in joined  # ghi chú uỷ quyền bắt buộc
    assert AUTHORIZATION_NOTE[:20] in joined


def test_json_carries_source_and_warnings() -> None:
    c = Contact(mst="0", name="A")
    c.source = "Cơ sở SX"
    p = CompanyProfile(mst="0", status="scrape_error", contacts=[c])
    p.warnings = ["Lỗi lấy hồ sơ"]
    data = build_report_dict([p])
    assert data["summary"]["n_warnings"] == 1
    assert data["companies"][0]["warnings"] == ["Lỗi lấy hồ sơ"]
    assert data["contacts"][0]["source"] == "Cơ sở SX"


def test_write_excel_highlights_failed_rows(tmp_path: Path) -> None:
    # Dòng login_fail phải được tô màu đỏ nhạt để dễ lọc (user: "có thể sẽ lỗi").
    profiles = [
        CompanyProfile(mst="0000000000", company_name_vi="OK Co", status="ok"),
        CompanyProfile(mst="0000000001", status="login_fail"),
    ]
    output_path = tmp_path / "hl.xlsx"
    write_excel(profiles, output_path)
    wb = load_workbook(output_path)
    ws = wb["TongHop"]
    # hàng 3 = công ty login_fail → có fill khác trắng
    fill = ws.cell(row=3, column=1).fill
    assert fill.fgColor.rgb not in (None, "00000000")
