"""COVCCI GIẢ LẬP — chạy local (127.0.0.1), KHÔNG kết nối Internet, KHÔNG có công
ty/MST thật nào trong này. Dùng để kiểm tra toàn bộ luồng login→cào→Excel của
CKADE mà không đụng tới site thật hay tài khoản của bất kỳ ai (xem docs/02).

Toàn bộ dữ liệu bên dưới là BỊA, đặt tên "Mô Phỏng" cho rõ ràng là dữ liệu test,
mã số thuế dùng dải 00000000xx giống data/mst_input.example.csv.

GEN 8: trang hồ sơ mô phỏng ĐÚNG cấu trúc thật (DNN/ASP.NET + Ext.Net) — field
đơn là <input id="...<suffix>-inputEl">, dữ liệu lưới nằm trong Ext store đọc qua
window.Ext — tái dùng tests/mock_covcci/_builders.py (dùng chung với ma trận biến
thể để không lệch cấu trúc).
"""
from __future__ import annotations

import secrets
import threading
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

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

# Tiền tố module kiểu Ext.Net/DNN trên trang thật (đổi theo tài khoản).
_PFX = "dnn_ctr511_ViewInfomation_ctl48_"

# ---------------------------------------------------------------------------
# Dữ liệu giả lập — KHÔNG phải công ty/MST thật
# ---------------------------------------------------------------------------
FAKE_COMPANIES: dict[str, dict] = {
    "0000000001": {
        "name": "Công ty TNHH Mô Phỏng Một (DỮ LIỆU GIẢ)",
        "address": "12 Đường Giả Lập, Phường Demo, Quận 1, TP.HCM",
        "phone": "02812340001",
        "email": "lienhe@mophongmot.test",
        "co_name": "Nguyễn Văn Mô Phỏng",
        "co_phone": "0909000011",
        "co_email": "pic1@mophongmot.test",
        "business_lines": "Sản xuất đồ gỗ nội thất (dữ liệu giả lập)",
        "contacts_tab1": [
            {"role": "Trưởng phòng XNK", "name": "Trần Thị Mô Phỏng A",
             "phone": "0912000011", "email": "a@mophongmot.test"},
        ],
        "contacts_tab2": [
            {"role": "Kế toán trưởng", "name": "Lê Văn Mô Phỏng B",
             "phone": "0912000012", "email": "b@mophongmot.test"},
        ],
        "production": {"name": "Cơ sở SX Mô Phỏng 1", "address": "KCN Demo",
                       "manager": "Phạm Thị Mô Phỏng C", "phone": "0912000013",
                       "email": "c@mophongmot.test"},
    },
    "0000000002": {
        "name": "Công ty CP Mô Phỏng Hai (DỮ LIỆU GIẢ)",
        "address": "45 Đường Giả Lập 2, Quận 3, TP.HCM",
        "phone": "02812340002",
        "email": "",  # cố ý để trống — kiểm tra field thiếu vẫn chạy ổn
        "co_name": "", "co_phone": "", "co_email": "", "business_lines": "",
        "contacts_tab1": [],  # store tồn tại nhưng 0 dòng dữ liệu
        "contacts_tab2": None,
        "production": None,
    },
    # 0000000003: CỐ Ý không có trong dict này -> mô phỏng đăng nhập thất bại.
    "0000000004": {
        "name": "Công ty TNHH Mô Phỏng Bốn (DỮ LIỆU GIẢ)",
        "address": "78 Đường Giả Lập 3, Quận 7, TP.HCM",
        "phone": "02812340004",
        "email": "lienhe@mophongbon.test",
        "co_name": "Hoàng Văn Mô Phỏng D",
        "co_phone": "0909000044",
        "co_email": "pic4@mophongbon.test",
        "business_lines": "Thương mại xuất nhập khẩu (dữ liệu giả lập)",
        "contacts_tab1": [
            {"role": "Giám đốc", "name": "Hoàng Văn Mô Phỏng D",
             "phone": "0909000044", "email": "pic4@mophongbon.test"},
        ],
        "contacts_tab2": None,
        "production": None,
    },
}

