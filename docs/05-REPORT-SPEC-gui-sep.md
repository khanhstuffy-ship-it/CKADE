# 05 — Đặc tả REPORT gửi sếp (PO/BA)

> Mục tiêu: chốt **cấu trúc file Excel báo cáo** mà sếp sẽ mở, trả lời đúng 3 câu
> hỏi sếp đặt ra. Tài liệu này dùng **DỮ LIỆU GIẢ** để minh hoạ layout — KHÔNG
> chứa MST/tên/SĐT/email thật.
>
> Ngày: 2027-01-01. Trạng thái: **ĐÃ DUYỆT (orchestrator) — bản cập nhật theo
> quyết định (1)-(4); tên sheet/cột đồng bộ 1-1 với `src/excel.py`.**
>
> Bối cảnh real-run (orchestrator giữ PII): 28 tài khoản → 6 còn hạn / 22 hết
> hạn; 6 account cào đủ 10/10 field + 27 liên hệ PIC. Số dưới đây chỉ minh hoạ
> bố cục, không kèm dữ liệu khách.

---

## A. 3 câu hỏi của sếp → 3 sheet + ánh xạ 1-1 với code

| # | Sếp hỏi | Sheet (tên code) | Trả lời bằng gì |
|---|---------|------------------|------------------|
| 1 | "Account nào còn hạn?" | **TongQuan** + cột Trạng thái ở **TongHop** | KPI đếm + danh sách MST còn/hết hạn |
| 2 | "Thông tin trong mỗi account?" | **TongHop** | 10 field/công ty (1 dòng 1 công ty) |
| 3 | "Bản tổng hợp" | **TongQuan** (KPI + BarChart) + **DanhBa_PIC** | Dashboard + danh bạ PIC gộp |

Workbook: `CKADE_Report_<YYYYMMDD>.xlsx`. Thứ tự sheet (DUYỆT):
`TongQuan` → `TongHop` → `DanhBa_PIC`.

> **Lưu ý tên sheet:** bản đề xuất đầu gọi sheet chi tiết là "ChiTietAccount";
> để spec = code khớp 1-1, dùng đúng tên code hiện tại là **"TongHop"**
> (`ws.title = "TongHop"`). "ChiTietAccount" chỉ là bí danh mô tả vai trò.

---

## B. Sheet 1 — "TongQuan" (dashboard, sếp nhìn đầu tiên)

> **Delta cho Frontend:** `excel.py` hiện CHƯA có sheet này → Frontend thêm mới.
> Frontend đã nhúng **BarChart phân bố trạng thái** ở đây → **đủ, KHÔNG thêm pie**
> (quyết định 2).

**Khối tiêu đề (metadata):**
```
Báo cáo thu thập dữ liệu C/O — CKADE
Ngày chạy        : 2027-01-01 10:30
Nguồn danh sách  : mst_input.csv (tài khoản sở hữu / được uỷ quyền)
Tổng MST đưa vào : 28
```

**Khối KPI (mỗi ô 1 chỉ số, nổi bật trên cùng) — mẫu GIẢ:**

| Chỉ số | Giá trị |
|---|---|
| Tổng tài khoản | 28 |
| ✅ Còn hạn (login OK) | 6 |
| ❌ Hết hạn (login fail) | 22 |
| ⚠️ Lỗi khác | 0 |
| % còn hạn | 21.4% |
| Tổng PIC thu được (sau merge) | 27 |
| TB PIC / công ty còn hạn | 4.5 |

**Bảng phân loại trạng thái (nguồn cho BarChart):**

| Trạng thái | Số lượng | Tỷ lệ |
|---|---|---|
| Còn hạn | 6 | 21.4% |
| Hết hạn | 22 | 78.6% |
| Lỗi khác | 0 | 0% |
| **Tổng** | **28** | **100%** |

**Ghi chú phạm vi (bắt buộc in cuối sheet):**
> Chỉ gồm tài khoản công ty sở hữu / được uỷ quyền. Không bao gồm dữ liệu dò từ
> GACC/hải quan.

---

## C. Sheet 2 — "TongHop" (mỗi công ty 1 dòng — "thông tin trong account")

**Cột = `TONGHOP_HEADERS` trong `excel.py` (khớp 1-1, đúng thứ tự):**

