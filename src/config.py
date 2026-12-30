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
    """Tất cả tham số điều khiển vòng lặp thu thập.

    Giá trị mặc định ở đây chỉ là fallback tĩnh; để đọc từ biến môi trường / .env
    đúng tại thời điểm chạy, dùng get_settings() thay vì Settings() trực tiếp.
    """

    base_url: str = "https://covcci.com.vn"
    mst_input_path: Path = DATA_DIR / "mst_input.csv"
    output_xlsx_path: Path = OUTPUT_DIR / "covcci_data.xlsx"
    # File checkpoint (resume giữa các đợt). Mặc định nằm CẠNH file output để
    # không dùng nhầm chung giữa các lần chạy khác output.
    checkpoint_path: Path = OUTPUT_DIR / "checkpoint.json"

    # Trang hồ sơ doanh nghiệp (sau đăng nhập). QUAN TRỌNG: field thật
    # (txtTaxCode/txtName_Vi/txtContactPerson...) nằm Ở ĐÂY, KHÁC trang đáp
    # returnurl ngay sau login. Chỉnh qua CKADE_PROFILE_PATH nếu cổng đổi URL.
    profile_path: str = "/quan-ly-ho-so/mn/co/Type/Info"

    # Trình duyệt: headless khi chạy ngầm/CI; để false khi debug cần nhìn thấy.
    headless: bool = True
    browser_timeout_ms: int = 20_000
    # Chặn ảnh/font/media khi tải trang để nhanh hơn (dữ liệu không cần chúng;
    # vẫn giữ JS/CSS để Ext.Net chạy & nạp store). Tắt bằng CKADE_BLOCK_RESOURCES=0.
    block_resources: bool = True

    # Rate limit: nghỉ ngẫu nhiên giữa [min, max] giây sau mỗi MST, để
    # không dồn dập request vào hệ thống VCCI.
    delay_min_seconds: float = 2.0
    delay_max_seconds: float = 5.0

    # Số lần thử lại khi một bước (login/scrape) gặp lỗi tạm thời.
    max_retries: int = 2

    # Giới hạn số MST xử lý trong một lần chạy (0 = không giới hạn).
    # Hữu ích khi chạy trên GitHub Actions có giới hạn thời gian job.
    max_mst_per_run: int = 0

    # Thư mục lưu ảnh chụp màn hình khi lỗi, để debug.
    error_screenshot_dir: Path = DATA_DIR / "error_screenshots"


def get_settings() -> Settings:
    """Đọc cấu hình từ biến môi trường / .env TẠI THỜI ĐIỂM GỌI (không phải import)."""
    return Settings(
        base_url=os.environ.get("CKADE_BASE_URL", "https://covcci.com.vn"),
        mst_input_path=Path(os.environ.get("CKADE_MST_INPUT", str(DATA_DIR / "mst_input.csv"))),
        output_xlsx_path=Path(
            os.environ.get("CKADE_OUTPUT_XLSX", str(OUTPUT_DIR / "covcci_data.xlsx"))
        ),
        checkpoint_path=Path(
            os.environ.get(
                "CKADE_CHECKPOINT_PATH",
                str(
                    Path(os.environ.get("CKADE_OUTPUT_XLSX", str(OUTPUT_DIR / "covcci_data.xlsx"))).parent
                    / "checkpoint.json"
                ),
            )
        ),
        profile_path=os.environ.get("CKADE_PROFILE_PATH", "/quan-ly-ho-so/mn/co/Type/Info"),
        headless=_env_bool("CKADE_HEADLESS", True),
        browser_timeout_ms=_env_int("CKADE_BROWSER_TIMEOUT_MS", 20_000),
        block_resources=_env_bool("CKADE_BLOCK_RESOURCES", True),
        delay_min_seconds=_env_float("CKADE_DELAY_MIN_S", 2.0),
        delay_max_seconds=_env_float("CKADE_DELAY_MAX_S", 5.0),
        max_retries=_env_int("CKADE_MAX_RETRIES", 2),
        max_mst_per_run=_env_int("CKADE_MAX_MST_PER_RUN", 0),
        error_screenshot_dir=Path(
            os.environ.get("CKADE_ERROR_SCREENSHOT_DIR", str(DATA_DIR / "error_screenshots"))
        ),
    )
