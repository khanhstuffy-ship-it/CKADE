# CKADE

Tự động hoá thu thập dữ liệu hồ sơ doanh nghiệp trên cổng VCCI C/O (`covcci.com.vn`) → xuất Excel. Toàn bộ miễn phí.

## Cài & chạy trên máy mới (1 lệnh)

Cần sẵn: **Python 3.10+** và **git**.

```bash
# 1. Tải mã nguồn
git clone https://github.com/khanhstuffy-ship-it/ckade.git
cd ckade

# 2. Cài (tạo .venv, cài thư viện, tải Chromium) — chỉ chạy 1 lần/máy
bash setup.sh        # Windows: setup.bat

# 3. Sửa danh sách MST cần thu thập
#    mở data/mst_input.csv, mỗi dòng 1 MST (user = pass = MST)

# 4. Chạy thu thập  ->  data/output/covcci_data.xlsx
bash run.sh          # Windows: run.bat
```

Tham số thêm (tuỳ chọn):

```bash
bash run.sh --check-logins              # CHỈ kiểm tra account nào còn vào được (không cào PII)
bash run.sh --input ds.csv --output kq.xlsx   # đổi file vào/ra
bash run.sh --no-headless               # hiện trình duyệt để debug
```

Lần sau chỉ cần `bash run.sh` (không cài lại). Cập nhật mã mới: `git pull` rồi chạy lại `run.sh`.

**Trạng thái:** đã code & chạy thật, có bộ test. Tài liệu kế hoạch/nền tảng:

- [`docs/02-BAN-GIAO-ke-hoach-dung.md`](docs/02-BAN-GIAO-ke-hoach-dung.md) — **kế hoạch dựng** (3 phương án, kiến trúc, sườn code, checklist, câu hỏi cần duyệt). ⭐ đọc trước.
- [`docs/01-DAU-VAO-tong-hop.md`](docs/01-DAU-VAO-tong-hop.md) — tổng hợp đã đọc từ video + Word + extension.
- [`docs/03-NANG-CAP-log.md`](docs/03-NANG-CAP-log.md) — nhật ký nâng cấp dàn ý mỗi giờ.
- `reference-extension/` — extension gốc "Colkad by Kayden" v1.1.2 (để tra selector).

⚠️ Xem mục **C. Điều kiện tiên quyết — Quyền truy cập** trong file 02 trước khi chạy thật.
