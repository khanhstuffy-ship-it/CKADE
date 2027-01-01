# 05 — Đặc tả REPORT gửi sếp (PO/BA)

> Mục tiêu: chốt **cấu trúc file Excel báo cáo** mà sếp sẽ mở, trả lời đúng 3 câu
> hỏi sếp. Dùng **DỮ LIỆU GIẢ** minh hoạ — KHÔNG chứa PII thật.
>
> Ngày: 2027-01-01. Trạng thái: **ĐÃ DUYỆT (orchestrator); đồng bộ 1-1 với
> `src/excel.py` trên nhánh `feat/fe-report-dashboard` (KHÔNG theo main).**
> C.1 đã chốt. TongQuan + BarChart + STATUS_LABELS: Frontend làm xong trên nhánh đó.
>
> Bối cảnh real-run (orchestrator giữ PII): 28 tài khoản → **6 còn hạn / 22 hết
> hạn**; 6 account cào đủ 10/10 field; **27 liên hệ PIC thô → 25 sau khử trùng**
> (merge gộp 2 dòng trùng). Diagnostic xác nhận 4 trường "thiếu" là **Cơ sở SX để
> trống thật trên cổng, KHÔNG phải bug**. Số minh hoạ, không kèm data khách.

---

## A. 3 câu hỏi của sếp → 3 sheet + ánh xạ 1-1 với code

| # | Sếp hỏi | Sheet (tên code) | Trả lời bằng gì |
|---|---------|------------------|------------------|
| 1 | "Account nào còn hạn?" | **TongQuan** + cột Trạng thái ở **TongHop** | KPI đếm + danh sách MST còn/hết hạn |
| 2 | "Thông tin trong mỗi account?" | **TongHop** | 10 field/công ty (1 dòng 1 công ty) |
| 3 | "Bản tổng hợp" | **TongQuan** (KPI + BarChart) + **DanhBa_PIC** | Dashboard + danh bạ PIC gộp |

Workbook: `CKADE_Report_<YYYYMMDD>.xlsx`. Thứ tự sheet (khớp code):
`TongQuan` (sheet 0) → `TongHop` → `DanhBa_PIC`.

> Tên sheet chi tiết là **"TongHop"** (`ws.create_sheet("TongHop")`).
> "ChiTietAccount" chỉ là bí danh mô tả vai trò, không phải tên sheet.

---

## B. Sheet 1 — "TongQuan" (dashboard) — ✅ FE ĐÃ LÀM (nhánh feat/fe-report-dashboard)

Khớp `_write_dashboard()` / `_compute_stats()` / `DASHBOARD_SHEET="TongQuan"`:

- **Tiêu đề:** "BÁO CÁO THU THẬP DỮ LIỆU C/O — VCCI" + "Tạo lúc: dd/mm/yyyy HH:MM".
- **Khối "TỔNG QUAN" (KPI), 7 dòng** (label | value | %):
  1. Số công ty (MST) đã xử lý
  2. • Còn hạn (đăng nhập & lấy được hồ sơ) — có %
  3. • Hết hạn (không đăng nhập được) — có %
  4. • Lỗi khi lấy hồ sơ — có %
  5. Tỉ lệ còn hạn
  6. Tổng số PIC (người phụ trách / liên hệ) — đếm **sau merge** (real-run: 25;
     ghi chú kèm "27 thô, 25 sau khử trùng")
  7. TB số PIC / công ty còn hạn (25/6 ≈ 4.2)
  - 3 dòng trạng thái tô accent theo `_STATUS_ACCENT`.
- **BarChart** "Phân bố trạng thái công ty" (cột), nguồn là bảng F/G
  (Trạng thái | Số công ty) theo `_STATUS_ORDER`.

> Quyết định 2: BarChart đã đủ → **không thêm pie**.
>
> ⚠️ **BẮT BUỘC (điều kiện nghiệm thu report):** in **ghi chú phạm vi uỷ quyền
> (loại trừ GACC)** ở cuối sheet TongQuan — đây là ranh giới PHÁP LÝ, không phải
> trang trí. Nội dung gợi ý: *"Chỉ gồm tài khoản công ty sở hữu / được uỷ quyền.
> Không bao gồm dữ liệu dò từ GACC/hải quan."* → FE phải thêm nếu chưa có.

