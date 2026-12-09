# 45 quy luật và cách đo chúng

## Ý tưởng

Người chơi xổ số hay nói về "quy luật": số lặp từ kỳ trước, số gan, cân bằng
chẵn lẻ, tổng 6 số… Mỗi câu như vậy là một giả thuyết kiểm được. Dự án này biến
chúng thành 45 hàm boolean và đo hai thứ cho từng hàm:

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
bộ 6 số thật bằng một bộ ngẫu nhiên, rồi kiểm cả 45 quy luật. Lặp 1.500 lần.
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

**Nhiều phép thử.** Mỗi phép thử có 4,55% khả năng cho |z| > 2 do thuần may rủi,
nên với 45 quy luật, số kết quả như vậy *dự kiến* là khoảng 2, và xác suất có ít
nhất một kết quả là trên 87%. Lần chạy ngày 29/11/2026 cho 4 kết quả (R05, R06,
R17, R42) — nhiều hơn 2 một chút, vẫn trong mức dự kiến, vì các quy luật không
độc lập với nhau: R05, R06 và R17 đều đo cùng một thứ theo ba cách. Luôn nói kèm
điều này, nếu không bảng số liệu sẽ bị đọc sai.

Thêm quy luật **không** làm phân tích mạnh hơn theo nghĩa dự đoán — nó chỉ làm
tăng số phép thử, nên càng phải nói rõ con số kỳ vọng. Trang web có một ô riêng
cho mức kỳ vọng ấy, tính bằng `0,0455 × số quy luật`.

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
| `hot10_15` | top 10 số về nhiều nhất trong 15 kỳ trước |
| `bonus1` | số phụ của kỳ liền trước |
| `pair5` | các cặp số từng về cùng nhau ≥5 lần trong lịch sử |
| `partner` | các số từng về cùng ≥5 lần với một số của kỳ liền trước |
| `tong_lo`, `tong_hi` | khoảng ±1σ của tổng 6 số, tính trên lịch sử |
| `tren_tb` | các số có tần suất lịch sử trên trung vị |
| `dec_hot` | 2 nhóm chục xuất hiện nhiều nhất trong 20 kỳ trước |
| `g` | độ gan: với mỗi số, bao nhiêu kỳ kể từ lần về gần nhất (nhìn lại 40 kỳ) |
| `bonus5` | các số phụ của 5 kỳ trước |

## Bốn nhóm

- **Lặp lại** (R01–R08, R22, R25–R27) — quan hệ với bộ số các kỳ trước.
- **Cân bằng** (R10–R13, R24, R34–R36, R41) — chẵn/lẻ, thấp/cao, tổng, phân tán.
- **Nóng / Gan** (R16–R19, R23, R30–R31, R42–R44) — tần suất và độ gan.
- **Hình dạng** (R09, R14, R15, R20, R21, R28–R29, R32–R33, R37–R38) — hình dạng
  bộ số trên dải 1–55.
- **Đồng hành** (R39, R40, R45) — các số hay về cùng nhau. Nhóm này thêm ngày
  29/11/2026 và là dạng quy luật trước đó chưa đo: nó nhìn quan hệ giữa các con
  số với nhau, không nhìn từng con số riêng lẻ.

Nhóm chỉ để đọc và lọc trên trang web, không ảnh hưởng tính toán.

## Thêm một quy luật

Thêm vào cuối danh sách `RULES` trong script, dạng
`(mã, tên tiếng Việt, nhóm, lambda c, k: ...)`:

- `c` là bộ 6 số đang xét (một `set`), `k` là bối cảnh ở trên.
- Dùng **mã mới** (R26, R27…). Đừng chèn giữa hay đánh số lại: mã nằm trong
  `quy_luat_chi_tiet.json` và trên trang web, đổi mã sẽ làm dữ liệu cũ vô nghĩa.
- Hàm chỉ được đọc `c` và `k`. Nhìn ra ngoài là rò rỉ tương lai.
- Giữ nó nhanh — mỗi hàm chạy 150.000 lần cho Monte Carlo, cộng 1,2 triệu lần
  nữa trong backtest.
- Cập nhật `NHOM` nếu muốn nó vào một nhóm có sẵn.

Sau khi thêm, chạy `--quick` trước để chắc đường ống không vỡ, rồi chạy đầy đủ.

