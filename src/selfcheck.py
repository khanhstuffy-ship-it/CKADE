"""Self-check collect (0 token AI) — sinh cảnh báo Python cho từng hồ sơ cào được.

Mục đích: sau khi cào mỗi MST, tự phát hiện các ca đáng ngờ (thiếu field bắt buộc,
0 PIC, login_fail, scrape_error) để người TỰ ĐỌC trong cột/log "Cảnh báo", khỏi
cần AI soi từng dòng. Thuần Python, không gọi model, không tốn token.

Hàm ở đây là PURE (chỉ đọc CompanyProfile) nên test được không cần browser.
"""
from __future__ import annotations

from src.scrape import CompanyProfile


def collect_warnings(profile: CompanyProfile) -> list[str]:
    """Danh sách cảnh báo cho một hồ sơ (rỗng nếu không có gì bất thường).

    - login_fail / scrape_error: trả đúng 1 cảnh báo tương ứng (không soi tiếp).
    - status ok: cảnh báo khi thiếu tên công ty, thiếu MST, hoặc 0 PIC
      (không có cả người phụ trách C/O lẫn liên hệ lưới nào).
    """
    status = (profile.status or "").strip()
    if status == "login_fail":
        return ["Không đăng nhập được (login_fail)"]
    if status == "scrape_error":
        return ["Không đọc được trang hồ sơ (scrape_error)"]

    w: list[str] = []
    if not (profile.company_name_vi or "").strip():
        w.append("Thiếu tên công ty")
    if not (profile.mst or "").strip():
        w.append("Thiếu MST")
    has_pic = bool((profile.co_name or "").strip()) or len(profile.contacts) > 0
    if not has_pic:
        w.append("Không có PIC (0 người phụ trách C/O lẫn liên hệ lưới)")
    return w


def collect_summary(profile: CompanyProfile) -> str:
    """Tóm tắt 1 dòng (số liên hệ + các NGUỒN có data) để ghi log — không phải cảnh báo."""
    n = len(profile.contacts)
    sources = sorted({c.source for c in profile.contacts if c.source})
    s = f"{n} liên hệ"
    if sources:
        s += f" / nguồn: {', '.join(sources)}"
    return s


def warnings_text(profile: CompanyProfile) -> str:
    """Gộp cảnh báo thành chuỗi 1 ô (dùng cho cột 'Cảnh báo'); '' nếu sạch."""
    return "; ".join(collect_warnings(profile))
