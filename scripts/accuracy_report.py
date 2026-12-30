"""Chấm 'tỉ lệ chính xác' của bộ trích xuất trên MA TRẬN biến thể (dữ liệu bịa).

Chạy mỗi biến thể qua scrape_profile (page.set_content), so với đáp án biết
trước, in accuracy theo field + tổng. Dùng để theo dõi tỉ lệ tăng qua mỗi vòng
nâng cấp. KHÔNG đụng site thật.

Chạy:
  CKADE_CHROMIUM_EXECUTABLE=/opt/pw-browsers/chromium python3 scripts/accuracy_report.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.mock_covcci.variants import SCORED_FIELDS, build_variants  # noqa: E402


def score() -> tuple[float, list[str]]:
    from playwright.sync_api import sync_playwright

    from src.scrape import scrape_profile

    variants = build_variants()
    total_points = 0
    got_points = 0
    field_fail: dict[str, int] = {}
    details: list[str] = []

    exe = os.environ.get("CKADE_CHROMIUM_EXECUTABLE")
    with sync_playwright() as pw:
        kwargs = {"headless": True}
        if exe:
            kwargs["executable_path"] = exe
        browser = pw.chromium.launch(**kwargs)

        for v in variants:
            # Mỗi biến thể một page MỚI: tránh rò rỉ window.Ext giữa các biến thể
            # (set_content không reset JS context trên cùng một page). Trang thật
            # cũng là một lần điều hướng riêng cho mỗi công ty.
            page = browser.new_page()
            page.set_content(v.html)
            prof = scrape_profile(page, mst="0000000000")
            vpoints = 0
            vgot = 0
            misses = []
            for f in SCORED_FIELDS:
                exp = v.expected.get(f, "")
                act = getattr(prof, f, "")
                total_points += 1
                vpoints += 1
                if act == exp:
                    got_points += 1
                    vgot += 1
                else:
                    field_fail[f] = field_fail.get(f, 0) + 1
                    misses.append(f"{f}: mong '{exp}' nhưng ra '{act}'")

            # Chấm contacts theo tập email.
            got_emails = {c.email for c in prof.contacts if c.email}
            total_points += 1
            vpoints += 1
            if got_emails == v.expected_contact_emails:
                got_points += 1
                vgot += 1
            else:
                field_fail["contacts"] = field_fail.get("contacts", 0) + 1
                misses.append(f"contacts: mong {v.expected_contact_emails} nhưng ra {got_emails}")

            pct = 100.0 * vgot / vpoints
            mark = "OK " if vgot == vpoints else "FAIL"
            details.append(f"[{mark}] {v.id:<22} {vgot}/{vpoints} ({pct:.0f}%)")
            for m in misses:
                details.append(f"        - {m}")
            page.close()

        browser.close()

    accuracy = 100.0 * got_points / total_points if total_points else 0.0
    details.append("")
    details.append(f"TỔNG: {got_points}/{total_points} điểm  =>  ACCURACY = {accuracy:.1f}%")
    details.append(f"Số biến thể: {len(variants)}")
    if field_fail:
        details.append("Field còn sai: " + ", ".join(f"{k}×{v}" for k, v in sorted(field_fail.items())))
    return accuracy, details


def main() -> int:
    try:
        accuracy, details = score()
    except ImportError:
        print("Thiếu playwright — cài: pip install -r requirements-dev.txt")
        return 0
    print("\n".join(details))
    # Exit code 0 nếu accuracy == 100, ngược lại 1 (để CI/loop biết còn phải sửa).
    return 0 if accuracy >= 100.0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
