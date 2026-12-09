# VLgame — phân tích Vietlott Power 6/55

Dự án lấy kết quả quay số Power 6/55 từ vietlott.vn, kiểm các "quy luật" bằng
thống kê có mốc so sánh, và trình bày trên một dashboard Artifact.

Mọi việc liên quan đến dữ liệu, quy luật, thuật toán dự báo, chọn số hay
dashboard: **dùng skill `power655`** (`.claude/skills/power655/`). Skill có sẵn
hai script làm trọn đường ống và bốn file tham chiếu cho API, phương pháp thống
kê, 12 thuật toán dự báo, và cấu trúc dashboard.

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

**Trên dashboard, đừng viết câu khẳng định tĩnh về số liệu.** Lần cập nhật sau
sẽ làm câu đó thành sai. Mọi con số phải là một `data-draw` đọc từ dataset — xem
`references/dashboard.md`. Kể cả số lượng: "25 quy luật" và "12 bộ số" từng nằm
cứng trong tiêu đề và thành sai ngay khi hai con số ấy đổi.

## Hai nơi hiển thị, cùng một dữ liệu

Dự án có **hai** mặt tiền, và làm mới một cái không làm mới cái kia:

| | Cập nhật bằng |
|---|---|
| Trang web https://chinhnhpti013.github.io/VLgame/ | `lam_trang.py` rồi commit + push `docs/data/` |
| Dashboard Artifact (riêng tư) | upload 13 JSON lên artifact rồi trỏ 13 dataset |

Repo đã **công khai** từ 09/12/2026 để GitHub Pages chạy được trên plan Free.
Đừng commit gì riêng tư vào đây nữa.

Quy tắc của trang web giống dashboard: **không viết con số nào vào HTML.** Mọi
số phải đọc từ `docs/data/*.json` lúc chạy. Cửa sổ kỳ, kỳ tiếp theo và số kỳ
đang chờ đều do JS tự suy ra từ `ky_quay.json`, nên chúng không cũ đi giữa hai
lần build. Khi thêm mục mới, kiểm bằng tay hai danh sách khớp nhau: mọi `id` mà
JS gọi phải có trong HTML, và mọi field JS đọc phải có trong JSON — cả hai đều
là lỗi im lặng.

## Làm mới dashboard sau mỗi kỳ quay

Quy trình là **thủ công, chạy ở máy này**. Một yêu cầu kiểu "làm mới dashboard
6/55" là đủ; các bước:

1. `python .claude/skills/power655/scripts/refresh_655.py --out out` (5–15 phút)
   Script tự nhận ra kỳ nào chưa có và chỉ tải phần đó.
2. Upload 13 file JSON trong `out/` lên artifact rồi trỏ 13 dataset sang file
   mới. `references/dashboard.md` ghi đủ từng bước và các bẫy.
3. `python scripts/lam_trang.py` rồi commit + push `docs/data/` để trang web
   theo kịp. Pages tự dựng lại sau khoảng một phút.
4. Báo lại cho người dùng theo nguyên tắc ở trên: con số thực tế luôn đi kèm mốc
   kỳ vọng ngẫu nhiên.

## Mốc hiện tại

- Dashboard: https://claude.ai/artifact/DfF1vLTE5U2Y78JKdsUqeq (riêng tư)
- Repo: https://github.com/chinhnhpti013/VLgame (private)
- Dữ liệu: cửa sổ 200 kỳ, 01235 (28/08/2025) → 01434 (08/12/2026)
- Kho: 205 kỳ trong `data/kho_ky_quay.json`, lớn dần sau mỗi lần làm mới
- Kỳ tiếp theo: 01435, Thứ Năm 10/12/2026
- Dashboard đọc 13 dataset; tab thứ năm "Thuật toán dự báo" (05/12/2026) hiển
  thị bảng xếp hạng, bảng phân tích xác suất 55 con số, 5 kiểm định và bộ số
  ensemble. Panel "Làm mới dashboard" (09/12/2026) nằm trên các ô KPI, đếm số
  kỳ đã quay mà dashboard chưa có.

## Tại sao không có routine tự động

Đã thử và đã bỏ, ngày 18–19/11/2026. Hai rào chắn, cái thứ hai không vượt được:

1. Routine tải script từ artifact rồi chạy → bộ phân loại quyền chế độ auto từ
   chối thẳng (`[Unauthorized Access]`). Sửa được bằng cách cho routine clone
   repo và chạy script trong checkout.
2. Proxy của môi trường cloud chặn vietlott.vn
   (`Tunnel connection failed: 403 Forbidden`). Cần thêm domain vào allowlist
   egress của tổ chức — cài đặt của nền tảng, không sửa được từ script, từ
   `RemoteTrigger`, hay từ trong repo.

Routine `trig_01MyYff3GB5SqeppDvaXuXBp` còn tồn tại nhưng **đã tắt**
(`enabled: false`). Chi tiết trong `references/dashboard.md`. Nếu sau này
allowlist được mở, bật lại bằng `RemoteTrigger` `update` với
`{"enabled": true}` — prompt của nó vẫn đúng.
