# VLgame — phân tích Vietlott Power 6/55

Lấy kết quả các kỳ quay Power 6/55 từ vietlott.vn, kiểm những "quy luật" thường
được nhắc trong giới chơi xổ số, và so từng quy luật với mốc kỳ vọng nếu bộ số
hoàn toàn ngẫu nhiên.

**Kết luận của dự án: không quy luật nào có giá trị dự đoán.** Mỗi kỳ quay là
một phép lấy mẫu độc lập 6 trong 55 số. Backtest 100 kỳ cho cách chấm điểm mới
nhất và đúng nhất về phương pháp về *thấp hơn* mốc chọn bừa, và 12 thuật toán dự
báo không có cái nào hơn mốc ngẫu nhiên. Đây là một bài tập thống kê, không phải
hệ thống đánh số.

Số liệu cụ thể thay đổi sau mỗi kỳ quay nên README không nhắc lại chúng — xem
trang web, nơi mọi con số đọc trực tiếp từ dữ liệu.

## Trang web

**https://chinhnhpti013.github.io/VLgame/**

Trang tĩnh trong `docs/`, không dependency, không build. Sáu tab: kỳ quay, quy
luật, chọn số & backtest, 55 con số, thuật toán dự báo, và dữ liệu thô tải về.

Không có con số nào được viết tay vào HTML — tất cả đọc từ `docs/data/*.json`,
nên trang không thể nói sai sau một lần làm mới. Cả cửa sổ kỳ, kỳ tiếp theo và
số kỳ đã quay mà trang chưa có cũng do trang tự suy ra từ dữ liệu.

## Chạy

```bash
# làm mới: chỉ tải các kỳ còn thiếu rồi tính lại, 8–18 phút
python .claude/skills/power655/scripts/refresh_655.py --out out

# dựng dữ liệu cho trang web
python scripts/lam_trang.py

# xem thử trang ở máy
python -m http.server -d docs 8000      # http://localhost:8000
```

Python 3, chỉ dùng stdlib. Không có dependency ngoài.

Đường ống có 6 bước: tải các kỳ còn thiếu vào kho, kiểm 45 quy luật với mô phỏng
Monte Carlo 1.500 lần, chọn 10 bộ số đã lọc trùng, backtest 100 kỳ cho 5 cách
chọn, ghi JSON + CSV, rồi chạy 12 thuật toán dự báo đánh giá walk-forward.

| Cờ | Dùng khi |
|---|---|
| `--quick` | chạy thử đường ống ~2 phút; số liệu **không dùng được** |
| `--offline` | tính lại từ kho, không gọi mạng |
| `--full` | nghi kho sai hoặc thiếu; tải lại từ đầu, ~27 request |
| `--draws N` | đổi cửa sổ phân tích (mặc định 200) |
| `--no-ml` | bỏ bước 6 (12 thuật toán dự báo) |

Mọi seed ngẫu nhiên đều cố định (42 / 7 / 11), nên cùng dữ liệu vào cho cùng số
liệu ra. Không có chúng thì số liệu nhảy mỗi lần chạy và không ai phân biệt được
kỳ mới với nhiễu.

## Tự cập nhật bằng GitHub Actions

`.github/workflows/capnhat.yml` chạy đúng việc đó trên máy của GitHub:

- **tự động** 19:30 giờ VN các ngày Thứ Ba / Thứ Năm / Thứ Bảy, sau giờ quay 18:00
- **bằng tay** ở [tab Actions](../../actions/workflows/capnhat.yml) → *Run workflow*,
  hoặc bấm nút "Làm mới dữ liệu" trên trang web (nút đó mở đúng trang này)

Workflow tải các kỳ còn thiếu, chạy lại toàn bộ phân tích, commit
`data/kho_ky_quay.json` + `docs/data/`, rồi Pages tự dựng lại trang sau khoảng một
phút. Nếu không có kỳ mới, nó không commit gì.

