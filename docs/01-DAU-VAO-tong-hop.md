# 01 — Tổng hợp đầu vào (đã đọc hết)

> File này là bản "đọc hết" các tài liệu bạn gửi: video `IMG_6583.mp4`, file Word lời nói, và extension `VCCI.zip`. Dùng làm nguồn dữ liệu gốc cho kế hoạch dựng ở file `02`.

Ngày lập: 2026-12-29 (giờ VN). Thế hệ dàn ý: **Gen 0 (baseline)**.

---

## 1. Nguồn đầu vào

| Nguồn | Nội dung | Cách đã đọc |
|---|---|---|
| `IMG_6583.mp4` (6'56", 640×360, 60fps, có tiếng) | Bạn quay màn hình + thuyết minh quy trình làm tay trên cổng VCCI C/O | Tách ~84 khung (5s/khung) + phóng to khung chính; tách audio → nhận dạng giọng nói Whisper large-v3-turbo (tiếng Việt) |
| `Noi_Dung_Chi_Tiet_Video_VCCI.docx` | Bản transcript + bảng yêu cầu kỹ thuật do bạn tự soạn | Đọc toàn văn (9.9k ký tự) — **đây là nguồn chuẩn** |
| `VCCI.zip` | 10+ bản extension Chrome "Colkad by Kayden" / "COVCCI Data Collector" | Giải nén, so bản mới nhất **v1.1.2**, đọc toàn bộ `content.js`, `popup.js`, `background.js`, `manifest.json` |

Transcript Whisper lưu tại `docs/transcript-whisper.txt` (đối chiếu, khớp với bản Word).

---

## 2. Lời nói theo mốc thời gian (rút gọn, nguồn: file Word của bạn)

- **00:00–00:31** — "Tao sẽ mở một quy trình cho mày coi. Tao có phần mềm thu thập mã số thuế, sẽ gửi link để liên kết sau, nhưng cần mày **xây phần mềm này trước**."
- **00:31–01:21** — Giao kế hoạch: gửi video *cách làm tay*; cần mày xem rồi **chuyển toàn bộ thành auto**; "thậm chí tắt máy vẫn chạy được", hoặc mở máy mới chạy cũng được. Cần **hoạch định tối ưu, chi tiết, cho tao duyệt trước khi làm**.
- **01:21–01:52** — Web là **VCCI**, đường dẫn **`https://covcci.com.vn`**. Cần đăng nhập ở đây.
- **01:52–02:44** — Sẽ có **file data chứa mã số thuế (MST)**. Demo: search một công ty (ví dụ ẩn) → lấy MST tương ứng → nhập VCCI → **login fail** (minh hoạ trường hợp đăng nhập lỗi).
- **02:44–03:07** — Thử công ty khác (ví dụ ẩn) → nhập MST → **login thành công**.
- **03:07–03:39** — Workflow: **Username = MST, Password = MST**. Vào **Hồ sơ doanh nghiệp**. Bỏ: Mã doanh nghiệp. Lấy: MST…
- **03:39–04:22** — Chỉ lấy **tên tiếng Việt** (bỏ tên tiếng Anh). Trường cần: MST, tên tiếng Việt, địa chỉ, SĐT, email, **tên người phụ trách C/O** (tên/SĐT/email ở khối dưới). Trùng cũng kệ, cứ lấy.
- **04:22–04:53** — Ở các bảng/tab phụ có **rất nhiều trường → lấy hết** (vd các chức danh như Trưởng phòng kế hoạch vật tư / kế toán vật tư, kèm họ tên, SĐT, email).
- **04:53–05:27** — Lấy thêm **Ngành nghề kinh doanh**. Rồi **log out → đăng nhập MST kế tiếp**. Sẽ có **danh sách MST** để chạy. Cần **auto hết** (hiện đang dùng chuột tay).
- **05:27–06:09** — Yêu cầu: **xuất Excel**; **tất cả phải FREE**; chạy trên máy / chạy ngầm / tắt máy vẫn chạy càng tốt; **GitHub có thể chấp nhận** nhưng ưu tiên free.
- **06:09–06:56** — Gửi kèm **extension đang dùng để collect tay**; bên trong có workflow sẵn + form Excel. Mày **học từ đó, nâng cấp lên**, rồi **đề xuất**: nên viết phần mềm hay extension hay gì khác — cái nào tiện nhất thì báo. **Càng chi tiết càng tốt.**

---

## 3. Quy trình làm tay (từ thao tác màn hình)

```
Có danh sách MST (file)                    ← đầu vào
  └─ với mỗi MST:
       1. Mở https://covcci.com.vn → bấm "Đăng nhập"
       2. Username = MST, Password = MST → Login
       3. Nếu FAIL → bỏ qua, sang MST kế
       4. Nếu OK  → vào "Quản lý hồ sơ / Hồ sơ doanh nghiệp"
            - Tab "Thông tin chung": MST, Tên tiếng Việt, Địa chỉ, SĐT, Email
            - Khối "Thông tin người phụ trách C/O": tên, SĐT, email
            - Mục "Ngành nghề kinh doanh" (cột phải)
            - Các tab phụ còn lại: lấy HẾT các bảng liên hệ/nhân sự/cơ sở SX
       5. Log out
  └─ Gộp tất cả → xuất Excel
```

---

## 4. Phân tích extension hiện tại — "Colkad by Kayden" v1.1.2

**Bản chất:** Chrome Manifest V3, có **side panel**. Chỉ chạy content script trên `https://covcci.com.vn/*`. Là công cụ **bán thủ công**: bạn tự đăng nhập + tự mở hồ sơ, rồi bấm **"Lưu công ty này"** để nó cào **trang đang mở**. Nó **KHÔNG** tự đăng nhập, **KHÔNG** tự lặp theo danh sách MST, **KHÔNG** tự chuyển công ty.

**`manifest.json`:** permissions = `activeTab, storage, downloads, sidePanel, scripting, webNavigation`; `host_permissions: <all_urls>`; content script match `https://covcci.com.vn/*`, `all_frames:true`.

**Cào dữ liệu (`popup.js > scanPage`)** — chạy `chrome.scripting.executeScript` trên mọi frame, trích:
- `company` = `input` có `id` chứa **`txtName_Vi`** (tên tiếng Việt).
- Khối **"Thông tin chung"** → `Email` (qua hàm `inputValueByLabel`).
- Khối **"Thông tin người phụ trách C/O"** → `Tên / ĐT / Email người phụ trách C/O`.
- Mọi **`.x-grid`** (lưới ExtJS) → các dòng liên hệ: cột `chức vụ/phòng/nghề nghiệp`, `họ và tên`, `điện thoại`, `email`; nhận diện lưới "Cơ sở SX" (có cột địa chỉ + phụ trách) để gán `role = "Cơ sở SX"`.
- Thiếu tên → điền mặc định `"Valued Customer"`.

**Kết luận quan trọng về công nghệ nền:** cổng COVCCI là **ExtJS** (các class `.x-grid`, `.x-grid-data-row`, `.x-grid-cell-inner`, `.x-column-header-text`). → DOM động, render bằng JS, có iframe/frame. Việc tự động hoá phải chờ lưới render (không phải HTML tĩnh) ⇒ nên dùng **trình duyệt thật điều khiển bằng Playwright**, không dùng `requests`/HTML parse thuần.

**Xuất dữ liệu (`popup.js`):** xuất **CSV** (có BOM UTF-8, mở Excel đọc tiếng Việt OK). Header:
```
Tên công ty | Chức vụ hoặc phòng | Họ và tên | Điện thoại | Email
```
Có lưu `chrome.storage.local`, chống trùng, cho sửa/xoá dòng, nút "Xoá tất cả", zoom UI. Tên file: `covcci-contacts.csv`.

**Hạn chế để nâng cấp:**
1. Phải thao tác tay từng công ty (login + mở hồ sơ + bấm nút).
2. Chỉ lấy khối liên hệ; **chưa lấy đủ** các trường bạn liệt kê (địa chỉ, SĐT công ty, ngành nghề kinh doanh) thành cột riêng.
3. Xuất CSV, chưa phải `.xlsx` nhiều sheet.
4. Không có vòng lặp danh sách MST, không auto login/logout.

---

## 5. Bảng field cần lấy (tổng hợp yêu cầu + selector gợi ý từ extension)

| Nhóm | Trường | Lấy? | Gợi ý selector / vị trí |
|---|---|---|---|
| Thông tin chung | Mã số thuế (MST) | ✅ | input theo label "Mã số thuế" |
| Thông tin chung | Tên tiếng Việt | ✅ | `input[id*="txtName_Vi"]` |
| Thông tin chung | Tên tiếng Anh | ❌ bỏ | — |
| Thông tin chung | Mã doanh nghiệp | ❌ bỏ | — |
| Thông tin chung | Địa chỉ | ✅ | input theo label "Địa chỉ" |
| Thông tin chung | Số điện thoại | ✅ | input theo label "Điện thoại" |
| Thông tin chung | Email | ✅ | `inputValueByLabel('Email', 'Thông tin chung')` |
| Người phụ trách C/O | Tên / SĐT / Email | ✅ | khối "Thông tin người phụ trách C/O" |
| Cột phải | Ngành nghề kinh doanh | ✅ | mục "Ngành nghề kinh doanh" |
| Các tab phụ | Toàn bộ bảng nhân sự/liên hệ/cơ sở SX | ✅ lấy hết | mọi `.x-grid` trên từng tab |

> Lưu ý: video gốc 640×360 nên vài nhãn tab nhỏ bị mờ — tên tab/label cụ thể cần xác nhận lại khi có quyền truy cập thật (xem file 02, mục Điều kiện tiên quyết).

---

## 6. Ghi chú quan trọng về quyền truy cập (đọc kỹ ở file 02)

Cơ chế đăng nhập **Username = Password = MST** nghĩa là chỉ dùng mã số thuế (thông tin công khai) để vào tài khoản. Việc tự động đăng nhập hàng loạt chỉ hợp lệ nếu đây là **tài khoản của chính bạn** hoặc **khách hàng đã uỷ quyền** cho bạn làm dịch vụ C/O. Kế hoạch ở file 02 được xây **trên giả định bạn có quyền hợp pháp với danh sách MST đó**, và cần bạn xác nhận trước khi chạy thật.