| # | Cột (code) | Ghi chú |
|---|-----------|---------|
| 1 | MST | |
| 2 | Tên tiếng Việt | bỏ tên tiếng Anh + mã DN |
| 3 | Địa chỉ | |
| 4 | SĐT | |
| 5 | Email | |
| 6 | Người phụ trách C/O | ── nhóm PIC (cột 6-8, header cam) ── |
| 7 | SĐT C/O | |
| 8 | Email C/O | |
| 9 | Ngành nghề KD | |
| 10 | Trạng thái | giá trị + tô màu: xem D.1 |

Dữ liệu mẫu GIẢ:

| MST | Tên tiếng Việt | Địa chỉ | SĐT | Email | Người p.trách C/O | SĐT C/O | Email C/O | Ngành nghề KD | Trạng thái |
|-----|----------------|---------|-----|-------|-------------------|---------|-----------|---------------|-----------|
| 0100000001 | Công ty TNHH Mẫu An | 12 Đường Giả, Q.1 | 028 1111 1111 | info@maua.test | Nguyễn Văn Giả | 0900 000 001 | co@maua.test | Dệt may | ok |
| 0100000003 | — | — | — | — | — | — | — | — | login_fail |

**Quy ước:**
- Dòng OK: điền đủ field lấy được; thiếu field để trống (không "N/A").
- Dòng lỗi: chỉ MST + Trạng thái; cột khác để trống/`—`.
- Style (đã có trong `_style_sheet`/`_highlight_status_rows`): freeze hàng tiêu
  đề (`A2`), auto-filter, header PIC màu cam, dòng lỗi tô đỏ nhạt, zebra.

> **KHÔNG thêm cột "Ghi chú" tự do** (quyết định 3 — giữ gọn, tránh nhầm cột dữ liệu).

---

## C.1. Giá trị cột "Trạng thái" — cần Frontend/Backend chốt

`_highlight_status_rows` tô đỏ mọi dòng có `status != "ok"`. Nhưng sếp đọc nhãn
"Còn hạn/Hết hạn". Hai lựa chọn (cần chốt để spec=code 1-1):
- **(khuyến nghị)** giữ giá trị nội bộ `ok` / `login_fail` nhưng **hiển thị nhãn
  VN**: `ok→"Còn hạn"`, `login_fail→"Hết hạn"`, còn lại→"Lỗi khác"; logic tô màu
  đổi sang "khác 'Còn hạn' thì coi là lỗi/hết hạn".
- hoặc KPI ở TongQuan ánh xạ từ giá trị gốc, cột Trạng thái giữ nguyên `ok/login_fail`.
→ Điểm đồng bộ BẮT BUỘC giữa TongQuan (đếm) và TongHop (giá trị cột).

---

## D. Sheet 3 — "DanhBa_PIC" (đích chính — 1 liên hệ/dòng, SAU merge)

**Cột = `LIENHE_HEADERS` + cột "Nguồn" (đã duyệt bổ sung):**

| # | Cột | Trạng thái code |
|---|-----|-----------------|
| 1 | MST | đã có |
| 2 | Tên công ty | đã có |
| 3 | Chức vụ/Phòng | đã có |
| 4 | Họ và tên | đã có |
| 5 | Điện thoại | đã có |
| 6 | Email | đã có |
| 7 | **Nguồn** | **Delta Frontend: THÊM** (C/O chính \| Lưới danh bạ \| Cơ sở SX) |

Dữ liệu mẫu GIẢ:

| MST | Tên công ty | Chức vụ/Phòng | Họ và tên | Điện thoại | Email | Nguồn |
|-----|-------------|---------------|-----------|-----------|-------|-------|
| 0100000001 | Công ty TNHH Mẫu An | Người phụ trách C/O | Nguyễn Văn Giả | 0900 000 001 | co@maua.test | C/O chính |
| 0100000001 | Công ty TNHH Mẫu An | Trưởng phòng KH-VT | Lê Văn Giả | 0900 000 011 | lvg@maua.test | Lưới danh bạ |

**Quy ước:**
- **PIC trùng:** Backend `merge_contacts()` gộp cùng-người-2-lưới thành 1 dòng đủ
  → `DanhBa_PIC` là **nguồn SẠCH sau merge**. **KHÔNG tạo sheet "DanhBa_KhuTrung"**
  (quyết định 1).
