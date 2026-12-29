# 02 — Bàn giao kế hoạch dựng phần mềm CKADE

> Mục tiêu file: để bạn mở ra **duyệt toàn bộ** trước khi code thật nhiều hơn. Mỗi giờ lịch tự động sẽ **nâng cấp** file này thêm một thế hệ.

- Ngày lập: 2026-12-29 (giờ VN)
- Thế hệ hiện tại: **Gen 1** — xem lịch sử ở `docs/03-NANG-CAP-log.md`
- Nguồn: xem `docs/01-DAU-VAO-tong-hop.md`

## 📌 QUYẾT ĐỊNH ĐÃ CHỐT (bạn duyệt)

**Chọn Phương án B — chạy trên máy bạn (Playwright, không dùng GitHub Actions để vận hành).**

Lý do: lần chạy thật đầu tiên gần như chắc chắn cần sửa selector/kiểm tra CAPTCHA; chạy trên máy bạn cho phép bật trình duyệt có giao diện để debug trực tiếp, và dữ liệu cá nhân (tên/SĐT/email người phụ trách công ty) không phải đi qua hạ tầng GitHub. Phương án C (`.github/workflows/collect.yml`) vẫn được **giữ lại trong repo nhưng TẮT** (chỉ `workflow_dispatch` tay), để dùng sau này nếu cần "tắt máy vẫn chạy" — không xoá, chỉ chưa dùng.

**Sườn code (`src/`) đã dựng và đã chạy thử thật trong môi trường dev:**
- `config.py`, `fields.py`, `utils.py`, `excel.py` — đã viết đầy đủ, đã chạy qua test thật (pytest 4/4 pass).
- `login.py`, `scrape.py` — khung đúng luồng nhưng phần đọc DOM thật còn là **stub** (`NotImplementedError` có ghi rõ việc cần làm), vì cần xác nhận selector + CAPTCHA trên trang thật trước (xem mục C bên dưới) — **không code liều để tránh bị khoá tài khoản/IP**.
- `main.py` đã chạy thử end-to-end: mở Chromium thật, lặp qua danh sách MST giả, dừng đúng ở bước login (đúng chủ ý), ghi Excel ra 2 sheet đúng cấu trúc.

Việc còn lại trước khi chạy với dữ liệu thật: xem mục C (quyền truy cập) + G (checklist chuẩn bị) bên dưới.

---

## A. Mục tiêu (một câu)

Biến quy trình **thu thập dữ liệu hồ sơ doanh nghiệp trên `covcci.com.vn`** đang làm **bằng tay** (đăng nhập từng MST → cào hồ sơ + mọi tab → logout → MST kế) thành **tự động hoàn toàn**, chạy được **ngầm/không cần ngồi canh**, **xuất Excel**, và **toàn bộ miễn phí**.

## B. Yêu cầu bắt buộc (từ lời bạn nói)

1. **Đầu vào:** một file danh sách MST (bạn gửi sau). Mỗi MST dùng cho cả Username lẫn Password.
2. **Tự động:** login → cào → logout → lặp. Login lỗi thì bỏ qua, chạy tiếp.
3. **Dữ liệu:** đúng bảng field ở file 01 mục 5 (lấy tên tiếng Việt, bỏ tên tiếng Anh & mã DN; lấy hết các bảng tab phụ + ngành nghề KD).
4. **Đầu ra:** **Excel (.xlsx)** (kèm CSV fallback cho tương thích).
5. **Chi phí:** **FREE 100%**. GitHub chấp nhận được nhưng ưu tiên miễn phí.
6. **Môi trường chạy:** chạy trên máy / chạy ngầm / **tắt máy vẫn chạy** càng tốt.
7. **Bàn giao:** đề xuất phương án tối ưu + giải thích chi tiết **trước khi** code.

## C. ⚠️ Điều kiện tiên quyết — QUYỀN TRUY CẬP (cần bạn xác nhận)

Cơ chế `Username = Password = MST` chỉ dùng thông tin công khai để vào tài khoản. Trước khi chạy thật, cần bạn xác nhận:
- [ ] Danh sách MST là **tài khoản của bạn** hoặc **khách hàng đã uỷ quyền** cho bạn (dịch vụ C/O).
- [ ] Việc thu thập này **phù hợp điều khoản** của VCCI/COVCCI và pháp luật về dữ liệu.

Kế hoạch này xây trên giả định trên là **đúng**. Phần tự động sẽ có **giới hạn tốc độ (rate limit)**, **nghỉ giữa các request**, **không đăng ký tài khoản**, **không đoán mật khẩu** — chỉ đăng nhập các MST bạn cung cấp và cào dữ liệu hồ sơ của chính tài khoản đó.

