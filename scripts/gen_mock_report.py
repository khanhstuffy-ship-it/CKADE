"""Sinh báo cáo Excel MẪU từ dữ liệu GIẢ (không có PII thật).

Chỉ để xem trước giao diện 3 sheet (TongQuan / TongHop / DanhBa_PIC).
Mọi MST/tên/SĐT/email ở đây là BỊA — tuyệt đối không dùng dữ liệu thật.

Chạy:  python -m scripts.gen_mock_report [đường_dẫn_xuất.xlsx]
"""
from __future__ import annotations

import sys
from pathlib import Path

from src.excel import write_excel, write_json
from src.report_html import write_html_report
from src.scrape import CompanyProfile, Contact


def _mock_profiles() -> list[CompanyProfile]:
    mk = lambda mst, *rows: [  # noqa: E731
        Contact(mst=mst, company=c, role=r, name=n, phone=p, email=e)
        for (c, r, n, p, e) in rows
    ]
    return [
        CompanyProfile(
            mst="0100000001",
            company_name_vi="Công ty TNHH Mẫu An Khang",
            address="Số 1 Đường Giả Lập, P. Mẫu, Q.1, TP. Ví Dụ",
            phone="02800000001",
            email="info@mau-ankhang.test",
            co_name="Nguyễn Văn Mẫu",
            co_phone="0900000001",
            co_email="pic@mau-ankhang.test",
            business_lines="Sản xuất hàng may mặc; Xuất khẩu dệt may",
            status="ok",
            contacts=mk(
                "0100000001",
                ("Công ty TNHH Mẫu An Khang", "NV làm thủ tục C/O", "Trần Thị Mẫu", "0900000002", "tt@mau-ankhang.test"),
                ("Công ty TNHH Mẫu An Khang", "Trưởng phòng KH-VT", "Lê Văn Giả", "0900000003", "kh@mau-ankhang.test"),
                ("Công ty TNHH Mẫu An Khang", "Cơ sở SX", "Phạm Thị Lập", "0900000004", "sx@mau-ankhang.test"),
            ),
        ),
        CompanyProfile(
            mst="0100000002",
            company_name_vi="Công ty CP Ví Dụ Bình Minh",
            address="Lô B2 KCN Giả Định, TP. Mẫu",
            phone="02800000002",
            email="contact@vidu-binhminh.test",
            co_name="Hoàng Văn Thử",
            co_phone="0910000001",
            co_email="pic@vidu-binhminh.test",
            business_lines="Chế biến nông sản; Thương mại",
            status="ok",
            contacts=mk(
                "0100000002",
                ("Công ty CP Ví Dụ Bình Minh", "Kế toán vật tư", "Đỗ Thị Mẫu", "0910000002", "kt@vidu-binhminh.test"),
                ("Công ty CP Ví Dụ Bình Minh", "NV ủy quyền C/O", "Vũ Văn Lập", "0910000003", "uq@vidu-binhminh.test"),
            ),
        ),
        CompanyProfile(
            mst="0100000003",
            company_name_vi="Công ty TNHH Giả Lập Cường Thịnh",
            address="45 Phố Bịa, TP. Ví Dụ",
            phone="02800000003",
            email="cs@gialap-cuongthinh.test",
            co_name="Bùi Thị Thử",
            co_phone="0920000001",
            co_email="pic@gialap-cuongthinh.test",
            business_lines="Sản xuất đồ gỗ nội thất",
            status="ok",
            contacts=mk(
                "0100000003",
                ("Công ty TNHH Giả Lập Cường Thịnh", "Giám đốc", "Ngô Văn Mẫu", "0920000002", "gd@gialap-cuongthinh.test"),
            ),
        ),
        # Hết hạn / không đăng nhập được (bịa) — không có dữ liệu hồ sơ.
        CompanyProfile(mst="0100000004", status="login_fail"),
        CompanyProfile(mst="0100000005", status="login_fail"),
        # Lỗi khi lấy hồ sơ (bịa).
        CompanyProfile(mst="0100000006", company_name_vi="Công ty TNHH Mẫu Lỗi", status="scrape_error"),
    ]


def _apply_mock_source_and_warnings(profiles: list[CompanyProfile]) -> None:
    """Gán NGUỒN cho từng liên hệ + CẢNH BÁO self-check (mô phỏng Backend).

    Backend thật sẽ thêm Contact.source + CompanyProfile.warnings; ở mock ta gán
    động (dataclass không slots) để xem trước cột Nguồn/Cảnh báo. Toàn GIẢ.
    """
    for p in profiles:
        for c in p.contacts:
            if "Cơ sở SX" in c.role:
                c.source = "Cơ sở SX"
            elif "C/O" in c.role:
                c.source = "C/O chính"
            else:
                c.source = "Lưới danh bạ"
        warns: list[str] = []
        if p.status == "login_fail":
            warns.append("Không đăng nhập được (hết hạn/sai MST)")
        elif p.status == "scrape_error":
            warns.append("Lỗi lấy hồ sơ — không đọc được tên/MST")
        elif p.status == "ok" and len(p.contacts) < 2:
            warns.append("Chỉ có 1 PIC — nên kiểm tra lại")
        p.warnings = warns


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/output/mau_bao_cao_MOCK.xlsx")
    profiles = _mock_profiles()
    _apply_mock_source_and_warnings(profiles)
    write_excel(profiles, out)
    out_json = out.with_suffix(".json")
    write_json(profiles, out_json)
    out_html = out.with_suffix(".html")
    write_html_report(profiles, out_html)
    print(f"Đã tạo báo cáo MẪU (dữ liệu GIẢ) tại: {out.resolve()}")
    print(f"JSON kèm theo (cho report viewer): {out_json.resolve()}")
    print(f"HTML viewer standalone (mở trực tiếp): {out_html.resolve()}")


if __name__ == "__main__":
    main()
