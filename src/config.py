"""Cấu hình chạy CKADE — đọc từ biến môi trường / .env, có giá trị mặc định an toàn.

Không đặt bí mật thật ở đây. File .env (nếu dùng) nằm trong .gitignore.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv  # type: ignore

    load_dotenv()
except ImportError:
    # python-dotenv là optional: nếu chưa cài, chỉ dùng os.environ thật.
    pass

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
OUTPUT_DIR = DATA_DIR / "output"
CHECKPOINT_PATH = DATA_DIR / "checkpoint.json"


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _env_bool(name: str, default: bool) -> bool:
    val = os.environ.get(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "y")


@dataclass(frozen=True)
class Settings:
    """Tất cả tham số điều khiển vòng lặp thu thập."""

    base_url: str = os.environ.get("CKADE_BASE_URL", "https://covcci.com.vn")

    # Đường dẫn file đầu vào (danh sách MST) và đầu ra (Excel).
    mst_input_path: Path = Path(
        os.environ.get("CKADE_MST_INPUT", str(DATA_DIR / "mst_input.csv"))
    )
    output_xlsx_path: Path = Path(
        os.environ.get("CKADE_OUTPUT_XLSX", str(OUTPUT_DIR / "covcci_data.xlsx"))
    )

    # Trình duyệt: headless khi chạy ngầm/CI; để false khi debug cần nhìn thấy.
    headless: bool = _env_bool("CKADE_HEADLESS", True)
    browser_timeout_ms: int = _env_int("CKADE_BROWSER_TIMEOUT_MS", 20_000)

    # Rate limit: nghỉ ngẫu nhiên giữa [min, max] giây sau mỗi MST, để
    # không dồn dập request vào hệ thống VCCI.
    delay_min_seconds: float = _env_float("CKADE_DELAY_MIN_S", 2.0)
    delay_max_seconds: float = _env_float("CKADE_DELAY_MAX_S", 5.0)

    # Số lần thử lại khi một bước (login/scrape) gặp lỗi tạm thời.
    max_retries: int = _env_int("CKADE_MAX_RETRIES", 2)

    # Giới hạn số MST xử lý trong một lần chạy (0 = không giới hạn).
    # Hữu ích khi chạy trên GitHub Actions có giới hạn thời gian job.
    max_mst_per_run: int = _env_int("CKADE_MAX_MST_PER_RUN", 0)

    # Thư mục lưu ảnh chụp màn hình khi lỗi, để debug.
    error_screenshot_dir: Path = Path(
        os.environ.get("CKADE_ERROR_SCREENSHOT_DIR", str(DATA_DIR / "error_screenshots"))
    )


def get_settings() -> Settings:
    return Settings()
