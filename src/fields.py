"""Bản đồ field → selector trên hồ sơ doanh nghiệp COVCCI.

GEN 8 — selector ĐÃ XÁC NHẬN trên trang thật (người dùng tự đăng nhập tài khoản
của mình rồi dán HTML trang /quan-ly-ho-so/mn/co/Type/Info). Cổng chạy
DNN/ASP.NET WebForms + Ext.Net (ExtJS 4.x). Vì vậy:

  * FIELD ĐƠN: đọc value của <input>/<textarea> theo HẬU TỐ id
    "<Suffix>-inputEl". Ext.Net render mỗi field thành thẻ có id dạng
    `dnn_ctr511_ViewInfomation_ctl48_txtTaxCode-inputEl` — phần đầu (module id
    511, ctl48) ĐỔI theo tài khoản, nên KHỚP THEO HẬU TỐ, không hardcode id đầy
    đủ. Khớp trọn "<Suffix>-inputEl" nên không nhầm txtTaxCode với
    txtTaxCodeUnit/txtTaxCodeOn (các hậu tố khác nhau).

  * LƯỚI (danh bạ nhân sự): dữ liệu nằm trong Ext store `proxy:{data:[...]}`,
    đọc qua runtime Ext (ComponentQuery/StoreManager) — xem src/scrape.py. Ở đây
    chỉ khai báo HẬU TỐ storeId để nhận diện lưới nào là danh bạ, và các KHÓA
    field trong mỗi bản ghi.

File này chỉ chứa SELECTOR/KHÓA (id/class/tên field), KHÔNG chứa giá trị thật.
Đây là nơi DUY NHẤT cần sửa nếu giao diện COVCCI đổi.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# FIELD ĐƠN — hậu tố id (bộ đọc dùng selector input[id$="<suffix>-inputEl"])
# ---------------------------------------------------------------------------

# Thông tin chung
FIELD_COMPANY_CODE = "txtCode"          # Mã doanh nghiệp
FIELD_TAX_CODE = "txtTaxCode"           # Mã số thuế
FIELD_COMPANY_NAME_VI = "txtName_Vi"    # Tên tiếng Việt (dùng _Vi để không đụng txtName của cửa sổ chữ ký)
FIELD_COMPANY_NAME_US = "txtName_Us"    # Tên tiếng Anh
FIELD_PROVINCE = "txtProvince"          # Tỉnh/TP
FIELD_DISTRICT = "txtDistrict"          # Quận/Huyện
FIELD_ADDRESS = "txtAddress"            # Địa chỉ
FIELD_PHONE = "txtTel"                  # Điện thoại công ty
FIELD_EMAIL = "txtEmail"                # Email công ty
FIELD_FAX = "txtFax"
FIELD_WEBSITE = "txtWebsite"
FIELD_STATUS = "txtIsEnabled"           # Trạng thái hoạt động
FIELD_BUSINESS_LINES = "txtDescription"  # Ngành nghề kinh doanh (textarea)

# Người phụ trách C/O (PIC) — QUAN TRỌNG NHẤT, id trần (không tiền tố module)
FIELD_CO_NAME = "txtContactPerson"      # Tên người phụ trách C/O
FIELD_CO_PHONE = "txtContactPhone"      # ĐT người phụ trách C/O
FIELD_CO_EMAIL = "txtContactEmail"      # Email người phụ trách C/O

# Đại diện pháp luật (id gốc trên trang viết sai chính tả "txtLegalPeson")
FIELD_LEGAL_NAME = "txtLegalPeson"
FIELD_LEGAL_POSITION = "txtLegalPosition"
FIELD_LEGAL_IDCARD = "txtLegalIdentityCard"

# Mọi field đơn muốn thử đọc (dự phòng/mở rộng). scrape_profile chỉ đổ một tập
# con vào CompanyProfile, nhưng giữ danh sách đầy đủ ở đây cho tiện mở rộng.
ALL_SINGLE_FIELDS: tuple[str, ...] = (
    FIELD_COMPANY_CODE, FIELD_TAX_CODE, FIELD_COMPANY_NAME_VI, FIELD_COMPANY_NAME_US,
    FIELD_PROVINCE, FIELD_DISTRICT, FIELD_ADDRESS, FIELD_PHONE, FIELD_EMAIL,
    FIELD_FAX, FIELD_WEBSITE, FIELD_STATUS, FIELD_BUSINESS_LINES,
    FIELD_CO_NAME, FIELD_CO_PHONE, FIELD_CO_EMAIL,
    FIELD_LEGAL_NAME, FIELD_LEGAL_POSITION, FIELD_LEGAL_IDCARD,
)

# ---------------------------------------------------------------------------
# LƯỚI (Ext store) — nhận diện danh bạ nhân sự theo HẬU TỐ storeId
# ---------------------------------------------------------------------------
# Trên trang thật: grvPerson1/strPerson1 = Lãnh đạo ký hồ sơ;
# grvPerson2/strPerson2 = NV đi làm thủ tục C/O (thực chiến);
# grvPerson3/strPerson3 = NV uỷ quyền; strBranch = chi nhánh;
# strProductionFacility1/2 = cơ sở sản xuất.
CONTACT_STORE_SUFFIXES: tuple[str, ...] = (
    "strPerson1", "strPerson2", "strPerson3",
    "strProductionFacility1", "strProductionFacility2",
    "strBranch",
)

# Trong các store danh bạ, đây là store CƠ SỞ SX / CHI NHÁNH (gốc = "Cơ sở SX");
# còn lại (strPerson*) là store NGƯỜI (gốc = "Lưới danh bạ"). Dùng để gán Contact.source.
FACILITY_STORE_SUFFIXES: tuple[str, ...] = (
    "strProductionFacility1", "strProductionFacility2", "strBranch",
)

# Khóa field trong mỗi bản ghi store "người" (thử lần lượt, không phân biệt hoa/thường).
# LƯU Ý phủ khóa: đây là nơi DUY NHẤT để khai báo các tên cột đồng nghĩa. Nếu trên
# trang thật một lưới đặt sđt/email dưới tên cột KHÁC các khóa dưới đây thì liên hệ
# sẽ bị đọc RỖNG (triệu chứng "liên hệ thiếu sđt/email"). scrape._record_to_contact
# ghi log DANH SÁCH KHÓA (không ghi giá trị) khi gặp liên hệ thiếu cả sđt lẫn email,
# để bổ sung đúng tên cột thật vào đây khi cần.
# (KHÔNG thêm "Name" vào đây: "Name" là tên CƠ SỞ trong store cơ sở SX, xem
# FACILITY_KEY_COMPANY — thêm vào sẽ lấy nhầm tên cơ sở làm tên người.)
PERSON_KEY_NAME: tuple[str, ...] = ("FullName", "PersonName")
PERSON_KEY_ROLE: tuple[str, ...] = ("Position", "Title", "Role", "Department")
PERSON_KEY_PHONE: tuple[str, ...] = (
    "Tel", "Phone", "Mobile", "PhoneNumber",
    "Telephone", "MobilePhone", "CellPhone", "PhoneNo", "ContactPhone", "ContactTel",
)
PERSON_KEY_EMAIL: tuple[str, ...] = ("Email", "Mail", "EmailAddress", "ContactEmail")

# Bản ghi "cơ sở sản xuất"/chi nhánh: tên cơ sở + người phụ trách riêng.
FACILITY_KEY_COMPANY: tuple[str, ...] = ("Name", "CompanyName", "FactoryName", "FacilityName")
FACILITY_KEY_CONTACT: tuple[str, ...] = ("ContactPerson", "Manager", "Representative")

# Nhãn tab (trái→phải) trên hồ sơ thật — chỉ để tham khảo/điều hướng nếu cần.
# KHÔNG cần mở tab để cào lưới vì dữ liệu đã nằm sẵn trong Ext store.
PROFILE_TAB_LABELS: tuple[str, ...] = (
    "Thông tin chung",
    "Các CN, VP đại diện",
    "LĐ ký xác nhận nhận C/O",
    "NV làm thủ tục cấp C/O",
    "NV Cty ủy quyền làm thủ tục cấp C/O",
    "Cơ sở SX",
    "Cơ sở SX DN mua",
)
