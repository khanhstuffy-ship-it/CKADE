"""Test không cần tài khoản/mạng thật: chỉ kiểm tra việc ghi Excel đúng cấu trúc.

Chạy: pytest
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from src.excel import LIENHE_HEADERS, TONGHOP_HEADERS, write_excel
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
    assert wb.sheetnames == ["TongHop", "DanhBa_PIC"]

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
    assert wb.sheetnames == ["TongHop", "DanhBa_PIC"]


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
