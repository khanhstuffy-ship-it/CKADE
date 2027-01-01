"""Cào dữ liệu hồ sơ doanh nghiệp đã đăng nhập (xem docs/01 mục 3-5, docs/02 mục E-F).

GEN 8 — bám cấu trúc THẬT (DNN/ASP.NET + Ext.Net), xem src/fields.py:

  1. FIELD ĐƠN (thông tin công ty + PIC + đại diện pháp luật): đọc trực tiếp
     value của <input>/<textarea> theo hậu tố id "<Suffix>-inputEl". Không phụ
     thuộc runtime Ext, nên đây là phần CHẮC CHẮN nhất — và cũng là ~90% giá trị
     (đặc biệt là PIC: người phụ trách C/O).

  2. LƯỚI danh bạ (lãnh đạo ký hồ sơ, NV làm thủ tục C/O, cơ sở SX...): dữ liệu
     nằm trong Ext store `proxy:{data:[...]}`, KHÔNG ở DOM khi tab chưa mở. Đọc
     qua runtime Ext (ComponentQuery + StoreManager) trong một lần page.evaluate
     → lấy được MỌI lưới mà không cần bấm qua từng tab. Nếu trang không có Ext
     (hiếm), trả về rỗng thay vì đoán sai.

Mỗi hàm trích xuất là một đơn vị độc lập, test riêng được bằng HTML giả mô phỏng
đúng cấu trúc trên (xem tests/mock_covcci/_builders.py, tests/test_scrape.py).
scrape_profile() ở cuối chỉ ráp các phần lại.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from src import fields
from src.utils import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Kiểu dữ liệu đầu ra
# ---------------------------------------------------------------------------
# Nhãn NGUỒN của một liên hệ (gốc lưới). Dùng cho cột "Nguồn" ở DanhBa_PIC.
SOURCE_PIC = "C/O chính"        # người phụ trách C/O chính (field đơn txtContactPerson...)
SOURCE_GRID = "Lưới danh bạ"    # store người: lãnh đạo ký / NV thủ tục / NV uỷ quyền
SOURCE_FACILITY = "Cơ sở SX"    # store cơ sở sản xuất / chi nhánh


@dataclass
class Contact:
    """Một dòng trong sheet 'DanhBa_PIC' (xem docs/02 mục H)."""

    mst: str
    company: str = ""
    role: str = ""
    name: str = ""
    phone: str = ""
    email: str = ""
    # Gốc của liên hệ: SOURCE_PIC | SOURCE_GRID | SOURCE_FACILITY. Mặc định ""
    # để KHÔNG phá contract cũ (bản ghi ResultStore/JSON không có khóa này vẫn dựng được).
    source: str = ""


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
    # Cảnh báo self-check (0 token): thiếu field / 0 PIC / login_fail... Người tự
    # đọc khỏi cần AI soi. Mặc định "" -> không phá contract cũ.
    warnings: str = ""
    contacts: list[Contact] = field(default_factory=list)


# ---------------------------------------------------------------------------
# PHẦN 1 — đọc field đơn theo hậu tố id ("<suffix>-inputEl")
# ---------------------------------------------------------------------------
_JS_READ_FIELD_BY_ID_SUFFIX = r"""
(suffix) => {
  const clean = v => String(v==null ? "" : v).replace(/\s+/g," ").trim();
  // Ext.Net render field thành <input|textarea id="...<suffix>-inputEl">.
  let el = document.querySelector(
    `input[id$="${suffix}-inputEl"], textarea[id$="${suffix}-inputEl"]`);
  // Dự phòng: vài field id trần (không hậu tố -inputEl).
  if (!el) el = document.querySelector(`input[id$="${suffix}"], textarea[id$="${suffix}"]`);
  if (!el) return "";
  // textarea & input đều có .value trong DOM; fallback sang textContent.
  return clean(el.value != null && el.value !== "" ? el.value : el.textContent);
}
"""


def read_field(page: "object", suffix: str) -> str:
    """Giá trị của field đơn có id kết thúc bằng `<suffix>-inputEl` (rỗng nếu không có)."""
    return page.evaluate(_JS_READ_FIELD_BY_ID_SUFFIX, suffix)  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# PHẦN 2 — đọc dữ liệu mọi lưới danh bạ qua Ext store
# ---------------------------------------------------------------------------
# Trả về list[{storeId, title, rows:[{...}]}], hoặc null nếu trang không có Ext.
_JS_SCRAPE_STORES = r"""
() => {
  if (!window.Ext) return null;              // không có runtime Ext -> báo hiệu
  const clean = v => String(v==null ? "" : v).replace(/\s+/g," ").trim();
  const out = [];
  const seen = new Set();
  const push = (storeId, title, store) => {
    if (!store) return;
    const sid = storeId || "";
    if (sid && seen.has(sid)) return;
    if (sid) seen.add(sid);
    const rows = [];
    try { store.each(r => rows.push((r && r.data) ? r.data : r)); } catch (e) {}
    out.push({ storeId: sid, title: clean(title), rows });
  };
  // 2a) Qua các grid đã dựng (kể cả tab chưa render, vì component vẫn tồn tại).
  try {
    const q = (Ext.ComponentQuery && Ext.ComponentQuery.query)
      ? (Ext.ComponentQuery.query('grid') || []) : [];
    for (const g of q) {
      let title = "";
      try {
        const fs = g.up && g.up('fieldset');
        if (fs) title = fs.title || (fs.getTitle && fs.getTitle()) || "";
      } catch (e) {}
      const st = g.getStore ? g.getStore() : null;
      push(st ? (st.storeId || "") : "", title, st);
    }
  } catch (e) {}
  // 2b) Qua StoreManager: mọi store đã đăng ký (an toàn kép).
  try {
    const sm = Ext.data && Ext.data.StoreManager;
    let items = [];
    if (sm) {
      if (sm.items) items = sm.items;
      else if (sm.getRange) items = sm.getRange() || [];
      else if (sm.each) sm.each(s => items.push(s));
    }
    for (const st of items) push(st ? (st.storeId || "") : "", "", st);
  } catch (e) {}
  return out;
}
"""


def _pick(record: dict, keys: tuple[str, ...]) -> str:
    """Lấy giá trị đầu tiên khác rỗng theo danh sách khóa (không phân biệt hoa/thường).

    QUAN TRỌNG: bỏ qua giá trị RỖNG hoặc CHỈ-KHOẢNG-TRẮNG để còn thử khóa dự phòng
    kế tiếp. (Bug cũ: khóa đầu chứa "   " được coi là "có giá trị" nên short-circuit,
    rồi strip ra "" -> che mất khóa sau có dữ liệu thật, vd Tel="  " che Mobile.)
    """
    low = {str(k).lower(): v for k, v in record.items()}
    for k in keys:
        v = low.get(k.lower())
        if v is None:
            continue
        s = str(v).replace("\xa0", " ").strip()
        if s:
            return s
    return ""


def _record_to_contact(record: dict, mst: str, default_company: str, source: str = "") -> Contact:
    """Đổi một bản ghi store thành Contact.

    - Store "người": có FullName -> name=FullName, company=công ty hồ sơ.
    - Store "cơ sở SX"/chi nhánh: không có FullName -> name=người phụ trách,
      company=tên cơ sở (lấy theo từng dòng).
    `source` = gốc lưới (SOURCE_GRID | SOURCE_FACILITY), gán vào Contact.source.
    """
    name = _pick(record, fields.PERSON_KEY_NAME)
    company = default_company
    if not name:
        name = _pick(record, fields.FACILITY_KEY_CONTACT)
        comp = _pick(record, fields.FACILITY_KEY_COMPANY)
        if comp:
            company = comp
    return Contact(
        mst=mst,
        company=company,
        role=_pick(record, fields.PERSON_KEY_ROLE),
        name=name,
        phone=_pick(record, fields.PERSON_KEY_PHONE),
        email=_pick(record, fields.PERSON_KEY_EMAIL),
        source=source,
    )


def _is_contact_store(store: dict) -> bool:
    """Store này có phải danh bạ nhân sự/cơ sở không (bỏ qua store dropdown tỉnh/giới tính...)."""
    sid = str(store.get("storeId", ""))
    if any(sid.endswith(suf) for suf in fields.CONTACT_STORE_SUFFIXES):
        return True
    # storeId lạ: chỉ nhận khi rõ ràng chứa người (có khóa FullName).
    for rec in store.get("rows", []) or []:
        if any(str(k).lower() == "fullname" for k in rec.keys()):
            return True
    return False


def scrape_grids(page: "object", mst: str, default_company: str) -> list[Contact]:
    """Mọi lưới danh bạ (đọc qua Ext store) → list[Contact]."""
    stores = page.evaluate(_JS_SCRAPE_STORES)  # type: ignore[attr-defined]
    if not stores:
        if stores is None:
            logger.info("MST %s: trang không có runtime Ext — bỏ qua phần lưới danh bạ.", mst)
        return []
    contacts: list[Contact] = []
    for store in stores:
        if not _is_contact_store(store):
            continue
        sid = str(store.get("storeId", ""))
        # Gốc lưới: cơ sở SX/chi nhánh -> SOURCE_FACILITY; còn lại -> SOURCE_GRID.
        source = SOURCE_FACILITY if any(
            sid.endswith(suf) for suf in fields.FACILITY_STORE_SUFFIXES
        ) else SOURCE_GRID
        for rec in store.get("rows", []) or []:
            if not isinstance(rec, dict):
                continue
            c = _record_to_contact(rec, mst, default_company, source)
            if c.name or c.phone or c.email:
                # CHẨN ĐOÁN (quyết định "site trống" vs "scrape bỏ sót"): liên hệ
                # có TÊN nhưng thiếu CẢ sđt lẫn email. Ghi DANH SÁCH KHÓA của bản
                # ghi (KHÔNG ghi giá trị -> không lộ PII) kèm storeId. Nếu log cho
                # thấy có cột dạng phone/mail mà ta CHƯA map -> do scrape (bổ sung
                # khóa vào src/fields.py); nếu bản ghi vốn không có cột phone/email
                # -> dữ liệu trên site để trống thật.
                if c.name and not c.phone and not c.email:
                    logger.info(
                        "MST %s: 1 liên hệ thiếu sđt & email; store=%s khóa bản ghi=%s",
                        mst, sid, sorted(str(k) for k in rec.keys()),
                    )
                contacts.append(c)
    return contacts


def merge_contacts(contacts: list[Contact]) -> list[Contact]:
    """Gộp các liên hệ CÙNG (công ty, tên) xuất hiện ở nhiều lưới.

    Trên trang thật một người có thể nằm ở nhiều lưới (vd lãnh đạo ký hồ sơ kiêm
    NV đi làm thủ tục C/O), mà mỗi lưới để LỘ tập cột khác nhau — lưới này có cột
    Email, lưới kia không. Nếu chỉ khử trùng theo tuple đầy đủ (company,name,phone,
    email) thì sinh ra DÒNG PARTIAL trùng tên thiếu sđt/email (đúng triệu chứng
    4/27 liên hệ thiếu). Hàm này thay bằng gộp theo (công ty, tên): điền các ô còn
    trống từ bản ghi khác, giữ thứ tự xuất hiện đầu tiên.

    Liên hệ KHÔNG có tên (vd dòng cơ sở SX chỉ có tên cơ sở) được giữ nguyên và
    khử trùng theo tuple đầy đủ như cũ (không gộp nhầm nhiều cơ sở với nhau).
    """
    out: list[Contact] = []
    by_name: dict[tuple[str, str], Contact] = {}
    seen_exact: set[tuple[str, str, str, str]] = set()
    for c in contacts:
        if c.name:
            key = (c.company, c.name)
            existing = by_name.get(key)
            if existing is not None:
                existing.role = existing.role or c.role
                existing.phone = existing.phone or c.phone
                existing.email = existing.email or c.email
                existing.source = existing.source or c.source
                continue
            by_name[key] = c
            out.append(c)
        else:
            k = (c.company, c.name, c.phone, c.email)
            if k in seen_exact:
                continue
            seen_exact.add(k)
            out.append(c)
    return out


# ---------------------------------------------------------------------------
# PHẦN 3 — RÁP LẠI: cào toàn bộ hồ sơ của một công ty
# ---------------------------------------------------------------------------
def scrape_profile(page: "object", mst: str) -> CompanyProfile:
    """Ráp field đơn + danh bạ lưới thành một CompanyProfile hoàn chỉnh.

    Luồng (docs/02 mục E):
      1. Đọc field "Thông tin chung" (tên, địa chỉ, SĐT, email công ty) theo id.
      2. Đọc khối "Người phụ trách C/O" (PIC) theo id — phần giá trị nhất.
      3. Đọc "Ngành nghề kinh doanh".
      4. Đọc mọi lưới danh bạ qua Ext store (không cần bấm tab), khử trùng lặp.
    """
    company = read_field(page, fields.FIELD_COMPANY_NAME_VI)
    profile = CompanyProfile(mst=mst, company_name_vi=company)

    # 1 + 3: field công ty
    profile.address = read_field(page, fields.FIELD_ADDRESS)
    profile.phone = read_field(page, fields.FIELD_PHONE)
    profile.email = read_field(page, fields.FIELD_EMAIL)
    profile.business_lines = read_field(page, fields.FIELD_BUSINESS_LINES)

    # MST trên trang (nếu đọc được) ưu tiên hơn MST đầu vào.
    tax = read_field(page, fields.FIELD_TAX_CODE)
    if tax:
        profile.mst = tax

    # 2: người phụ trách C/O (PIC)
    profile.co_name = read_field(page, fields.FIELD_CO_NAME)
    profile.co_phone = read_field(page, fields.FIELD_CO_PHONE)
    profile.co_email = read_field(page, fields.FIELD_CO_EMAIL)

    # 4: danh bạ lưới, GỘP theo (company, name) để không sinh dòng partial trùng
    # tên thiếu sđt/email (xem merge_contacts).
    try:
        raw_contacts = scrape_grids(page, mst, company)
    except Exception:  # noqa: BLE001
        logger.warning("MST %s: lỗi khi đọc lưới danh bạ — vẫn giữ phần field đơn.", mst)
        raw_contacts = []

    # PIC CHÍNH (người phụ trách C/O, field đơn) cũng là một liên hệ của DanhBa_PIC,
    # gốc = SOURCE_PIC. Đặt ĐẦU danh sách để merge_contacts coi là bản canonical:
    # nếu cùng người này còn xuất hiện trong lưới, nguồn "C/O chính" được giữ và các
    # ô trống được điền thêm từ lưới.
    pic_first: list[Contact] = []
    if profile.co_name or profile.co_phone or profile.co_email:
        pic_first.append(Contact(
            mst=profile.mst, company=company, role="Người phụ trách C/O",
            name=profile.co_name, phone=profile.co_phone, email=profile.co_email,
            source=SOURCE_PIC,
        ))

    profile.contacts = merge_contacts(pic_first + raw_contacts)

    # Sanity: không đọc được cả TÊN lẫn MST trên trang => gần như chắc chưa ở
    # đúng trang hồ sơ (hoặc Ext.Net chưa render). Đánh dấu để thấy rõ, đừng ghi
    # một dòng rỗng mà tưởng là "ok".
    if not profile.company_name_vi and not tax:
        profile.status = "scrape_error"
        logger.warning("MST %s: không đọc được tên lẫn MST — đánh dấu scrape_error.", mst)

    return profile
