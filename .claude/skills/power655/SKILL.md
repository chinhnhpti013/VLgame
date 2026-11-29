---
name: power655
description: Phân tích xổ số Vietlott Power 6/55 — tải kết quả các kỳ quay từ vietlott.vn, kiểm 25 quy luật thống kê so với mốc ngẫu nhiên Monte Carlo, chọn bộ số, backtest, và làm mới dashboard Artifact. Dùng skill này bất cứ khi nào người dùng nhắc đến Power 6/55, vietlott, kỳ quay, bộ số, số nóng, số gan, quy luật xổ số, tần suất con số, dashboard 6/55, hoặc muốn dự đoán / chọn số cho kỳ tiếp theo — kể cả khi họ chỉ nói "lấy kết quả mấy kỳ gần nhất", "xem số nào hay về", "tính lại dashboard" mà không gọi tên skill. Cũng dùng khi cần sửa script refresh_655.py hoặc đẩy dữ liệu mới lên dashboard của dự án này.
---

# Power 6/55

Dự án phân tích Vietlott Power 6/55: lấy dữ liệu thật từ vietlott.vn, kiểm các
"quy luật" dân gian bằng thống kê tử tế, và trình bày trên một dashboard Artifact.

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

Script tự làm trọn 5 bước: tải **các kỳ còn thiếu** vào kho
`data/kho_ky_quay.json`, kiểm 45 quy luật + Monte Carlo 1.500 lần, chọn 10 bộ
số đã lọc trùng, backtest 100 kỳ cho 5 chiến lược, ghi 8 file JSON + 1 CSV vào
`out/`. Mất 5–15 phút. Chỉ cần Python 3 stdlib.

Bước tải không còn lấy lại cả 200 kỳ: kho đã đầy thì chỉ 2–3 request là xong,
vì script dừng ở trang đầu tiên không có kỳ mới. Phân tích vẫn luôn chạy trên
`--draws` kỳ cuối của kho (mặc định 200), tức một cửa sổ trượt dần.

| Cờ | Dùng khi |
|---|---|
| `--quick` | chạy thử đường ống ~2 phút; số liệu **không dùng được** |
| `--full` | nghi dữ liệu kho sai hoặc thiếu; tải lại từ đầu, ~27 request |
| `--offline` | tính lại từ kho, không gọi mạng |
| `--draws N` | đổi cửa sổ phân tích |

Mọi seed ngẫu nhiên đều cố định (42 cho Monte Carlo, 7 cho chọn số, 11 cho
backtest), nên cùng dữ liệu vào sẽ cho cùng số liệu ra. Giữ nguyên các seed đó
khi sửa script — nếu không, số liệu sẽ nhảy mỗi lần chạy và người dùng không
phân biệt được đâu là kỳ mới, đâu là nhiễu.

## Ba việc hay gặp

**Thêm hoặc sửa một quy luật** → đọc `references/quy-luat.md`. Quy luật nằm
trong danh sách `RULES` của script; thêm vào cuối với mã mới (R26…) để không
làm lệch mã của các quy luật cũ trong dữ liệu lịch sử.

**Tải dữ liệu bằng tay, hoặc API đổi** → đọc `references/vietlott-api.md`.
Điều quan trọng nhất: **đừng tải hàng loạt các trang HTML kết quả.** Cloudflare
chặn sau ~18 request và trả 429 suốt nhiều giờ. Dùng endpoint ajaxpro mà chính
trang kết quả của vietlott gọi — 26 request là đủ 200 kỳ.

**Cập nhật dashboard** → đọc `references/dashboard.md`. Có đủ URL artifact, id
các dataset, và thứ tự các bước upload file rồi trỏ dataset sang file mới.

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

## Lịch quay

Power 6/55 quay 18:00 các ngày Thứ Ba, Thứ Năm, Thứ Bảy. Mã kỳ tăng liên tục
(01430 = 28/11/2026), nên kỳ tiếp theo là mã hiện tại + 1 vào ngày quay kế tiếp.

Dashboard được làm mới **thủ công**, ở máy của người dùng. Không có cron nào
chạy: đã thử routine cloud và phải bỏ vì proxy môi trường chặn vietlott.vn
(`references/dashboard.md` ghi đầy đủ). Nên sau mỗi kỳ quay, việc làm mới chỉ
diễn ra khi người dùng yêu cầu.

Khi họ yêu cầu, làm trọn cả ba bước, đừng dừng ở bước 1: chạy script, upload 8
file lên artifact rồi trỏ dataset sang file mới, và báo lại kết quả. Dữ liệu
nằm trong `out/` mà không được đẩy lên artifact thì dashboard vẫn hiển thị số cũ
— im lặng, không báo lỗi gì.
