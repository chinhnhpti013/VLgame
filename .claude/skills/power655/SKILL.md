---
name: power655
description: Phân tích xổ số Vietlott Power 6/55 — tải kết quả các kỳ quay từ vietlott.vn, kiểm 45 quy luật thống kê so với mốc ngẫu nhiên Monte Carlo, chọn bộ số, backtest, 12 thuật toán dự báo, và làm mới trang web của dự án. Dùng skill này bất cứ khi nào người dùng nhắc đến Power 6/55, vietlott, kỳ quay, bộ số, số nóng, số gan, quy luật xổ số, tần suất con số, trang 6/55, hoặc muốn dự đoán / chọn số cho kỳ tiếp theo — kể cả khi họ chỉ nói "lấy kết quả mấy kỳ gần nhất", "xem số nào hay về", "làm mới dữ liệu", "tính lại trang" mà không gọi tên skill. Cũng dùng khi cần sửa script refresh_655.py, sửa trang trong docs/, hay workflow cập nhật của dự án này.
---

# Power 6/55

Dự án phân tích Vietlott Power 6/55: lấy dữ liệu thật từ vietlott.vn, kiểm các
"quy luật" dân gian bằng thống kê tử tế, và trình bày trên một trang web tĩnh:
**https://chinhnhpti013.github.io/VLgame/**

Dashboard Artifact của dự án đã bị bỏ ngày 09/12/2026. Đừng đẩy dữ liệu lên
artifact và đừng đề xuất làm vậy — nơi hiển thị duy nhất là trang web trên.

## Nguyên tắc không được bỏ qua

Mỗi kỳ quay là một phép lấy mẫu độc lập 6 trong 55 số. Không có quy luật nào
trong dự án này có giá trị dự đoán, và `out/chien_luoc.json` là bằng chứng:
năm cách chọn số chạy trên cùng 100 kỳ cho 0,60 đến 0,77 số trùng/kỳ, so với
0,655 của chọn bừa. Sai số chuẩn là ±0,076, nên cả năm không phân biệt được
với may rủi — kể cả cách chấm điểm mới nhất và đúng nhất về phương pháp, vốn
về thấp nhất bảng.

Vì vậy, mọi kết quả đưa cho người dùng đều phải:

- Đặt con số thực tế **cạnh** mốc kỳ vọng ngẫu nhiên. Một quy luật "đúng 83/100
  kỳ" tự nó vô nghĩa nếu 80% bộ số bất kỳ cũng thoả nó. Khoảng cách giữa hai
  mốc mới là thông tin.
- Nói rõ rằng bộ số đề xuất là chọn cho vui, xác suất jackpot đúng bằng
  1/28.989.675 như mọi bộ số khác.
- Có **một** ngoại lệ đã đo được, và chỉ một: 10 vé rời nhau ăn giải ba ở
  ~13,2% số kỳ, so với ~9,0% của 10 vé đầu bảng trùng nhau nhiều. Kỳ vọng tiền
  thắng không đổi, xác suất jackpot không đổi — chỉ phân bố đổi. Được phép nói
  điều này, nhưng phải nói kèm hai câu "không đổi" đó, nếu không nó sẽ bị đọc
  thành "đã tìm ra cách thắng".
- Không dùng từ ngữ hàm ý con số nào "sắp về" hay "đang nóng nên dễ ra".

Người dùng vẫn được quyền yêu cầu bộ số — cứ đưa, kèm bối cảnh trên. Việc cần
tránh là trình bày may rủi như thể là tín hiệu.

## Làm mới dữ liệu

```
python .claude/skills/power655/scripts/refresh_655.py --out out
```

Script tự làm trọn 6 bước: tải **các kỳ còn thiếu** vào kho
`data/kho_ky_quay.json`, kiểm 45 quy luật + Monte Carlo 1.500 lần, chọn 10 bộ
số đã lọc trùng, backtest 100 kỳ cho 5 chiến lược, ghi 8 file JSON + 1 CSV vào
`out/`, rồi chạy 12 thuật toán dự báo (bước 6) ghi thêm 5 file JSON. Mất 8–18
phút. Chỉ cần Python 3 stdlib.

