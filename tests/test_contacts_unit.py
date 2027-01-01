"""Unit test THUẦN PYTHON (KHÔNG cần browser/playwright) cho bộ trích xuất liên hệ.

Khoanh vùng 3 khiếm khuyết từng làm liên hệ thiếu sđt/email trên real run
(soi từ Gen 11+): (D1) _pick bị giá trị chỉ-khoảng-trắng che khóa dự phòng;
(D2) không gộp cùng một người ở nhiều lưới -> dòng partial; (D3) phủ khóa
sđt/email quá hẹp. Các hàm này là Python thuần nên test được mà không cần site
thật lẫn trình duyệt. Toàn bộ dữ liệu là BỊA.
"""
from __future__ import annotations

from src import fields
from src.scrape import (
    SOURCE_FACILITY,
    SOURCE_GRID,
    SOURCE_PIC,
    CompanyProfile,
    Contact,
    _pick,
    _record_to_contact,
    merge_contacts,
)
from src.selfcheck import collect_summary, collect_warnings, warnings_text


# --- D1: _pick phải bỏ qua rỗng / chỉ-khoảng-trắng để thử khóa kế tiếp ---------
def test_pick_skips_empty_and_whitespace_to_fallback() -> None:
    rec = {"Tel": "   ", "Mobile": "0900000001"}
    assert _pick(rec, fields.PERSON_KEY_PHONE) == "0900000001"
    rec2 = {"Tel": "", "Phone": "\xa0", "Mobile": "0900000002"}
    assert _pick(rec2, fields.PERSON_KEY_PHONE) == "0900000002"


def test_pick_returns_empty_when_all_blank() -> None:
    assert _pick({"Tel": "  ", "Mobile": ""}, fields.PERSON_KEY_PHONE) == ""
    assert _pick({}, fields.PERSON_KEY_EMAIL) == ""


def test_pick_first_nonblank_wins_and_is_cleaned() -> None:
    # _pick chỉ strip hai đầu + thay \xa0 (không gộp khoảng trắng GIỮA, đúng hành vi cũ).
    assert _pick({"Tel": " 0912345 "}, fields.PERSON_KEY_PHONE) == "0912345"
    assert _pick({"Tel": "\xa00912345\xa0"}, fields.PERSON_KEY_PHONE) == "0912345"


# --- D3: phủ khóa sđt/email gồm các tên cột đồng nghĩa thường gặp --------------
def test_person_phone_email_key_synonyms_covered() -> None:
    for k in ("Telephone", "MobilePhone", "CellPhone", "ContactPhone"):
        rec = {"FullName": "Ng", k: "0911000000"}
        assert _record_to_contact(rec, "m", "Cty").phone == "0911000000", k
    for k in ("EmailAddress", "ContactEmail", "Mail"):
        rec = {"FullName": "Ng", k: "x@y.test"}
        assert _record_to_contact(rec, "m", "Cty").email == "x@y.test", k


def test_facility_name_not_mistaken_for_person_name() -> None:
    # "Name" là tên CƠ SỞ, không phải tên người -> name lấy từ ContactPerson.
    rec = {"Name": "Cơ sở SX 1", "ContactPerson": "Vũ E", "Tel": "0912", "Email": "e@y.test"}
    c = _record_to_contact(rec, "m", "Cty Mẹ")
    assert c.name == "Vũ E"
    assert c.company == "Cơ sở SX 1"


def test_facility_contact_phone_email_synonyms() -> None:
    # Ca 4/27 PIC Cơ sở SX: sđt/email dưới ContactPhone/ContactEmail (không Tel/Email).
    rec = {"Name": "Cơ sở SX 2", "ContactPerson": "Hồ F",
           "ContactPhone": "0911000014", "ContactEmail": "f@y.test"}
    c = _record_to_contact(rec, "m", "Cty Mẹ")
    assert c.name == "Hồ F"
    assert c.company == "Cơ sở SX 2"
    assert c.phone == "0911000014"
    assert c.email == "f@y.test"


# --- D2: gộp cùng một người ở nhiều lưới, điền ô trống, không sinh partial ------
def test_merge_fills_blanks_for_same_person() -> None:
    contacts = [
        Contact(mst="m", company="Cty", role="GĐ", name="Trần A", phone="0911", email="a@y.test"),
        Contact(mst="m", company="Cty", role="NV thủ tục", name="Trần A", phone="0911", email=""),
    ]
    out = merge_contacts(contacts)
    assert len(out) == 1
    assert out[0].phone == "0911"
    assert out[0].email == "a@y.test"
    # role giữ giá trị xuất hiện đầu tiên không rỗng.
    assert out[0].role == "GĐ"


