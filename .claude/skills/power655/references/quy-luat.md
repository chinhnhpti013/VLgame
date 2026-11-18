# 25 quy luật và cách đo chúng

## Ý tưởng

Người chơi xổ số hay nói về "quy luật": số lặp từ kỳ trước, số gan, cân bằng
chẵn lẻ, tổng 6 số… Mỗi câu như vậy là một giả thuyết kiểm được. Dự án này biến
chúng thành 25 hàm boolean và đo hai thứ cho từng hàm:

1. **Thực tế** — nó đúng ở bao nhiêu trong 100 kỳ gần nhất.
2. **Kỳ vọng ngẫu nhiên** — nó tự đúng ở bao nhiêu phần trăm nếu bộ số hoàn
   toàn ngẫu nhiên, trên **đúng bối cảnh lịch sử thật** đó.

Con số thứ hai là phần quan trọng. "Có ≥2 số trùng chữ số đuôi" đúng 83/100 kỳ
nghe như một phát hiện, cho đến khi biết rằng 80% mọi bộ 6 số cũng thoả nó —
đây là nghịch lý ngày sinh, không phải tính chất của máy quay.

## Đo kỳ vọng ngẫu nhiên

Monte Carlo, không phải công thức giải tích, vì nhiều quy luật phụ thuộc vào
lịch sử (số gan, số nóng, số lặp) nên không có dạng đóng gọn gàng.

Với mỗi kỳ trong 100 kỳ: giữ nguyên lịch sử thật của các kỳ **trước** nó, thay
bộ 6 số thật bằng một bộ ngẫu nhiên, rồi kiểm cả 25 quy luật. Lặp 1.500 lần.
Tỷ lệ đúng trên 150.000 lượt là kỳ vọng.

Cách này giữ đúng điều kiện: nếu kỳ 01380 có nhiều số gan, thì mẫu ngẫu nhiên
cho kỳ đó cũng đối diện đúng tập số gan ấy.

## Chuẩn hoá

```
p  = kỳ vọng (tỷ lệ)
sd = sqrt(100 · p · (1 − p))
z  = (số kỳ đúng − 100p) / sd
```

|z| < 2 → không phân biệt được với ngẫu nhiên.

**Nhiều phép thử.** Với 25 quy luật, xác suất có ≥1 kết quả |z| > 2 do thuần
may rủi là khoảng 70%. Lần chạy đầu cho đúng 3 kết quả như vậy (R05, R06, R17) —
tức là đúng mức dự kiến, không phải phát hiện. Luôn nói kèm điều này, nếu không
bảng số liệu sẽ bị đọc sai.

## Chống rò rỉ tương lai

Mỗi kỳ chỉ được xét bằng `sets[:i]`, tức các kỳ đứng trước nó. Dữ liệu gồm 200
kỳ nhưng chỉ phân tích 100 kỳ cuối, để kỳ sớm nhất được phân tích vẫn có 100 kỳ
lịch sử phía sau làm nền.

Đây là điều dễ làm sai nhất khi sửa script. Hàm nào nhận `hist` thì phải nhận
đúng phần lịch sử đã cắt, không phải cả mảng.

## Bối cảnh tính cho mỗi kỳ

`context(hist, bonus5)` dựng sẵn các tập để 25 hàm dùng chung, vì tính lại trong
từng hàm thì Monte Carlo sẽ chậm gấp nhiều lần:

| Khoá | Nghĩa |
|---|---|
| `p1`, `p2`, `p3` | bộ số của kỳ liền trước, N−2, N−3 |
| `u2`, `u3`, `u5`, `u10` | hợp các số đã về trong 2 / 3 / 5 / 10 kỳ trước |
| `adj` | các số kề (±1) số của kỳ liền trước |
| `hot15`, `hot20` | top 15 / 20 số về nhiều nhất trong 30 kỳ trước |
| `g` | độ gan: với mỗi số, bao nhiêu kỳ kể từ lần về gần nhất (nhìn lại 40 kỳ) |
| `bonus5` | các số phụ của 5 kỳ trước |

## Bốn nhóm

- **Lặp lại** (R01–R08, R22, R25) — quan hệ với bộ số các kỳ trước.
- **Cân bằng** (R10–R13, R24) — chẵn/lẻ, thấp/cao, tổng.
- **Nóng / Gan** (R16–R19, R23) — tần suất và độ gan.
- **Hình dạng** (R09, R14, R15, R20, R21) — hình dạng bộ số trên dải 1–55.

Nhóm chỉ để lọc trên dashboard, không ảnh hưởng tính toán.

## Thêm một quy luật

Thêm vào cuối danh sách `RULES` trong script, dạng
`(mã, tên tiếng Việt, nhóm, lambda c, k: ...)`:

- `c` là bộ 6 số đang xét (một `set`), `k` là bối cảnh ở trên.
- Dùng **mã mới** (R26, R27…). Đừng chèn giữa hay đánh số lại: mã nằm trong
  `quy_luat_chi_tiet.json` và trong dashboard, đổi mã sẽ làm dữ liệu cũ vô nghĩa.
- Hàm chỉ được đọc `c` và `k`. Nhìn ra ngoài là rò rỉ tương lai.
- Giữ nó nhanh — mỗi hàm chạy 150.000 lần cho Monte Carlo, cộng 1,2 triệu lần
  nữa trong backtest.
- Cập nhật `NHOM` nếu muốn nó vào một nhóm có sẵn.

Sau khi thêm, chạy `--quick` trước để chắc đường ống không vỡ, rồi chạy đầy đủ.

## Chọn bộ số

Lấy quy luật đúng nhiều nhất làm bộ lọc, lấy 10 quy luật đúng nhiều nhất làm
thang điểm:

```
điểm = Σ (tỷ lệ đúng của quy luật) cho mỗi quy luật trong top 10 mà bộ số thoả
      + 0,25 · điểm_trung_bình_của_6_con_số
điểm_của_một_số = tần suất 50 kỳ (chuẩn hoá) + 0,5 · tần suất toàn bộ + 0,3 · độ gan/20
```

Lấy 500.000 mẫu ngẫu nhiên, bỏ các bộ không thoả bộ lọc, xếp hạng phần còn lại.

Các trọng số này là tuỳ chọn, không phải suy ra từ lý thuyết nào. Đó chính là lý
do phải có backtest: để thấy cả cái thang điểm này cũng không hơn chọn bừa.

## Backtest

Với mỗi kỳ trong 100 kỳ: chạy lại đúng thuật toán chọn số, chỉ dùng dữ liệu các
kỳ trước, rồi đếm số con số trùng kết quả thật. 12.000 mẫu/kỳ (thay vì 500.000)
cho đủ độ chính xác ở quy mô này.

Mốc để so: 6 · 6/55 = **0,655** số trùng/kỳ nếu chọn bừa. Sai số chuẩn của
trung bình trên 100 kỳ khoảng 0,076, nên bất cứ kết quả trong khoảng 0,50–0,81
đều là "không khác ngẫu nhiên".

Lần chạy gần nhất: 0,670 số trùng/kỳ, cao nhất 3 số trùng trong một kỳ. Không có
lợi thế nào.

Một lưu ý về `quy_luat` trong backtest: thang điểm dùng bảng quy luật tính trên
cả 100 kỳ, tức có một chút rò rỉ tương lai **có lợi** cho phương pháp. Để vậy là
cố ý: nếu đã ưu ái phương pháp mà nó vẫn không thắng được chọn bừa, kết luận
càng chắc.
