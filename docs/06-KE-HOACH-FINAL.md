# 06 — Kế hoạch FINAL (30 MST) + giao việc 4 agent (sau 23h 01/01)

> Mục tiêu: bản FINAL chạy-1-lệnh cho đúng 30 MST, **0 token AI khi chạy** (login+collect thuần Python/Playwright; tool tự xuất report + tự kiểm). Token chỉ tốn khi trao đổi/sửa với người. ∴ dồn sức vào **collect chắc** + **đóng gói**.

## Trạng thái khi nghỉ (01/01 ~19:20 VN)
- Real run thật đã chạy: 28 MST → 6 còn hạn / 22 hết hạn. 6 collect đủ field, 27→25 PIC (sau dedup).
- Diagnostic đã chốt: 4 liên hệ "thiếu sđt/email" = **Cơ sở SX site để trống thật** (cột Tel/Email chuẩn nhưng trống), KHÔNG phải bug.
- Đã merge vào main (đang chờ test xanh rồi push): fix-contact-scrape-gap (D1 whitespace + merge_contacts dedup + D3 phòng xa), FE report-dashboard (TongQuan+BarChart+report_html+JSON), QA real-scenario tests. Suite mục tiêu ~60 test xanh, accuracy 100%.
- Nhánh còn chờ: `claude/report-spec-po-ba` (docs, PO/BA chưa push).

## Việc giao 4 agent — fire sau 23h tối nay (01/01, giờ VN)
Mỗi agent làm trên MOCK, KHÔNG đụng PII thật, KHÔNG push main khi chưa Orchestrator duyệt.

### Backend
1. Thêm field `source` vào Contact (gốc lưới: "C/O chính" | "Lưới danh bạ" | "Cơ sở SX"); merge_contacts giữ/hợp nhất source. KHÔNG phá contract cũ (default "").
2. **Self-check collect (0 token)**: sau scrape mỗi MST, sinh cảnh báo Python: thiếu field bắt buộc, 0 PIC, login_fail, số lưới có data — ghi vào cột/log "Cảnh báo" để người tự đọc, khỏi cần AI soi.
3. Viết test cho source + self-check. Giữ accuracy 100%.

### Frontend
1. Thêm cột "Nguồn" vào DanhBa_PIC (đọc Contact.source của Backend).
2. Thêm **ghi chú phạm vi uỷ quyền (loại trừ GACC)** ở cuối sheet TongQuan — bắt buộc (ranh giới pháp lý).
3. Hiện cột/sheet "Cảnh báo" từ self-check Backend cho dễ đọc. Cập nhật test_excel.

### QA
1. Regression toàn suite sau khi Backend thêm source + self-check (không được tụt accuracy/PII).
2. Test: cột Nguồn đúng gốc lưới; self-check bắn cảnh báo đúng ca (thiếu field/0 PIC).
3. PII sweep lại toàn repo.

### PO/BA
1. Push nhánh spec `claude/report-spec-po-ba` (review).
2. Nghiệm thu report cuối vs spec v3 (3 sheet + Nguồn + ghi chú GACC + self-check). Ra checklist pass/fail.

## Bước kế (Orchestrator, cần người duyệt)
1. Merge source+Nguồn+self-check → main sau khi QA xanh.
2. Chạy lại FINAL 30 MST → report tự xuất (xlsx + html) → gửi người.
3. **Đóng gói chạy-1-lệnh**: PyInstaller `.exe` / `run.bat` đọc `data/mst_input.csv` → collect → xuất report, 0 token. Queue bước sau cùng.

## Bất biến (nhắc lại)
- Dữ liệu khách thật CHỈ ở phiên Orchestrator, không vào repo.
- Chỉ tài khoản công ty sở hữu/uỷ quyền; KHÔNG dùng list dò GACC.
- error_screenshots + *.png đã gitignore (chặn PII ảnh lỗi).
