"""QA bổ sung (độc lập với test của Backend) cho fix D1/D2/D3 — khẳng định thêm
các EDGE CASE mà bộ test hiện có chưa chạm, để khoá chặt hành vi tránh regress.

Thuần Python (không browser) cho phần logic; 1 test tích hợp qua scrape_profile
cho luồng nhiều lưới. Toàn bộ dữ liệu BỊA. Xem src/scrape.py (_pick, merge_contacts)
và src/fields.py (PERSON_KEY_*).
"""
from __future__ import annotations

from src import fields
from src.fields import FIELD_COMPANY_NAME_VI
from src.scrape import Contact, _pick, _record_to_contact, merge_contacts, scrape_profile
from tests.mock_covcci._builders import ext_store_script, field_input

_PFX = "dnn_ctr511_ViewInfomation_ctl48_"


# --- D1: fallback phải đi HẾT danh sách khóa mở rộng, không dừng ở khóa trống --
def test_pick_falls_through_entire_expanded_key_list() -> None:
    # Tel/Phone/Mobile/PhoneNumber đều rỗng hoặc chỉ-space; số thật ở khóa cuối.
    rec = {"Tel": "  ", "Phone": "", "Mobile": "\xa0", "PhoneNumber": "   ",
           "ContactTel": "0911000123"}
    assert _pick(rec, fields.PERSON_KEY_PHONE) == "0911000123"


def test_pick_key_lookup_is_case_insensitive_for_synonyms() -> None:
    # Khóa bản ghi viết thường vẫn khớp khóa đồng nghĩa khai báo kiểu CamelCase.
    assert _pick({"mobilephone": "0911000124"}, fields.PERSON_KEY_PHONE) == "0911000124"
    assert _pick({"emailaddress": "z@y.test"}, fields.PERSON_KEY_EMAIL) == "z@y.test"


def test_record_to_contact_recovers_both_phone_and_email_via_synonyms() -> None:
    # Một bản ghi vừa thiếu Tel vừa thiếu Email, số/mail nằm ở cột đồng nghĩa.
    rec = {"FullName": "Bùi G", "Position": "NV", "Tel": "   ",
           "CellPhone": "0911000125", "Mail": "", "ContactEmail": "g@y.test"}
    c = _record_to_contact(rec, "m", "Cty")
    assert (c.phone, c.email) == ("0911000125", "g@y.test")


# --- D2: gộp >2 lưới, chống gộp nhầm khác công ty, và không ghi đè ô đã có -----
def test_merge_accumulates_fields_across_three_grids() -> None:
    # Cùng người ở 3 lưới, mỗi lưới để lộ 1 mảnh: tên / sđt / email.
    contacts = [
        Contact(mst="m", company="Cty", name="Phan H", phone="", email=""),
        Contact(mst="m", company="Cty", name="Phan H", phone="0911000126", email=""),
        Contact(mst="m", company="Cty", name="Phan H", phone="", email="h@y.test"),
    ]
    out = merge_contacts(contacts)
    assert len(out) == 1
    assert (out[0].phone, out[0].email) == ("0911000126", "h@y.test")


def test_merge_does_not_cross_companies_for_same_name() -> None:
    # Cùng tên nhưng KHÁC công ty (vd 2 cơ sở/2 pháp nhân) -> GIỮ 2 dòng riêng.
    contacts = [
        Contact(mst="m", company="Cty A", name="Trùng Tên", phone="0911", email="a@y.test"),
        Contact(mst="m", company="Cty B", name="Trùng Tên", phone="0922", email="b@y.test"),
    ]
    out = merge_contacts(contacts)
    assert len(out) == 2
    assert {(c.company, c.phone) for c in out} == {("Cty A", "0911"), ("Cty B", "0922")}


def test_merge_keeps_first_nonblank_value_and_does_not_overwrite() -> None:
    # Hai lưới cùng người, cùng trường có giá trị KHÁC nhau -> giữ giá trị ĐẦU,
    # không để lưới sau ghi đè (tránh nuốt dữ liệu đã đúng).
    contacts = [
        Contact(mst="m", company="Cty", role="GĐ", name="Võ I", phone="0911000127", email="i@y.test"),
        Contact(mst="m", company="Cty", role="NV", name="Võ I", phone="0999999999", email="other@y.test"),
    ]
    out = merge_contacts(contacts)
    assert len(out) == 1
    assert (out[0].role, out[0].phone, out[0].email) == ("GĐ", "0911000127", "i@y.test")


def test_merge_preserves_first_seen_order_of_distinct_people() -> None:
    contacts = [
        Contact(mst="m", company="Cty", name="An", phone="0911", email="an@y.test"),
        Contact(mst="m", company="Cty", name="Bình", phone="0922", email="binh@y.test"),
        Contact(mst="m", company="Cty", name="An", phone="", email=""),  # gộp vào An
    ]
    out = merge_contacts(contacts)
    assert [c.name for c in out] == ["An", "Bình"]


# --- D2 tích hợp: cùng người ở 3 LƯỚI qua scrape_profile -> 1 dòng đủ field ----
def _mock_same_person_three_grids() -> str:
    body = (
        field_input(FIELD_COMPANY_NAME_VI, "Công ty Ba Lưới", _PFX)
        + ext_store_script([
            # Lưới 1: chỉ có tên + chức vụ (thiếu sđt/email).
            {"storeId": _PFX + "strPerson1", "title": "Lãnh đạo ký",
             "rows": [{"Position": "GĐ", "FullName": "Đỗ Ba Lưới"}]},
            # Lưới 2: cùng người, chỉ lộ sđt (dưới cột đồng nghĩa MobilePhone).
            {"storeId": _PFX + "strPerson2", "title": "NV thủ tục",
             "rows": [{"FullName": "Đỗ Ba Lưới", "MobilePhone": "0911000128"}]},
            # Lưới 3: cùng người, chỉ lộ email (dưới cột đồng nghĩa EmailAddress).
            {"storeId": _PFX + "strPerson3", "title": "Đầu mối C/O",
             "rows": [{"FullName": "Đỗ Ba Lưới", "EmailAddress": "bl@example.test"}]},
        ])
    )
    return f'<!doctype html><html lang="vi"><body>{body}</body></html>'


def test_scrape_profile_merges_same_person_across_three_grids(page) -> None:
    page.set_content(_mock_same_person_three_grids())
    profile = scrape_profile(page, mst="0")
    same = [c for c in profile.contacts if c.name == "Đỗ Ba Lưới"]
    assert len(same) == 1, "3 lưới cùng người phải gộp về đúng 1 dòng"
    assert same[0].phone == "0911000128"   # nhặt từ lưới 2
    assert same[0].email == "bl@example.test"  # nhặt từ lưới 3
    assert same[0].role == "GĐ"             # nhặt từ lưới 1
