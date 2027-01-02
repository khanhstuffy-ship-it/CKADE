# 07 — Báo cáo & Report Viewer (Frontend)

> Hướng dẫn dùng 3 định dạng báo cáo CKADE xuất ra: **Excel (.xlsx)**, **JSON**, và **HTML viewer** (mở offline, không cần Excel). Mọi ví dụ dưới đây dùng **dữ liệu GIẢ** — không chứa PII thật.

Mã nguồn: `src/excel.py` (Excel + JSON), `src/report_html.py` (HTML viewer). Sinh bản mẫu: `scripts/gen_mock_report.py`.

---

## 1. Ba định dạng xuất

| File | Dùng khi | Mở bằng |
|---|---|---|
| `*.xlsx` | Bàn giao chính thức, lọc/in ấn | Excel / LibreOffice / Google Sheets |
| `*.json` | Tích hợp, cấp dữ liệu cho viewer, test | Bất kỳ (máy đọc) |
| `*.html` | Xem nhanh / gửi sếp, không có Excel | Trình duyệt (double-click) |

Cả ba cùng một nguồn dữ liệu (`CompanyProfile` / `Contact` của Backend) nên số liệu luôn khớp.

---

## 2. Tạo báo cáo

### Bản mẫu (demo, dữ liệu GIẢ)
```bash
python -m scripts.gen_mock_report            # -> data/output/mau_bao_cao_MOCK.{xlsx,json,html}
python -m scripts.gen_mock_report path/ra.xlsx   # tự sinh .json + .html cùng tên
```

### Trong code (chạy thật)
```python
from pathlib import Path
from src.excel import write_excel, write_json
from src.report_html import write_html_report

write_excel(profiles, Path("out/report.xlsx"))       # 3 sheet
write_json(profiles, Path("out/report.json"))        # summary + companies + contacts
write_html_report(profiles, Path("out/report.html")) # viewer standalone
```
`profiles` là `list[CompanyProfile]` do `src/scrape.py` dựng. Cả ba hàm không raise khi rỗng — vẫn tạo file hợp lệ để kiểm tra bằng mắt.

---

## 3. File Excel — 3 sheet

1. **TongQuan** (dashboard, để đầu cho sếp): số công ty; **Còn hạn / Hết hạn / Lỗi lấy hồ sơ** kèm % (tô xanh/hồng/vàng); tỉ lệ còn hạn; tổng PIC; TB PIC/công ty; **số công ty có cảnh báo**; biểu đồ cột trạng thái; và **ghi chú phạm vi uỷ quyền** (loại trừ GACC) ở cuối — ranh giới pháp lý, bắt buộc.
2. **TongHop**: mỗi công ty 1 dòng. Nhóm 3 cột **PIC C/O** tô cam nổi bật; cột **Trạng thái** (nhãn dễ đọc, tô màu cả dòng); cột **Cảnh báo** (self-check, tô vàng khi có). Freeze hàng tiêu đề + auto-filter + in vừa khổ ngang.
3. **DanhBa_PIC** (đích chính): toàn bộ danh bạ liên hệ/nhân sự, kèm cột **Nguồn** (gốc lưới của liên hệ).

> Trạng thái: `ok` → **Còn hạn**, `login_fail` → **Hết hạn**, `scrape_error` → **Lỗi lấy hồ sơ**.

---

## 4. HTML viewer — mở offline

**Double-click** file `.html` là xem được: không cần mạng, không cần cài gì, dữ liệu nhúng sẵn trong file (chia sẻ 1 file là đủ).

Tính năng:
- **Dashboard**: các thẻ KPI + thanh phân bố trạng thái + **banner ghi chú phạm vi uỷ quyền**.
- **Tab "Tổng hợp công ty"**: ô tìm kiếm tức thì (tên/MST/email/SĐT/người phụ trách) + **lọc theo trạng thái**; cột PIC C/O tô cam; badge + màu dòng theo trạng thái; cột **Cảnh báo**.
- **Tab "Danh bạ PIC"**: tìm kiếm toàn bộ liên hệ; cột **Nguồn**.

An toàn: bảng dựng bằng DOM (`textContent`), ký tự `<` trong dữ liệu nhúng được escape — không chèn HTML thô, không vỡ file với dữ liệu thật.

---

## 5. Schema JSON (cho tích hợp / viewer)

```jsonc
{
  "generated_at": "2027-01-02T03:58:00",
  "summary": {
    "total_companies": 6,
    "con_han": 3, "het_han": 2, "loi": 1,
    "con_han_pct": 50.0,
    "total_pic": 6,
    "avg_pic_per_con_han": 2.0,
    "n_warnings": 4
  },
  "companies": [
    {
      "mst": "...", "company_name_vi": "...", "address": "...",
      "phone": "...", "email": "...",
      "co_name": "...", "co_phone": "...", "co_email": "...",
      "business_lines": "...",
      "status": "ok|login_fail|scrape_error",
      "status_label": "Còn hạn|Hết hạn|Lỗi lấy hồ sơ",
      "warnings": ["..."],
      "contacts": [ { "mst": "...", "company": "...", "role": "...",
                     "name": "...", "phone": "...", "email": "...", "source": "..." } ]
    }
  ],
  "contacts": [ /* toàn bộ contacts gộp phẳng (như trong từng company) */ ]
}
```

Khoá ngoài hợp đồng Backend mà lớp báo cáo tự thêm: `status_label`, `warnings` (công ty), `source` (liên hệ), toàn bộ `summary`.

---

## 6. Hợp đồng với Backend (field lớp báo cáo đọc)

Lớp báo cáo chỉ **trình bày**, đọc từ `CompanyProfile` / `Contact`. Hai field mới được đọc **phòng thủ** (`getattr` + fallback) nên tool chạy cả trước lẫn sau khi Backend merge:

| Field | Kiểu | Ý nghĩa | Fallback nếu chưa có |
|---|---|---|---|
| `Contact.source` | `str` | Gốc lưới: `"C/O chính"` \| `"Lưới danh bạ"` \| `"Cơ sở SX"` | `""` (cột Nguồn rỗng) |
| `CompanyProfile.warnings` | `list[str]` | Cảnh báo self-check (thiếu field / 0 PIC / login_fail…) | đọc `.warning: str`, hoặc `[]` |

Nếu Backend đổi tên field → báo Frontend đổi `getattr` trong `src/excel.py` (`_source_of`, `_warnings_of`).

---

## 7. Test

```bash
pytest tests/test_excel.py tests/test_report_html.py -q
```
Không cần mạng/Playwright. Kiểm tra: cấu trúc 3 sheet, nhãn trạng thái, cột Nguồn/Cảnh báo, ghi chú uỷ quyền, schema JSON, và fallback khi Backend chưa có field mới.
