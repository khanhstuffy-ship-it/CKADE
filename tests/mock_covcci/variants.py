"""MA TRẬN biến thể hồ sơ COVCCI (dữ liệu BỊA) + đáp án biết trước.

Mục đích: đo "tỉ lệ chính xác" của bộ trích xuất (scrape) trên nhiều kiểu DOM/
nhãn/thiếu field khác nhau — mô phỏng sự đa dạng của trang thật mà KHÔNG cần
truy cập site thật. Mỗi vòng nâng cấp sẽ thêm biến thể (cấp số nhân) và sửa các
chỗ sai để đẩy accuracy -> 100%.

Mỗi biến thể = (id, html, expected). expected là dict field -> giá trị đúng;
contacts là tập email mong đợi (định danh gọn cho liên hệ).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Variant:
    id: str
    html: str
    expected: dict
    expected_contact_emails: set[str] = field(default_factory=set)


def _page(body: str) -> str:
    return f'<!doctype html><html lang="vi"><body>{body}</body></html>'


def _f(label: str, value: str) -> str:
    return f"<div><label>{label}</label><input value=\"{value}\"/></div>"


def _grid(headers: list[str], rows: list[list[str]]) -> str:
    h = "".join(f'<span class="x-column-header-text">{x}</span>' for x in headers)
    b = ""
    for r in rows:
        b += '<div class="x-grid-data-row">' + "".join(
            f'<div class="x-grid-cell-inner">{c}</div>' for c in r
        ) + "</div>"
    return f'<div class="x-grid">{h}{b}</div>'


# --- Khối chuẩn tái dùng ---------------------------------------------------
def _general_block(name_id: str, mst: str, addr: str, phone: str, email: str,
                   addr_label: str = "Địa chỉ", phone_label: str = "Điện thoại",
                   email_label: str = "Email") -> str:
    return (
        f'<input id="{name_id}" value="PLACEHOLDER_NAME"/>'
        f'<fieldset><legend>Thông tin chung</legend>'
        f'{_f("Mã số thuế", mst)}{_f(addr_label, addr)}'
        f'{_f(phone_label, phone)}{_f(email_label, email)}</fieldset>'
    )


def _co_block(name: str, phone: str, email: str) -> str:
    return (
        '<fieldset><legend>Thông tin người phụ trách C/O</legend>'
        f'{_f("Tên người phụ trách C/O", name)}'
        f'{_f("ĐT người phụ trách C/O", phone)}'
        f'{_f("Email người phụ trách C/O", email)}</fieldset>'
    )


# === MA TRẬN BIẾN THỂ ======================================================
def build_variants() -> list[Variant]:
    V: list[Variant] = []

    # V1 — baseline đầy đủ.
    html = _page(
        _general_block("form_txtName_Vi_1", "0000000001",
                       "12 Đường Giả Lập, Q1", "02800000001", "cty1@mp.test").replace(
            "PLACEHOLDER_NAME", "Công ty Mô Phỏng 1")
        + _co_block("Nguyễn Mô Phỏng A", "0900000001", "pic1@mp.test")
        + _f("Ngành nghề kinh doanh", "Sản xuất đồ gỗ")
        + _grid(["Chức vụ", "Họ và tên", "Điện thoại", "Email"],
                [["Trưởng phòng", "Trần A", "0911000001", "a1@mp.test"]])
    )
    V.append(Variant("v1_baseline", html, {
        "company_name_vi": "Công ty Mô Phỏng 1", "address": "12 Đường Giả Lập, Q1",
        "phone": "02800000001", "email": "cty1@mp.test", "co_name": "Nguyễn Mô Phỏng A",
        "co_phone": "0900000001", "co_email": "pic1@mp.test", "business_lines": "Sản xuất đồ gỗ",
    }, {"a1@mp.test"}))

    # V2 — nhãn biến thể: "Số điện thoại", "E-mail".
    html = _page(
        _general_block("form_txtName_Vi_2", "0000000002", "45 Đường GL, Q3",
                       "02800000002", "cty2@mp.test",
                       phone_label="Số điện thoại", email_label="E-mail").replace(
            "PLACEHOLDER_NAME", "Công ty Mô Phỏng 2")
        + _co_block("Lê Mô Phỏng B", "0900000002", "pic2@mp.test")
        + _f("Ngành nghề kinh doanh", "Dệt may")
    )
    V.append(Variant("v2_label_variants", html, {
        "company_name_vi": "Công ty Mô Phỏng 2", "address": "45 Đường GL, Q3",
        "phone": "02800000002", "email": "cty2@mp.test", "co_name": "Lê Mô Phỏng B",
        "co_phone": "0900000002", "co_email": "pic2@mp.test", "business_lines": "Dệt may",
    }, set()))

    # V3 — thiếu hẳn khối C/O + không có grid.
    html = _page(
        _general_block("form_txtName_Vi_3", "0000000003", "78 Đường GL, Q7",
                       "02800000003", "cty3@mp.test").replace(
            "PLACEHOLDER_NAME", "Công ty Mô Phỏng 3")
        + _f("Ngành nghề kinh doanh", "Thương mại")
    )
    V.append(Variant("v3_missing_co", html, {
        "company_name_vi": "Công ty Mô Phỏng 3", "address": "78 Đường GL, Q7",
        "phone": "02800000003", "email": "cty3@mp.test", "co_name": "",
        "co_phone": "", "co_email": "", "business_lines": "Thương mại",
    }, set()))

    # V4 — giá trị có khoảng trắng/xuống dòng thừa (phải được clean).
    html = _page(
        _general_block("form_txtName_Vi_4", "0000000004",
                       "  90   Đường   GL ,  Q10  ", "0280 0000 004", "cty4@mp.test").replace(
            "PLACEHOLDER_NAME", "  Công ty   Mô Phỏng 4  ")
        + _co_block("Phạm Mô Phỏng D", "0900000004", "pic4@mp.test")
    )
    V.append(Variant("v4_whitespace", html, {
        "company_name_vi": "Công ty Mô Phỏng 4", "address": "90 Đường GL , Q10",
        "phone": "0280 0000 004", "email": "cty4@mp.test", "co_name": "Phạm Mô Phỏng D",
        "co_phone": "0900000004", "co_email": "pic4@mp.test", "business_lines": "",
    }, set()))

    # V5 — grid "cơ sở sản xuất": company lấy theo từng dòng.
    html = _page(
        _general_block("form_txtName_Vi_5", "0000000005", "KCN GL", "02800000005",
                       "cty5@mp.test").replace("PLACEHOLDER_NAME", "Công ty Mô Phỏng 5")
        + _grid(["Tên", "Địa chỉ", "Người phụ trách", "Điện thoại", "Email"],
                [["Cơ sở SX 5A", "Lô 5", "Vũ E", "0911000005", "e5@mp.test"]])
    )
    V.append(Variant("v5_production_grid", html, {
        "company_name_vi": "Công ty Mô Phỏng 5", "address": "KCN GL",
        "phone": "02800000005", "email": "cty5@mp.test", "co_name": "",
        "co_phone": "", "co_email": "", "business_lines": "",
    }, {"e5@mp.test"}))

    # V6 — nhiều grid trên cùng trang (gộp hết).
    html = _page(
        _general_block("form_txtName_Vi_6", "0000000006", "6 GL", "02800000006",
                       "cty6@mp.test").replace("PLACEHOLDER_NAME", "Công ty Mô Phỏng 6")
        + _grid(["Chức vụ", "Họ và tên", "Điện thoại", "Email"],
                [["GĐ", "Đỗ F", "0911000006", "f6@mp.test"]])
        + _grid(["Chức vụ", "Họ và tên", "Điện thoại", "Email"],
                [["KT", "Bùi G", "0911000007", "g6@mp.test"]])
    )
    V.append(Variant("v6_multi_grid", html, {
        "company_name_vi": "Công ty Mô Phỏng 6", "address": "6 GL",
        "phone": "02800000006", "email": "cty6@mp.test", "co_name": "",
        "co_phone": "", "co_email": "", "business_lines": "",
    }, {"f6@mp.test", "g6@mp.test"}))

    # === NHÂN ĐÔI (Gen 6): 6 -> 12, case khó hơn =========================

    # V7 — nhãn có dấu ":" ở cuối.
    html = _page(
        '<input id="form_txtName_Vi_7" value="Công ty Mô Phỏng 7"/>'
        '<fieldset><legend>Thông tin chung</legend>'
        + _f("Mã số thuế:", "0000000007") + _f("Địa chỉ:", "7 GL")
        + _f("Điện thoại:", "02800000007") + _f("Email:", "cty7@mp.test")
        + "</fieldset>" + _f("Ngành nghề kinh doanh:", "Logistics")
    )
    V.append(Variant("v7_colon_labels", html, {
        "company_name_vi": "Công ty Mô Phỏng 7", "address": "7 GL",
        "phone": "02800000007", "email": "cty7@mp.test", "co_name": "",
        "co_phone": "", "co_email": "", "business_lines": "Logistics",
    }, set()))

    # V8 — nhãn VIẾT HOA toàn bộ.
    html = _page(
        '<input id="form_txtName_Vi_8" value="Công ty Mô Phỏng 8"/>'
        '<fieldset><legend>Thông tin chung</legend>'
        + _f("MÃ SỐ THUẾ", "0000000008") + _f("ĐỊA CHỈ", "8 GL")
        + _f("ĐIỆN THOẠI", "02800000008") + _f("EMAIL", "cty8@mp.test")
        + "</fieldset>"
    )
    V.append(Variant("v8_uppercase_labels", html, {
        "company_name_vi": "Công ty Mô Phỏng 8", "address": "8 GL",
        "phone": "02800000008", "email": "cty8@mp.test", "co_name": "",
        "co_phone": "", "co_email": "", "business_lines": "",
    }, set()))

    # V9 — header grid có khoảng trắng/xuống dòng thừa.
    html = _page(
        '<input id="form_txtName_Vi_9" value="Công ty Mô Phỏng 9"/>'
        + _grid(["  Chức vụ ", " Họ và tên\n", "Điện thoại ", "  Email"],
                [["NV", "Ngô H", "0911000009", "h9@mp.test"]])
    )
    V.append(Variant("v9_grid_header_whitespace", html, {
        "company_name_vi": "Công ty Mô Phỏng 9", "address": "", "phone": "",
        "email": "", "co_name": "", "co_phone": "", "co_email": "", "business_lines": "",
    }, {"h9@mp.test"}))

    # V10 — email công ty vs email C/O dễ lẫn (phải đúng section).
    html = _page(
        '<input id="form_txtName_Vi_10" value="Công ty Mô Phỏng 10"/>'
        + '<fieldset><legend>Thông tin chung</legend>'
        + _f("Địa chỉ", "10 GL") + _f("Điện thoại", "02800000010")
        + _f("Email", "congty10@mp.test") + "</fieldset>"
        + _co_block("Trịnh Mười", "0900000010", "pic10@mp.test")
    )
    V.append(Variant("v10_email_section_scope", html, {
        "company_name_vi": "Công ty Mô Phỏng 10", "address": "10 GL",
        "phone": "02800000010", "email": "congty10@mp.test", "co_name": "Trịnh Mười",
        "co_phone": "0900000010", "co_email": "pic10@mp.test", "business_lines": "",
    }, set()))

    # V11 — grid thiếu cột Email (chỉ chức vụ + tên + SĐT).
    html = _page(
        '<input id="form_txtName_Vi_11" value="Công ty Mô Phỏng 11"/>'
        + _grid(["Chức vụ", "Họ và tên", "Điện thoại"],
                [["GĐ", "Lý K", "0911000011"]])
    )
    V.append(Variant("v11_grid_no_email", html, {
        "company_name_vi": "Công ty Mô Phỏng 11", "address": "", "phone": "",
        "email": "", "co_name": "", "co_phone": "", "co_email": "", "business_lines": "",
    }, set()))  # không có email -> tập email rỗng, nhưng liên hệ vẫn được bắt

    # V12 — liên hệ trùng giữa 2 grid (phải khử trùng).
    dup = ["TP", "Mai L", "0911000012", "l12@mp.test"]
    html = _page(
        '<input id="form_txtName_Vi_12" value="Công ty Mô Phỏng 12"/>'
        + _grid(["Chức vụ", "Họ và tên", "Điện thoại", "Email"], [dup])
        + _grid(["Chức vụ", "Họ và tên", "Điện thoại", "Email"], [dup])
    )
    V.append(Variant("v12_duplicate_contacts", html, {
        "company_name_vi": "Công ty Mô Phỏng 12", "address": "", "phone": "",
        "email": "", "co_name": "", "co_phone": "", "co_email": "", "business_lines": "",
    }, {"l12@mp.test"}))

    return V


# Các field đơn được chấm điểm.
SCORED_FIELDS = (
    "company_name_vi", "address", "phone", "email",
    "co_name", "co_phone", "co_email", "business_lines",
)