# Danh sách MST để chạy demo — khớp các khoá ở trên + 1 mã không tồn tại (fail).
DEMO_MST_LIST: list[str] = ["0000000001", "0000000002", "0000000003", "0000000004"]

SESSIONS: dict[str, str] = {}  # token -> mst


def _person_row(r: dict) -> dict:
    """Đổi dòng danh bạ (role/name/phone/email) -> bản ghi Ext store (khóa thật)."""
    return {"Position": r["role"], "FullName": r["name"], "Tel": r["phone"], "Email": r["email"]}


def render_home_page() -> str:
    return """<!doctype html><html lang="vi"><body>
<h1>COVCCI (MÔ PHỎNG — không phải site thật)</h1>
<a href="/login">Đăng nhập</a>
</body></html>"""


def render_login_page(fail: bool = False) -> str:
    # Mô phỏng ĐÚNG cấu trúc DNN thật: id dnn_ctr_Login_Login_DNN_*, nút Login là
    # thẻ <a> postback. KHÔNG có CAPTCHA (giống trang thật đã xác nhận).
    fail_html = (
        '<div class="dnnFormMessage dnnFormValidationSummary">Đăng nhập không thành công. '
        'Mã số thuế hoặc mật khẩu không đúng.</div>'
        if fail else ""
    )
    return f"""<!doctype html><html lang="vi"><body id="Body">
{fail_html}
<form method="post" action="/Login?returnurl=%2fho-so-chung-nhan-xuat-xu" id="Form">
  <div class="dnnFormItem">
    <label for="dnn_ctr_Login_Login_DNN_txtUsername">Username:</label>
    <input name="Username" type="text" id="dnn_ctr_Login_Login_DNN_txtUsername" autocomplete="off"/>
  </div>
  <div class="dnnFormItem">
    <label for="dnn_ctr_Login_Login_DNN_txtPassword">Password:</label>
    <input name="Password" type="password" id="dnn_ctr_Login_Login_DNN_txtPassword" autocomplete="off"/>
  </div>
  <a id="dnn_ctr_Login_Login_DNN_cmdLogin" title="Login" class="dnnPrimaryAction"
     href="javascript:document.getElementById('Form').submit()">Login</a>
</form>
</body></html>"""


def render_landing_page() -> str:
    # Trang đáp NGAY SAU login (returnurl) — giống thật: KHÔNG có field hồ sơ,
    # chỉ là landing của hệ thống C/O + link đăng xuất + link vào quản lý hồ sơ.
    return """<!doctype html><html lang="vi"><body>
<nav><a href="/Logoff?returnurl=%2f" class="login">Đăng xuất</a></nav>
<h1>Hệ thống Quản lý hồ sơ C/O (MÔ PHỎNG)</h1>
<p>Đăng nhập thành công. Vào
<a href="/quan-ly-ho-so/mn/co/Type/Info">Quản lý hồ sơ doanh nghiệp</a>.</p>
</body></html>"""