## Chấm điểm: cộng log-tỷ-lệ, có hệ số tin cậy

Thang điểm cũ cộng *tỷ lệ đúng* của 10 quy luật đúng nhiều nhất. Nó sai ở chỗ
căn bản: quy luật đúng 83/100 kỳ được trọng số 0,83 dù kỳ vọng ngẫu nhiên của nó
cũng là 80% — tức nó không phân biệt được bộ số nào với bộ số nào, mà lại được
trọng số lớn nhất bảng. Thang cũ vì vậy ưu tiên đúng những quy luật vô dụng nhất.

Thang điểm hiện tại cộng log-tỷ-lệ, tức Naive Bayes trên các quy luật:

```
s     = z² / (z² + 4)                         hệ số tin cậy
w⁺    = log(thực tế / kỳ vọng)         · s    khi bộ số THOẢ quy luật
w⁻    = log((1−thực tế) / (1−kỳ vọng)) · s    khi bộ số KHÔNG thoả
điểm  = Σ w (mọi quy luật) + Σ log(p̂ₓ / (6/55)) · sₓ  (6 con số)
p̂ₓ    = (số lần về + 60 · 6/55) / (số kỳ + 60)
```

Ba điều hệ số `s` xử lý được mà thang cũ không:

- `s` bằng 0,06 khi |z| = 0,5 và 0,50 khi |z| = 2, nên quy luật không lệch khỏi
  ngẫu nhiên gần như không góp gì. Khoảng cách, chứ không phải tỷ lệ đúng, mới là
  thông tin — và `s` là chỗ nguyên tắc đó nằm trong code chứ không chỉ trong văn bản.
- Quy luật đúng **ít hơn** ngẫu nhiên cho `w⁺` âm, tức bị trừ điểm. Thang cũ
  không biểu diễn được chuyện đó.
- `p̂ₓ` co tần suất từng số về mốc 6/55 với độ mạnh tiên nghiệm 60 kỳ, nên một số
  về 30 lần trong 200 kỳ không được coi là "hơn" số về 14 lần nhiều hơn mức 200
  kỳ cho phép kết luận.

Quy luật nào có |w⁺ − w⁻| < 0,01 thì bỏ khỏi vòng lấy mẫu — nó không đổi được
thứ tự bộ số nào, và bỏ đi giúp vòng lấy mẫu nhanh lên nhiều lần. Lần chạy gần
nhất còn 30/45 quy luật.

**Và nó vẫn không hơn chọn bừa.** Thang này đúng về phương pháp hơn thang cũ,
nhưng cái nó chấm điểm vẫn là một biến ngẫu nhiên độc lập. Bảng 5 chiến lược ở
dưới là chỗ thấy điều đó.

## Lọc 10 bộ số rời nhau

Mỗi kỳ chọn ra 10 bộ. Bộ 1 là bộ điểm cao nhất trên cả 55 con số; mỗi bộ sau là
bộ điểm cao nhất **trong các con số chưa dùng**, lấy `samples/10` mẫu mỗi bộ.
10 bộ rời nhau hoàn toàn cần 60 con số mà chỉ có 55, nên bộ cuối được phép trùng
tối đa 1 con số với mỗi bộ đã chọn.

Lý do không xếp hạng rồi lấy 12 bộ đầu như trước: các bộ đầu bảng đều là biến thể
quanh vài con số điểm cao, nên 12 bộ cũ chỉ phủ 15 con số — gần như một vé nhân
bản 12 lần. Bản đã lọc phủ 54–55 con số.

Chênh lệch điểm giữa các bộ đầu bảng nhỏ hơn mức nhiễu, nên dùng chỗ tự do ấy để
phủ rộng bảng số thì có ích hơn. Có ích **ở một nghĩa cụ thể**, xem mục dưới.

## Mười vé rời nhau có thật sự khác không

Có, và đây là chỗ duy nhất trong cả dự án mà một lựa chọn đổi được con số thật.

Kỳ vọng số con số trúng cộng dồn của cả bộ vé **không** phụ thuộc vào việc các vé
có trùng nhau hay không — tính tuyến tính của kỳ vọng. Nhưng xác suất *có ít nhất
một vé ăn giải ba* thì phụ thuộc:

