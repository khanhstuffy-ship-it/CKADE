"""Đăng nhập COVCCI: Username = MST, Password = MST (xem docs/01 mục 3).

⚠️ GEN 0/1 — stub: luồng và selector nút "Đăng nhập" / ô Username / Password
suy ra từ ảnh chụp màn hình video (docs/01). CHƯA xác nhận trên trang thật vì
chưa có quyền đăng nhập thử. Trước khi chạy thật, cần:
  1. Xác nhận lại các selector LOGIN_* bên dưới bằng một lần đăng nhập thử thủ công.
  2. Kiểm tra cổng có CAPTCHA hay không (docs/02 mục J, câu hỏi 3) — nếu có,
     auto-login có thể bất khả thi và cần quay lại Phương án A (bán tự động).
"""
from __future__ import annotations

from src.config import Settings
from src.utils import get_logger, retry

logger = get_logger(__name__)

# Selector CẦN XÁC NHẬN khi có quyền truy cập thật:
LOGIN_BUTTON_TEXT = "Đăng nhập"  # nút mở form login trên trang chủ VCCI
USERNAME_INPUT_SELECTOR = 'input[name="Username" i], input[placeholder*="Username" i]'
PASSWORD_INPUT_SELECTOR = 'input[name="Password" i], input[type="password"]'
SUBMIT_BUTTON_TEXT = "Login"
LOGIN_FAIL_INDICATOR_TEXT = "fail"  # thông báo lỗi khi login sai, cần xác nhận text chính xác tiếng Việt
LOGOUT_LINK_TEXT = "Đăng xuất"


class LoginResult:
    def __init__(self, ok: bool, reason: str = ""):
        self.ok = ok
        self.reason = reason

    def __bool__(self) -> bool:
        return self.ok


@retry(max_retries=1)
def login(page: "object", mst: str, settings: Settings) -> LoginResult:  # noqa: ARG001
    """Đăng nhập với Username=Password=MST.

    `page` là đối tượng Playwright Page (gõ kiểu lỏng ở đây để file này import
    được mà không bắt buộc cài playwright — hữu ích khi chạy test/lint).

    Trả về LoginResult(ok=False, reason="login_fail") khi sai MST — đây là
    trường hợp BÌNH THƯỜNG (không phải lỗi hệ thống), vòng lặp ở main.py sẽ
    bỏ qua và sang MST kế tiếp, không retry/crash.
    """
    raise NotImplementedError(
        "GEN 0/1 stub — cần triển khai thật với Playwright:\n"
        "  1. page.goto(settings.base_url)\n"
        "  2. Bấm nút có text LOGIN_BUTTON_TEXT để mở form\n"
        "  3. Điền USERNAME_INPUT_SELECTOR = mst, PASSWORD_INPUT_SELECTOR = mst\n"
        "  4. Bấm submit, chờ điều hướng hoặc thông báo lỗi\n"
        "  5. Nếu thấy LOGIN_FAIL_INDICATOR_TEXT -> return LoginResult(False, 'login_fail')\n"
        "  6. Nếu vào được trang quản lý hồ sơ -> return LoginResult(True)\n"
        "Xem docs/02 mục C trước khi chạy thật (cần quyền + xác nhận không có CAPTCHA)."
    )


def logout(page: "object") -> None:  # noqa: ARG001
    raise NotImplementedError(
        "GEN 0/1 stub — bấm link/nút có text LOGOUT_LINK_TEXT, chờ quay lại màn hình login."
    )
