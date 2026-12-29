# 03 — Nhật ký nâng cấp dàn ý (mỗi giờ)

Mỗi dòng = một thế hệ nâng cấp. Lịch chạy **Sonnet** mỗi giờ 01:00→06:00 (giờ VN) tự thêm vào đây sau khi nâng cấp `docs/02-...`.

| Gen | Thời điểm (VN) | Model | Tóm tắt nâng cấp |
|---|---|---|---|
| 0 | 2026-12-29 ~00:xx | Opus (phiên gốc) | Baseline: đọc hết video + Word + extension; dựng file 01 (đầu vào) và 02 (kế hoạch 3 phương án, kiến trúc, field map, rủi ro, câu hỏi duyệt). |
| 1 | 2026-12-29 ~10:00 | Sonnet (phiên gốc) | Bạn chốt Phương án B. Dựng sườn `src/` thật (không chỉ pseudo-code), chạy thử end-to-end bằng Playwright + Chromium thật trong môi trường dev, 4/4 unit test pass. `login.py`/`scrape.py` giữ stub có chủ đích (chờ xác nhận selector + CAPTCHA). Thêm `.github/workflows/collect.yml` cho Phương án C nhưng tắt mặc định, giữ dự phòng. |
| 2 | 2026-12-29 ~10:45 | Opus (phiên gốc) | Bóc tách & code thật từng phần: `scrape.py` (đọc tên/field theo label/section, cào mọi `.x-grid`, ráp `scrape_profile`) + `login.py` (tách `detect_login_result` test được riêng, luồng login MST=MST). Test trên HTML giả mô phỏng ExtJS: 16/16 pass. Làm đẹp `excel.py`: header xanh, nhóm cột PIC (C/O) tô cam, dòng lỗi tô hồng, freeze tiêu đề, auto-filter, in vừa khổ ngang; sheet 2 đổi tên "DanhBa_PIC". Phần DOM thật của login + điều hướng tab vẫn chờ xác nhận selector/CAPTCHA trên trang có quyền. |

<!-- LỊCH TỰ ĐỘNG GHI TIẾP BÊN DƯỚI (mỗi giờ 1 dòng) -->
