"""Test report viewer HTML standalone — không cần mạng/Playwright.

Chỉ kiểm tra file sinh ra là HTML hợp lệ, có nhúng dữ liệu và an toàn với ký tự
đặc biệt trong dữ liệu (không làm vỡ thẻ <script>).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from src.report_html import render_html_report, write_html_report
from src.scrape import CompanyProfile, Contact


def _profiles() -> list[CompanyProfile]:
    return [
        CompanyProfile(
            mst="0000000000", company_name_vi="Công ty <Mẫu> & Co", status="ok",
            co_name="Nguyễn Văn A",
            contacts=[Contact(mst="0000000000", name="Trần B", role="Trưởng phòng")],
        ),
        CompanyProfile(mst="0000000001", status="login_fail"),
    ]


def test_html_is_standalone_and_embeds_data(tmp_path: Path) -> None:
    out = tmp_path / "viewer.html"
    write_html_report(_profiles(), out)
    html = out.read_text(encoding="utf-8")

    assert html.lstrip().startswith("<!DOCTYPE html>")
    # Không phụ thuộc mạng: không có link/script ngoài (http).
    assert "http://" not in html and "https://" not in html
    # Dữ liệu được nhúng trong khối JSON.
    assert '<script type="application/json" id="report-data">' in html
    m = re.search(r'id="report-data">(.*?)</script>', html, re.S)
    assert m, "thiếu khối dữ liệu"
    payload = m.group(1)
    # "<" trong dữ liệu đã được escape nên không đóng sớm thẻ script.
    assert "<" not in payload
    data = json.loads(payload)
    assert data["summary"]["total_companies"] == 2
    assert data["summary"]["con_han"] == 1 and data["summary"]["het_han"] == 1
    # Ký tự đặc biệt trong tên công ty được giữ nguyên sau khi parse JSON.
    assert data["companies"][0]["company_name_vi"] == "Công ty <Mẫu> & Co"


def test_render_is_pure_function() -> None:
    a = render_html_report(_profiles())
    b = render_html_report(_profiles())
    # Mỗi bản chỉ có đúng 1 khối dữ liệu nhúng; cùng cấu trúc.
    assert a.count('id="report-data">') == b.count('id="report-data">') == 1