def render_profile_page(mst: str) -> str:
    c = FAKE_COMPANIES[mst]

    singles = (
        field_input(FIELD_COMPANY_NAME_VI, c["name"], _PFX)
        + field_input(FIELD_TAX_CODE, mst, _PFX)
        + field_input(FIELD_ADDRESS, c["address"], _PFX)
        + field_input(FIELD_PHONE, c["phone"], _PFX)
        + field_input(FIELD_EMAIL, c["email"], _PFX)
        # PIC + ngành nghề dùng id trần giống trang thật.
        + field_input(FIELD_CO_NAME, c["co_name"])
        + field_input(FIELD_CO_PHONE, c["co_phone"])
        + field_input(FIELD_CO_EMAIL, c["co_email"])
        + field_input(FIELD_BUSINESS_LINES, c["business_lines"], textarea=True)
    )

    stores: list[dict] = []
    if c["contacts_tab1"] is not None:
        stores.append({
            "storeId": _PFX + "strPerson1", "title": "Lãnh đạo, cán bộ được phép ký hồ sơ",
            "rows": [_person_row(r) for r in c["contacts_tab1"]],
        })
    if c["contacts_tab2"]:
        stores.append({
            "storeId": _PFX + "strPerson2", "title": "Danh sách nhân viên đi làm thủ tục",
            "rows": [_person_row(r) for r in c["contacts_tab2"]],
        })
    if c["production"]:
        p = c["production"]
        stores.append({
            "storeId": _PFX + "strProductionFacility1", "title": "Cơ sở sản xuất",
            "rows": [{"Name": p["name"], "Address": p["address"],
                      "ContactPerson": p["manager"], "Tel": p["phone"], "Email": p["email"]}],
        })

    return f"""<!doctype html><html lang="vi"><body>
<nav><a href="/Logoff?returnurl=%2f" class="login">Đăng xuất</a></nav>
<h1>Hồ sơ doanh nghiệp (MÔ PHỎNG)</h1>
<div id="profile-info">
{singles}
</div>
{ext_store_script(stores)}
</body></html>"""


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: object) -> None:  # im lặng, khỏi rác log
        pass

    def _session_mst(self) -> str | None:
        raw = self.headers.get("Cookie", "")
        jar = cookies.SimpleCookie()
        jar.load(raw)
        if "session" in jar:
            return SESSIONS.get(jar["session"].value)
        return None

    def _send(self, status: int, body: str, set_cookie: str | None = None, location: str | None = None) -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        if set_cookie:
            self.send_header("Set-Cookie", set_cookie)
        if location:
            self.send_header("Location", location)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path.lower()  # chấp nhận cả /Login lẫn /login
        if path == "/":
            self._send(200, render_home_page())
        elif path == "/login":
            self._send(200, render_login_page(fail=False))
        elif path == "/ho-so-chung-nhan-xuat-xu":
            # Trang đáp sau login (returnurl) — cần session, không có field hồ sơ.
            if not self._session_mst():
                self._send(302, "", location="/")
                return
            self._send(200, render_landing_page())
        elif path in ("/profile", "/quan-ly-ho-so/mn/co/type/info"):
            # Trang hồ sơ doanh nghiệp THẬT — nơi có field + Ext store.
            mst = self._session_mst()
            if not mst:
                self._send(302, "", location="/")
                return
            self._send(200, render_profile_page(mst))
        elif path in ("/logout", "/logoff"):
            raw = self.headers.get("Cookie", "")
            jar = cookies.SimpleCookie()
            jar.load(raw)
            if "session" in jar:
                SESSIONS.pop(jar["session"].value, None)
            self._send(302, "", set_cookie="session=; Max-Age=0; Path=/", location="/")
        else:
            self._send(404, "<h1>404</h1>")

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path.lower()  # chấp nhận cả /Login lẫn /login
        if path != "/login":
            self._send(404, "<h1>404</h1>")
            return
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8")
        form = parse_qs(body)
        username = (form.get("Username", [""])[0]).strip()
        password = (form.get("Password", [""])[0]).strip()

        if username == password and username in FAKE_COMPANIES:
            token = secrets.token_hex(16)
            SESSIONS[token] = username
            # Giống thật: login xong đáp về returnurl (landing), KHÔNG phải trang
            # hồ sơ. CKADE phải tự điều hướng tiếp tới trang hồ sơ (open_profile).
            self._send(302, "", set_cookie=f"session={token}; Path=/",
                       location="/ho-so-chung-nhan-xuat-xu")
        else:
            self._send(200, render_login_page(fail=True))


class MockCovciServer:
    """COVCCI giả lập, chạy trên 127.0.0.1 ở 1 thread nền. Dùng as context manager."""

    def __init__(self) -> None:
        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        host, port = self._httpd.server_address[:2]
        return f"http://{host}:{port}"

    def __enter__(self) -> "MockCovciServer":
        self._thread.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=5)
