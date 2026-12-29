"""Fixture dùng chung cho test: một Playwright Page chạy trên Chromium headless.

Dùng được cả khi Chromium nằm ở đường dẫn cài sẵn (CKADE_CHROMIUM_EXECUTABLE)
hay đường dẫn mặc định của Playwright. Nếu không có trình duyệt, test tự skip
(không làm vỡ cả bộ test).
"""
from __future__ import annotations

import os

import pytest

try:
    from playwright.sync_api import sync_playwright

    _HAS_PLAYWRIGHT = True
except ImportError:  # pragma: no cover
    _HAS_PLAYWRIGHT = False


@pytest.fixture(scope="session")
def _browser():
    if not _HAS_PLAYWRIGHT:
        pytest.skip("playwright chưa cài")
    launch_kwargs: dict = {"headless": True}
    exe = os.environ.get("CKADE_CHROMIUM_EXECUTABLE")
    if exe:
        launch_kwargs["executable_path"] = exe
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(**launch_kwargs)
        except Exception as exc:  # noqa: BLE001
            pytest.skip(f"không mở được Chromium: {exc}")
        yield browser
        browser.close()


@pytest.fixture
def page(_browser):
    pg = _browser.new_page()
    yield pg
    pg.close()