def test_merge_fills_missing_phone_from_other_grid() -> None:
    contacts = [
        Contact(mst="m", company="Cty", name="Lê B", phone="", email="b@y.test"),
        Contact(mst="m", company="Cty", name="Lê B", phone="0922", email="b@y.test"),
    ]
    out = merge_contacts(contacts)
    assert len(out) == 1
    assert out[0].phone == "0922"
    assert out[0].email == "b@y.test"


def test_merge_keeps_distinct_people() -> None:
    contacts = [
        Contact(mst="m", company="Cty", name="Trần A", phone="0911", email="a@y.test"),
        Contact(mst="m", company="Cty", name="Lê B", phone="0922", email="b@y.test"),
    ]
    out = merge_contacts(contacts)
    assert len(out) == 2


def test_merge_nameless_rows_dedup_by_full_tuple() -> None:
    # Dòng không tên (vd cơ sở SX khuyết người phụ trách): khử trùng theo tuple đủ,
    # KHÔNG gộp nhầm nhiều cơ sở khác nhau vào một.
    contacts = [
        Contact(mst="m", company="Cơ sở 1", name="", phone="0912", email="f1@y.test"),
        Contact(mst="m", company="Cơ sở 1", name="", phone="0912", email="f1@y.test"),  # trùng hệt
        Contact(mst="m", company="Cơ sở 2", name="", phone="0913", email="f2@y.test"),
    ]
    out = merge_contacts(contacts)
    assert len(out) == 2
    assert {c.company for c in out} == {"Cơ sở 1", "Cơ sở 2"}


# --- source field: giữ/hợp nhất khi gộp liên hệ ---------------------------------
def test_record_to_contact_carries_source() -> None:
    rec = {"FullName": "Ng", "Tel": "0911", "Email": "a@y.test"}
    assert _record_to_contact(rec, "m", "Cty", SOURCE_GRID).source == SOURCE_GRID
    assert _record_to_contact(rec, "m", "Cty", SOURCE_FACILITY).source == SOURCE_FACILITY


def test_merge_keeps_source_and_prefers_first() -> None:
    # PIC chính (C/O chính) thiếu email; cùng người trong lưới có email.
    contacts = [
        Contact(mst="m", company="Cty", name="Trần A", phone="0911", email="", source=SOURCE_PIC),
        Contact(mst="m", company="Cty", name="Trần A", phone="0911", email="a@y.test", source=SOURCE_GRID),
    ]
    out = merge_contacts(contacts)
    assert len(out) == 1
    assert out[0].source == SOURCE_PIC        # nguồn bản canonical (đầu tiên) được giữ
    assert out[0].email == "a@y.test"          # ô trống được điền từ lưới


# --- self-check (0 token) -------------------------------------------------------
def test_warnings_login_fail_and_scrape_error() -> None:
    assert collect_warnings(CompanyProfile(mst="m", status="login_fail")) == [
        "Không đăng nhập được (login_fail)"]
    assert collect_warnings(CompanyProfile(mst="m", status="scrape_error")) == [
        "Không đọc được trang hồ sơ (scrape_error)"]


def test_warnings_ok_missing_fields_and_zero_pic() -> None:
    p = CompanyProfile(mst="", company_name_vi="", status="ok")  # thiếu tên + MST + 0 PIC
    w = collect_warnings(p)
    assert "Thiếu tên công ty" in w
    assert "Thiếu MST" in w
    assert any("Không có PIC" in x for x in w)


def test_warnings_ok_clean_when_has_pic() -> None:
    p = CompanyProfile(mst="m", company_name_vi="Cty", co_name="Ng PIC", status="ok")
    assert collect_warnings(p) == []
    assert warnings_text(p) == ""


def test_warnings_zero_pic_only_when_no_contacts_and_no_co_name() -> None:
    # Có liên hệ lưới -> không cảnh báo 0 PIC dù co_name trống.
    p = CompanyProfile(mst="m", company_name_vi="Cty", co_name="", status="ok",
                       contacts=[Contact(mst="m", name="X", source=SOURCE_GRID)])
    assert all("Không có PIC" not in x for x in collect_warnings(p))


def test_collect_summary_counts_and_sources() -> None:
    p = CompanyProfile(mst="m", company_name_vi="Cty", status="ok", contacts=[
        Contact(mst="m", name="A", source=SOURCE_PIC),
        Contact(mst="m", name="B", source=SOURCE_GRID),
        Contact(mst="m", name="C", source=SOURCE_FACILITY),
    ])
    s = collect_summary(p)
    assert s.startswith("3 liên hệ")
    assert SOURCE_PIC in s and SOURCE_GRID in s and SOURCE_FACILITY in s
