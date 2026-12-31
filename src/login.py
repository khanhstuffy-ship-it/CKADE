"""Đăng nhập COVCCI: Username = Password = MST (xem docs/01 mục 3).

✅ ĐÃ XÁC NHẬN trên trang thật (29-12, từ outerHTML trang /Login):
  - Cổng chạy DotNetNuke (DNN) / ASP.NET WebForms — KHÔNG phải ExtJS.
  - KHÔNG CÓ CAPTCHA ở form đăng nhập → auto-login khả thi.
  - Selector cố định (id DNN), xem hằng số bên dưới.
  - Nút "Login" là thẻ <a> chạy postback (__doPostBack), click vào là được.
  - Đăng nhập thành công: header đổi link sang "Đăng xuất/Logoff" và trang rời
    khỏi /Login (điều hướng về returnurl = hệ thống hồ sơ C/O).

Tách 2 phần để test không cần site thật:
  - `detect_login_result(page)` — phán đoán thành/bại từ text trang (test bằng HTML giả).
  - `login(page, mst, settings)` — luồng thao tác thật.
"""
from __future__ import annotations

import time

from src.config import Settings
from src.utils import get_logger

logger = get_logger(__name__)

# --- Selector ĐÃ XÁC NHẬN trên trang /Login thật (DNN) ----------------------
# Đường dẫn trang đăng nhập; returnurl đưa thẳng vào hệ thống hồ sơ C/O sau khi vào.
LOGIN_PATH = "/Login?returnurl=%2fho-so-chung-nhan-xuat-xu"
USERNAME_INPUT_SELECTOR = "#dnn_ctr_Login_Login_DNN_txtUsername"
PASSWORD_INPUT_SELECTOR = "#dnn_ctr_Login_Login_DNN_txtPassword"
LOGIN_BUTTON_SELECTOR = "#dnn_ctr_Login_Login_DNN_cmdLogin"  # thẻ <a> postback
# Dự phòng nếu id đổi (DNN có thể đổi tiền tố container): bắt theo đuôi id.
USERNAME_INPUT_FALLBACK = 'input[id$="txtUsername"], input[name$="txtUsername"]'
PASSWORD_INPUT_FALLBACK = 'input[type="password"][id$="txtPassword"], input[type="password"]'
LOGIN_BUTTON_FALLBACK = 'a[id$="cmdLogin"], a[title="Login"]'
# Sau đăng nhập, link đăng xuất của DNN có href chứa "Logoff".
LOGOUT_SELECTOR = 'a[href*="Logoff" i], a[href*="Logoff"]'

# Dấu hiệu nhận biết kết quả qua text trang.
LOGIN_FAIL_TEXTS = (
    "login failed", "đăng nhập không thành công", "đăng nhập thất bại",
    "tên đăng nhập hoặc mật khẩu", "không đúng", "sai mật khẩu",
)
LOGIN_SUCCESS_MARKERS = (
    "đăng xuất", "logoff", "vào hệ thống", "quản lý hồ sơ", "hồ sơ doanh nghiệp",
)


class LoginResult:
    def __init__(self, ok: bool, reason: str = ""):
        self.ok = ok
        self.reason = reason

    def __bool__(self) -> bool:
        return self.ok

    def __repr__(self) -> str:  # pragma: no cover
        return f"LoginResult(ok={self.ok}, reason={self.reason!r})"


_JS_PAGE_TEXT = r"""
() => (document.body ? document.body.innerText : "").toLowerCase()
"""


def detect_login_result(page: "object") -> LoginResult:
    """Phán đoán đăng nhập thành/bại từ nội dung trang hiện tại.

    Thứ tự ưu tiên:
      1. Có text báo lỗi đăng nhập -> fail (an toàn: coi như sai MST, bỏ qua).
      2. Có dấu hiệu đã đăng nhập (link Đăng xuất / vào trang hồ sơ) -> ok.
      3. Không rõ -> fail với reason 'unknown' (không mạo hiểm cào khi chưa chắc).
    """
    # Đọc text trang có RETRY: ngay sau postback, trang có thể đang điều hướng
    # (302) khiến evaluate báo "execution context was destroyed". Thử lại vài lần
    # sau khi chờ DOM ổn định.
    text = ""
    for _ in range(3):
        try:
            text = page.evaluate(_JS_PAGE_TEXT)  # type: ignore[attr-defined]
            break
        except Exception:  # noqa: BLE001 - thường do điều hướng giữa chừng
            try:
                page.wait_for_load_state("domcontentloaded")  # type: ignore[attr-defined]
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.3)
    for t in LOGIN_FAIL_TEXTS:
        if t in text:
            return LoginResult(False, "login_fail")
    for m in LOGIN_SUCCESS_MARKERS:
        if m in text:
            return LoginResult(True)
    return LoginResult(False, "unknown")


def _fill_first(page: "object", primary: str, fallback: str, value: str) -> None:
    """Điền vào selector chính; nếu không có thì thử fallback."""
    try:
        if page.locator(primary).count() > 0:  # type: ignore[attr-defined]
            page.fill(primary, value)  # type: ignore[attr-defined]
            return
    except Exception:  # noqa: BLE001
        pass
    page.fill(fallback, value)  # type: ignore[attr-defined]


