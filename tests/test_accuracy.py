"""Khoá tỉ lệ chính xác của bộ trích xuất trên MA TRẬN biến thể = 100%.

Mỗi biến thể trong tests/mock_covcci/variants.py phải được trích đúng mọi field
đã chấm điểm + đúng tập email liên hệ. Vòng nâng cấp hàng giờ thêm biến thể vào
ma trận; test này đảm bảo accuracy không tụt dưới 100% (regression guard).
"""
from __future__ import annotations

import pytest

from src.scrape import scrape_profile
from tests.mock_covcci.variants import SCORED_FIELDS, build_variants


@pytest.mark.parametrize("variant", build_variants(), ids=lambda v: v.id)
def test_variant_extracted_accurately(page, variant) -> None:
    page.set_content(variant.html)
    prof = scrape_profile(page, mst="0000000000")

    for f in SCORED_FIELDS:
        assert getattr(prof, f, "") == variant.expected.get(f, ""), (
            f"{variant.id}: field '{f}' sai"
        )

    got_emails = {c.email for c in prof.contacts if c.email}
    assert got_emails == variant.expected_contact_emails, f"{variant.id}: contacts sai"


def test_matrix_has_minimum_size() -> None:
    # Ma trận không được co lại — cấp số nhân chỉ tăng.
    assert len(build_variants()) >= 6
