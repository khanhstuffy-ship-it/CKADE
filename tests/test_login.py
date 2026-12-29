"""Test phần phán đoán kết quả đăng nhập trên HTML giả (không cần site thật)."""
from __future__ import annotations

from src.login import detect_login_result

PAGE_FAIL = """
<!doctype html><html><body>
  <div class="alert">Đăng nhập thất bại. Vui lòng kiểm tra lại.</div>
  <form><input name="Username"><input type="password" name="Password"></form>
</body></html>
"""

PAGE_SUCCESS = """
<!doctype html><html><body>
  <nav><a href="/logout">Đăng xuất</a></nav>
  <h1>Quản lý hồ sơ doanh nghiệp</h1>
</body></html>
"""

PAGE_UNKNOWN = """
<!doctype html><html><body>
  <form><input name="Username"><input type="password" name="Password"></form>
</body></html>
"""


def test_detect_login_fail(page) -> None:
    page.set_content(PAGE_FAIL)
    r = detect_login_result(page)
    assert not r.ok
    assert r.reason == "login_fail"


def test_detect_login_success(page) -> None:
    page.set_content(PAGE_SUCCESS)
    r = detect_login_result(page)
    assert r.ok


def test_detect_login_unknown_is_treated_as_fail(page) -> None:
    page.set_content(PAGE_UNKNOWN)
    r = detect_login_result(page)
    assert not r.ok
    assert r.reason == "unknown"
