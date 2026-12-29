"""Test từng hàm trích xuất trên HTML giả mô phỏng ExtJS (không cần site thật).

Mỗi test nạp một đoạn HTML bằng page.set_content(...) rồi gọi đúng một hàm
trích xuất — "bóc tách từng phần".
"""
from __future__ import annotations

from src.scrape import (
    CompanyProfile,
    read_company_name_vi,
    read_value_by_label,
    scrape_grids,
    scrape_profile,
)

# --- HTML giả: khối Thông tin chung + người phụ trách C/O + 1 grid liên hệ ---
MOCK_PROFILE_HTML = """
<!doctype html><html lang="vi"><body>
  <input id="form_txtName_Vi_123" value="Công ty TNHH Ví Dụ" />
  <input id="other_hidden" type="hidden" value="SHOULD_NOT_READ" />

  <fieldset>
    <legend>Thông tin chung</legend>
    <div><label>Mã số thuế</label><input value="0000000000"/></div>
    <div><label>Địa chỉ</label><input value="123 Đường ABC, Quận 1"/></div>
    <div><label>Điện thoại</label><input value="02812345678"/></div>
    <div><label>Email</label><input value="info@example.test"/></div>
  </fieldset>

  <fieldset>
    <legend>Thông tin người phụ trách C/O</legend>
    <div><label>Tên người phụ trách C/O</label><input value="Nguyễn Văn A"/></div>
    <div><label>ĐT người phụ trách C/O</label><input value="0909000001"/></div>
    <div><label>Email người phụ trách C/O</label><input value="pic@example.test"/></div>
  </fieldset>

  <div><label>Ngành nghề kinh doanh</label><input value="Sản xuất thiết bị"/></div>

  <div class="x-grid">
    <span class="x-column-header-text">Chức vụ</span>
    <span class="x-column-header-text">Họ và tên</span>
    <span class="x-column-header-text">Điện thoại</span>
    <span class="x-column-header-text">Email</span>
    <div class="x-grid-data-row">
      <div class="x-grid-cell-inner">Trưởng phòng KH-VT</div>
      <div class="x-grid-cell-inner">Trần Thị B</div>
      <div class="x-grid-cell-inner">0912000002</div>
      <div class="x-grid-cell-inner">b@example.test</div>
    </div>
    <div class="x-grid-data-row">
      <div class="x-grid-cell-inner">Kế toán</div>
      <div class="x-grid-cell-inner">Lê Văn C</div>
      <div class="x-grid-cell-inner">0912000003</div>
      <div class="x-grid-cell-inner">c@example.test</div>
    </div>
  </div>
</body></html>
"""


def test_read_company_name_vi(page) -> None:
    page.set_content(MOCK_PROFILE_HTML)
    assert read_company_name_vi(page) == "Công ty TNHH Ví Dụ"


def test_read_company_name_vi_ignores_hidden_and_other(page) -> None:
    page.set_content(MOCK_PROFILE_HTML)
    # Không được đọc nhầm input hidden hay input khác không có txtName_Vi.
    assert read_company_name_vi(page) != "SHOULD_NOT_READ"


def test_read_value_by_label_whole_document(page) -> None:
    page.set_content(MOCK_PROFILE_HTML)
    assert read_value_by_label(page, ("địa chỉ",)) == "123 Đường ABC, Quận 1"
    assert read_value_by_label(page, ("ngành nghề kinh doanh",)) == "Sản xuất thiết bị"


def test_read_value_by_label_within_section(page) -> None:
    page.set_content(MOCK_PROFILE_HTML)
    # Email trong "Thông tin chung" phải là email công ty, không phải email PIC.
    assert read_value_by_label(page, ("email",), "Thông tin chung") == "info@example.test"
    # Khối người phụ trách C/O.
    assert (
        read_value_by_label(page, ("email người phụ trách c/o",), "Thông tin người phụ trách C/O")
        == "pic@example.test"
    )


def test_read_value_by_label_missing_returns_empty(page) -> None:
    page.set_content(MOCK_PROFILE_HTML)
    assert read_value_by_label(page, ("trường không tồn tại",)) == ""


def test_scrape_grids_contacts(page) -> None:
    page.set_content(MOCK_PROFILE_HTML)
    contacts = scrape_grids(page, mst="0000000000", default_company="Công ty TNHH Ví Dụ")
    assert len(contacts) == 2
    assert contacts[0].role == "Trưởng phòng KH-VT"
    assert contacts[0].name == "Trần Thị B"
    assert contacts[0].phone == "0912000002"
    assert contacts[0].email == "b@example.test"
    # company lấy mặc định từ hồ sơ khi grid không phải "cơ sở sản xuất".
    assert contacts[0].company == "Công ty TNHH Ví Dụ"


def test_scrape_profile_assembles_everything(page) -> None:
    page.set_content(MOCK_PROFILE_HTML)
    profile: CompanyProfile = scrape_profile(page, mst="0000000000")
    assert profile.company_name_vi == "Công ty TNHH Ví Dụ"
    assert profile.address == "123 Đường ABC, Quận 1"
    assert profile.phone == "02812345678"
    assert profile.email == "info@example.test"
    assert profile.co_name == "Nguyễn Văn A"
    assert profile.co_phone == "0909000001"
    assert profile.co_email == "pic@example.test"
    assert profile.business_lines == "Sản xuất thiết bị"
    assert len(profile.contacts) == 2
    assert profile.status == "ok"


# --- grid "Cơ sở sản xuất" (isProduction) lấy company theo từng dòng ---
MOCK_PRODUCTION_GRID_HTML = """
<!doctype html><html lang="vi"><body>
  <div class="x-grid">
    <span class="x-column-header-text">Tên</span>
    <span class="x-column-header-text">Địa chỉ</span>
    <span class="x-column-header-text">Người phụ trách</span>
    <span class="x-column-header-text">Điện thoại</span>
    <span class="x-column-header-text">Email</span>
    <div class="x-grid-data-row">
      <div class="x-grid-cell-inner">Cơ sở SX số 1</div>
      <div class="x-grid-cell-inner">KCN X</div>
      <div class="x-grid-cell-inner">Phạm Văn D</div>
      <div class="x-grid-cell-inner">0912000004</div>
      <div class="x-grid-cell-inner">d@example.test</div>
    </div>
  </div>
</body></html>
"""


def test_scrape_grids_production_facility_uses_row_company(page) -> None:
    page.set_content(MOCK_PRODUCTION_GRID_HTML)
    contacts = scrape_grids(page, mst="0000000000", default_company="Công ty Mẹ")
    assert len(contacts) == 1
    # Vì là lưới cơ sở SX (có Tên + Địa chỉ + Phụ trách + Email) → company lấy từ dòng.
    assert contacts[0].company == "Cơ sở SX số 1"
    assert contacts[0].name == "Phạm Văn D"
    assert contacts[0].email == "d@example.test"