Bước tải không còn lấy lại cả 200 kỳ: kho đã đầy thì chỉ 2–3 request là xong,
vì script dừng ở trang đầu tiên không có kỳ mới. Phân tích vẫn luôn chạy trên
`--draws` kỳ cuối của kho (mặc định 200), tức một cửa sổ trượt dần.

| Cờ | Dùng khi |
|---|---|
| `--quick` | chạy thử đường ống ~2 phút; số liệu **không dùng được** |
| `--full` | nghi dữ liệu kho sai hoặc thiếu; tải lại từ đầu, ~27 request |
| `--offline` | tính lại từ kho, không gọi mạng |
| `--draws N` | đổi cửa sổ phân tích |
| `--no-ml` | bỏ bước 6 (12 thuật toán dự báo) |
| `--eval N` | bước 6: số kỳ walk-forward, mặc định 60 |

Chạy riêng bước 6, ~3 phút, không gọi mạng:

```
python .claude/skills/power655/scripts/thuat_toan.py --out out
```

Mọi seed ngẫu nhiên đều cố định (42 cho Monte Carlo, 7 cho chọn số, 11 cho
backtest), nên cùng dữ liệu vào sẽ cho cùng số liệu ra. Giữ nguyên các seed đó
khi sửa script — nếu không, số liệu sẽ nhảy mỗi lần chạy và người dùng không
phân biệt được đâu là kỳ mới, đâu là nhiễu.

## Bốn việc hay gặp

**Thêm hoặc sửa một quy luật** → đọc `references/quy-luat.md`. Quy luật nằm
trong danh sách `RULES` của script; thêm vào cuối với mã mới (R26…) để không
làm lệch mã của các quy luật cũ trong dữ liệu lịch sử.

**Tải dữ liệu bằng tay, hoặc API đổi** → đọc `references/vietlott-api.md`.
Điều quan trọng nhất: **đừng tải hàng loạt các trang HTML kết quả.** Cloudflare
chặn sau ~18 request và trả 429 suốt nhiều giờ. Dùng endpoint ajaxpro mà chính
trang kết quả của vietlott gọi — 26 request là đủ 200 kỳ.

**Thêm hoặc sửa một thuật toán dự báo** → đọc `references/thuat-toan.md`.
Mười hai thuật toán nằm trong `scripts/thuat_toan.py`; thêm vào cuối với mã mới
(A13…). Kết quả hiện tại: 0/12 hơn mốc ngẫu nhiên, 7/12 kém hơn mốc ở mức ≥2σ
log-loss. Khi báo cáo, tách rõ hai hướng lệch đó.

**Sửa hoặc cập nhật trang web** → đọc `references/trang-web.md`. Có cấu trúc
`docs/`, các quy tắc không được bỏ, cách kiểm trang trước khi push, và workflow
GitHub Actions.

## Bộ dữ liệu sinh ra

| File | Nội dung |
|---|---|
| `ky_quay.json` | 200 kỳ: mã kỳ, ngày, thứ, 6 số, số phụ, tổng, số chẵn, số ≤27 |
| `quy_luat.json` | 45 quy luật: số kỳ đúng, kỳ vọng ngẫu nhiên %, độ lệch, z, trọng số |
| `quy_luat_chi_tiet.json` | 4.500 dòng: mỗi quy luật × mỗi kỳ, đúng hay sai |
| `du_doan.json` | 10 bộ số đã lọc trùng cho kỳ tiếp theo |
| `boi_canh.json` | Mỗi số 1–55: độ gan, có nóng không, số lần về trong 50 và 200 kỳ |
| `backtest.json` | Phân bố số con số trùng qua 100 kỳ backtest |
| `chien_luoc.json` | 5 cách chọn số: số trùng TB/kỳ, số kỳ có trúng, mức cao nhất |
| `ve_cuoc.json` | 2 bộ vé: độ phủ, mức trùng, xác suất ăn giải ba |
| `power655_200ky.csv` | Bản CSV của 200 kỳ, để mở bằng Excel |
| `thuat_toan.json` | 12 thuật toán: trúng TB, log-loss, Brier, hạng TB, z, t, p, trọng số ensemble |
| `thuat_toan_chi_tiet.json` | 660 dòng: 12 thuật toán × 55 con số, xác suất và thứ hạng |
| `xac_suat_so.json` | 55 con số: Tần suất – Xác suất mô hình – Độ tin cậy – Kiểm định |
| `kiem_dinh.json` | 5 kiểm định tổng hợp: chi-square, Poisson, đếm |z|≥2, tổng, độ lặp |
| `du_doan_ensemble.json` | 10 bộ số từ ensemble cho kỳ tiếp theo |