Hai thứ phải đúng để nó chạy được:

1. **Settings → Actions → General → Workflow permissions** phải là
   *Read and write permissions*, nếu không bước commit sẽ đỏ.
2. Runner của GitHub phải ra được vietlott.vn.

### Nếu bị chặn

Bước "Tải và tính lại" đỏ với lỗi kết nối nghĩa là Cloudflare của vietlott không
cho IP datacenter của GitHub đi qua. Đây là rào đã từng chặn một routine cloud
trước đây, ở một môi trường khác. Khi đó:

- chạy `refresh_655.py` ở máy nhà rồi push `data/kho_ky_quay.json`
- workflow vẫn dùng được với input **offline** (*Run workflow* → bật `offline`):
  nó tính lại từ kho đã push và dựng `docs/data/`, không gọi mạng

Một lưu ý về lịch: GitHub có thể hoãn `schedule` vài phút đến vài chục phút vào
giờ cao điểm, và tự tắt workflow theo lịch nếu repo không có hoạt động nào trong
60 ngày. Bỏ một kỳ không mất gì — lần chạy sau tải bù hết, vì `fetch()` chỉ dừng
khi gặp một trang không còn kỳ mới.

Workflow này **không** cập nhật dashboard Artifact. Nó cần làm bằng tay.

## Dữ liệu sinh ra

13 file JSON + 1 CSV trong `out/`:

| File | Nội dung |
|---|---|
| `ky_quay.json` | các kỳ trong cửa sổ: mã kỳ, ngày, thứ, 6 số, số phụ, tổng, số chẵn, số ≤27 |
| `quy_luat.json` | 45 quy luật: số kỳ đúng, kỳ vọng ngẫu nhiên %, độ lệch, z, trọng số |
| `quy_luat_chi_tiet.json` | mỗi quy luật × mỗi kỳ, đúng hay sai |
| `du_doan.json` | 10 bộ số đã lọc trùng cho kỳ tiếp theo |
| `boi_canh.json` | mỗi số 1–55: độ gan, có nóng không, số lần về trong 50 và 200 kỳ |
| `backtest.json` | phân bố số con số trùng qua 100 kỳ backtest |
| `chien_luoc.json` | 5 cách chọn số trên cùng một bài kiểm tra |
| `ve_cuoc.json` | 2 bộ vé: độ phủ, mức trùng, xác suất ăn giải ba |
| `thuat_toan.json` | 12 thuật toán: trúng TB, log-loss, Brier, hạng TB, z, t, p, trọng số |
| `thuat_toan_chi_tiet.json` | 12 thuật toán × 55 con số: xác suất và thứ hạng |
| `xac_suat_so.json` | 55 con số: tần suất, xác suất mô hình, KTC Wilson, kiểm định |
| `kiem_dinh.json` | 5 kiểm định tổng hợp |
| `du_doan_ensemble.json` | 10 bộ số từ ensemble cho kỳ tiếp theo |
| `power655_200ky.csv` | bản CSV của các kỳ, mở bằng Excel |

`out/` không được git theo dõi: nó tạo lại được từ `data/kho_ky_quay.json` trong
vài phút mà không cần gọi mạng (`--offline`). Kho là thứ duy nhất cần giữ.

`scripts/lam_trang.py` copy 13 file đó sang `docs/data/` để trang web đọc, và
từ chối chạy nếu thiếu file hoặc JSON hỏng.

## Phương pháp, gọn

Mỗi quy luật là một hàm boolean trên bộ 6 số, có quyền nhìn lịch sử các kỳ
**trước** đó. Với mỗi kỳ trong 100 kỳ gần nhất, hàm được chấm hai lần: trên bộ
số thật, và trên 1.500 bộ số ngẫu nhiên đặt vào đúng bối cảnh lịch sử ấy. Hiệu
hai con số, chia cho sai số chuẩn, cho `z`.

