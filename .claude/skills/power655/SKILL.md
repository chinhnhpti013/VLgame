---
name: power655
description: Phân tích xổ số Vietlott Power 6/55 — tải kết quả các kỳ quay từ vietlott.vn, kiểm 25 quy luật thống kê so với mốc ngẫu nhiên Monte Carlo, chọn bộ số, backtest, và làm mới dashboard Artifact. Dùng skill này bất cứ khi nào người dùng nhắc đến Power 6/55, vietlott, kỳ quay, bộ số, số nóng, số gan, quy luật xổ số, tần suất con số, dashboard 6/55, hoặc muốn dự đoán / chọn số cho kỳ tiếp theo — kể cả khi họ chỉ nói "lấy kết quả mấy kỳ gần nhất", "xem số nào hay về", "tính lại dashboard" mà không gọi tên skill. Cũng dùng khi cần sửa script refresh_655.py hoặc routine chạy theo lịch của dự án này.
---

# Power 6/55

Dự án phân tích Vietlott Power 6/55: lấy dữ liệu thật từ vietlott.vn, kiểm các
"quy luật" dân gian bằng thống kê tử tế, và trình bày trên một dashboard Artifact.

## Nguyên tắc không được bỏ qua

Mỗi kỳ quay là một phép lấy mẫu độc lập 6 trong 55 số. Không có quy luật nào
trong dự án này có giá trị dự đoán, và backtest trong `out/backtest.json` là
bằng chứng cho điều đó: phương pháp chọn số cho ~0,67 số trùng/kỳ so với 0,655
của chọn bừa — chênh lệch nằm trong sai số.

Vì vậy, mọi kết quả đưa cho người dùng đều phải:

- Đặt con số thực tế **cạnh** mốc kỳ vọng ngẫu nhiên. Một quy luật "đúng 83/100
  kỳ" tự nó vô nghĩa nếu 80% bộ số bất kỳ cũng thoả nó. Khoảng cách giữa hai
  mốc mới là thông tin.
- Nói rõ rằng bộ số đề xuất là chọn cho vui, xác suất jackpot đúng bằng
  1/28.989.675 như mọi bộ số khác.
- Không dùng từ ngữ hàm ý con số nào "sắp về" hay "đang nóng nên dễ ra".

Người dùng vẫn được quyền yêu cầu bộ số — cứ đưa, kèm bối cảnh trên. Việc cần
tránh là trình bày may rủi như thể là tín hiệu.

## Làm mới toàn bộ dữ liệu

```
python .claude/skills/power655/scripts/refresh_655.py --out out
```

Script tự làm trọn 5 bước: tải 200 kỳ, kiểm 25 quy luật + Monte Carlo 1.500 lần,
chọn bộ số, backtest 100 kỳ, ghi 6 file JSON + 1 CSV vào `out/`. Mất 5–15 phút.
Thêm `--quick` để chạy thử đường ống trong ~2 phút (ít mẫu hơn, số liệu không
dùng được). Chỉ cần Python 3 stdlib.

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
| `quy_luat.json` | 25 quy luật: số kỳ đúng, kỳ vọng ngẫu nhiên %, độ lệch, z |
| `quy_luat_chi_tiet.json` | 2.500 dòng: mỗi quy luật × mỗi kỳ, đúng hay sai |
| `du_doan.json` | 12 bộ số xếp hạng cao nhất cho kỳ tiếp theo |
| `boi_canh.json` | Mỗi số 1–55: độ gan, có nóng không, số lần về trong 50 và 200 kỳ |
| `backtest.json` | Phân bố số con số trùng qua 100 kỳ backtest |
| `power655_200ky.csv` | Bản CSV của 200 kỳ, để mở bằng Excel |

## Đọc số liệu

`z` là độ lệch giữa thực tế và kỳ vọng ngẫu nhiên, chia cho sai số chuẩn.
|z| < 2 nghĩa là không phân biệt được với ngẫu nhiên.

Khi báo cáo rằng vài quy luật có |z| ≥ 2, luôn nói kèm: với 25 phép thử cùng
lúc, xác suất có ít nhất một kết quả |z| > 2 do thuần may rủi là khoảng 70%.
Thiếu câu đó, bảng số liệu sẽ bị đọc thành "đã tìm ra quy luật".

## Lịch quay

Power 6/55 quay 18:00 các ngày Thứ Ba, Thứ Năm, Thứ Bảy. Mã kỳ tăng liên tục
(01425 = 17/11/2026), nên kỳ tiếp theo là mã hiện tại + 1 vào ngày quay kế tiếp.

Có một routine cloud chạy 20:00 VN các ngày Ba/Năm/Bảy để tự làm mới dashboard:
`trig_01MyYff3GB5SqeppDvaXuXBp`. Routine clone repo
`github.com/chinhnhpti013/VLgame` rồi chạy `scripts/refresh_655.py` trong đó,
nên **push lên `main` là routine dùng ngay bản mới** — không có bước đồng bộ nào
phải làm tay.

Phiên bản đầu của routine tải script từ artifact rồi đối chiếu SHA-256 trước khi
chạy. Cách đó bị bộ phân loại quyền của chế độ auto từ chối (`[Unauthorized
Access]`): mẫu "tải file từ xa rồi thực thi" bị chặn kể cả khi đã kiểm hash.
Đừng quay lại kiến trúc đó. Chạy script nằm trong checkout là mẫu được cho phép.
