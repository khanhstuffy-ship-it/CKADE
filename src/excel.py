"""Ghi kết quả ra Excel (.xlsx) — 2 sheet theo docs/02 mục H.

Dùng openpyxl (miễn phí, không phụ thuộc Microsoft Office) để không vi phạm
yêu cầu "tất cả phải free" trong video.
"""
from __future__ import annotations

from pathlib import Path

from src.scrape import CompanyProfile
from src.utils import get_logger

logger = get_logger(__name__)

TONGHOP_HEADERS = [
    "MST",
    "Tên tiếng Việt",
    "Địa chỉ",
    "SĐT",
    "Email",
    "Người phụ trách C/O",
    "SĐT C/O",
    "Email C/O",
    "Ngành nghề KD",
    "Trạng thái",
]

LIENHE_HEADERS = [
    "MST",
    "Tên công ty",
    "Chức vụ/Phòng",
    "Họ và tên",
    "Điện thoại",
    "Email",
]


def write_excel(profiles: list[CompanyProfile], output_path: Path) -> None:
    """Ghi danh sách CompanyProfile ra 1 file .xlsx với 2 sheet.

    Không raise nếu danh sách rỗng — ghi file chỉ có header, để lần chạy nào
    cũng tạo ra một file hợp lệ, dễ kiểm tra bằng mắt.
    """
    try:
        from openpyxl import Workbook
    except ImportError as exc:  # pragma: no cover - thông báo rõ ràng khi thiếu dependency
        raise RuntimeError(
            "Thiếu thư viện openpyxl. Cài bằng: pip install -r requirements.txt"
        ) from exc

    wb = Workbook()

    ws_tonghop = wb.active
    ws_tonghop.title = "TongHop"
    ws_tonghop.append(TONGHOP_HEADERS)
    for p in profiles:
        ws_tonghop.append(
            [
                p.mst,
                p.company_name_vi,
                p.address,
                p.phone,
                p.email,
                p.co_name,
                p.co_phone,
                p.co_email,
                p.business_lines,
                p.status,
            ]
        )

    ws_lienhe = wb.create_sheet("LienHe")
    ws_lienhe.append(LIENHE_HEADERS)
    for p in profiles:
        for c in p.contacts:
            ws_lienhe.append([c.mst, c.company, c.role, c.name, c.phone, c.email])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    logger.info(
        "Đã ghi %d công ty / %d liên hệ vào %s",
        len(profiles),
        sum(len(p.contacts) for p in profiles),
        output_path,
    )
