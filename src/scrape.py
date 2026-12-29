"""Cào dữ liệu hồ sơ doanh nghiệp đã đăng nhập (xem docs/01 mục 3-5, docs/02 mục E-F).

Cách tiếp cận: port lại logic cào từ reference-extension (popup.js > scanPage)
sang Playwright bằng `page.evaluate(...)` — tức là chạy đúng đoạn JS duyệt DOM
NGAY TRONG trang (giống hệt cách extension dùng executeScript), vừa nhanh vừa
giữ nguyên hành vi đã kiểm chứng của extension.

Mỗi hàm trích xuất là MỘT đơn vị độc lập, test riêng được bằng HTML giả mô
phỏng ExtJS (xem tests/test_scrape.py) — "bóc tách từng phần". scrape_profile()
ở cuối chỉ ráp các phần đó lại.

⚠️ Phần CẦN XÁC NHẬN khi có quyền truy cập thật: điều hướng qua các TAB phụ
(ExtJS tab bar) — selector tab suy từ video mờ, đánh dấu rõ bên dưới.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from src.fields import FIELD_COMPANY_NAME_VI_INPUT_ID_CONTAINS
from src.utils import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Kiểu dữ liệu đầu ra
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# PHẦN 1a — đọc tên tiếng Việt (input có id chứa txtName_Vi)
# ---------------------------------------------------------------------------
_JS_READ_INPUT_BY_ID_CONTAINS = r"""
(substr) => {
  const clean = v => String(v||"").replace(/\s+/g," ").trim();
  const el = [...document.querySelectorAll('input')].find(x => (x.id||"").includes(substr));
  return el ? clean(el.value) : "";
}
"""


def read_company_name_vi(page: "object") -> str:
    """Tên tiếng Việt của công ty — ô input[id*='txtName_Vi'] (ổn định nhất)."""
    return page.evaluate(_JS_READ_INPUT_BY_ID_CONTAINS, FIELD_COMPANY_NAME_VI_INPUT_ID_CONTAINS)  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# PHẦN 1b — đọc value của input theo nhãn (label), có thể giới hạn trong 1 section
# Port từ popup.js > inputValueByLabel + sectionByTitle.
# ---------------------------------------------------------------------------
_JS_READ_VALUE_BY_LABEL = r"""
(args) => {
  const {labels, sectionTitle} = args;
  const clean = v => String(v||"").replace(/\s+/g," ").trim();
  const key = v => clean(v).toLowerCase();
  function sectionByTitle(title){
    const wanted = key(title);
    const legends = [...document.querySelectorAll('legend')];
    const legend = legends.find(x => key(x.innerText) === wanted);
    if (legend) return legend.parentElement;
    const any = [...document.querySelectorAll('*')].find(
      x => x.children.length < 3 && key(x.innerText) === wanted);
    return any ? any.parentElement : document;
  }
  function inputValueByLabel(label, root){
    const wanted = key(label).replace(/:$/,'');
    const nodes = [...root.querySelectorAll('*')].filter(
      el => el.children.length < 4
        && !el.closest('.x-grid')            // header/ô cột lưới KHÔNG phải nhãn field
        && key(el.textContent).replace(/:$/,'') === wanted);
    for (const node of nodes){
      if (node.htmlFor){
        const linked = document.getElementById(node.htmlFor);
        if (linked) return clean(linked.value);
      }
      if (node.matches && node.matches('label') && node.querySelector('input'))
        return clean(node.querySelector('input').value);
      let cur = node;
      for (let i=0; i<4 && cur; i++, cur=cur.parentElement){
        const direct = cur.querySelector('input:not([type="hidden"])');
        if (direct) return clean(direct.value);
        const sib = cur.nextElementSibling;
        const next = sib ? sib.querySelector('input:not([type="hidden"])') : null;
        if (next) return clean(next.value);
      }
    }
    return "";
  }
  const root = sectionTitle ? sectionByTitle(sectionTitle) : document;
  for (const lb of labels){
    const v = inputValueByLabel(lb, root);
    if (v) return v;
  }
  return "";
}
"""


def read_value_by_label(
    page: "object", labels: tuple[str, ...], section_title: str | None = None
) -> str:
    """Giá trị input gần nhãn `labels` (thử lần lượt), tuỳ chọn giới hạn trong section."""
    return page.evaluate(  # type: ignore[attr-defined]
        _JS_READ_VALUE_BY_LABEL,
        {"labels": list(labels), "sectionTitle": section_title},
    )


# ---------------------------------------------------------------------------
# PHẦN 1c — cào mọi bảng .x-grid trên tab đang mở
# Port từ popup.js > scanPage (phần vòng lặp .x-grid).
# ---------------------------------------------------------------------------
_JS_SCRAPE_GRIDS = r"""
() => {
  const clean = v => String(v||"").replace(/\s+/g," ").trim();
  const key = v => clean(v).toLowerCase();
  const find = (h,w) => h.findIndex(x => w.some(y => x.includes(y)));
  const out = [];
  for (const grid of document.querySelectorAll('.x-grid')){
    const h = [...grid.querySelectorAll('.x-column-header-text')].map(c => key(c.innerText));
    const role    = find(h, ['chức vụ','phòng','công ty/nghề nghiệp','nghề nghiệp']);
    const name    = find(h, ['họ và tên','họ tên']);
    const gridCo  = find(h, ['tên']);
    const manager = find(h, ['phụ trách']);
    const phone   = find(h, ['điện thoại','số điện thoại']);
    const email   = find(h, ['email','e-mail']);
    if (email < 0 && phone < 0 && name < 0) continue;
    const isProduction = gridCo >= 0 && email >= 0
      && h.some(x => x.includes('địa chỉ')) && h.some(x => x.includes('phụ trách'));
    for (const row of grid.querySelectorAll('.x-grid-data-row')){
      const c = [...row.querySelectorAll('.x-grid-cell-inner')].map(x => clean(x.innerText));
      const item = {
        role:    role < 0 ? '' : (c[role] || ''),
        name:    name >= 0 ? (c[name] || '') : (manager >= 0 ? (c[manager] || '') : ''),
        phone:   phone < 0 ? '' : (c[phone] || ''),
        email:   email < 0 ? '' : (c[email] || ''),
        company: (isProduction && gridCo >= 0) ? (c[gridCo] || '') : ''
      };
      if (item.name || item.phone || item.email) out.push(item);
    }
  }
  return out;
}
"""


def scrape_grids(page: "object", mst: str, default_company: str) -> list[Contact]:
    """Mọi bảng liên hệ/nhân sự/cơ sở SX trên tab đang mở → list[Contact]."""
    raw = page.evaluate(_JS_SCRAPE_GRIDS)  # type: ignore[attr-defined]
    contacts: list[Contact] = []
    for r in raw:
        contacts.append(
            Contact(
                mst=mst,
                company=r.get("company") or default_company,
                role=r.get("role", ""),
                name=r.get("name", ""),
                phone=r.get("phone", ""),
                email=r.get("email", ""),
            )
        )
    return contacts


# ---------------------------------------------------------------------------
# PHẦN 1d — liệt kê & mở các tab phụ (ExtJS tab bar)
# ⚠️ CẦN XÁC NHẬN selector tab trên trang thật.
# ---------------------------------------------------------------------------
_JS_LIST_TABS = r"""
() => {
  const clean = v => String(v||"").replace(/\s+/g," ").trim();
  // ExtJS tab thường là phần tử có class .x-tab với text ở .x-tab-inner.
  const tabs = [...document.querySelectorAll('.x-tab')]
    .map(t => clean(t.innerText))
    .filter(Boolean);
  return [...new Set(tabs)];
}
"""


def list_profile_tabs(page: "object") -> list[str]:
    """Danh sách nhãn tab trên hồ sơ (CẦN XÁC NHẬN selector .x-tab trên trang thật)."""
    try:
        return page.evaluate(_JS_LIST_TABS)  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        return []


def open_tab(page: "object", tab_label: str) -> bool:
    """Bấm vào tab theo nhãn. Trả về True nếu tìm thấy & bấm được.

    CẦN XÁC NHẬN: trên trang thật, sau khi bấm cần chờ lưới của tab render xong
    (ví dụ chờ '.x-grid') — xử lý chờ đặt ở scrape_profile để test được riêng.
    """
    try:
        locator = page.get_by_text(tab_label, exact=True)  # type: ignore[attr-defined]
        if locator.count() == 0:
            return False
        locator.first.click()
        return True
    except Exception:  # noqa: BLE001
        return False


# ---------------------------------------------------------------------------
# PHẦN 2 — RÁP LẠI: cào toàn bộ hồ sơ của một công ty
# ---------------------------------------------------------------------------
def scrape_current_tab(page: "object", mst: str, company: str) -> list[Contact]:
    """Cào mọi grid của tab đang hiển thị (dùng lại cho từng tab khi lặp)."""
    return scrape_grids(page, mst, company)


def scrape_profile(page: "object", mst: str) -> CompanyProfile:
    """Ráp các phần 1a-1d lại thành một CompanyProfile hoàn chỉnh.

    Luồng (docs/02 mục E):
      1. Đọc field "Thông tin chung" (tên, địa chỉ, SĐT, email).
      2. Đọc khối "Thông tin người phụ trách C/O".
      3. Đọc "Ngành nghề kinh doanh".
      4. Cào grid của tab hiện tại, rồi lặp qua các tab phụ còn lại cào thêm.
    """
    from src.fields import (
        CO_SECTION_TITLE,
        FIELD_ADDRESS,
        FIELD_BUSINESS_LINES,
        FIELD_CO_EMAIL,
        FIELD_CO_NAME,
        FIELD_CO_PHONE,
        FIELD_EMAIL,
        FIELD_PHONE,
        FIELD_TAX_CODE,
    )

    company = read_company_name_vi(page)
    profile = CompanyProfile(mst=mst, company_name_vi=company)

    # 1 + 2 + 3: các field đơn
    profile.address = read_value_by_label(page, FIELD_ADDRESS.labels)
    profile.phone = read_value_by_label(page, FIELD_PHONE.labels)
    profile.email = read_value_by_label(page, FIELD_EMAIL.labels, FIELD_EMAIL.section_title)
    tax = read_value_by_label(page, FIELD_TAX_CODE.labels)
    if tax:
        # MST trên trang (nếu đọc được) ưu tiên hơn MST đầu vào — nhưng vẫn giữ
        # mst đầu vào làm khóa để đối chiếu; ở đây chỉ ghi đè nếu trang có.
        profile.mst = tax or mst
    profile.co_name = read_value_by_label(page, FIELD_CO_NAME.labels, CO_SECTION_TITLE)
    profile.co_phone = read_value_by_label(page, FIELD_CO_PHONE.labels, CO_SECTION_TITLE)
    profile.co_email = read_value_by_label(page, FIELD_CO_EMAIL.labels, CO_SECTION_TITLE)
    profile.business_lines = read_value_by_label(page, FIELD_BUSINESS_LINES.labels)

    # 4: grid tab hiện tại
    seen: set[tuple[str, str, str, str]] = set()
    collected: list[Contact] = []

    def add(contacts: list[Contact]) -> None:
        for c in contacts:
            k = (c.company, c.name, c.phone, c.email)
            if k in seen:
                continue
            seen.add(k)
            collected.append(c)

    add(scrape_current_tab(page, mst, company))

    # Lặp qua các tab phụ còn lại (nếu có). Bọc an toàn: lỗi 1 tab không làm
    # hỏng cả hồ sơ.
    for tab in list_profile_tabs(page):
        try:
            if open_tab(page, tab):
                # CẦN XÁC NHẬN: trên trang thật nên chờ lưới render, ví dụ:
                # page.wait_for_selector('.x-grid', timeout=5000)
                add(scrape_current_tab(page, mst, company))
        except Exception:  # noqa: BLE001
            logger.warning("Bỏ qua tab '%s' của MST %s do lỗi khi mở/cào.", tab, mst)

    profile.contacts = collected
    return profile
