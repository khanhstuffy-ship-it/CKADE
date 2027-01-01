# 05 — Đặc tả REPORT gửi sếp (PO/BA)

> Mục tiêu: chốt **cấu trúc file Excel báo cáo** mà sếp sẽ mở, trả lời đúng 3 câu
> hỏi sếp đặt ra. Tài liệu này dùng **DỮ LIỆU GIẢ** để minh hoạ layout — KHÔNG
> chứa MST/tên/SĐT/email thật. Soạn bởi PO/BA. Trạng thái: **đề xuất, chờ duyệt**.
>
> Ngày: 2027-01-01. Nguồn bối cảnh: real-run (orchestrator giữ PII) — 28 tài
> khoản → 6 còn hạn / 22 hết hạn; 6 account cào đủ 10/10 field + 27 liên hệ PIC.
> Các con số dưới đây **tái dùng để minh hoạ bố cục**, không kèm dữ liệu khách.

---

## A. 3 câu hỏi của sếp → 3 sheet trả lời

| # | Sếp hỏi | Sheet trả lời | Trả lời bằng gì |
|---|---------|---------------|------------------|
| 1 | "Account nào còn hạn?" | **TongQuan** + cột Trạng thái ở **ChiTietAccount** | Đếm + danh sách MST còn vào được vs hết hạn |
| 2 | "Thông tin trong mỗi account là gì?" | **ChiTietAccount** | 10 field/công ty (1 dòng 1 công ty) |
| 3 | "Cho tao bản tổng hợp" | **TongQuan** (dashboard) + **DanhBa_PIC** | KPI + danh bạ người liên hệ gộp |

Workbook tên gợi ý: `CKADE_Report_<YYYYMMDD>.xlsx` — 3 sheet theo thứ tự:
`TongQuan` → `ChiTietAccount` → `DanhBa_PIC`.

---

## B. Sheet 1 — "TongQuan" (dashboard, sếp nhìn đầu tiên)

**Khối tiêu đề (metadata):**
```
Báo cáo thu thập dữ liệu C/O — CKADE
Ngày chạy        : 2027-01-01 10:30
Nguồn danh sách  : mst_input.csv (tài khoản sở hữu / được uỷ quyền)
Tổng MST đưa vào : 28
```

**Khối KPI (mỗi ô 1 chỉ số, đặt nổi bật trên cùng):**

| Chỉ số | Giá trị (mẫu GIẢ) |
|---|---|
| Tổng tài khoản | 28 |
| ✅ Còn hạn (login OK) | 6 |
| ❌ Hết hạn (login fail) | 22 |
| ⚠️ Lỗi khác | 0 |
| % còn hạn | 21.4% |
| Tổng PIC thu được | 27 |
| TB PIC / công ty còn hạn | 4.5 |

**Bảng phân loại trạng thái (để vẽ biểu đồ tròn nếu cần):**

| Trạng thái | Số lượng | Tỷ lệ |
|---|---|---|
| Còn hạn | 6 | 21.4% |
| Hết hạn | 22 | 78.6% |
| Lỗi khác | 0 | 0% |
| **Tổng** | **28** | **100%** |

**Ghi chú phạm vi (bắt buộc in ở cuối sheet):**
> Chỉ gồm tài khoản công ty sở hữu / được uỷ quyền. Không bao gồm dữ liệu dò từ
> GACC/hải quan.

---

## C. Sheet 2 — "ChiTietAccount" (mỗi công ty 1 dòng, 10 field)

Cột (mẫu dữ liệu GIẢ):

| STT | MST | Trạng thái | Tên tiếng Việt | Địa chỉ | SĐT | Email | Người p.trách C/O | SĐT C/O | Email C/O | Ngành nghề KD | Số PIC | Thời điểm cào |
|----|-----|-----------|----------------|---------|-----|-------|-------------------|---------|-----------|---------------|--------|---------------|
| 1 | 0100000001 | Còn hạn | Công ty TNHH Mẫu An | 12 Đường Giả, Q.1, TP Giả | 028 1111 1111 | info@maua.test | Nguyễn Văn Giả | 0900 000 001 | co@maua.test | Dệt may | 5 | 2027-01-01 10:31 |
| 2 | 0100000002 | Còn hạn | Công ty CP Mẫu Bình | 34 Phố Giả, Q.3, TP Giả | 028 2222 2222 | info@maub.test | Trần Thị Giả | 0900 000 002 | co@maub.test | Thủy sản | 4 | 2027-01-01 10:33 |
| 3 | 0100000003 | Hết hạn | — | — | — | — | — | — | — | — | 0 | 2027-01-01 10:34 |

**Quy ước:**
- Dòng **Còn hạn**: điền đủ field lấy được; thiếu field để trống (không "N/A").
- Dòng **Hết hạn / lỗi**: chỉ MST + Trạng thái + Thời điểm; các cột khác để `—`.
- **Tô màu theo Trạng thái:** xanh = còn hạn, hồng = hết hạn, vàng = lỗi khác
  (đồng bộ với `excel.py` hiện có).
- **Freeze** hàng tiêu đề + cột MST; auto-filter bật sẵn để sếp lọc nhanh.
- Tên lấy **tiếng Việt** (bỏ tên tiếng Anh + mã doanh nghiệp — theo doc 01/02).

---

## D. Sheet 3 — "DanhBa_PIC" (mỗi liên hệ 1 dòng — đích chính)

