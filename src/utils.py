"""Tiện ích dùng chung: logging, retry, delay ngẫu nhiên, checkpoint."""
from __future__ import annotations

import functools
import json
import logging
import random
import time
from pathlib import Path
from typing import Any, Callable, TypeVar

T = TypeVar("T")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def random_delay(min_seconds: float, max_seconds: float) -> None:
    """Nghỉ một khoảng ngẫu nhiên — tránh dồn dập request (rate limit)."""
    time.sleep(random.uniform(min_seconds, max_seconds))


def retry(max_retries: int, exceptions: tuple[type[BaseException], ...] = (Exception,)):
    """Decorator: thử lại một hàm tối đa max_retries lần khi gặp lỗi tạm thời.

    Dùng cho các bước mạng/UI dễ chập chờn (login, load trang), KHÔNG dùng
    bừa bãi cho mọi thứ — lỗi logic thì nên để nổ ngay, không retry.
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            logger = get_logger(func.__module__)
            last_exc: BaseException | None = None
            for attempt in range(1, max_retries + 2):  # thử gốc + max_retries lần lại
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:  # noqa: PERF203 - rõ ràng hơn là nhanh ở đây
                    last_exc = exc
                    logger.warning(
                        "Lỗi ở %s (lần %d/%d): %s",
                        func.__name__,
                        attempt,
                        max_retries + 1,
                        exc,
                    )
                    if attempt <= max_retries:
                        random_delay(1.0, 2.0)
            assert last_exc is not None
            raise last_exc

        return wrapper

    return decorator


class Checkpoint:
    """Lưu danh sách MST đã xử lý xong, để chạy nhiều đợt mà không lặp lại.

    Dùng cho trường hợp: chạy dở bị ngắt (mất mạng, hết giờ CI job), lần sau
    chạy tiếp từ chỗ dừng thay vì làm lại từ đầu.
    """

    def __init__(self, path: Path):
        self.path = path
        self._done: set[str] = set()
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                self._done = set(data.get("done_mst", []))
            except (json.JSONDecodeError, OSError):
                self._done = set()

    def is_done(self, mst: str) -> bool:
        return mst in self._done

    def mark_done(self, mst: str) -> None:
        self._done.add(mst)
        self._save()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps({"done_mst": sorted(self._done)}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def reset(self) -> None:
        self._done.clear()
        if self.path.exists():
            self.path.unlink()


class ResultStore:
    """Lưu KẾT QUẢ từng MST (không chỉ 'đã xong') để chạy nhiều đợt an toàn.

    Khác Checkpoint (chỉ nhớ MST nào đã xong): ResultStore giữ cả bản ghi kết
    quả, nên khi chạy tiếp (resume) đầu ra GỒM CẢ kết quả các đợt trước — không
    bị thiếu dòng. Dùng cho cả luồng cào (lưu hồ sơ) lẫn luồng kiểm tra đăng nhập
    (lưu trạng thái). Mỗi bản ghi là 1 dict (nên chứa khóa 'mst' và 'status').
    """

    def __init__(self, path: Path):
        self.path = Path(path)
        self._data: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                recs = raw.get("records", {})
                if isinstance(recs, dict):
                    self._data = {str(k): v for k, v in recs.items() if isinstance(v, dict)}
            except (json.JSONDecodeError, OSError):
                self._data = {}

    def get(self, mst: str) -> dict | None:
        return self._data.get(mst)

    def put(self, mst: str, record: dict) -> None:
        self._data[mst] = record
        self._save()

    def records(self) -> list[dict]:
        """Toàn bộ bản ghi (không bảo đảm thứ tự — người gọi tự sắp theo input)."""
        return list(self._data.values())

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps({"records": self._data}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