---

## D. Ba phương án & khuyến nghị

### Phương án A — Nâng cấp extension hiện tại (bán tự động → tự động trong trình duyệt)
- Thêm: đọc danh sách MST, tự điền login, tự mở hồ sơ, tự duyệt tab, tự logout, lặp; xuất `.xlsx`.
- ✅ Tận dụng selector đã có; chạy đúng phiên đăng nhập của bạn; miễn phí.
- ❌ Phải **mở Chrome + bật extension + ngồi máy**; "tắt máy vẫn chạy" **không đạt**; tự động hoá đăng nhập trong extension dễ vỡ khi ExtJS đổi.

### Phương án B — Phần mềm chạy nền bằng Playwright (KHUYẾN NGHỊ) ⭐
- Script Python/Node điều khiển **Chromium thật (headless)**; đọc file MST; lặp login→cào→logout; xuất `.xlsx`.
- ✅ Tự động hoàn toàn, chạy ngầm, không cần mở Chrome tay; selector tái dùng từ extension; xử lý ExtJS tốt (chờ lưới render); **miễn phí** (Playwright + openpyxl đều free).
- ✅ Có thể lên lịch Windows (Task Scheduler) để "mở máy là chạy".
- ❌ "Tắt máy vẫn chạy" cần đẩy lên cloud (xem C bên dưới).

### Phương án C — Chạy trên GitHub Actions (tuỳ chọn: "tắt máy vẫn chạy")
- Đóng gói script B vào 1 repo (chính là **CKADE** này), chạy bằng **GitHub Actions** (cron). Khi tới giờ, GitHub tự dựng máy ảo chạy script, kết quả `.xlsx` để ở **Artifacts** để tải về.
- ✅ Thật sự **tắt máy vẫn chạy**; **miễn phí** trong hạn mức Actions (repo cá nhân: 2000 phút/tháng).
- ❗ Phải nạp **danh sách MST** vào repo/secret và chấp nhận dữ liệu C/O chạy qua hạ tầng GitHub. Cân nhắc quyền riêng tư; dùng **private repo** + **secret**, không commit dữ liệu thật.

**Khuyến nghị:** Dựng **lõi theo Phương án B** (Playwright, module hoá), rồi **cắm thêm C** (một file workflow Actions gọi đúng lõi đó) để đạt "tắt máy vẫn chạy". A giữ lại như công cụ kiểm tra tay / lấy nhanh 1 công ty.

---

## E. Kiến trúc đề xuất (Phương án B + C)

```
CKADE/  (repo này)
├─ src/
│  ├─ main.py            # điểm vào: đọc config + danh sách MST, chạy vòng lặp
│  ├─ login.py           # mở covcci.com.vn, đăng nhập MST=MST, kiểm tra thành/bại
│  ├─ scrape.py          # cào hồ sơ: thông tin chung + C/O + ngành nghề + mọi .x-grid tab
│  ├─ fields.py          # bản đồ field→selector (port từ extension content.js/popup.js)
│  ├─ excel.py           # ghi .xlsx (openpyxl): 1 sheet tổng + 1 sheet liên hệ
│  ├─ config.py          # đọc .env/ config: tốc độ, timeout, đường dẫn file MST
│  └─ utils.py           # retry, delay ngẫu nhiên, logging, checkpoint (chạy dở lần sau tiếp)
├─ data/
│  ├─ mst_input.csv      # (bạn nạp) danh sách MST — KHÔNG commit dữ liệu thật
│  └─ output/            # .xlsx kết quả
├─ reference-extension/  # extension gốc của bạn (đã kèm) để tra selector
├─ .github/workflows/
│  └─ collect.yml        # (tuỳ chọn C) cron chạy src/main.py, upload .xlsx artifact
├─ requirements.txt      # playwright, openpyxl
├─ .env.example          # mẫu cấu hình
└─ docs/                 # các file bàn giao này
```

**Luồng chạy `main.py` (pseudo, CHƯA code):**
```
đọc config + danh sách MST
mở trình duyệt Chromium (headless)
checkpoint = đọc tiến độ cũ (để chạy tiếp nếu lần trước dở)
cho mỗi MST chưa xử lý:
    try:
        ok = login(page, mst)            # Username=MST, Password=MST
        nếu không ok: ghi "login_fail", continue
        data = scrape_profile(page)      # dict các field + list liên hệ các tab
        lưu data vào buffer + checkpoint
        logout(page)
        nghỉ ngẫu nhiên 2–5s (rate limit)
    except lỗi:
        ghi log, chụp screenshot, continue
ghi Excel từ buffer
đóng trình duyệt
```

