# Mười hai thuật toán dự báo

File `scripts/thuat_toan.py`. Chạy cùng đường ống (`refresh_655.py` bước 6)
hoặc chạy riêng, không gọi mạng:

```bash
python .claude/skills/power655/scripts/thuat_toan.py --out out
python .claude/skills/power655/scripts/thuat_toan.py --out out --quick   # ~10 giây
```

## Giao ước chung

Mỗi thuật toán nhận `hist` = các kỳ **đứng trước** kỳ đang xét, trả về vector
xác suất `p[1..55]` với ràng buộc `sum(p) = 6`, vì mỗi kỳ quay có đúng 6 số.
Mốc so sánh là `p = 6/55 = 10,909%` cho mọi con số.

Ràng buộc `sum(p) = 6` là lý do bảng xác suất đọc được: một thuật toán không
thể "nâng" cả 55 con số lên, nó chỉ có thể dịch xác suất từ số này sang số
khác. Tổng độ lệch so với mốc luôn bằng 0.

Xác suất bị chặn trong `[0,4%, 45%]` (`PMIN`, `PMAX`) để log-loss không vỡ khi
một mô hình đẩy một con số về 0.

## Bảng thuật toán

| Mã | Thuật toán | Cách hiện thực |
|---|---|---|
| A01 | Tần suất xuất hiện | Đếm số lần về trên toàn bộ lịch sử, `p ∝ count` |
| A02 | Xác suất Bayes | Hậu nghiệm Beta–Binomial, tiên nghiệm quanh 6/55, độ mạnh τ=60 |
| A03 | Markov Chain | Bậc 1: `P(x về | y về kỳ trước)` lấy trung bình trên 6 số của kỳ trước, co dãn τ=40 |
| A04 | Monte Carlo | Rút vector tỷ lệ từ hậu nghiệm Dirichlet (40 lần), bốc 6 số không hoàn lại bằng mẹo Gumbel, loại kỳ có tổng ngoài ±1,5σ hoặc số chẵn ngoài 2–4 |
| A05 | Moving Average | Tần suất trong 25 kỳ gần nhất |
| A06 | Exponential Smoothing | λ=0,93; kỳ gần nhất trọng số 0,07, kỳ thứ 50 còn 0,002 |
| A07 | Poisson | λ từ 100 kỳ gần nhất, `p = 1 − e^(−λ/100)` |
| A08 | Logistic Regression | 10 đặc trưng, L2=1e−4, gradient descent toàn lô 40 vòng |
| A09 | Random Forest | 40 cây hồi quy, sâu 4, histogram 10 bin, bootstrap + 4 đặc trưng/nút |
| A10 | Neural Network (LSTM) | 1 lớp, 6 nơ-ron nhớ, trọng số dùng chung cho 55 con số, BPTT trên 40 kỳ cuối |
| A11 | K-Nearest Neighbors | 20 kỳ có trạng thái đi trước giống nhất, lấy tần suất các số về **ngay sau** chúng |
| A12 | Ensemble Learning | Hedge trực tuyến trên 11 thuật toán **cộng** một chuyên gia "mốc 6/55" |

Mười đặc trưng dùng cho A08/A09 (và 5 trong số đó cho A10): có trong kỳ liền
trước, có trong kỳ N−2, độ gan chuẩn hoá, tần suất 10 kỳ, tần suất 30 kỳ, tần
suất toàn kỳ, là số kề (±1) số của kỳ trước, độ mạnh bạn đồng hành, từng là số
phụ trong 5 kỳ, mật độ nhóm chục trong 20 kỳ.

### A12 là chỗ dễ đọc sai nhất

Ensemble ở đây **không** phải "trộn 11 mô hình để mạnh hơn". Nó là Hedge với
trọng số `∝ exp(−2 · tổng log-loss tích luỹ)`, và trong danh sách chuyên gia có
một chuyên gia hằng số `p = 6/55`. Thuật toán nào không đánh bại được mốc thì
trọng số tụt dần, và mốc chiếm phần. Vì không thuật toán nào đánh bại được mốc,
ensemble hội tụ **về** mốc. Cột `trong_so_moc` trong `thuat_toan.json` cho biết
mốc đang chiếm bao nhiêu phần trăm.