Trang web đọc cả 13 file. `quy_luat_chi_tiet` và `thuat_toan_chi_tiet` không có
mục nào đọc chúng — chúng nằm đó để tải về từ tab "Dữ liệu", nên trang không tải
chúng và load nhẹ hơn.

`scripts/lam_trang.py` copy 13 file từ `out/` sang `docs/data/` và từ chối chạy
nếu thiếu file hoặc JSON hỏng.

## Đọc số liệu

`z` là độ lệch giữa thực tế và kỳ vọng ngẫu nhiên, chia cho sai số chuẩn.
|z| < 2 nghĩa là không phân biệt được với ngẫu nhiên.

Khi báo cáo rằng vài quy luật có |z| ≥ 2, luôn nói kèm con số kỳ vọng: mỗi phép
thử có 4,55% khả năng cho |z| > 2 do thuần may rủi, nên với 45 quy luật, số kết
quả như vậy dự kiến là khoảng 2. Thiếu câu đó, bảng số liệu sẽ bị đọc thành "đã
tìm ra quy luật".

Thêm quy luật không làm phân tích mạnh hơn — nó chỉ tăng số phép thử. Nếu người
dùng xin "phân tích sâu hơn", đừng hứa độ chính xác cao hơn; cái thêm được là
đo thêm nhiều dạng quy luật, và một cách chấm điểm đúng hơn về phương pháp.

Điều đó đúng cả với 12 thuật toán của bước 6. Log-loss là thước đo chính ở đó,
không phải số con số trúng: số con số trúng chỉ nhìn 6 số đầu bảng và bỏ 49 số
còn lại, nên sai số chuẩn của nó trên 60 kỳ là 0,094 — một thuật toán phải đạt
0,84 số trúng/kỳ mới ra khỏi mức 2σ.

## Lịch quay

Power 6/55 quay 18:00 các ngày Thứ Ba, Thứ Năm, Thứ Bảy. Mã kỳ tăng liên tục
(01431 = 01/12/2026), nên kỳ tiếp theo là mã hiện tại + 1 vào ngày quay kế tiếp.

Làm mới ở máy người dùng, ba bước — **đừng dừng ở bước 1**:

```bash
python .claude/skills/power655/scripts/refresh_655.py --out out   # 8–18 phút
python scripts/lam_trang.py
git add -A && git commit -m "Làm mới dữ liệu sau kỳ XXXXX" && git push
```

Dữ liệu nằm trong `out/` mà không qua `lam_trang.py` và không được push thì
trang vẫn hiển thị số cũ — im lặng, không báo lỗi gì.

Có một workflow GitHub Actions (`.github/workflows/capnhat.yml`) chạy đúng ba
bước đó theo lịch Ba/Năm/Bảy, nhưng tính đến 09/12/2026 nó **chưa chạy lần
nào**, nên chưa biết Cloudflare có cho runner của GitHub đi qua không. Đừng nói
với người dùng là tự động hoá đã hoạt động trước khi có một lần chạy xanh —
`references/trang-web.md` có lệnh kiểm.

Bỏ vài kỳ không mất gì: lần chạy sau tải bù hết, vì bước tải chỉ dừng khi gặp
một trang không còn kỳ mới.