---

## C. Sheet 2 — "TongHop" (mỗi công ty 1 dòng — "thông tin trong account")

**Cột = `TONGHOP_HEADERS` (khớp 1-1, đúng thứ tự):**

| # | Cột | Ghi chú |
|---|-----|---------|
| 1 | MST | |
| 2 | Tên tiếng Việt | bỏ tên tiếng Anh + mã DN |
| 3 | Địa chỉ | |
| 4 | SĐT | |
| 5 | Email | |
| 6 | Người phụ trách C/O | ── nhóm PIC (cột 6-8, header cam) ── |
| 7 | SĐT C/O | |
| 8 | Email C/O | |
| 9 | Ngành nghề KD | |
| 10 | Trạng thái | **hiển thị NHÃN VN** (xem C.1) |

**Quy ước:** dòng OK điền đủ, thiếu field để trống; dòng lỗi chỉ MST + Trạng thái.
Style đã có: freeze `A2`, auto-filter, header PIC cam, tô màu dòng theo status gốc,
zebra. **KHÔNG cột "Ghi chú" tự do** (quyết định 3).

---

## C.1. Giá trị & nhãn cột "Trạng thái" — ✅ ĐÃ CHỐT (orchestrator)

**1 chiều:** status NỘI BỘ là nguồn DUY NHẤT cho tô màu + KPI; nhãn VN chỉ để đọc.

| status nội bộ | nhãn hiển thị (STATUS_LABELS) |
|---|---|
| `ok` | Còn hạn |
| `login_fail` | Hết hạn |
| `scrape_error` | Lỗi lấy hồ sơ |

- Cột Trạng thái ghi `STATUS_LABELS.get(p.status, p.status)` (nhãn).
- `_highlight_status_rows(statuses, ...)` tô màu theo **status gốc** (không theo nhãn).
- `_compute_stats` đếm KPI theo status gốc (`_STATUS_ORDER`).
→ Khớp đúng impl FE hiện tại trên nhánh.

---

## D. Sheet 3 — "DanhBa_PIC" (đích chính — 1 liên hệ/dòng, SAU merge)

**Cột hiện tại = `LIENHE_HEADERS` (6 cột):**
MST | Tên công ty | Chức vụ/Phòng | Họ và tên | Điện thoại | Email

**DELTA THẬT còn lại — cột "Nguồn" (cột 7):** C/O chính | Lưới danh bạ | Cơ sở SX.
- Cần **Backend thêm field `source` vào Contact** (merge_contacts biết store gốc),
  rồi FE thêm header + xuất cột. Orchestrator xếp **sau khi core fix merge**.

**Quy ước:**
- **PIC trùng:** Backend `merge_contacts()` gộp cùng-người-2-lưới thành 1 dòng đủ
  → DanhBa_PIC là **nguồn SẠCH sau merge**. KHÔNG sheet "DanhBa_KhuTrung" (QĐ 1).
- Thiếu tên → để TRỐNG (không "Valued Customer").
- "Tổng PIC" ở TongQuan = số dòng DanhBa_PIC **sau merge** (real-run: 25; 27 là
  số thô trước khử trùng — 2 dòng trùng được gộp).

---

## E. User story + Acceptance Criteria

### US-R1 (P0) — Sếp biết ngay account nào còn hạn
- [ ] TongQuan KPI: tổng, còn hạn, hết hạn, lỗi lấy hồ sơ, % còn hạn. *(FE done)*
- [ ] Số KPI = đúng số dòng tương ứng ở TongHop (khớp tuyệt đối, theo status gốc).
- [ ] Có bảng trạng thái + BarChart. *(FE done)*

### US-R2 (P0) — Sếp xem thông tin từng account
- [ ] Mỗi công ty 1 dòng, đủ 10 cột `TONGHOP_HEADERS`.
- [ ] Dòng lỗi không bịa dữ liệu; chỉ MST + Trạng thái.
- [ ] Tên tiếng Việt; không cột tên EN / mã DN / Ghi chú tự do.
- [ ] Cột Trạng thái là nhãn VN; tô màu & KPI theo status gốc (C.1).

