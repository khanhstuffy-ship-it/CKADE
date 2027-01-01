"""Test từng hàm trích xuất trên HTML giả mô phỏng ĐÚNG cấu trúc thật (Gen 8):
Ext.Net input[id$="<suffix>-inputEl"] + Ext store cho lưới. Không cần site thật.

Mỗi test nạp một đoạn HTML bằng page.set_content(...) rồi gọi đúng một hàm — "bóc
tách từng phần".
"""
from __future__ import annotations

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
from src.scrape import CompanyProfile, read_field, scrape_grids, scrape_profile
from tests.mock_covcci._builders import ext_store_script, field_input

_PFX = "dnn_ctr511_ViewInfomation_ctl48_"


def _mock_profile() -> str:
    body = (
        field_input(FIELD_COMPANY_NAME_VI, "Công ty TNHH Ví Dụ", _PFX)
        + field_input(FIELD_TAX_CODE, "0000000000", _PFX)
        + field_input(FIELD_ADDRESS, "123 Đường ABC, Quận 1", _PFX)
        + field_input(FIELD_PHONE, "02812345678", _PFX)
        + field_input(FIELD_EMAIL, "info@example.test", _PFX)
        # PIC id trần + email công ty phải không bị lẫn với email PIC
        + field_input(FIELD_CO_NAME, "Nguyễn Văn A")
        + field_input(FIELD_CO_PHONE, "0909000001")
        + field_input(FIELD_CO_EMAIL, "pic@example.test")
        + field_input(FIELD_BUSINESS_LINES, "Sản xuất thiết bị", textarea=True)
        + ext_store_script([
            {"storeId": _PFX + "strPerson1", "title": "Lãnh đạo ký hồ sơ", "rows": [
                {"Position": "Trưởng phòng KH-VT", "FullName": "Trần Thị B",
                 "Tel": "0912000002", "Email": "b@example.test"},
                {"Position": "Kế toán", "FullName": "Lê Văn C",
                 "Tel": "0912000003", "Email": "c@example.test"},
            ]},
        ])
    )
    return f'<!doctype html><html lang="vi"><body>{body}</body></html>'


def test_read_field_ignores_prefix_and_other_fields(page) -> None:
    page.set_content(_mock_profile())
    # Khớp theo hậu tố nên không phụ thuộc tiền tố module.
    assert read_field(page, FIELD_COMPANY_NAME_VI) == "Công ty TNHH Ví Dụ"
    assert read_field(page, FIELD_ADDRESS) == "123 Đường ABC, Quận 1"
    # Email công ty vs email PIC là 2 field id khác nhau, không được lẫn.
    assert read_field(page, FIELD_EMAIL) == "info@example.test"
    assert read_field(page, FIELD_CO_EMAIL) == "pic@example.test"


def test_read_field_textarea(page) -> None:
    page.set_content(_mock_profile())
    assert read_field(page, FIELD_BUSINESS_LINES) == "Sản xuất thiết bị"


def test_read_field_missing_returns_empty(page) -> None:
    page.set_content(_mock_profile())
    assert read_field(page, "txtKhongTonTai") == ""


def test_scrape_grids_person_store(page) -> None:
    page.set_content(_mock_profile())
    contacts = scrape_grids(page, mst="0000000000", default_company="Công ty TNHH Ví Dụ")
    assert len(contacts) == 2
    assert contacts[0].role == "Trưởng phòng KH-VT"
    assert contacts[0].name == "Trần Thị B"
    assert contacts[0].phone == "0912000002"
    assert contacts[0].email == "b@example.test"
    # company lấy mặc định từ hồ sơ khi là store "người".
    assert contacts[0].company == "Công ty TNHH Ví Dụ"


def test_scrape_grids_no_ext_returns_empty(page) -> None:
    # Trang không có runtime Ext -> trả rỗng, không đoán sai.
    page.set_content('<!doctype html><html><body><input id="x-inputEl" value="y"/></body></html>')
    assert scrape_grids(page, mst="0", default_company="X") == []


# --- lưới "cơ sở sản xuất": company lấy theo từng dòng (Name), người = ContactPerson ---
def _mock_production() -> str:
    body = ext_store_script([
        {"storeId": _PFX + "strProductionFacility1", "title": "Cơ sở sản xuất", "rows": [
            {"Name": "Cơ sở SX số 1", "Address": "KCN X", "ContactPerson": "Phạm Văn D",
             "Tel": "0912000004", "Email": "d@example.test"},
        ]},
    ])
    return f'<!doctype html><html lang="vi"><body>{body}</body></html>'


def test_scrape_grids_production_facility_uses_row_company(page) -> None:
    page.set_content(_mock_production())
    contacts = scrape_grids(page, mst="0000000000", default_company="Công ty Mẹ")
    assert len(contacts) == 1
    assert contacts[0].company == "Cơ sở SX số 1"   # lấy từ Name của dòng
    assert contacts[0].name == "Phạm Văn D"         # lấy từ ContactPerson
    assert contacts[0].email == "d@example.test"