- Thiếu tên → để TRỐNG (KHÔNG "Valued Customer").
- "Tổng PIC" ở TongQuan = số dòng DanhBa_PIC sau merge (phải khớp).

---

## E. User story + Acceptance Criteria (cho report)

### US-R1 (P0) — Sếp biết ngay account nào còn hạn
- [ ] TongQuan hiển thị KPI: tổng, còn hạn, hết hạn, lỗi khác, % còn hạn.
- [ ] Số KPI = đúng số dòng tương ứng ở TongHop (khớp tuyệt đối).
- [ ] Có bảng phân loại trạng thái + BarChart.

### US-R2 (P0) — Sếp xem thông tin từng account
- [ ] Mỗi công ty 1 dòng, đủ 10 cột theo `TONGHOP_HEADERS`.
- [ ] Dòng lỗi không bịa dữ liệu; chỉ MST + Trạng thái.
- [ ] Tên tiếng Việt; không có cột tên EN / mã DN / Ghi chú tự do.
- [ ] Tô màu trạng thái + auto-filter + freeze tiêu đề (đã có trong excel.py).

### US-R3 (P0) — Sếp có danh bạ PIC để liên hệ
- [ ] Mỗi liên hệ 1 dòng, có MST + tên công ty để truy ngược.
- [ ] Có cột "Nguồn" (C/O chính / Lưới danh bạ / Cơ sở SX).
- [ ] Danh bạ là bản SAU `merge_contacts()` (không trùng cùng-người).
- [ ] SĐT/email giữ định dạng gốc, không mất số 0 đầu (ghi dạng text).

### US-R4 (P1) — Báo cáo tự giải thích & truy nguồn
- [ ] TongQuan có metadata: ngày chạy, nguồn file, tổng MST.
- [ ] Ghi chú phạm vi uỷ quyền (loại trừ GACC) cuối TongQuan.
- [ ] Tên file: `CKADE_Report_<YYYYMMDD>.xlsx`.

### US-R5 (P2) — An toàn PII
- [ ] Report KHÔNG commit vào repo (ở `data/output/`, đã .gitignore).
- [ ] Không PII thật trong docs/tests/source.

---

## F. Rủi ro report & xử lý

| Mã | Rủi ro | Xử lý |
|----|--------|-------|
| R-01 | Excel đổi định dạng SĐT/email (mất số 0, số mũ) | Ghi dạng text, canh trái |
| R-02 | KPI TongQuan lệch TongHop/DanhBa_PIC | Tính KPI TỪ dữ liệu đã ghi, không tính tay; khớp số |
| R-03 | PIC trùng làm sếp gọi nhiều lần | Đã xử lý bằng `merge_contacts()` Backend; DanhBa_PIC là nguồn sạch |
| R-04 | Dòng hết hạn gây hiểu nhầm "không có data công ty" | `—` + màu đỏ nhạt + chú thích màu ở TongQuan |
| R-05 | Lộ PII khi gửi file | Không commit; bàn giao kênh riêng |
| R-06 | Spec ≠ code (tên sheet/cột) | Mục A/C/D khoá tên theo `excel.py`; C.1 chốt giá trị Trạng thái |

---

## G. Quyết định đã chốt (orchestrator, 2027-01-01)
1. PIC trùng → xử lý bằng `merge_contacts()`, **không** sheet khử trùng riêng.
2. TongQuan dùng **BarChart** (Frontend đã nhúng), **không** thêm pie.
3. **Không** thêm cột "Ghi chú" tự do ở TongHop.
4. **DUYỆT** thứ tự sheet + tên cột; **đồng bộ 1-1 với `excel.py`** (mục A/C/D).
+ Cột "Nguồn" ở DanhBa_PIC: **duyệt thêm** → Frontend bổ sung.

## H. Delta còn lại cho Frontend (để spec = code khớp 1-1)
- [ ] Thêm sheet **TongQuan** (metadata + KPI + bảng trạng thái + BarChart).
- [ ] Thêm cột **"Nguồn"** vào `LIENHE_HEADERS` (sheet DanhBa_PIC).
- [ ] Chốt **giá trị cột Trạng thái** (mục C.1) + đồng bộ logic tô màu & KPI.
- [ ] Đảm bảo DanhBa_PIC xuất từ danh bạ **sau `merge_contacts()`**.
