# CKADE — Bàn giao cuối ngày (29-12)

> Tài liệu này tóm tắt trạng thái dự án để bàn giao. Cập nhật tự động lúc 20:00 VN.
> Nhật ký từng thế hệ xem `docs/03-NANG-CAP-log.md`; kế hoạch gốc xem `docs/02`.

## 1. CKADE là gì
Công cụ tự động đăng nhập cổng C/O của VCCI (`covcci.com.vn`) theo quy tắc
**Username = Password = Mã số thuế**, mở hồ sơ doanh nghiệp, trích xuất thông
tin — **đích chính là PIC (người phụ trách / danh bạ liên hệ): tên, chức vụ,
SĐT, email** — rồi xuất Excel. Thay cho thao tác tay trong video gốc.

Phương án vận hành đã chốt: **Phương án B** — chạy trên máy của bạn bằng
Playwright. Phương án C (GitHub Actions) giữ trong repo nhưng tắt, làm dự phòng.

## 2. Kiến trúc (thư mục `src/`)
| Module | Vai trò | Trạng thái |
|--------|---------|-----------|
| `config.py` | Đọc cấu hình từ biến môi trường/.env tại lúc chạy | ✅ xong |
| `fields.py` | Bản đồ field → selector (ExtJS), nhãn, alias cột grid | ✅ (selector site thật CẦN XÁC NHẬN) |
| `login.py` | Đăng nhập MST=MST + `detect_login_result` (test riêng được) | ✅ logic; selector/CAPTCHA site thật CẦN XÁC NHẬN |
| `scrape.py` | Trích tên/field theo section + cào mọi `.x-grid` + ráp `scrape_profile` | ✅ xong, phủ test |
| `excel.py` | Xuất .xlsx đẹp, nhấn mạnh cột PIC, tô dòng lỗi | ✅ xong |
| `main.py` | Vòng lặp: login→cào→logout→checkpoint→Excel | ✅ xong |
| `utils.py` | logging, retry, delay, `Checkpoint` (resume) | ✅ xong |

## 3. Kiểm thử & độ chính xác
- **Toàn bộ test: xanh** (chạy `CKADE_CHROMIUM_EXECUTABLE=/opt/pw-browsers/chromium python3 -m pytest -q`).
- **Test tích hợp end-to-end** (`tests/test_simulation.py`): dựng COVCCI giả lập
  local (dữ liệu bịa), chạy đúng `main.run()` thật qua Chromium → login → cào →
  logout → Excel. Có case cố ý `login_fail`.
- **Ma trận accuracy** (`tests/mock_covcci/variants.py` + `scripts/accuracy_report.py`):
  nhiều biến thể hồ sơ giả có đáp án biết trước; chấm **% chính xác** theo field.
  Hiện: **100% trên 12 biến thể** (29/29 test), bám đúng cấu trúc thật Ext.Net.

## 4. Cách chạy

### a) Chạy MÔ PHỎNG (an toàn, bất kỳ lúc nào, không đụng site thật)
```bash
CKADE_CHROMIUM_EXECUTABLE=/opt/pw-browsers/chromium python3 scripts/run_simulation.py
CKADE_CHROMIUM_EXECUTABLE=/opt/pw-browsers/chromium python3 scripts/accuracy_report.py
```

### b) Chạy THẬT — chỉ trên máy BẠN, với tài khoản được phép
```bash
pip install -r requirements.txt
playwright install chromium            # trên máy bạn (ở đây đã có sẵn Chromium)
# tạo data/mst_input.csv: 1 cột MST (file này KHÔNG commit)
python -m src.main --input data/mst_input.csv --output data/output/ket_qua.xlsx
```
Tinh chỉnh qua biến môi trường: `CKADE_HEADLESS`, `CKADE_DELAY_MIN_S/MAX_S`,
`CKADE_MAX_MST_PER_RUN`, `CKADE_CHECKPOINT_PATH`, `CKADE_PROFILE_PATH`,
`CKADE_BLOCK_RESOURCES` (xem `src/config.py`).

### c) CHỈ kiểm tra đăng nhập (không cào PII) — thống kê tài khoản còn sống
```bash
# tk.csv: 1 cột MST các tài khoản CÔNG TY MÌNH sở hữu/được uỷ quyền
python -m src.main --check-logins --input tk.csv --output data/output/trang_thai.xlsx
```
Mỗi MST chỉ login → ghi trạng thái → logout ngay. Ra 1 sheet `KiemTraDangNhap`:
`MST | Trạng thái | Thời điểm | Ghi chú` (xanh=còn vào được, hồng=hết hiệu lực,
vàng=lỗi khác). Chỉ dùng cho tài khoản hợp lệ (mục 5).

## 5. ⚠️ Ranh giới — đọc trước khi chạy thật
Công cụ này chỉ được dùng với **tài khoản của chính bạn** hoặc **khách hàng đã
uỷ quyền rõ ràng** cho bạn làm dịch vụ C/O. Vì `covcci.com.vn` dùng mã số thuế
(thông tin công khai) làm mật khẩu, việc đăng nhập hàng loạt vào tài khoản của
các công ty **không phải của bạn/không uỷ quyền** là truy cập trái phép + thu
thập dữ liệu cá nhân của người khác. Danh sách dò từ dữ liệu hải quan (GACC)
**không phải** danh sách khách hàng và không nằm trong phạm vi hợp lệ.

## 6. Vòng tự nâng cấp hàng giờ (chạy nền)
Có một tác vụ hẹn giờ chạy **mỗi tiếng**: đo accuracy trên ma trận → sửa mọi
lỗi về 100% → **nhân đôi số biến thể** (case khó hơn) → ghi log Gen → commit/push.
**Chỉ chạy dữ liệu bịa**, không đụng site/tài khoản/GACC thật. Lịch sử tích luỹ
trong `docs/03-NANG-CAP-log.md`.

## 7. Còn treo (cần bạn hỗ trợ 1 lần)
1. ✅ **Trang Login đã xác nhận** (30-12): cổng chạy DotNetNuke/ASP.NET,
   **KHÔNG có CAPTCHA**, selector login đã chốt trong `login.py`. Auto-login OK.
2. ✅ **Trang hồ sơ đã xác nhận** (30-12): bạn tự đăng nhập tài khoản của mình
   rồi gửi outerHTML. Cổng là **DNN/ASP.NET + Ext.Net (ExtJS 4.x)**. Đã chốt
   selector THẬT trong `fields.py`/`scrape.py`: field đơn đọc value
   `input[id$="<suffix>-inputEl"]` (khớp hậu tố, không phụ thuộc tiền tố module;
   PIC = `txtContactPerson/Phone/Email`); lưới danh bạ (lãnh đạo ký, NV làm thủ
   tục C/O, cơ sở SX...) đọc qua **Ext store** — không cần bấm qua từng tab.
   → **Không còn gì treo về mặt kỹ thuật.**

## 8. Tình trạng tổng thể
Bộ khung + logic trích xuất (login + field + danh bạ) + xuất Excel + mô phỏng +
đo accuracy: **hoàn chỉnh và đã kiểm thử trên cấu trúc THẬT** (DNN/ASP.NET +
Ext.Net). Cả trang Login lẫn trang hồ sơ đều đã xác nhận selector; không còn
phần nào "giả định". Việc còn lại thuần về **VẬN HÀNH**: chạy trên máy bạn với
**tài khoản của chính bạn / khách đã uỷ quyền** (mục 5), đưa danh sách MST hợp
lệ vào `data/mst_input.csv` → thu được Excel (sheet `TongHop` + `DanhBa_PIC`).
