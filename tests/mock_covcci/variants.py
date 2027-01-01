"""MA TRẬN biến thể hồ sơ COVCCI (dữ liệu BỊA) + đáp án biết trước.

Mục đích: đo "tỉ lệ chính xác" của bộ trích xuất trên nhiều kiểu hồ sơ khác nhau
(tiền tố module đổi, id trần, thiếu field, khoảng trắng thừa, khóa store hoa/
thường, nhiều store, store chưa render, cơ sở SX, trùng lặp...) — mô phỏng sự đa
dạng của trang thật mà KHÔNG đụng site thật. Mỗi vòng nâng cấp thêm biến thể và
sửa chỗ sai để đẩy accuracy -> 100%.

GEN 8: dựng HTML theo ĐÚNG cấu trúc thật (Ext.Net input[id$="<suffix>-inputEl"]
+ Ext store cho lưới), xem tests/mock_covcci/_builders.py.

Mỗi biến thể = (id, html, expected, expected_contact_emails). Toàn bộ dữ liệu là BỊA.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from src.fields import (
    FIELD_ADDRESS,
    FIELD_BUSINESS_LINES,
    FIELD_CO_EMAIL,
    FIELD_CO_NAME,
    FIELD_CO_PHONE,
    FIELD_COMPANY_NAME_VI,
    FIELD_EMAIL,
    FIELD_PHONE,
    FIELD_TAX_CODE,
)
from tests.mock_covcci._builders import ext_store_script, field_input

# Tiền tố module kiểu Ext.Net/DNN — ĐỔI theo tài khoản (bộ đọc phải khớp hậu tố).
PFX = "dnn_ctr511_ViewInfomation_ctl48_"


@dataclass
class Variant:
    id: str
    html: str
    expected: dict
    expected_contact_emails: set[str] = field(default_factory=set)


def _page(body: str) -> str:
    return f'<!doctype html><html lang="vi"><body>{body}</body></html>'


def _general(name_vi: str, tax: str, addr: str, phone: str, email: str, prefix: str = PFX) -> str:
    return (
        field_input(FIELD_COMPANY_NAME_VI, name_vi, prefix)
        + field_input(FIELD_TAX_CODE, tax, prefix)
        + field_input(FIELD_ADDRESS, addr, prefix)
        + field_input(FIELD_PHONE, phone, prefix)
        + field_input(FIELD_EMAIL, email, prefix)
    )


def _pic(name: str, phone: str, email: str, prefix: str = "") -> str:
    return (
        field_input(FIELD_CO_NAME, name, prefix)
        + field_input(FIELD_CO_PHONE, phone, prefix)
        + field_input(FIELD_CO_EMAIL, email, prefix)
    )


def _lines(value: str, prefix: str = "") -> str:
    return field_input(FIELD_BUSINESS_LINES, value, prefix, textarea=True)


def _person(position: str, full_name: str, tel: str, email: str) -> dict:
    return {"Position": position, "FullName": full_name, "Tel": tel, "Email": email}


def _empty(co: bool = False) -> dict:
    return {
        "address": "", "phone": "", "email": "",
        "co_name": "", "co_phone": "", "co_email": "", "business_lines": "",
    }


# === MA TRẬN BIẾN THỂ ======================================================
def build_variants() -> list[Variant]:
    V: list[Variant] = []

    # V1 — baseline đầy đủ, có tiền tố module + 1 lưới lãnh đạo.
    html = _page(
        _general("Công ty Mô Phỏng 1", "0000000001", "12 Đường Giả Lập, Q1",
                 "02800000001", "cty1@mp.test")
        + _pic("Nguyễn Mô Phỏng A", "0900000001", "pic1@mp.test")
        + _lines("Sản xuất đồ gỗ")
        + ext_store_script([
            {"storeId": PFX + "strPerson1", "title": "Lãnh đạo ký hồ sơ",
             "rows": [_person("Trưởng phòng", "Trần A", "0911000001", "a1@mp.test")]},
        ])
    )
    V.append(Variant("v1_baseline", html, {
        "company_name_vi": "Công ty Mô Phỏng 1", "address": "12 Đường Giả Lập, Q1",
        "phone": "02800000001", "email": "cty1@mp.test", "co_name": "Nguyễn Mô Phỏng A",
        "co_phone": "0900000001", "co_email": "pic1@mp.test", "business_lines": "Sản xuất đồ gỗ",
    }, {"a1@mp.test", "pic1@mp.test"}))  # PIC chính giờ cũng là 1 liên hệ (source C/O chính)

    # V2 — PIC dùng id TRẦN (không tiền tố), general có tiền tố khác.
    html = _page(
        _general("Công ty Mô Phỏng 2", "0000000002", "45 Đường GL, Q3",
                 "02800000002", "cty2@mp.test", prefix="ctl07_")
        + _pic("Lê Mô Phỏng B", "0900000002", "pic2@mp.test", prefix="")
        + _lines("Dệt may", prefix="")
    )
    V.append(Variant("v2_bare_ids", html, {
        "company_name_vi": "Công ty Mô Phỏng 2", "address": "45 Đường GL, Q3",
        "phone": "02800000002", "email": "cty2@mp.test", "co_name": "Lê Mô Phỏng B",
        "co_phone": "0900000002", "co_email": "pic2@mp.test", "business_lines": "Dệt may",
    }, {"pic2@mp.test"}))  # PIC chính phát thành liên hệ (source C/O chính)

    # V3 — thiếu hẳn khối PIC + không có store nào.
    html = _page(
        _general("Công ty Mô Phỏng 3", "0000000003", "78 Đường GL, Q7",
                 "02800000003", "cty3@mp.test")
        + _lines("Thương mại")
    )
    V.append(Variant("v3_missing_pic", html, {
        "company_name_vi": "Công ty Mô Phỏng 3", "address": "78 Đường GL, Q7",
        "phone": "02800000003", "email": "cty3@mp.test", "co_name": "",
        "co_phone": "", "co_email": "", "business_lines": "Thương mại",
    }, set()))

    # V4 — giá trị có khoảng trắng/xuống dòng thừa (phải được clean).
    html = _page(
        _general("  Công ty   Mô Phỏng 4  ", "0000000004", "  90   Đường   GL ,  Q10  ",
                 "0280 0000 004", "cty4@mp.test")
        + _pic("Phạm Mô Phỏng D", "0900000004", "pic4@mp.test")
    )
    V.append(Variant("v4_whitespace", html, {
        "company_name_vi": "Công ty Mô Phỏng 4", "address": "90 Đường GL , Q10",
        "phone": "0280 0000 004", "email": "cty4@mp.test", "co_name": "Phạm Mô Phỏng D",
        "co_phone": "0900000004", "co_email": "pic4@mp.test", "business_lines": "",
    }, {"pic4@mp.test"}))  # PIC chính phát thành liên hệ (source C/O chính)

    # V5 — lưới "cơ sở sản xuất": company lấy theo từng dòng (Name), người = ContactPerson.
    html = _page(
        _general("Công ty Mô Phỏng 5", "0000000005", "KCN GL", "02800000005", "cty5@mp.test")
        + ext_store_script([
            {"storeId": PFX + "strProductionFacility1", "title": "Cơ sở sản xuất",
             "rows": [{"Name": "Cơ sở SX 5A", "Address": "Lô 5",
                       "ContactPerson": "Vũ E", "Tel": "0911000005", "Email": "e5@mp.test"}]},
        ])
    )
    V.append(Variant("v5_production_facility", html, {
        "company_name_vi": "Công ty Mô Phỏng 5", "address": "KCN GL",
        "phone": "02800000005", "email": "cty5@mp.test", "co_name": "",
        "co_phone": "", "co_email": "", "business_lines": "",
    }, {"e5@mp.test"}))

    # V6 — hai store người (lãnh đạo + NV thủ tục) gộp lại.
    html = _page(
        _general("Công ty Mô Phỏng 6", "0000000006", "6 GL", "02800000006", "cty6@mp.test")
        + ext_store_script([
            {"storeId": PFX + "strPerson1", "title": "Lãnh đạo",
             "rows": [_person("GĐ", "Đỗ F", "0911000006", "f6@mp.test")]},
            {"storeId": PFX + "strPerson2", "title": "NV làm thủ tục C/O",
             "rows": [_person("NV", "Bùi G", "0911000007", "g6@mp.test")]},
        ])
    )
    V.append(Variant("v6_multi_store", html, {
        "company_name_vi": "Công ty Mô Phỏng 6", "address": "6 GL",
        "phone": "02800000006", "email": "cty6@mp.test", "co_name": "",
        "co_phone": "", "co_email": "", "business_lines": "",
    }, {"f6@mp.test", "g6@mp.test"}))

    # V7 — khóa field store VIẾT THƯỜNG (fullname/position/tel/email) -> _pick phải khớp.
    html = _page(
        field_input(FIELD_COMPANY_NAME_VI, "Công ty Mô Phỏng 7", PFX)
        + ext_store_script([
            {"storeId": PFX + "strPerson1", "title": "Lãnh đạo",
             "rows": [{"position": "NV", "fullname": "Ngô H",
                       "tel": "0911000009", "email": "h7@mp.test"}]},
        ])
    )
    V.append(Variant("v7_lowercase_keys", html, {
        "company_name_vi": "Công ty Mô Phỏng 7", **_empty(),
    }, {"h7@mp.test"}))

    # V8 — tiền tố module KHÁC HẲN (vẫn phải khớp theo hậu tố).
    html = _page(
        _general("Công ty Mô Phỏng 8", "0000000008", "8 GL", "02800000008",
                 "cty8@mp.test", prefix="dnn_ctr999_Xyz_ctl02_")
    )
    V.append(Variant("v8_other_prefix", html, {
        "company_name_vi": "Công ty Mô Phỏng 8", "address": "8 GL",
        "phone": "02800000008", "email": "cty8@mp.test", "co_name": "",
        "co_phone": "", "co_email": "", "business_lines": "",
    }, set()))

    # V9 — store CHỈ có trong StoreManager (grid chưa render) -> đường đọc 2b.
    html = _page(
        field_input(FIELD_COMPANY_NAME_VI, "Công ty Mô Phỏng 9", PFX)
        + ext_store_script([
            {"storeId": PFX + "strPerson2", "grid": False,
             "rows": [_person("NV", "Mai I", "0911000010", "i9@mp.test")]},
        ])
    )
    V.append(Variant("v9_storemanager_only", html, {
        "company_name_vi": "Công ty Mô Phỏng 9", **_empty(),
    }, {"i9@mp.test"}))

    # V10 — email công ty vs email PIC (phải không lẫn: id khác nhau).
    html = _page(
        _general("Công ty Mô Phỏng 10", "0000000010", "10 GL", "02800000010", "congty10@mp.test")
        + _pic("Trịnh Mười", "0900000010", "pic10@mp.test")
    )
    V.append(Variant("v10_email_not_confused", html, {
        "company_name_vi": "Công ty Mô Phỏng 10", "address": "10 GL",
        "phone": "02800000010", "email": "congty10@mp.test", "co_name": "Trịnh Mười",
        "co_phone": "0900000010", "co_email": "pic10@mp.test", "business_lines": "",
    }, {"pic10@mp.test"}))  # PIC chính phát thành liên hệ (source C/O chính)

    # V11 — bản ghi store THIẾU Email (chỉ chức vụ + tên + SĐT): vẫn bắt liên hệ.
    html = _page(
        field_input(FIELD_COMPANY_NAME_VI, "Công ty Mô Phỏng 11", PFX)
        + ext_store_script([
            {"storeId": PFX + "strPerson1",
             "rows": [{"Position": "GĐ", "FullName": "Lý K", "Tel": "0911000011"}]},
        ])
    )
    V.append(Variant("v11_record_no_email", html, {
        "company_name_vi": "Công ty Mô Phỏng 11", **_empty(),
    }, set()))  # không email -> tập email rỗng, nhưng contact vẫn tồn tại (có phone)

    # V12 — cùng một người ở 2 store (phải khử trùng).
    dup = _person("TP", "Mai L", "0911000012", "l12@mp.test")
    html = _page(
        field_input(FIELD_COMPANY_NAME_VI, "Công ty Mô Phỏng 12", PFX)
        + ext_store_script([
            {"storeId": PFX + "strPerson1", "rows": [dict(dup)]},
            {"storeId": PFX + "strPerson2", "rows": [dict(dup)]},
        ])
    )
    V.append(Variant("v12_dedup_across_stores", html, {
        "company_name_vi": "Công ty Mô Phỏng 12", **_empty(),
    }, {"l12@mp.test"}))

    # V13 — khóa store dùng TÊN CỘT ĐỒNG NGHĨA (MobilePhone/EmailAddress) thay cho
    # Tel/Email. Tái hiện liên hệ BỊ ĐỌC RỖNG do phủ khóa hẹp (gap loại b). Phải
    # bắt được nhờ PERSON_KEY_PHONE/EMAIL đã mở rộng trong src/fields.py.
    html = _page(
        field_input(FIELD_COMPANY_NAME_VI, "Công ty Mô Phỏng 13", PFX)
        + ext_store_script([
            {"storeId": PFX + "strPerson2", "title": "NV làm thủ tục C/O",
             "rows": [{"Position": "NV", "FullName": "Đinh Mười Ba",
                       "MobilePhone": "0911000013", "EmailAddress": "m13@mp.test"}]},
        ])
    )
    V.append(Variant("v13_key_synonyms", html, {
        "company_name_vi": "Công ty Mô Phỏng 13", **_empty(),
    }, {"m13@mp.test"}))

    # V14 — CƠ SỞ SX: sđt/email người phụ trách dưới cột ContactPhone/ContactEmail
    # (không phải Tel/Email). Đây chính là ca "4/27 PIC Cơ sở SX thiếu sđt/email":
    # trước đây phủ khóa hẹp -> đọc rỗng. Phải bắt được nhờ fields mở rộng.
    html = _page(
        field_input(FIELD_COMPANY_NAME_VI, "Công ty Mô Phỏng 14", PFX)
        + ext_store_script([
            {"storeId": PFX + "strProductionFacility1", "title": "Cơ sở sản xuất",
             "rows": [{"Name": "Cơ sở SX 14A", "Address": "Lô 14",
                       "ContactPerson": "Hồ Mười Bốn",
                       "ContactPhone": "0911000014", "ContactEmail": "f14@mp.test"}]},
        ])
    )
    V.append(Variant("v14_facility_contact_keys", html, {
        "company_name_vi": "Công ty Mô Phỏng 14", **_empty(),
    }, {"f14@mp.test"}))

    return V


# Các field đơn được chấm điểm.
SCORED_FIELDS = (
    "company_name_vi", "address", "phone", "email",
    "co_name", "co_phone", "co_email", "business_lines",
)
