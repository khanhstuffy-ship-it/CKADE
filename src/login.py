"""Đăng nhập COVCCI: Username = Password = MST (xem docs/01 mục 3).

Tách làm 2 phần để test được phần quan trọng mà không cần site thật:
  - `detect_login_result(page)` — PHÁN ĐOÁN đăng nhập thành/bại từ trạng thái
    trang. Hàm thuần, test được bằng HTML giả.
  - `login(page, mst, settings)` — luồng thao tác thật (goto/điền/bấm). Selector
    đánh dấu CẦN XÁC NHẬN vì suy từ video; phần phán đoán kết quả dùng lại
    detect_login_result.

⚠️ Trước khi chạy thật cần kiểm tra cổng có CAPTCHA không (docs/02 mục J câu 3).
Nếu có CAPTCHA, auto-login bất khả thi → quay lại Phương án A (bán tự động).
"""
from __future__ import annotations

from src.config import Settings
from src.utils import get_logger, random_delay

logger = get_logger(__name__)

# --- Selector/text CẦN XÁC NHẬN trên trang thật ----------------------------
LOGIN_BUTTON_TEXT = "Đăng nhập"  # nút mở form login ở trang chủ
USERNAME_INPUT_SELECTOR = 'input[name="Username" i], input[placeholder*="Username" i], input[id*="Username" i]'
PASSWORD_INPUT_SELECTOR = 'input[type="password"], input[name="Password" i], input[id*="Password" i]'
SUBMIT_BUTTON_SELECTOR = 'button:has-text("Login"), input[type="submit"], button[type="submit"]'
LOGOUT_TEXT = "Đăng xuất"

# Dấu hiệu nhận biết kết quả (CẦN XÁC NHẬN text chính xác của cổng):
LOGIN_FAIL_TEXTS = ("login failed", "đăng nhập thất bại", "sai", "không đúng", "fail")
LOGIN_SUCCESS_MARKERS = ("đăng xuất", "logout", "quản lý hồ sơ", "hồ sơ doanh nghiệp")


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
    text = page.evaluate(_JS_PAGE_TEXT)  # type: ignore[attr-defined]
    for t in LOGIN_FAIL_TEXTS:
        if t in text:
            return LoginResult(False, "login_fail")
    for m in LOGIN_SUCCESS_MARKERS:
        if m in text:
            return LoginResult(True)
    return LoginResult(False, "unknown")


def login(page: "object", mst: str, settings: Settings) -> LoginResult:
    """Đăng nhập với Username=Password=MST rồi phán đoán kết quả.

    Trả về LoginResult(ok=False, reason='login_fail') khi sai MST — trường hợp
    BÌNH THƯỜNG, vòng lặp main sẽ bỏ qua và sang MST kế (đúng ý 'có thể lỗi').
    """
    page.goto(settings.base_url, wait_until="domcontentloaded")  # type: ignore[attr-defined]

    # Mở form login nếu cần (một số trang form đã hiện sẵn).
    try:
        btn = page.get_by_text(LOGIN_BUTTON_TEXT, exact=False)  # type: ignore[attr-defined]
        if btn.count() > 0:
            btn.first.click()
    except Exception:  # noqa: BLE001
        pass  # form có thể đã hiện sẵn

    # Điền Username = Password = MST.
    page.fill(USERNAME_INPUT_SELECTOR, mst)  # type: ignore[attr-defined]
    page.fill(PASSWORD_INPUT_SELECTOR, mst)  # type: ignore[attr-defined]

    # Bấm đăng nhập.
    try:
        page.click(SUBMIT_BUTTON_SELECTOR)  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        page.keyboard.press("Enter")  # type: ignore[attr-defined]

    # Chờ trang phản hồi (điều hướng hoặc hiện thông báo).
    try:
        page.wait_for_load_state("networkidle", timeout=settings.browser_timeout_ms)  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    random_delay(0.5, 1.0)

    result = detect_login_result(page)
    logger.info("MST %s: đăng nhập %s", mst, "OK" if result.ok else f"thất bại ({result.reason})")
    return result


def logout(page: "object") -> None:
    """Đăng xuất để sẵn sàng cho MST kế tiếp."""
    try:
        link = page.get_by_text(LOGOUT_TEXT, exact=False)  # type: ignore[attr-defined]
        if link.count() > 0:
            link.first.click()
            page.wait_for_load_state("domcontentloaded")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        logger.warning("Không tìm thấy nút Đăng xuất — có thể cần xác nhận lại selector.")
