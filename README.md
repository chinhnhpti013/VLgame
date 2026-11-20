# VLgame — phân tích Vietlott Power 6/55

Lấy kết quả 200 kỳ quay Power 6/55 gần nhất từ vietlott.vn, kiểm 25 "quy luật"
thường được nhắc trong giới chơi xổ số, và so từng quy luật với mốc kỳ vọng nếu
bộ số hoàn toàn ngẫu nhiên.

**Kết luận của dự án: không quy luật nào có giá trị dự đoán.** Mỗi kỳ quay là
một phép lấy mẫu độc lập 6 trong 55 số. Backtest trong `out/backtest.json` cho
0,560 số trùng mỗi kỳ, so với 0,655 của chọn bừa — thấp hơn, và chênh lệch nằm
trong sai số chuẩn ±0,067. Dự án này là một bài tập thống kê, không phải hệ
thống đánh số.

## Chạy

```bash
python .claude/skills/power655/scripts/refresh_655.py --out out
```

Python 3, chỉ dùng stdlib, 5–15 phút. Script tải dữ liệu, kiểm 25 quy luật với
mô phỏng Monte Carlo 1.500 lần, chọn bộ số cho kỳ tiếp theo, backtest 100 kỳ, và
ghi kết quả vào `out/`.

Thêm `--quick` để chạy thử đường ống trong ~2 phút (ít mẫu, số liệu không dùng
để kết luận).

## Dữ liệu sinh ra

| File | Nội dung |
|---|---|
| `out/ky_quay.json` | 200 kỳ: mã kỳ, ngày, thứ, 6 số, số phụ, tổng, số chẵn, số ≤27 |
| `out/quy_luat.json` | 25 quy luật: số kỳ đúng, kỳ vọng ngẫu nhiên, độ lệch, z |
| `out/quy_luat_chi_tiet.json` | 2.500 dòng: mỗi quy luật × mỗi kỳ, đúng hay sai |
| `out/du_doan.json` | 12 bộ số xếp hạng cao nhất cho kỳ tiếp theo |
| `out/boi_canh.json` | Mỗi số 1–55: độ gan, nóng/không, tần suất 50 và 200 kỳ |
| `out/backtest.json` | Phân bố số con số trùng qua 100 kỳ backtest |
| `out/power655_200ky.csv` | Bản CSV của 200 kỳ, mở bằng Excel |

## Dashboard

https://claude.ai/artifact/DfF1vLTE5U2Y78JKdsUqeq (riêng tư)

Bốn tab: 25 quy luật thực tế so với ngẫu nhiên, tần suất 55 con số theo cửa sổ
50/100/200 kỳ, bảng 200 kỳ lọc theo con số, và bộ số đề xuất kèm backtest.

Dashboard được làm mới thủ công sau mỗi kỳ quay: chạy `refresh_655.py` rồi đẩy 6
file JSON lên artifact. Đã thử dựng một routine cloud chạy tự động nhưng phải bỏ
— proxy của môi trường cloud chặn vietlott.vn. Lý do đầy đủ trong
`.claude/skills/power655/references/dashboard.md`.

## Phương pháp, gọn

Mỗi quy luật là một hàm boolean trên bộ 6 số, có quyền nhìn lịch sử các kỳ
**trước** đó. Với mỗi kỳ trong 100 kỳ gần nhất, hàm được chấm hai lần: trên bộ
số thật, và trên 1.500 bộ số ngẫu nhiên đặt vào đúng bối cảnh lịch sử ấy. Hiệu
hai con số, chia cho sai số chuẩn, cho `z`.

|z| < 2 nghĩa là không phân biệt được với ngẫu nhiên. Lần chạy gần nhất có 3
trong 25 quy luật vượt mức đó — đúng bằng mức dự kiến khi thử 25 giả thuyết cùng
lúc, nên không phải phát hiện.

Chi tiết: `.claude/skills/power655/references/quy-luat.md`.

## Thư mục

```
CLAUDE.md                       hướng dẫn cho Claude Code
.claude/skills/power655/        skill của dự án
  SKILL.md
  scripts/refresh_655.py        đường ống làm mới, 5 bước
  references/vietlott-api.md    API ajaxpro và bẫy Cloudflare
  references/quy-luat.md        25 quy luật và phương pháp thống kê
  references/dashboard.md       cấu trúc dashboard và cách cập nhật
out/                            dữ liệu sinh ra
data/                           dữ liệu cũ, bản nhập tay
```

## Nguồn

Toàn bộ số liệu từ vietlott.vn, qua endpoint `ajaxpro` mà chính trang kết quả
của site gọi. Lần dựng dữ liệu đầu đã đối chiếu 18 kỳ lấy từ hai đường truy cập
khác nhau của site và khớp toàn bộ.
