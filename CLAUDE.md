# VLgame — phân tích Vietlott Power 6/55

Dự án lấy kết quả quay số Power 6/55 từ vietlott.vn, kiểm các "quy luật" bằng
thống kê có mốc so sánh, và trình bày trên một dashboard Artifact.

Mọi việc liên quan đến dữ liệu, quy luật, chọn số hay dashboard: **dùng skill
`power655`** (`.claude/skills/power655/`). Skill có sẵn script làm trọn đường
ống và ba file tham chiếu cho API, phương pháp thống kê, và cấu trúc dashboard.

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
out/                         dữ liệu sinh ra (8 JSON + 1 CSV), .gitignore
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

**Trên dashboard, đừng viết câu khẳng định tĩnh về số liệu.** Lần cập nhật sau
sẽ làm câu đó thành sai. Mọi con số phải là một `data-draw` đọc từ dataset — xem
`references/dashboard.md`. Kể cả số lượng: "25 quy luật" và "12 bộ số" từng nằm
cứng trong tiêu đề và thành sai ngay khi hai con số ấy đổi.

## Làm mới dashboard sau mỗi kỳ quay

Quy trình là **thủ công, chạy ở máy này**. Một yêu cầu kiểu "làm mới dashboard
6/55" là đủ; các bước:

1. `python .claude/skills/power655/scripts/refresh_655.py --out out` (5–15 phút)
   Script tự nhận ra kỳ nào chưa có và chỉ tải phần đó.
2. Upload 8 file JSON trong `out/` lên artifact rồi trỏ 8 dataset sang file mới.
   `references/dashboard.md` ghi đủ từng bước và các bẫy.
3. Báo lại cho người dùng theo nguyên tắc ở trên: con số thực tế luôn đi kèm mốc
   kỳ vọng ngẫu nhiên.

## Mốc hiện tại

- Dashboard: https://claude.ai/artifact/DfF1vLTE5U2Y78JKdsUqeq (riêng tư)
- Repo: https://github.com/chinhnhpti013/VLgame (private)
- Dữ liệu: cửa sổ 200 kỳ, 01231 (19/08/2025) → 01430 (28/11/2026)
- Kho: 201 kỳ trong `data/kho_ky_quay.json`, lớn dần sau mỗi lần làm mới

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