## F. Bản đồ field → selector (port từ extension, Gen 0 — sẽ tinh chỉnh)

| Field | Nguồn trong extension | Cần kiểm chứng thật |
|---|---|---|
| Tên tiếng Việt | `input[id*="txtName_Vi"]` | ✔ chắc |
| Email (TT chung) | `inputValueByLabel('Email', section 'Thông tin chung')` | ✔ |
| Người phụ trách C/O (tên/ĐT/email) | section 'Thông tin người phụ trách C/O' | ✔ |
| Bảng liên hệ/nhân sự | mọi `.x-grid` → `.x-grid-data-row` → `.x-grid-cell-inner` | ✔ |
| MST, Địa chỉ, SĐT công ty | theo label (cần xác nhận id/label chính xác) | ❓ cần login thật |
| Ngành nghề kinh doanh | mục cột phải (cần xác nhận selector) | ❓ cần login thật |
| Danh sách tab phụ | tên + thứ tự tab (video mờ) | ❓ cần login thật |

## G. Cần chuẩn bị gì (checklist cho bạn)

- [ ] **File danh sách MST** (CSV/Excel, 1 cột MST). Gửi mẫu 3–5 dòng để chốt định dạng.
- [ ] Xác nhận **quyền truy cập** (mục C).
- [ ] Chốt **cột Excel đầu ra** mong muốn (gợi ý ở mục H).
- [ ] Chọn môi trường chạy: (B) máy bạn chạy ngầm, hay (C) GitHub Actions "tắt máy vẫn chạy", hay cả hai.
- [ ] (Nếu C) đồng ý dùng **private repo + secret** cho danh sách MST.
- [ ] Cho 1 **ảnh chụp màn hình hồ sơ sau khi đăng nhập** (che phần nhạy cảm) để chốt selector các tab — vì video 640×360 bị mờ.

## H. Đề xuất cột Excel đầu ra (Gen 0)

**Sheet "TongHop" (mỗi công ty 1 dòng):**
`MST | Tên tiếng Việt | Địa chỉ | SĐT | Email | Người phụ trách C/O | SĐT C/O | Email C/O | Ngành nghề KD | Trạng thái (ok/login_fail)`

**Sheet "LienHe" (mỗi liên hệ 1 dòng, như extension):**
`MST | Tên công ty | Chức vụ/Phòng | Họ và tên | Điện thoại | Email`

## I. Rủi ro & cách xử lý

| Rủi ro | Xử lý |
|---|---|
| Quyền truy cập/ToS | Mục C: cần bạn xác nhận; chỉ chạy MST bạn uỷ quyền; rate limit |
| ExtJS render chậm/động | Playwright chờ selector; retry; chụp screenshot khi lỗi |
| Có **CAPTCHA** khi đăng nhập | Chưa rõ cổng có không → **cần kiểm chứng**; nếu có, auto login có thể bất khả thi → quay lại Phương án A (bán tự động) |
| Khoá tài khoản/IP khi login nhiều | Delay ngẫu nhiên, giới hạn số/giờ, checkpoint để chạy nhiều đợt |
| Thay đổi giao diện cổng | Tách selector ra `fields.py` để sửa 1 chỗ |
| Dữ liệu cá nhân (tên/SĐT/email người phụ trách) | Lưu nội bộ, private repo, không public |

## J. Câu hỏi cần bạn duyệt (sáng trả lời)

1. Chọn phương án nào làm chính: **B (chạy ngầm trên máy)**, **C (GitHub Actions, tắt máy vẫn chạy)**, hay **B+C**?
2. Ngôn ngữ lõi: **Python (Playwright + openpyxl)** — mình đề xuất; bạn OK chứ?
3. Cổng `covcci.com.vn` khi đăng nhập **có CAPTCHA không**? (quyết định auto login có khả thi)
4. Định dạng file MST bạn sẽ gửi (cột nào, có header không)?
5. Cột Excel đầu ra giữ như mục H hay chỉnh?

## K. Việc lịch mỗi giờ sẽ làm (nâng cấp dàn ý này)

Mỗi giờ (01:00–06:00 VN), một phiên Sonnet tự động sẽ: kéo repo → đọc file này → **nâng cấp 1 thế hệ** (chi tiết hoá selector/kiến trúc/kịch bản, thêm pseudo-code sâu hơn, bổ sung rủi ro & cách test, không chạy thật lên covcci.com.vn) → ghi vào `docs/03-NANG-CAP-log.md` → commit+push. Đến ~06:00 là có dàn ý đủ để bắt tay code.
