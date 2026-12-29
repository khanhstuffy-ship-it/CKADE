# 03 — Nhật ký nâng cấp dàn ý (mỗi giờ)

Mỗi dòng = một thế hệ nâng cấp. Lịch chạy **Sonnet** mỗi giờ 01:00→06:00 (giờ VN) tự thêm vào đây sau khi nâng cấp `docs/02-...`.

| Gen | Thời điểm (VN) | Model | Tóm tắt nâng cấp |
|---|---|---|---|
| 0 | 2026-12-29 ~00:xx | Opus (phiên gốc) | Baseline: đọc hết video + Word + extension; dựng file 01 (đầu vào) và 02 (kế hoạch 3 phương án, kiến trúc, field map, rủi ro, câu hỏi duyệt). |
| 1 | 2026-12-29 ~10:00 | Sonnet (phiên gốc) | Bạn chốt Phương án B. Dựng sườn `src/` thật (không chỉ pseudo-code), chạy thử end-to-end bằng Playwright + Chromium thật trong môi trường dev, 4/4 unit test pass. `login.py`/`scrape.py` giữ stub có chủ đích (chờ xác nhận selector + CAPTCHA). Thêm `.github/workflows/collect.yml` cho Phương án C nhưng tắt mặc định, giữ dự phòng. |

<!-- LỊCH TỰ ĐỘNG GHI TIẾP BÊN DƯỚI (mỗi giờ 1 dòng) -->
