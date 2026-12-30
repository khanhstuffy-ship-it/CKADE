"""COVCCI GIẢ LẬP — chạy local (127.0.0.1), KHÔNG kết nối Internet, KHÔNG có công
ty/MST thật nào trong này. Dùng để kiểm tra toàn bộ luồng login→cào→Excel của
CKADE mà không đụng tới site thật hay tài khoản của bất kỳ ai (xem docs/02).

Toàn bộ dữ liệu bên dưới là BỊA, đặt tên "Mô Phỏng" cho rõ ràng là dữ liệu test,
mã số thuế dùng dải 00000000xx giống data/mst_input.example.csv.

Cấu trúc HTML mô phỏng đúng pattern ExtJS đã được xác nhận bằng test thật
(tests/test_scrape.py::MOCK_PROFILE_HTML) — tái dùng y hệt class/selector đó.
"""
from __future__ import annotations

import html
import secrets
import threading
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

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
        "contacts_tab1": [],  # grid có header nhưng 0 dòng dữ liệu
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


def _esc(v: object) -> str:
    return html.escape(str(v or ""))


def _field(label: str, value: str) -> str:
    return f"<div><label>{_esc(label)}</label><input value=\"{_esc(value)}\"/></div>"


def _grid(headers: list[str], rows: list[list[str]]) -> str:
    head = "".join(f'<span class="x-column-header-text">{_esc(h)}</span>' for h in headers)
    body = ""
    for row in rows:
        cells = "".join(f'<div class="x-grid-cell-inner">{_esc(c)}</div>' for c in row)
        body += f'<div class="x-grid-data-row">{cells}</div>'
    return f'<div class="x-grid">{head}{body}</div>'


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


def render_profile_page(mst: str) -> str:
    c = FAKE_COMPANIES[mst]
    has_tab2 = bool(c["contacts_tab2"] is not None or c["production"] is not None)

    grid1 = _grid(
        ["Chức vụ", "Họ và tên", "Điện thoại", "Email"],
        [[r["role"], r["name"], r["phone"], r["email"]] for r in c["contacts_tab1"]],
    )
    panel_ds = ""
    if has_tab2:
        grid2 = ""
        if c["contacts_tab2"]:
            grid2 = _grid(
                ["Chức vụ", "Họ và tên", "Điện thoại", "Email"],
                [[r["role"], r["name"], r["phone"], r["email"]] for r in c["contacts_tab2"]],
            )
        grid_prod = ""
        if c["production"]:
            p = c["production"]
            grid_prod = _grid(
                ["Tên", "Địa chỉ", "Người phụ trách", "Điện thoại", "Email"],
                [[p["name"], p["address"], p["manager"], p["phone"], p["email"]]],
            )
        panel_ds = f'<div id="panel-ds" style="display:none">{grid2}{grid_prod}</div>'

    tabs = '<div class="x-tab" onclick="showPanel(\'tc\')">Thông tin chung</div>'
    if has_tab2:
        tabs += '<div class="x-tab" onclick="showPanel(\'ds\')">Danh sách liên hệ</div>'

    return f"""<!doctype html><html lang="vi"><body>
<nav><a href="/Logoff?returnurl=%2f" class="login">Đăng xuất</a></nav>
<h1>Hồ sơ doanh nghiệp (MÔ PHỎNG)</h1>
<div class="x-tab-bar">{tabs}</div>
<div id="panel-tc" style="display:block">
  <input id="form_txtName_Vi_{_esc(mst)}" value="{_esc(c['name'])}"/>
  <fieldset>
    <legend>Thông tin chung</legend>
    {_field("Mã số thuế", mst)}
    {_field("Địa chỉ", c["address"])}
    {_field("Điện thoại", c["phone"])}
    {_field("Email", c["email"])}
  </fieldset>
  <fieldset>
    <legend>Thông tin người phụ trách C/O</legend>
    {_field("Tên người phụ trách C/O", c["co_name"])}
    {_field("ĐT người phụ trách C/O", c["co_phone"])}
    {_field("Email người phụ trách C/O", c["co_email"])}
  </fieldset>
  {_field("Ngành nghề kinh doanh", c["business_lines"])}
  {grid1}
</div>
{panel_ds}
<script>
function showPanel(id){{
  document.getElementById('panel-tc').style.display = (id==='tc') ? 'block':'none';
  var ds = document.getElementById('panel-ds');
  if (ds) ds.style.display = (id==='ds') ? 'block':'none';
}}
</script>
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
        elif path == "/profile":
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
            self._send(302, "", set_cookie=f"session={token}; Path=/", location="/profile")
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
