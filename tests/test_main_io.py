"""Test đọc danh sách MST từ CSV — không cần mạng/Playwright."""
from __future__ import annotations

from pathlib import Path

import pytest

from src.main import read_mst_list


def test_read_mst_list_skips_header_and_blank_lines(tmp_path: Path) -> None:
    csv_path = tmp_path / "mst.csv"
    csv_path.write_text("MST\n0000000000\n\n0000000001\n", encoding="utf-8")

    result = read_mst_list(csv_path)

    assert result == ["0000000000", "0000000001"]


def test_read_mst_list_missing_file_raises_clear_error(tmp_path: Path) -> None:
    missing = tmp_path / "khong_ton_tai.csv"
    with pytest.raises(FileNotFoundError, match="data/mst_input.example.csv"):
        read_mst_list(missing)
