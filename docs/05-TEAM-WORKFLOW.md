# 05 — Workflow nhóm 4 AI Agent (CKADE)

> Điều phối bởi **Orchestrator** = phiên chính (session_01NoEpEQd72eSmaBy6H6uHNW).
> Mỗi agent 1 cloud riêng, repo CKADE@main.

## Nguyên tắc chung (bất biến)
1. **Dữ liệu khách THẬT chỉ ở phiên Orchestrator.** Agent làm trên **mock / dữ liệu giả**. Không đưa MST/PII thật cho agent, không để vào repo.
2. **Không push / không PR khi Orchestrator chưa duyệt.** Orchestrator gác cổng merge.
3. **Không tự đăng nhập covcci thật** (trừ Orchestrator, khi được ủy quyền + mở host). Agent test trên mock local.
4. Xong việc → `send_message` báo Orchestrator. Orchestrator gom → ráp report thật → gửi sếp.

## Kết quả run thật để ĐỐI CHIẾU (non-PII)
- 28 tài khoản: **6 còn hạn / 22 hết hạn / 0 lỗi** (khớp email sếp "đa số cần kết nối lại").
- 6 tài khoản còn hạn: cào **đủ 10/10 field**, tổng **27 liên hệ PIC** (23/27 có tên+sđt/email).
- **4/27 thiếu sđt/email = người ở grid "Cơ sở SX"** (grid đó không có cột sđt/email trên site) → **KHÔNG phải scrape sót.**
- Coverage store đã xác minh (vd Đại Lục): `strPerson1` (LĐ ký), `strPerson2` (NV cấp C/O), `strProductionFacility1` (Cơ sở SX) có data; các tab khác site trống.

## Vai trò × Tác vụ × Output

### 1) PO/BA — định nghĩa "đúng & đủ"
- **Input:** 3 yêu cầu sếp (account nào còn hạn / thông tin trong account / report).
- **Task:** viết user story + acceptance criteria cho report; chốt layout workbook report (3 sheet: TongQuan / ChiTietAccount / DanhBaPIC); định nghĩa cột bắt buộc + cách đánh dấu "còn hạn/hết hạn".
- **Output:** `docs/` spec report + bảng acceptance. Không code.

### 2) Backend Dev — lõi thu thập
- **Input:** finding 4/27 (Cơ sở SX name-only); coverage store.
- **Task:** (a) xác nhận trên mock 4/27 là site-structure, không phải bug (thêm biến thể mock Cơ sở SX name-only nếu chưa có); (b) rà robustness cho ca "nhiều login_fail liên tiếp" + resume ResultStore; (c) chuẩn hóa field cho report mà PO/BA chốt.
- **Output:** diff + test (mock), giữ accuracy 100%/12.

### 3) Frontend/Presentation — report đẹp
- **Input:** layout PO/BA chốt; format CompanyProfile/Contact từ Backend.
- **Task:** thêm sheet **TongQuan** (đếm còn hạn/hết hạn, %, số cty, tổng PIC, TB PIC/cty); trau chuốt TongHop + DanhBa_PIC (nhóm cột PIC nổi bật, freeze, filter, in vừa khổ).
- **Output:** `src/excel.py` nâng cấp + bản mẫu (mock) + diff.

### 4) QA/QC — chốt chặn
- **Input:** schema output thật; kịch bản 6 active/22 expired.
- **Task:** (a) verify schema (TongHop 10 cột, DanhBa 6 cột, cột Tên công ty ở check-logins + TongQuan mới); (b) test kịch bản "nhiều hết hạn + vài active" (resume, cột tên, login_fail hàng loạt); (c) **PII sweep repo = CLEAN**; (d) liệt kê rủi ro list lớn (rate-limit, account-lock, delay).
- **Output:** checklist pass/fail + bug report; **chặn merge nếu chưa xanh**.

## Luồng hand-off (1 vòng)
1. **PO/BA** chốt spec report → gửi Orchestrator + Frontend/Backend.
2. **Backend** xác nhận finding + chuẩn field → **Frontend** build sheet TongQuan + làm đẹp.
3. **QA** verify toàn bộ trên mock (test xanh, accuracy 100%, PII clean).
4. **Orchestrator** duyệt → merge → **ráp report THẬT** (dữ liệu khách ở phiên này) theo layout đã duyệt → gửi sếp.
5. Lặp lại khi có phản hồi sếp / data đợt mới.

## Cổng an toàn (Orchestrator giữ)
- Merge/push: chỉ Orchestrator.
- Dữ liệu thật: chỉ Orchestrator chạy covcci thật + ráp.
- Agent chỉ chạm code + mock.