`|z| < 2` nghĩa là không phân biệt được với ngẫu nhiên. Khi vài quy luật vượt
mức đó, con số phải đọc kèm số phép thử: mỗi phép thử có 4,55% khả năng cho
`|z| > 2` do thuần may rủi, nên với 45 quy luật, kỳ vọng là khoảng 2 dòng như
vậy. Thêm quy luật không làm phân tích mạnh hơn — nó chỉ tăng số phép thử.

Với 12 thuật toán dự báo, thước đo chính là **log-loss**, không phải số con số
trúng: số con số trúng chỉ nhìn 6 số đầu bảng và bỏ 49 số còn lại. Khi báo cáo
bảng xếp hạng phải tách hai hướng lệch — "hơn mốc 2σ" là chuyện phải đếm số phép
thử, còn "kém mốc 2σ" thì không phải may rủi, đó là cái giá của việc nhồi vào mô
hình một tín hiệu không tồn tại.

Chi tiết: [`references/quy-luat.md`](.claude/skills/power655/references/quy-luat.md)
và [`references/thuat-toan.md`](.claude/skills/power655/references/thuat-toan.md).

## Một ngoại lệ đã đo được

Có đúng một chỗ trong cả dự án mà một lựa chọn đổi được con số thật, và nó không
liên quan đến dự đoán: 10 vé **rời nhau** ăn giải ba ở khoảng 13,2% số kỳ, so với
khoảng 10% của 10 vé trùng nhau nhiều. Kỳ vọng tiền thắng không đổi, xác suất
jackpot không đổi — chỉ phân bố đổi, vì vé rời nhau không bao giờ cùng ăn cùng
trượt.

## Dashboard Artifact

https://claude.ai/artifact/DfF1vLTE5U2Y78JKdsUqeq (riêng tư)

Bản dashboard riêng tư, đọc 13 dataset, năm tab. Làm mới thủ công sau mỗi kỳ
quay: chạy `refresh_655.py` rồi upload 13 file JSON lên artifact và trỏ dataset
sang file mới. Đã thử dựng một routine cloud chạy tự động nhưng phải bỏ — proxy
của môi trường cloud chặn vietlott.vn. Lý do đầy đủ trong
[`references/dashboard.md`](.claude/skills/power655/references/dashboard.md).

## Thư mục

```
CLAUDE.md                       hướng dẫn cho Claude Code
README.md
.claude/skills/power655/        skill của dự án
  SKILL.md
  scripts/refresh_655.py        đường ống làm mới, 6 bước
  scripts/thuat_toan.py         bước 6: 12 thuật toán, chạy riêng được
  references/vietlott-api.md    API ajaxpro và bẫy Cloudflare
  references/quy-luat.md        45 quy luật và phương pháp thống kê
  references/thuat-toan.md      12 thuật toán dự báo và cách đánh giá
  references/dashboard.md       cấu trúc dashboard và cách cập nhật
.github/workflows/capnhat.yml    workflow tự cập nhật dữ liệu
scripts/lam_trang.py            out/ -> docs/data/
docs/                           trang web tĩnh (GitHub Pages)
  index.html
  data/*.json                   13 dataset + CSV, git theo dõi
out/                            dữ liệu sinh ra, .gitignore
data/kho_ky_quay.json           kho kỳ quay tích luỹ, git theo dõi
data/                           dữ liệu cũ, bản nhập tay
```

## Nguồn

Toàn bộ số liệu từ vietlott.vn, qua endpoint `ajaxpro` mà chính trang kết quả
của site gọi. **Đừng tải hàng loạt các trang HTML kết quả** — Cloudflare chặn
sau khoảng 18 request rồi trả 429 suốt nhiều giờ. Lần dựng dữ liệu đầu đã đối
chiếu 18 kỳ lấy từ hai đường truy cập khác nhau của site và khớp toàn bộ.

Trang này không bán gì và không khuyên ai mua vé. Xác suất jackpot của một bộ 6
số là 1/28.989.675, bất kể bộ số nào.
