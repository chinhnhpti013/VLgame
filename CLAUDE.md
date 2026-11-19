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

Người dùng vẫn được quyền yêu cầu bộ số cho kỳ tiếp theo — cứ đưa, kèm bối cảnh
trên. Việc cần tránh là trình bày may rủi như thể là tín hiệu.

## Cấu trúc

```
.claude/skills/power655/     skill: SKILL.md, scripts/, references/
out/                         dữ liệu sinh ra (6 JSON + 1 CSV)
data/                        dữ liệu cũ, bản nhập tay
```

## Thường dùng

```bash
# làm mới toàn bộ, 5-15 phút
python .claude/skills/power655/scripts/refresh_655.py --out out

# chạy thử đường ống, ~2 phút, số liệu không dùng được
python .claude/skills/power655/scripts/refresh_655.py --out out --quick
```

Chỉ cần Python 3 stdlib. Không có dependency ngoài.

## Vài cái bẫy đã gặp

**Đừng tải hàng loạt trang HTML kết quả của vietlott.** Cloudflare chặn sau ~18
request rồi trả 429 suốt nhiều giờ. Dùng endpoint ajaxpro — xem
`references/vietlott-api.md`.

**Giữ nguyên các seed ngẫu nhiên** trong script (42 / 7 / 11). Không có chúng,
số liệu nhảy mỗi lần chạy và không ai phân biệt được kỳ mới với nhiễu.

**Trên dashboard, đừng viết câu khẳng định tĩnh về số liệu.** Routine sẽ cập
nhật dữ liệu và câu đó thành sai. Mọi con số phải là một `data-draw` đọc từ
dataset — xem `references/dashboard.md`.

**Đừng cho routine tải script từ xa rồi chạy.** Kiến trúc đầu tiên làm vậy (tải
từ artifact, kiểm SHA-256) và bị bộ phân loại quyền chặn thẳng với
`[Unauthorized Access]`. Routine giờ clone repo và chạy script trong checkout —
mẫu được cho phép, và push lên `main` là lần chạy kế tiếp dùng ngay bản mới.

## Mốc hiện tại

- Dashboard: https://claude.ai/artifact/DfF1vLTE5U2Y78JKdsUqeq (riêng tư)
- Repo: https://github.com/chinhnhpti013/VLgame (private)
- Routine: `trig_01MyYff3GB5SqeppDvaXuXBp`, 20:00 VN các ngày Ba/Năm/Bảy
- Dữ liệu: 200 kỳ, 01226 (07/08/2025) → 01425 (17/11/2026)

## Việc còn mở

Routine **đang bật nhưng vẫn thất bại**: proxy của môi trường cloud
`env_01WjaMRHNqUSL6em59CQC4vj` chặn vietlott.vn
(`Tunnel connection failed: 403 Forbidden`). Đã xác nhận hai lần, 18/11 và
19/11/2026. Mỗi lần chạy nó dừng sạch trong ~9 giây, không sửa gì trên
dashboard, và gửi một push notification.

Cần thêm `vietlott.vn` vào allowlist domain egress của môi trường cloud. Đây là
cài đặt của nền tảng, không sửa được từ phía script hay qua `RemoteTrigger`.
Chỗ cần tìm, theo tài liệu công khai: Organization settings → Capabilities →
Code execution → "Allow network egress", chọn tuỳ chọn cho danh sách domain
tuỳ ý — có thể cần quyền owner của tổ chức. Tài liệu không ghi rõ đường dẫn cho
từng môi trường riêng, nên có thể phải dò trong phần cài đặt môi trường ở
claude.ai/code.

Trong lúc đó, làm mới bằng tay ở máy local vẫn bình thường: chạy script rồi theo
các bước upload trong `references/dashboard.md`.