# --- Tái hiện 4/27 liên hệ thiếu sđt/email trên real run (xem điều tra Gen 11+) ---
def _mock_whitespace_phone() -> str:
    # Tel chỉ chứa khoảng trắng, sđt thật nằm ở cột Mobile -> phải fallback sang Mobile.
    body = (
        field_input(FIELD_COMPANY_NAME_VI, "Công ty Whitespace", _PFX)
        + ext_store_script([
            {"storeId": _PFX + "strPerson1", "title": "Lãnh đạo", "rows": [
                {"Position": "GĐ", "FullName": "Ng A", "Tel": "   ", "Mobile": "0912000099",
                 "Email": "", "Mail": "a99@example.test"},
            ]},
        ])
    )
    return f'<!doctype html><html lang="vi"><body>{body}</body></html>'


def test_scrape_grids_whitespace_key_falls_through_to_fallback(page) -> None:
    page.set_content(_mock_whitespace_phone())
    contacts = scrape_grids(page, mst="0", default_company="Công ty Whitespace")
    assert len(contacts) == 1
    # Tel='   ' (chỉ khoảng trắng) KHÔNG được che mất Mobile.
    assert contacts[0].phone == "0912000099"
    # Email='' rỗng -> fallback sang Mail.
    assert contacts[0].email == "a99@example.test"


def _mock_same_person_two_grids() -> str:
    # Cùng một người ở 2 lưới; lưới 2 KHÔNG có cột Email -> trước đây sinh 2 dòng,
    # 1 dòng thiếu email. Sau khi gộp phải còn 1 dòng đủ sđt + email.
    body = (
        field_input(FIELD_COMPANY_NAME_VI, "Công ty Gộp", _PFX)
        + ext_store_script([
            {"storeId": _PFX + "strPerson1", "title": "Lãnh đạo ký", "rows": [
                {"Position": "GĐ", "FullName": "Trần Gộp", "Tel": "0911000100",
                 "Email": "gop@example.test"},
            ]},
            {"storeId": _PFX + "strPerson2", "title": "NV thủ tục (không cột email)", "rows": [
                {"Position": "NV thủ tục", "FullName": "Trần Gộp", "Tel": "0911000100"},
            ]},
        ])
    )
    return f'<!doctype html><html lang="vi"><body>{body}</body></html>'


def test_scrape_profile_merges_same_person_across_grids(page) -> None:
    page.set_content(_mock_same_person_two_grids())
    profile = scrape_profile(page, mst="0")
    # Một người duy nhất -> một dòng, KHÔNG sinh dòng partial thiếu email.
    same = [c for c in profile.contacts if c.name == "Trần Gộp"]
    assert len(same) == 1
    assert same[0].phone == "0911000100"
    assert same[0].email == "gop@example.test"


def _mock_all_three_sources() -> str:
    body = (
        field_input(FIELD_COMPANY_NAME_VI, "Công ty Nguồn", _PFX)
        + field_input(FIELD_CO_NAME, "PIC Chính")
        + field_input(FIELD_CO_PHONE, "0900000000")
        + field_input(FIELD_CO_EMAIL, "pic@src.test")
        + ext_store_script([
            {"storeId": _PFX + "strPerson1", "title": "Lãnh đạo ký", "rows": [
                {"Position": "GĐ", "FullName": "Người Lưới", "Tel": "0911", "Email": "grid@src.test"},
            ]},
            {"storeId": _PFX + "strProductionFacility1", "title": "Cơ sở SX", "rows": [
                {"Name": "CS 1", "ContactPerson": "Người CS", "Tel": "0922", "Email": "fac@src.test"},
            ]},
        ])
    )
    return f'<!doctype html><html lang="vi"><body>{body}</body></html>'


def test_scrape_profile_sets_source_for_each_origin(page) -> None:
    page.set_content(_mock_all_three_sources())
    profile = scrape_profile(page, mst="0")
    by_email = {c.email: c.source for c in profile.contacts}
    assert by_email["pic@src.test"] == "C/O chính"
    assert by_email["grid@src.test"] == "Lưới danh bạ"
    assert by_email["fac@src.test"] == "Cơ sở SX"


def test_scrape_profile_assembles_everything(page) -> None:
    page.set_content(_mock_profile())
    profile: CompanyProfile = scrape_profile(page, mst="9999999999")
    assert profile.company_name_vi == "Công ty TNHH Ví Dụ"
    assert profile.address == "123 Đường ABC, Quận 1"
    assert profile.phone == "02812345678"
    assert profile.email == "info@example.test"
    assert profile.co_name == "Nguyễn Văn A"
    assert profile.co_phone == "0909000001"
    assert profile.co_email == "pic@example.test"
    assert profile.business_lines == "Sản xuất thiết bị"
    # MST đọc được trên trang (txtTaxCode) ghi đè MST đầu vào.
    assert profile.mst == "0000000000"
    # 3 liên hệ: PIC chính (source C/O chính) + 2 người trong lưới (source Lưới danh bạ).
    assert len(profile.contacts) == 3
    pic = [c for c in profile.contacts if c.source == "C/O chính"]
    assert len(pic) == 1
    assert pic[0].name == "Nguyễn Văn A"
    assert pic[0].email == "pic@example.test"
    grid = [c for c in profile.contacts if c.source == "Lưới danh bạ"]
    assert len(grid) == 2
    assert profile.status == "ok"