def _click_first(page: "object", primary: str, fallback: str) -> None:
    try:
        if page.locator(primary).count() > 0:  # type: ignore[attr-defined]
            page.click(primary)  # type: ignore[attr-defined]
            return
    except Exception:  # noqa: BLE001
        pass
    page.click(fallback)  # type: ignore[attr-defined]


def login(page: "object", mst: str, settings: Settings) -> LoginResult:
    """Đăng nhập với Username=Password=MST rồi phán đoán kết quả.

    Trả về LoginResult(ok=False, reason='login_fail') khi sai MST — trường hợp
    BÌNH THƯỜNG, vòng lặp main sẽ bỏ qua và sang MST kế (đúng ý 'có thể lỗi').
    """
    login_url = settings.base_url.rstrip("/") + LOGIN_PATH
    page.goto(login_url, wait_until="domcontentloaded")  # type: ignore[attr-defined]

    # Điền Username = Password = MST (selector DNN đã xác nhận, có fallback).
    _fill_first(page, USERNAME_INPUT_SELECTOR, USERNAME_INPUT_FALLBACK, mst)
    _fill_first(page, PASSWORD_INPUT_SELECTOR, PASSWORD_INPUT_FALLBACK, mst)

    # Bấm nút Login (thẻ <a> postback). Fallback: Enter trong ô mật khẩu.
    try:
        _click_first(page, LOGIN_BUTTON_SELECTOR, LOGIN_BUTTON_FALLBACK)
    except Exception:  # noqa: BLE001
        try:
            page.press(PASSWORD_INPUT_SELECTOR, "Enter")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            page.keyboard.press("Enter")  # type: ignore[attr-defined]

    # Chờ phản hồi bằng TÍN HIỆU CỤ THỂ thay vì networkidle — cổng DNN/Ext.Net
    # hay polling nền khiến networkidle kẹt tới sát timeout.
    try:
        page.wait_for_load_state("domcontentloaded", timeout=settings.browser_timeout_ms)  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    result = detect_login_result(page)
    if result.reason == "unknown":
        # Chưa rõ -> chờ NGẮN cho link Đăng xuất xuất hiện rồi phán đoán lại
        # (tránh đợi vô ích khi đã có kết quả rõ ràng).
        try:
            page.wait_for_selector(LOGOUT_SELECTOR, timeout=min(5000, settings.browser_timeout_ms))  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass
        result = detect_login_result(page)

    # Tín hiệu URL bổ sung: còn ở /Login = chưa vào được; đã rời = coi như vào.
    try:
        url = (page.url or "").lower()  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        url = ""
    if not result.ok and url and "/login" not in url:
        result = LoginResult(True)
    if result.ok and "/login" in url:
        result = LoginResult(False, "login_fail")

    logger.info("MST %s: đăng nhập %s", mst, "OK" if result.ok else f"thất bại ({result.reason})")
    return result


def open_profile(page: "object", settings: Settings) -> bool:
    """Mở trang hồ sơ doanh nghiệp sau khi đã đăng nhập.

    QUAN TRỌNG: ngay sau login, trang đáp (returnurl) là trang landing của hệ
    thống C/O, KHÔNG chứa field hồ sơ. Field thật (txtTaxCode/txtName_Vi/
    txtContactPerson...) nằm ở `settings.profile_path`. Hàm này điều hướng tới đó
    rồi CHỜ Ext.Net render xong field nhận dạng mới cho cào.

    Trả về True nếu thấy field (trang sẵn sàng); False nếu chờ hết giờ — khi đó
    scrape_profile sẽ đọc rỗng và tự đánh dấu scrape_error.
    """
    url = settings.base_url.rstrip("/") + settings.profile_path
    page.goto(url, wait_until="domcontentloaded")  # type: ignore[attr-defined]
    for sel in ('input[id$="txtTaxCode-inputEl"]', 'input[id$="txtName_Vi-inputEl"]'):
        try:
            page.wait_for_selector(sel, timeout=min(8000, settings.browser_timeout_ms))  # type: ignore[attr-defined]
            return True
        except Exception:  # noqa: BLE001
            continue
    logger.warning(
        "Không thấy field hồ sơ sau khi mở %s — có thể sai CKADE_PROFILE_PATH "
        "hoặc trang chưa load kịp.", url,
    )
    return False


def logout(page: "object") -> None:
    """Đăng xuất để sẵn sàng cho MST kế tiếp (link DNN có href chứa 'Logoff')."""
    try:
        link = page.locator(LOGOUT_SELECTOR)  # type: ignore[attr-defined]
        if link.count() > 0:
            link.first.click()
            page.wait_for_load_state("domcontentloaded")  # type: ignore[attr-defined]
            return
    except Exception:  # noqa: BLE001
        pass
    logger.warning("Không tìm thấy link Đăng xuất (Logoff) — bỏ qua, phiên sẽ hết hạn tự nhiên.")
