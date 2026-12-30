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
  Hiện: **100%** _(số biến thể sẽ tăng theo cấp số nhân qua vòng tự nâng cấp — xem mục 6)_.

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
`CKADE_MAX_MST_PER_RUN`, `CKADE_CHECKPOINT_PATH` (xem `src/config.py`).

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
2. ⏳ **Trang hồ sơ (sau đăng nhập) — còn chờ**: cần bạn gửi outerHTML trang
   `/ho-so-chung-nhan-xuat-xu` (hoặc trang mở 1 hồ sơ) khi đã đăng nhập, để chốt
   selector các FIELD thật (tên, địa chỉ, SĐT, email, người phụ trách C/O, danh
   bạ liên hệ). Hiện phần này còn giả định — có thể không phải ExtJS.

## 8. Tình trạng tổng thể
Bộ khung + logic trích xuất + xuất Excel + mô phỏng + đo accuracy: **hoàn chỉnh
và đã kiểm thử**. Chỉ còn "đổ bê tông" phần DOM đăng nhập thật sau khi xác nhận
selector/CAPTCHA (mục 7). Khi có danh sách hợp lệ, chỉ việc thay input là chạy.
