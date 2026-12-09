# VLgame — phân tích Vietlott Power 6/55

Dự án lấy kết quả quay số Power 6/55 từ vietlott.vn, kiểm các "quy luật" bằng
thống kê có mốc so sánh, và trình bày trên một trang web tĩnh.

Mọi việc liên quan đến dữ liệu, quy luật, thuật toán dự báo, chọn số hay trang
web: **dùng skill `power655`** (`.claude/skills/power655/`). Skill có sẵn hai
script làm trọn đường ống và bốn file tham chiếu cho API, phương pháp thống kê,
12 thuật toán dự báo, và cấu trúc trang web.

Nơi hiển thị duy nhất là **https://chinhnhpti013.github.io/VLgame/**. Dashboard
Artifact đã bị bỏ ngày 09/12/2026 — đừng dựng lại, và đừng đề xuất đẩy dữ liệu
lên artifact.

## Nguyên tắc của dự án

Mỗi kỳ quay độc lập với mọi kỳ trước. Không quy luật nào trong dự án có giá trị
dự đoán, và backtest trong repo là bằng chứng cho điều đó.

Vì vậy, đừng bao giờ đưa ra một con số thực tế mà không đặt cạnh mốc kỳ vọng
ngẫu nhiên. "Quy luật đúng 83/100 kỳ" là vô nghĩa nếu 80% bộ số bất kỳ cũng
thoả nó. Khoảng cách giữa hai mốc mới là thông tin.

Có đúng một chỗ trong dự án mà một lựa chọn đổi được con số thật, và nó không
liên quan đến dự đoán: 10 vé rời nhau ăn giải ba ở ~13,2% số kỳ, so với ~9,0%
của 10 vé trùng nhau nhiều. Kỳ vọng tiền thắng và xác suất jackpot đều không
đổi. Nói được, nhưng luôn kèm hai câu "không đổi" đó.

Người dùng vẫn được quyền yêu cầu bộ số cho kỳ tiếp theo — cứ đưa, kèm bối cảnh
trên. Việc cần tránh là trình bày may rủi như thể là tín hiệu.

## Cấu trúc

```
.claude/skills/power655/     skill: SKILL.md, scripts/, references/
  scripts/refresh_655.py     đường ống 6 bước
  scripts/thuat_toan.py      bước 6: 12 thuật toán dự báo, chạy riêng được
scripts/lam_trang.py         copy out/*.json -> docs/data/ cho trang web
out/                         dữ liệu sinh ra (13 JSON + 1 CSV), .gitignore
docs/                        trang web tĩnh trên GitHub Pages
  index.html                 trang độc lập, không dependency, không build
  data/*.json                13 dataset + CSV, git theo dõi
data/kho_ky_quay.json        kho kỳ quay tích luỹ, git theo dõi
data/                        dữ liệu cũ, bản nhập tay
```

Kho là thứ duy nhất cần giữ: `out/` tạo lại được từ nó trong vài phút mà không
cần gọi mạng (`--offline`).

## Thường dùng

```bash
# làm mới: chỉ tải các kỳ còn thiếu rồi tính lại, 5-15 phút
python .claude/skills/power655/scripts/refresh_655.py --out out

# chạy thử đường ống, ~2 phút, số liệu không dùng được
python .claude/skills/power655/scripts/refresh_655.py --out out --quick

# tính lại từ kho, không gọi mạng
python .claude/skills/power655/scripts/refresh_655.py --out out --offline

# chỉ chạy lại 12 thuật toán dự báo, ~3 phút, không gọi mạng
python .claude/skills/power655/scripts/thuat_toan.py --out out

# dựng dữ liệu cho trang web, rồi xem thử ở máy
python scripts/lam_trang.py
python -m http.server -d docs 8000      # http://localhost:8000

# nghi kho sai hoặc thiếu: tải lại từ đầu, ~27 request
python .claude/skills/power655/scripts/refresh_655.py --out out --full
```

Chỉ cần Python 3 stdlib. Không có dependency ngoài.

## Vài cái bẫy đã gặp

**Đừng tải hàng loạt trang HTML kết quả của vietlott.** Cloudflare chặn sau ~18
request rồi trả 429 suốt nhiều giờ. Dùng endpoint ajaxpro — xem
`references/vietlott-api.md`.

**Giữ nguyên các seed ngẫu nhiên** trong script (42 / 7 / 11). Không có chúng,
số liệu nhảy mỗi lần chạy và không ai phân biệt được kỳ mới với nhiễu.

**Mười hai thuật toán dự báo không đổi được kết luận nào.** Thêm vào ngày
05/12/2026: tần suất, Bayes, Markov, Monte Carlo, trung bình trượt, làm trơn
hàm mũ, Poisson, logistic, random forest, LSTM, KNN, ensemble. Đánh giá
walk-forward 60 kỳ cho **0/12 thuật toán hơn mốc ngẫu nhiên** và 7/12 **kém
hơn** mốc ở mức ≥2σ về log-loss. Đó là kết quả đúng, không phải lỗi hiện thực —
xem `references/thuat-toan.md`. Khi báo cáo bảng xếp hạng, luôn tách hai hướng
lệch: "hơn mốc 2σ" là chuyện phải đếm số phép thử; "kém mốc 2σ" thì không phải
may rủi.