| Bộ vé | Phủ | Ăn giải ba |
|---|---|---|
| 10 vé đã lọc trùng | 54–55 số | ~13,3% số kỳ |
| 10 vé điểm cao nhất, không lọc | ~24 số | ~10% số kỳ |

Một vé ăn giải ba (trùng ≥3 số) ở 1,3329% số kỳ — 386.415 trong 28.989.675 bộ.
Mười vé rời nhau rải 6 số trúng ra 6 vé khác nhau nên gần như không bao giờ cùng
ăn cùng trượt, và đạt gần đúng mốc trần 10 × 1,3329% = 13,33%. Mười vé giống nhau
thì cùng ăn hoặc cùng trượt, mà phần lớn số kỳ là cùng trượt.

`danh_gia_ve()` đo đúng hai bộ vé của kỳ đang xét bằng 400.000 kỳ quay mô phỏng
(seed 23).

Hai điều phải nói kèm, nếu không mục này sẽ bị đọc thành "đã tìm ra cách thắng":

- **Kỳ vọng tiền thắng không đổi.** Rải vé đổi phân bố, không đổi trung bình.
- **Xác suất jackpot không đổi.** Với 10 vé khác nhau, xác suất có vé trúng cả 6
  số luôn là 10/28.989.675, dù các vé rời nhau hay trùng nhau.

Nói cách khác: rải vé làm tăng khả năng *ăn giải nhỏ*, không làm tăng khả năng
thắng lớn, và không liên quan gì đến dự đoán.

## Backtest 5 chiến lược

Với mỗi kỳ trong 100 kỳ: chạy lại 5 cách chọn số, chỉ dùng dữ liệu các kỳ trước,
rồi đếm số con số trùng kết quả thật. 10.000 mẫu/kỳ (thay vì 500.000) cho đủ độ
chính xác ở quy mô này.

| Mã | Cách chọn |
|---|---|
| S1 | chọn bừa — mốc so sánh thực nghiệm |
| S2 | 6 số nóng nhất 50 kỳ |
| S3 | 6 số gan nhất |
| S4 | điểm theo tần suất quy luật (thang cũ) |
| S5 | cộng log-tỷ-lệ có hệ số tin cậy (thang mới) |

Cả 5 chấm điểm trên **cùng một tập mẫu** của mỗi kỳ, nên chênh lệch giữa chúng
không lẫn với chênh lệch do lấy mẫu khác nhau. S2 và S3 không cần lấy mẫu.

Có S1 trong bảng là cố ý: mốc lý thuyết 0,655 là một con số, còn chọn bừa thực tế
trên đúng 100 kỳ này là một con số khác. Người đọc cần thấy cả hai để biết độ
rộng của nhiễu.

Mốc để so: 6 · 6/55 = **0,655** số trùng/kỳ nếu chọn bừa. Sai số chuẩn của
trung bình trên 100 kỳ khoảng 0,076, nên bất cứ kết quả trong khoảng 0,50–0,81
đều là "không khác ngẫu nhiên".

Lần chạy ngày 29/11/2026, trên 100 kỳ kết thúc ở kỳ 01430:

| Cách chọn | Số trùng/kỳ |
|---|---|
| chọn bừa | 0,68 |
| 6 số nóng nhất | 0,71 |
| 6 số gan nhất | 0,77 |
| thang điểm cũ | 0,73 |
| thang điểm mới | 0,60 |

Cả 5 nằm trong khoảng 0,50–0,81, tức không cách nào phân biệt được với may rủi.
Thang điểm mới — cái đúng nhất về phương pháp — về **thấp nhất** bảng. Đó không
phải lỗi của nó, cũng không phải bằng chứng rằng thang cũ tốt hơn: 0,60 và 0,73
cách nhau chưa tới hai sai số chuẩn.

Nếu lần chạy sau thang mới lên 0,80 và thang cũ xuống 0,55, đừng đổi phương pháp
theo. Đó chính là cái bẫy mà cả dự án này được dựng để chỉ ra.

Một lưu ý về `quy_luat` trong backtest: thang điểm dùng bảng quy luật tính trên
cả 100 kỳ, tức có một chút rò rỉ tương lai **có lợi** cho phương pháp. Để vậy là
cố ý: nếu đã ưu ái phương pháp mà nó vẫn không thắng được chọn bừa, kết luận
càng chắc.
