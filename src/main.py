"""Điểm vào CKADE — xem luồng pseudo-code gốc ở docs/02 mục E.

Chạy: python -m src.main --input data/mst_input.csv --output data/output/covcci_data.xlsx

Luồng mỗi MST: login (Username=Password=MST) -> MỞ trang hồ sơ doanh nghiệp
(settings.profile_path, KHÁC trang đáp returnurl) -> cào field + danh bạ ->
logout -> checkpoint. Selector login & hồ sơ đã xác nhận trên trang thật
(DNN/ASP.NET + Ext.Net, xem src/login.py & src/fields.py).
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path

from src.config import Settings, get_settings
from src.excel import write_excel
from src.login import login, logout, open_profile
from src.scrape import CompanyProfile, scrape_profile
from src.utils import Checkpoint, get_logger, random_delay, retry

logger = get_logger(__name__)


def read_mst_list(path: Path) -> list[str]:
    """Đọc danh sách MST từ CSV — 1 cột, có thể có header 'MST' hoặc không."""
    if not path.exists():
        raise FileNotFoundError(
            f"Không thấy file danh sách MST tại {path}. "
            "Xem data/mst_input.example.csv để biết định dạng mẫu, "
            "copy thành data/mst_input.csv (file này KHÔNG commit, xem .gitignore)."
        )
    rows: list[str] = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            if not row:
                continue
            value = row[0].strip()
            if not value or value.lower() in ("mst", "mã số thuế"):
                continue  # bỏ qua header nếu có
            rows.append(value)
    return rows


def run(settings: Settings) -> int:
    """Chạy toàn bộ vòng lặp. Trả về số công ty xử lý thành công."""
    mst_list = read_mst_list(settings.mst_input_path)
    checkpoint = Checkpoint(settings.checkpoint_path)

    profiles: list[CompanyProfile] = []
    processed = 0

    # NOTE: import playwright ở đây (không ở đầu file) để file này vẫn import
    # được (ví dụ cho test/lint) ngay cả khi chưa cài playwright.
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.error(
            "Thiếu thư viện playwright. Cài bằng:\n"
            "  pip install -r requirements.txt\n"
            "  playwright install chromium"
        )
        return 0

    with sync_playwright() as pw:
        launch_kwargs: dict = {"headless": settings.headless}
        # Một số môi trường (vd container đã có sẵn Chromium) cần trỏ thẳng
        # executable thay vì để Playwright tự tải — không bắt buộc, chỉ dùng
        # khi biến môi trường này được đặt.
        exe = os.environ.get("CKADE_CHROMIUM_EXECUTABLE")
        if exe:
            launch_kwargs["executable_path"] = exe
        browser = pw.chromium.launch(**launch_kwargs)
        page = browser.new_page()
        page.set_default_timeout(settings.browser_timeout_ms)

        # Tăng tốc tải trang: chặn ảnh/font/media (dữ liệu không cần chúng; GIỮ
        # JS/CSS để Ext.Net chạy & nạp store). Tắt bằng CKADE_BLOCK_RESOURCES=0.
        if settings.block_resources:
            def _block(route):  # type: ignore[no-untyped-def]
                if route.request.resource_type in ("image", "media", "font"):
                    route.abort()
                else:
                    route.continue_()

            page.route("**/*", _block)

        # Bọc login + mở hồ sơ + cào trong retry: lỗi mạng/UI chập chờn tự thử
        # lại. Sai MST trả None (login_fail) — KHÔNG phải exception — nên không
        # bị retry, vòng lặp bỏ qua bình thường.
        @retry(settings.max_retries)
        def _login_open_scrape(mst: str) -> CompanyProfile | None:
            res = login(page, mst, settings)
            if not res:
                return None
            open_profile(page, settings)
            return scrape_profile(page, mst)

        for mst in mst_list:
            if checkpoint.is_done(mst):
                logger.info("Bỏ qua %s (đã xử lý ở lần chạy trước)", mst)
                continue
            if settings.max_mst_per_run and processed >= settings.max_mst_per_run:
                logger.info("Đạt giới hạn max_mst_per_run=%d, dừng lần chạy này.", settings.max_mst_per_run)
                break

            logger.info("Xử lý MST %s", mst)
            try:
                profile = _login_open_scrape(mst)
                if profile is None:
                    logger.info("MST %s: login_fail, bỏ qua.", mst)
                    profiles.append(CompanyProfile(mst=mst, status="login_fail"))
                    checkpoint.mark_done(mst)
                    continue

                profiles.append(profile)
                logout(page)
                checkpoint.mark_done(mst)
                processed += 1
            except Exception:  # noqa: BLE001 - cố ý bắt rộng để 1 MST lỗi không làm hỏng cả lô
                logger.exception("Lỗi khi xử lý MST %s, bỏ qua và tiếp tục.", mst)
                settings.error_screenshot_dir.mkdir(parents=True, exist_ok=True)
                try:
                    page.screenshot(path=str(settings.error_screenshot_dir / f"{mst}.png"))
                except Exception:  # noqa: BLE001
                    pass
                profiles.append(CompanyProfile(mst=mst, status="scrape_error"))

            random_delay(settings.delay_min_seconds, settings.delay_max_seconds)

        browser.close()

    write_excel(profiles, settings.output_xlsx_path)
    return processed


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CKADE — thu thập hồ sơ COVCCI, xuất Excel.")
    parser.add_argument("--input", type=Path, help="Đường dẫn file CSV danh sách MST.")
    parser.add_argument("--output", type=Path, help="Đường dẫn file .xlsx đầu ra.")
    parser.add_argument("--no-headless", action="store_true", help="Chạy trình duyệt có giao diện (debug).")
    parser.add_argument(
        "--check-logins",
        action="store_true",
        help="CHỈ kiểm tra tài khoản nào còn đăng nhập được (KHÔNG cào dữ liệu hồ sơ).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    settings = get_settings()
    if args.input:
        settings = Settings(**{**settings.__dict__, "mst_input_path": args.input})
    if args.output:
        settings = Settings(**{**settings.__dict__, "output_xlsx_path": args.output})
    if args.no_headless:
        settings = Settings(**{**settings.__dict__, "headless": False})

    if args.check_logins:
        # Chế độ chỉ kiểm tra đăng nhập (không cào PII) — xem src/account_check.py.
        from src.account_check import main as check_main

        summary = check_main(settings)
        logger.info(
            "Hoàn tất kiểm tra: %d còn vào được / %d hết hiệu lực / %d lỗi (tổng %d).",
            summary["active"], summary["expired"], summary["error"], summary["total"],
        )
        return 0

    processed = run(settings)
    logger.info("Hoàn tất. Đã xử lý %d công ty.", processed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
