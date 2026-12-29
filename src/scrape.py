"""Cào dữ liệu hồ sơ doanh nghiệp đã đăng nhập (xem docs/01 mục 3-5, docs/02 mục E-F).

Port lại logic cào từ reference-extension (popup.js > scanPage), mở rộng thêm
các field công ty (MST, địa chỉ, SĐT, ngành nghề) mà extension gốc KHÔNG lấy
(nó chỉ lấy khối liên hệ), theo đúng yêu cầu của bạn trong video.

⚠️ GEN 0/1 — stub: cấu trúc hàm đã đúng luồng, nhưng phần truy vấn DOM thật
(Playwright locator) CHƯA viết vì chưa xác nhận được selector trên trang thật.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from src.fields import (
    CO_SECTION_TITLE,
    FIELD_ADDRESS,
    FIELD_BUSINESS_LINES,
    FIELD_CO_EMAIL,
    FIELD_CO_NAME,
    FIELD_CO_PHONE,
    FIELD_COMPANY_NAME_VI_INPUT_ID_CONTAINS,
    FIELD_EMAIL,
    FIELD_PHONE,
    FIELD_TAX_CODE,
    GRID_CELL_SELECTOR,
    GRID_HEADER_ALIASES,
    GRID_HEADER_SELECTOR,
    GRID_ROW_SELECTOR,
    GRID_SELECTOR,
)
from src.utils import get_logger

logger = get_logger(__name__)


@dataclass
class Contact:
    """Một dòng trong sheet 'LienHe' (xem docs/02 mục H)."""

    mst: str
    company: str = ""
    role: str = ""
    name: str = ""
    phone: str = ""
    email: str = ""


@dataclass
class CompanyProfile:
    """Một dòng trong sheet 'TongHop' (xem docs/02 mục H)."""

    mst: str
    company_name_vi: str = ""
    address: str = ""
    phone: str = ""
    email: str = ""
    co_name: str = ""
    co_phone: str = ""
    co_email: str = ""
    business_lines: str = ""
    status: str = "ok"  # "ok" | "login_fail" | "scrape_error"
    contacts: list[Contact] = field(default_factory=list)


def scrape_profile(page: "object", mst: str) -> CompanyProfile:  # noqa: ARG001
    """Cào toàn bộ dữ liệu của MỘT công ty đang mở trên trang hồ sơ.

    Luồng (xem docs/02 mục E):
      1. Đọc các field "Thông tin chung" (tên, địa chỉ, SĐT, email, MST).
      2. Đọc khối "Thông tin người phụ trách C/O".
      3. Đọc "Ngành nghề kinh doanh".
      4. Lặp qua MỌI tab phụ còn lại, với mỗi tab: duyệt mọi .x-grid, trích
         các dòng liên hệ/nhân sự/cơ sở SX (logic giống reference-extension).
    """
    raise NotImplementedError(
        "GEN 0/1 stub — cần triển khai thật với Playwright Page, dùng các "
        "selector/label trong src/fields.py. Gợi ý cấu trúc:\n"
        "  profile = CompanyProfile(mst=mst)\n"
        "  profile.company_name_vi = _read_input_by_id_contains(page, "
        f"{FIELD_COMPANY_NAME_VI_INPUT_ID_CONTAINS!r})\n"
        f"  profile.address = _read_by_label(page, {FIELD_ADDRESS.labels!r})\n"
        f"  profile.phone = _read_by_label(page, {FIELD_PHONE.labels!r})\n"
        f"  profile.email = _read_by_label(page, {FIELD_EMAIL.labels!r}, section={FIELD_EMAIL.section_title!r})\n"
        f"  # tương tự cho FIELD_TAX_CODE, {CO_SECTION_TITLE!r}, FIELD_BUSINESS_LINES\n"
        "  for tab in _list_profile_tabs(page):\n"
        "      _open_tab(page, tab)\n"
        "      profile.contacts += _scrape_all_grids(page, mst, profile.company_name_vi)\n"
        "  return profile"
    )


def _scrape_all_grids(page: "object", mst: str, company: str) -> list[Contact]:  # noqa: ARG001
    """Cào mọi bảng .x-grid trên tab đang mở — port từ popup.js > scanPage.

    Dùng GRID_SELECTOR / GRID_HEADER_SELECTOR / GRID_ROW_SELECTOR /
    GRID_CELL_SELECTOR / GRID_HEADER_ALIASES từ src/fields.py để map cột.
    """
    raise NotImplementedError(
        "GEN 0/1 stub — với mỗi phần tử khớp "
        f"{GRID_SELECTOR!r}: đọc header qua {GRID_HEADER_SELECTOR!r}, map cột "
        f"bằng {GRID_HEADER_ALIASES!r}, rồi đọc từng {GRID_ROW_SELECTOR!r} > "
        f"{GRID_CELL_SELECTOR!r} để dựng list[Contact]."
    )