Cột (mẫu dữ liệu GIẢ):

| STT | MST | Tên công ty | Chức vụ / Phòng | Họ và tên | Điện thoại | Email | Nguồn |
|----|-----|-------------|-----------------|-----------|-----------|-------|-------|
| 1 | 0100000001 | Công ty TNHH Mẫu An | Người phụ trách C/O | Nguyễn Văn Giả | 0900 000 001 | co@maua.test | C/O chính |
| 2 | 0100000001 | Công ty TNHH Mẫu An | Trưởng phòng KH-VT | Lê Văn Giả | 0900 000 011 | lvg@maua.test | Lưới danh bạ |
| 3 | 0100000001 | Công ty TNHH Mẫu An | Phụ trách cơ sở SX | Phạm Thị Giả | 0900 000 012 | ptg@maua.test | Cơ sở SX |

**Quy ước:**
- Một công ty có nhiều dòng; thiếu tên → để trống (KHÔNG điền "Valued Customer").
- Cột **Nguồn** phân loại gốc liên hệ: `C/O chính` / `Lưới danh bạ` / `Cơ sở SX`.
- Trùng liên hệ: giữ (theo yêu cầu gốc "trùng cũng kệ, cứ lấy") — nhưng xem R-03.
- Freeze tiêu đề, auto-filter, cho phép sort theo MST/chức vụ.

---

## E. User story + Acceptance Criteria (cho report)

### US-R1 (P0) — Sếp biết ngay account nào còn hạn
"Là sếp, mở sheet TongQuan tôi thấy ngay bao nhiêu tài khoản còn hạn / hết hạn
và tỷ lệ, không phải tự đếm."
- [ ] KPI hiển thị: tổng, còn hạn, hết hạn, lỗi khác, % còn hạn.
- [ ] Số liệu KPI = đúng số dòng tương ứng ở ChiTietAccount (khớp tuyệt đối).
- [ ] Có bảng phân loại trạng thái đủ 4 hàng + tổng = 100%.

### US-R2 (P0) — Sếp xem thông tin từng account
"Là sếp, tôi mở ChiTietAccount để xem thông tin của từng công ty đăng nhập được."
- [ ] Mỗi công ty đúng 1 dòng, đủ 10 field theo doc 02 mục H.
- [ ] Dòng hết hạn không bịa dữ liệu; chỉ MST + Trạng thái + Thời điểm.
- [ ] Tên là tiếng Việt; không có cột tên tiếng Anh / mã DN.
- [ ] Tô màu theo trạng thái + auto-filter + freeze tiêu đề.

### US-R3 (P0) — Sếp có danh bạ PIC để liên hệ
"Là sếp, tôi mở DanhBa_PIC để gọi/email đúng người phụ trách."
- [ ] Mỗi liên hệ 1 dòng, có MST + tên công ty để truy ngược.
- [ ] Có cột Nguồn (C/O chính / Lưới danh bạ / Cơ sở SX).
- [ ] Lấy đủ mọi dòng danh bạ của account còn hạn (khớp "Số PIC" ở sheet 2).
- [ ] SĐT/email giữ nguyên định dạng gốc, không bị Excel cắt số 0 đầu.

### US-R4 (P1) — Báo cáo tự giải thích & truy nguồn
"Là sếp, tôi hiểu báo cáo chạy khi nào, từ nguồn nào, phạm vi ra sao."
- [ ] Sheet TongQuan có metadata: ngày chạy, nguồn file, tổng MST.
- [ ] Có ghi chú phạm vi uỷ quyền (loại trừ GACC) ở cuối TongQuan.
- [ ] Tên file chứa ngày: `CKADE_Report_<YYYYMMDD>.xlsx`.

### US-R5 (P2) — An toàn PII khi bàn giao
"Là chủ công cụ, tôi muốn bản báo cáo chứa PII được xử lý cẩn thận."
- [ ] File report KHÔNG commit vào repo (nằm ở `data/output/`, đã .gitignore).
- [ ] Không có PII thật trong docs/tests/source.

---

## F. Rủi ro report & đề xuất xử lý

| Mã | Rủi ro | Xử lý đề xuất |
|----|--------|----------------|
| R-01 | SĐT/email bị Excel tự đổi định dạng (mất số 0, thành số mũ) | Ghi dạng text, canh trái |
| R-02 | Số liệu TongQuan lệch ChiTietAccount | Tính KPI TỪ chính dữ liệu đã ghi, không tính tay |
| R-03 | PIC trùng làm sếp gọi nhiều lần | Giữ bản đủ (sheet 3); cân nhắc thêm cột "Trùng?" hoặc sheet phụ đã khử trùng |
| R-04 | Dòng hết hạn gây hiểu nhầm là "không có dữ liệu công ty" | Dùng `—` + màu hồng + chú thích màu ở TongQuan |
| R-05 | Lộ PII khi gửi file | US-R5: không commit; bàn giao qua kênh riêng |

---

## G. Câu hỏi cần sếp/orchestrator duyệt
1. Giữ PIC trùng (hiện tại) hay thêm sheet "DanhBa_KhuTrung"?
2. TongQuan có cần biểu đồ tròn nhúng sẵn không, hay chỉ bảng số?
3. Có cần cột "Ghi chú" tự do ở ChiTietAccount để sếp điền tay không?
4. Thứ tự sheet & tên cột: chốt theo đề xuất này chứ?