Đó là kết quả đúng, không phải lỗi. Nếu một ngày cột đó tụt xuống gần 0, việc
đầu tiên phải làm là đếm số phép thử đã chạy, không phải mở sâm-pa-nhơ.

## Walk-forward và chống rò rỉ

Đánh giá trên `--eval` kỳ cuối (mặc định 60). Với mỗi kỳ, mọi thuật toán chỉ
được đọc quá khứ, dự báo, rồi mới so với kết quả thật.

Ba mô hình học tham số (A08, A09, A10) được fit lại mỗi `--refit` kỳ (mặc định
12) thay vì mỗi kỳ — fit mỗi kỳ thì một lần chạy hết nửa tiếng. Cửa sổ fit luôn
kết thúc **trước** kỳ dự báo.

Hai chỗ rò rỉ tương lai dễ mắc nhất, cả hai đã chặn trong `prepare()`:

- `D.feat[i]` chỉ được đọc `sets[:i]`. Hàm `prepare` phát đặc trưng cho chỉ số
  `i` **trước** khi nạp `sets[i]` vào trạng thái, nên thứ tự hai việc đó trong
  vòng lặp là bất khả xâm phạm.
- A11 (KNN) tìm láng giềng trong `range(FIT_FROM, i)`, và lấy `D.sets[j]` làm
  kết quả — `sets[j]` là kỳ **đi sau** trạng thái `desc[j]`, nên `j < i` là đủ.

`D.sum_mu` / `D.sum_sd` tính trên toàn bộ cửa sổ, tức có nhìn tương lai một
chút. Chúng chỉ vào A04 làm biên chấp nhận của bộ lọc tổng, và biên đó rộng
±1,5σ nên ảnh hưởng không đo được. Nếu muốn sạch tuyệt đối thì tính lại theo
từng `i`.

## Bốn thước đo

| Thước đo | Mốc ngẫu nhiên | Ý nghĩa |
|---|---|---|
| `trung_tb` | 0,655 | số con số trùng khi lấy 6 số điểm cao nhất |
| `log_loss` | 0,34462 | log-loss Bernoulli trên cả 55 con số |
| `brier` | 0,097191 | Brier score |
| `hang_tb` | 28,0 | thứ hạng trung bình của 6 số thật trong bảng 55 số |

**Log-loss là thước đo chính**, và bảng được sắp theo nó. Lý do: `trung_tb` chỉ
nhìn 6 số đầu bảng và bỏ 49 số còn lại, nên nó ồn kinh khủng — sai số chuẩn của
nó trên 60 kỳ là 0,094, tức một thuật toán phải đạt 0,84 số trùng/kỳ mới ra
khỏi mức 2σ. Log-loss chấm cả hướng **và** độ tự tin, nên một mô hình "đoán
đúng nhưng tự tin quá" không ăn được, và một mô hình chỉ nhắc lại mốc 6/55 cũng
không mất gì.

`loi_ich_ll` = `mốc − log-loss của mô hình`, dương là tốt hơn mốc. `t_ll` là
thống kê t ghép cặp của đại lượng đó qua các kỳ.

Phương sai của `trung_tb` mỗi kỳ là siêu bội, không phải nhị thức:
`Var = 6·(6/55)·(49/55)·(49/54) = 0,5292`, `SD = 0,7275`. Dùng nhị thức sẽ cho
sai số chuẩn to hơn thực tế và làm mọi kết luận quá dè dặt.

## Bảng xác suất theo con số

`out/xac_suat_so.json`, 55 dòng, bốn khối cột đúng theo yêu cầu:

| Khối | Cột |
|---|---|
| Tần suất | `lan_ve`, `tan_suat` (%), `tan_suat_moc` = 10,909 |
| Xác suất mô hình | `xs_mo_hinh` (ensemble, %), `lech_mo_hinh` so với mốc |
| Độ tin cậy | `ci_lo`–`ci_hi` (khoảng Wilson 95%), `trong_moc` (0/1), `do_tin_cay` = (1−p)·100 |
| Kiểm định | `z`, `p_value`, `chi2_gop`, `ket_luan` |

Khoảng Wilson chứ không phải khoảng chuẩn: tỷ lệ ở đây nhỏ (~0,109) và n chỉ
vài trăm kỳ, chỗ mà công thức chuẩn lệch rõ.

