"""Bản đồ field → selector trên hồ sơ doanh nghiệp COVCCI.

Port lại từ reference-extension (content.js / popup.js, xem docs/01 mục 4).
Cổng COVCCI chạy ExtJS (các class .x-grid, .x-grid-data-row, .x-column-header-text),
nên selector ở đây nhắm vào các pattern đó thay vì HTML tĩnh.

⚠️ GEN 0/1: các selector đánh dấu "CẦN XÁC NHẬN" là suy ra từ video độ phân giải
thấp (640×360) + đọc code extension, CHƯA được xác nhận trên trang thật vì
chưa có tài khoản/quyền truy cập để đăng nhập thử (xem docs/02 mục C).
Khi có ảnh chụp màn hình hồ sơ thật hoặc quyền đăng nhập thử nghiệm, cập nhật
lại các selector này — đây là nơi DUY NHẤT cần sửa khi giao diện COVCCI đổi.
"""
from __future__ import annotations

from typing import NamedTuple


class LabelSelector(NamedTuple):
    """Một field được xác định theo input mà gần nó có nhãn (label) chứa text này."""

    labels: tuple[str, ...]  # các cách viết có thể gặp của nhãn, chữ thường không dấu-sensitive
    section_title: str | None = None  # nếu field nằm trong 1 khung/section có tiêu đề riêng


# --- Thông tin chung -------------------------------------------------------

# Tên tiếng Việt: extension dùng input[id*="txtName_Vi"] — ô này gần như chắc chắn
# ổn định vì là input có id rõ ràng, không phải suy theo label.
FIELD_COMPANY_NAME_VI_INPUT_ID_CONTAINS = "txtName_Vi"

FIELD_TAX_CODE = LabelSelector(labels=("mã số thuế",))  # CẦN XÁC NHẬN selector input chính xác
FIELD_ADDRESS = LabelSelector(labels=("địa chỉ",))  # CẦN XÁC NHẬN
FIELD_PHONE = LabelSelector(labels=("điện thoại", "số điện thoại"))  # CẦN XÁC NHẬN
FIELD_EMAIL = LabelSelector(labels=("email", "e-mail"), section_title="Thông tin chung")

# --- Người phụ trách C/O ----------------------------------------------------

CO_SECTION_TITLE = "Thông tin người phụ trách C/O"
FIELD_CO_NAME = LabelSelector(labels=("tên người phụ trách c/o",), section_title=CO_SECTION_TITLE)
FIELD_CO_PHONE = LabelSelector(labels=("đt người phụ trách c/o",), section_title=CO_SECTION_TITLE)
FIELD_CO_EMAIL = LabelSelector(labels=("email người phụ trách c/o",), section_title=CO_SECTION_TITLE)

# --- Ngành nghề kinh doanh ---------------------------------------------------

FIELD_BUSINESS_LINES = LabelSelector(labels=("ngành nghề kinh doanh",))  # CẦN XÁC NHẬN vị trí/selector

# --- Lưới liên hệ / nhân sự (mọi tab phụ) ------------------------------------
# Cấu trúc ExtJS: mỗi bảng là 1 phần tử .x-grid; header ở .x-column-header-text;
# dữ liệu ở .x-grid-data-row > .x-grid-cell-inner (xem reference-extension/popup.js).

GRID_SELECTOR = ".x-grid"
GRID_HEADER_SELECTOR = ".x-column-header-text"
GRID_ROW_SELECTOR = ".x-grid-data-row"
GRID_CELL_SELECTOR = ".x-grid-cell-inner"

GRID_HEADER_ALIASES: dict[str, tuple[str, ...]] = {
    "role": ("chức vụ", "phòng", "công ty/nghề nghiệp", "nghề nghiệp"),
    "name": ("họ và tên", "họ tên"),
    "company": ("tên",),
    "manager": ("phụ trách",),
    "phone": ("điện thoại", "số điện thoại"),
    "email": ("email", "e-mail"),
}

# Danh sách tên tab phụ TRÊN HỒ SƠ (ngoài "Thông tin chung") mà video đề cập
# nhưng độ phân giải thấp nên chưa đọc chắc 100% — cần xác nhận lại tên/thứ tự
# tab thật khi có quyền truy cập (xem docs/01 mục 4, docs/02 mục C/J).
KNOWN_PROFILE_TABS_UNCONFIRMED: tuple[str, ...] = (
    "Thông tin chung",
    # "Danh sách liên hệ" / "Nhân sự" / "Cơ sở sản xuất" — tên chính xác CẦN XÁC NHẬN
)
