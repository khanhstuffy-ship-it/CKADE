# 03 — Nhật ký nâng cấp dàn ý (mỗi giờ)

Mỗi dòng = một thế hệ nâng cấp. Lịch chạy **Sonnet** mỗi giờ 01:00→06:00 (giờ VN) tự thêm vào đây sau khi nâng cấp `docs/02-...`.

| Gen | Thời điểm (VN) | Model | Tóm tắt nâng cấp |
|---|---|---|---|
| 0 | 2026-12-29 ~00:xx | Opus (phiên gốc) | Baseline: đọc hết video + Word + extension; dựng file 01 (đầu vào) và 02 (kế hoạch 3 phương án, kiến trúc, field map, rủi ro, câu hỏi duyệt). |
| 1 | 2026-12-29 ~10:00 | Sonnet (phiên gốc) | Bạn chốt Phương án B. Dựng sườn `src/` thật (không chỉ pseudo-code), chạy thử end-to-end bằng Playwright + Chromium thật trong môi trường dev, 4/4 unit test pass. `login.py`/`scrape.py` giữ stub có chủ đích (chờ xác nhận selector + CAPTCHA). Thêm `.github/workflows/collect.yml` cho Phương án C nhưng tắt mặc định, giữ dự phòng. |
| 2 | 2026-12-29 ~10:45 | Opus (phiên gốc) | Bóc tách & code thật từng phần: `scrape.py` (đọc tên/field theo label/section, cào mọi `.x-grid`, ráp `scrape_profile`) + `login.py` (tách `detect_login_result` test được riêng, luồng login MST=MST). Test trên HTML giả mô phỏng ExtJS: 16/16 pass. Làm đẹp `excel.py`: header xanh, nhóm cột PIC (C/O) tô cam, dòng lỗi tô hồng, freeze tiêu đề, auto-filter, in vừa khổ ngang; sheet 2 đổi tên "DanhBa_PIC". Phần DOM thật của login + điều hướng tab vẫn chờ xác nhận selector/CAPTCHA trên trang có quyền. |
| 3 | 2026-12-29 ~12:xx | Opus (phiên gốc) | Mô phỏng COVCCI local (`tests/mock_covcci`, dữ liệu bịa) + test tích hợp end-to-end chạy `main.run()` thật qua Chromium; 1 MST cố ý login_fail. 17/17 pass. |
| 4 | 2026-12-29 ~13:xx | Opus (phiên gốc) | Tự test lần 2 lòi bug checkpoint lạc chỗ (`output.parent.parent`); sửa thành `checkpoint_path` cấu hình được, nằm cạnh output. |
| 5 | 2026-12-29 ~14:xx | Opus (phiên gốc) | Ma trận biến thể + chấm điểm accuracy (`variants.py`, `accuracy_report.py`). Baseline 100% trên 6 biến thể. Định hướng nhân đôi mỗi vòng. |
| 6 | 2026-12-29 ~18:00 | Opus (phiên gốc) | Nhân đôi 6→12 biến thể (nhãn ":", VIẾT HOA, header lưới có space, email công ty vs C/O, lưới thiếu cột email, liên hệ trùng). Lộ bug thật: `read_value_by_label` khớp nhầm header cột lưới → vơ input tên công ty. Sửa: bỏ qua node trong `.x-grid`. Accuracy 95.4%→**100% trên 12 biến thể**, 30 test pass. (Lưu ý: 3 lượt hẹn giờ 14:58–16:58 chạy nhưng KHÔNG push được — phiên hẹn giờ thiếu tool `add_repo` để cấp quyền push, việc bị mất; nên làm & push ở phiên chính.) |

| 7 | 2026-12-30 ~13:20 | Opus (phiên gốc) | **Xác nhận trang Login THẬT** (bạn gửi outerHTML): cổng chạy **DotNetNuke/ASP.NET**, **KHÔNG có CAPTCHA** → auto-login khả thi. Chốt selector thật: `#dnn_ctr_Login_Login_DNN_txtUsername/txtPassword`, nút Login là `<a id=...cmdLogin>` postback; đăng xuất là link href chứa `Logoff`. Viết lại `login.py` theo DNN (có fallback theo đuôi id + tín hiệu URL rời `/Login`). Cập nhật mock login theo đúng cấu trúc DNN. 30/30 test pass, mô phỏng login DNN chạy đúng. CÒN LẠI: selector các FIELD trên trang hồ sơ (sau đăng nhập) vẫn giả định cũ — chờ outerHTML trang hồ sơ thật để chốt (có thể không phải ExtJS). |

<!-- LỊCH TỰ ĐỘNG GHI TIẾP BÊN DƯỚI (mỗi giờ 1 dòng) -->