`trong_moc = 1` nghĩa là khoảng tin cậy của tần suất thực tế **chứa** mốc
10,909% — tức con số đó không phân biệt được với một con số công bằng. Cột này
đáng đọc trước mọi cột khác.

## Năm kiểm định tổng hợp

`out/kiem_dinh.json`:

1. **Chi-square đồng đều 55 con số**, df=54. Kiểm thẳng giả thuyết "mọi số
   đồng xác suất".
2. **Phân tán Poisson**, `var/mean` của 55 số đếm, kỳ vọng 1,000.
3. **Số con số có |z| ≥ 2**, so với kỳ vọng 55 × 4,55% = 2,5 dòng do thuần may
   rủi. Dòng này tồn tại để chặn cách đọc "có 3 số lệch 2σ, vậy là có quy luật".
4. **Tổng 6 số trung bình**, so với kỳ vọng lý thuyết 168,0 (SD lý thuyết
   37,04 = `sqrt(6·252·49/54)`).
5. **Số trùng với kỳ liền trước**, so với 0,655 nếu hai kỳ độc lập. Đây là
   kiểm định trực tiếp nhất cho tính độc lập giữa các kỳ.

## Bộ số từ ensemble

`out/du_doan_ensemble.json`, 10 bộ. Điểm của một bộ = `Σ log(p_x / (6/55))`.
Vì ensemble gần như bằng mốc, điểm của mọi bộ gần như bằng nhau — nên tự do còn
lại được dùng để **phủ rộng bảng số**: bộ sau chỉ lấy từ các con số chưa dùng,
nên 9 bộ đầu rời hoàn toàn (10 bộ rời hoàn toàn cần 60 con số mà chỉ có 55, nên
bộ thứ 10 được trùng tối đa 1 số với mỗi bộ).

Đó là cùng một logic với `da_dang()` của `refresh_655.py`, và cùng một lý do:
mười vé rời nhau ăn giải ba ở ~13,2% số kỳ, so với ~9,0% của mười vé trùng nhau
nhiều. **Kỳ vọng tiền thắng không đổi, xác suất jackpot không đổi** — chỉ phân
bố đổi.

## Seed

101 Monte Carlo, 202 random forest, 303 LSTM, 404 chọn bộ số. Logistic dùng
gradient descent toàn lô nên không cần seed. Giữ nguyên bốn con số đó: đổi thì
số liệu nhảy mỗi lần chạy và không ai phân biệt được kỳ mới với nhiễu lấy mẫu.

## File sinh ra

| File | Dòng | Nội dung |
|---|---|---|
| `thuat_toan.json` | 12 | xếp hạng, 4 thước đo, z, t, p, trọng số ensemble |
| `thuat_toan_chi_tiet.json` | 660 | 12 thuật toán × 55 con số: xác suất, độ lệch, thứ hạng |
| `xac_suat_so.json` | 55 | bảng Tần suất – Xác suất mô hình – Độ tin cậy – Kiểm định |
| `kiem_dinh.json` | 5 | năm kiểm định tổng hợp |
| `du_doan_ensemble.json` | 10 | bộ số cho kỳ tiếp theo, từ ensemble |

Năm file này đã được nối lên dashboard ngày 05/12/2026, thành tab thứ năm
**"Thuật toán dự báo"**. Dashboard nay đọc 13 dataset. `thuat_toan_chi_tiet`
chưa có mục nào trên trang đọc nó — nó nằm đó để tải về từ Sources. Chi tiết
từng `data-draw` và các bẫy khi sửa trang: `dashboard.md`.

## Thêm một thuật toán thứ mười ba

Kế thừa `Model`, đặt `ma` tiếp theo (`A13`), viết `prob(self, D, i)` trả về
`norm6(...)`, rồi thêm vào danh sách `base` trong `danh_gia()`. Nếu nó phải học
tham số, đặt `refit = True` và viết `fit(self, D, upto, run)` — `upto` là chỉ số
kỳ đầu tiên **không** được dùng, `run` là số lần fit, dùng làm offset seed.

Thêm thuật toán không làm phân tích mạnh hơn. Nó chỉ tăng số phép thử: với 12
thuật toán, kỳ vọng số dòng có |z| ≥ 2 do thuần may rủi đã là 0,55. Con số đó
phải đi kèm mỗi lần báo cáo bảng xếp hạng.