**Trên trang web, đừng viết câu khẳng định tĩnh về số liệu.** Lần cập nhật sau
sẽ làm câu đó thành sai. Mọi con số phải đọc từ `docs/data/*.json` lúc chạy —
xem `references/trang-web.md`. Kể cả số lượng: "25 quy luật" và "12 bộ số" từng
nằm cứng trong tiêu đề và thành sai ngay khi hai con số ấy đổi.

Ngoại lệ duy nhất cho phép số cố định: hằng số toán học của 6/55, như
1/28.989.675 hay phân bố 48,24 / 39,47 / 10,96 / 1,33% của một vé. Chúng không
phụ thuộc dữ liệu nên không bao giờ cũ.

## Trang web

Nơi hiển thị duy nhất: **https://chinhnhpti013.github.io/VLgame/** — trang tĩnh
trong `docs/`, GitHub Pages dựng từ nhánh `main` folder `/docs`. Một file
`index.html`, HTML + CSS + JS thuần, không CDN và không build step. Sáu tab, bốn
biểu đồ SVG tự vẽ. Chi tiết và các bẫy khi sửa: `references/trang-web.md`.

Repo đã **công khai** từ 09/12/2026 để Pages chạy được trên plan Free. Đừng
commit gì riêng tư vào đây nữa.

Hai quy tắc không được bỏ:

- **Không con số nào viết tay trong HTML.** Cửa sổ kỳ, kỳ tiếp theo và số kỳ
  đang chờ đều do JS suy ra từ `ky_quay.json` lúc mở trang, nên chúng không cũ
  đi giữa hai lần build.
- **Kiểm hai danh sách khớp nhau** khi thêm mục: mọi `id` mà JS gọi phải có
  trong HTML, và mọi field JS đọc phải có trong JSON. Cả hai đều là lỗi im lặng.

## Làm mới dữ liệu sau mỗi kỳ quay

Ba bước, chạy ở máy này:

1. `python .claude/skills/power655/scripts/refresh_655.py --out out` (8–18 phút)
   Script tự nhận ra kỳ nào chưa có và chỉ tải phần đó.
2. `python scripts/lam_trang.py` — copy 13 JSON sang `docs/data/`.
3. Commit + push. Pages dựng lại sau khoảng một phút.
4. Báo lại cho người dùng theo nguyên tắc ở trên: con số thực tế luôn đi kèm mốc
   kỳ vọng ngẫu nhiên.

Bỏ vài kỳ không mất gì: `fetch()` tải theo trang và chỉ dừng khi gặp một trang
không còn kỳ mới, nên lần chạy sau tải bù hết. Kho tích luỹ, và cửa sổ phân tích
luôn là 200 kỳ cuối của kho.

## Mốc hiện tại

- Trang web: https://chinhnhpti013.github.io/VLgame/ (công khai)
- Repo: https://github.com/chinhnhpti013/VLgame (công khai)
- Dữ liệu: cửa sổ 200 kỳ, 01235 (28/08/2025) → 01434 (08/12/2026)
- Kho: 205 kỳ trong `data/kho_ky_quay.json`, lớn dần sau mỗi lần làm mới
- Kỳ tiếp theo: 01435, Thứ Năm 10/12/2026
- Trang đọc 13 dataset. `quy_luat_chi_tiet` và `thuat_toan_chi_tiet` không có
  mục nào đọc — chúng ở đó để tải về từ tab "Dữ liệu".

## Tự động hoá: một lần thất bại, một lần chưa biết

**Đã bỏ — routine cloud của Claude, 18–19/11/2026.** Hai rào, cái thứ hai không
vượt được:

1. Routine tải script từ xa rồi chạy → bộ phân loại quyền chế độ auto từ chối
   thẳng (`[Unauthorized Access]`). Sửa được bằng cách clone repo và chạy script
   trong checkout.
2. Proxy của môi trường cloud chặn vietlott.vn
   (`Tunnel connection failed: 403 Forbidden`). Cần thêm domain vào allowlist
   egress của tổ chức — cài đặt của nền tảng, không sửa được từ script hay từ
   trong repo.

**Chưa biết — GitHub Actions, thêm 09/12/2026.** `.github/workflows/capnhat.yml`
chạy đường ống trên runner của GitHub: theo lịch 12:30 UTC (19:30 VN) các ngày
Ba/Năm/Bảy, hoặc bằng tay qua `workflow_dispatch`. Runner của GitHub là môi
trường khác, không đi qua proxy đã chặn ở trên.

Tính đến 09/12/2026 workflow **chưa chạy lần nào**, nên chưa biết Cloudflare của
vietlott có cho IP datacenter đi qua không. Đừng nói với người dùng là nó hoạt
động trước khi có một lần chạy xanh. Nếu bước "Tải và tính lại" đỏ vì lỗi kết
nối thì đó là Cloudflare, và đường lùi là chạy ở máy rồi push kho, cộng
`workflow_dispatch` với input `offline`.