### US-R3 (P0) — Sếp có danh bạ PIC để liên hệ
- [ ] Mỗi liên hệ 1 dòng, có MST + tên công ty để truy ngược.
- [ ] Danh bạ là bản SAU `merge_contacts()` (không trùng cùng-người).
- [ ] SĐT/email giữ định dạng gốc, không mất số 0 đầu.
- [ ] *(chờ Backend)* cột "Nguồn" (C/O chính / Lưới danh bạ / Cơ sở SX).

### US-R4 (P1) — Báo cáo tự giải thích
- [ ] TongQuan có tiêu đề + thời điểm tạo. *(FE done)*
- [ ] **BẮT BUỘC** — Ghi chú phạm vi uỷ quyền (loại trừ GACC) cuối TongQuan
      (điều kiện nghiệm thu; ranh giới pháp lý). *(FE thêm nếu chưa có)*
- [ ] Tên file: `CKADE_Report_<YYYYMMDD>.xlsx`.

### US-R5 (P2) — An toàn PII
- [ ] Report KHÔNG commit (ở `data/output/`, đã .gitignore).
- [ ] Không PII thật trong docs/tests/source.

---

## F. Rủi ro report & xử lý

| Mã | Rủi ro | Xử lý |
|----|--------|-------|
| R-01 | Excel đổi định dạng SĐT/email | Ghi dạng text, canh trái |
| R-02 | KPI TongQuan lệch TongHop/DanhBa_PIC | Tính KPI từ dữ liệu đã ghi theo status gốc; khớp số |
| R-03 | PIC trùng | Đã xử lý bằng `merge_contacts()`; DanhBa_PIC là nguồn sạch |
| R-04 | Dòng hết hạn hiểu nhầm "không có data" | `—` + màu + chú thích màu ở TongQuan |
| R-05 | Lộ PII khi gửi file | Không commit; bàn giao kênh riêng |
| R-06 | Spec ≠ code | Khoá theo nhánh feat/fe-report-dashboard; C.1 đã chốt |

---

## G. Quyết định đã chốt (orchestrator, 2027-01-01)
1. PIC trùng → `merge_contacts()`, không sheet khử trùng riêng.
2. TongQuan dùng BarChart, không pie. *(FE done)*
3. Không thêm cột "Ghi chú" tự do.
4. Duyệt thứ tự sheet + tên cột; đồng bộ 1-1 với `excel.py` **nhánh feat/fe-report-dashboard**.
5. C.1: status nội bộ {ok|login_fail|scrape_error} là nguồn cho màu+KPI; nhãn VN chỉ để đọc.
6. Cột "Nguồn" duyệt thêm → chờ Backend thêm field `source` (sau core fix merge).

## H. Trạng thái delta
- [x] Sheet TongQuan (metadata + KPI + BarChart) — **FE done** (9c29e06 / e07394f).
- [x] STATUS_LABELS + tô màu/KPI theo status gốc — **FE done**, khớp C.1.
- [ ] Cột "Nguồn" ở DanhBa_PIC — **chờ Backend** thêm `Contact.source`, rồi FE thêm cột.
- [ ] **BẮT BUỘC (blocker nghiệm thu)** — Ghi chú phạm vi uỷ quyền (loại trừ
      GACC) cuối TongQuan. FE phải thêm nếu chưa có.

## I. Số liệu nghiệm thu (real-run, orchestrator giữ PII)
- Tài khoản: 28 → **6 còn hạn / 22 hết hạn** (0 lỗi lấy hồ sơ).
- PIC: **27 thô → 25 sau khử trùng** (merge gộp 2 dòng trùng).
- 4 trường "thiếu" = Cơ sở SX để trống thật trên cổng (không phải bug → không sửa).
- KPI spec dùng **25 (sau merge)**, ghi chú kèm "27 thô".
- **Chưa nghiệm thu cuối** — chờ orchestrator chốt merge core fix + `source`.
