# Trang web

## Toạ độ

| | |
|---|---|
| Trang | https://chinhnhpti013.github.io/VLgame/ |
| Repo | https://github.com/chinhnhpti013/VLgame (công khai) |
| Pages | Deploy from a branch · `main` · folder `/docs` |
| Workflow | `.github/workflows/capnhat.yml` |

Repo được công khai ngày 09/12/2026 vì GitHub Pages chỉ chạy với repo công khai
trên plan Free; repo private cần Pro, và kể cả có Pro thì trang vẫn công khai —
publish riêng tư là tính năng của Enterprise Cloud. **Đừng commit gì riêng tư.**

Email thật của chủ repo nằm trong metadata các commit trước 09/12/2026. Commit
mới nên dùng địa chỉ `@users.noreply.github.com`.

## Cấu trúc

```
docs/index.html        toàn bộ trang: HTML + CSS + JS trong một file
docs/.nojekyll         để Pages phục vụ nguyên trạng, không qua Jekyll
docs/data/*.json       13 dataset + 1 CSV, git theo dõi
docs/data/meta.json    scripts/lam_trang.py sinh ra: tao_luc + danh sách file
scripts/lam_trang.py   copy out/*.json -> docs/data/
```

Không CDN, không npm, không build step. Mở `index.html` trực tiếp bằng `file://`
sẽ **không** chạy — trình duyệt chặn `fetch` file cục bộ. Phải qua một server:

```bash
python -m http.server -d docs 8000      # http://localhost:8000
```

Trang bắt lỗi này và hiện đúng câu hướng dẫn đó, nên nếu ai báo "trang trắng"
thì hỏi họ mở bằng cách nào trước khi đi tìm bug.

### Sáu tab

| id | Tab | Dataset đọc |
|---|---|---|
| `ky` | Kỳ quay | `ky_quay`, `xac_suat_so` |
| `ql` | Quy luật | `quy_luat` |
| `cs` | Chọn số & backtest | `chien_luoc`, `backtest`, `ve_cuoc`, `du_doan` |
| `cn` | 55 con số | `xac_suat_so`, `boi_canh` |
| `tt` | Thuật toán dự báo | `thuat_toan`, `kiem_dinh`, `du_doan_ensemble` |
| `dl` | Dữ liệu | `meta` |

Tab nằm trong hash: `#ql` mở thẳng tab Quy luật. `quy_luat_chi_tiet` (4.500
dòng) và `thuat_toan_chi_tiet` (660 dòng) **không** được mục nào đọc — chúng chỉ
để tải về từ tab Dữ liệu, nên trang không tải chúng và load nhẹ hơn.

## Quy tắc khi sửa trang

**Không viết câu khẳng định tĩnh về số liệu.** Lần cập nhật sau sẽ làm câu đó
thành sai. Câu "không kỳ nào trùng từ 4 số trở lên" từng nằm cứng trong HTML của
dashboard cũ và sai ngay ở lần cập nhật sau. Cả **số lượng** cũng là số liệu:
"25 quy luật" và "12 bộ số" từng nằm trong tiêu đề và thành sai khi hai con số
ấy đổi. Nay mọi con số đọc từ JSON lúc chạy, kể cả số đếm.

**Ngoại lệ duy nhất**: hằng số toán học của 6/55 — 1/28.989.675, và phân bố
48,24 / 39,47 / 10,96 / 1,33% của một vé. Chúng không phụ thuộc dữ liệu.

**Độ chính xác phải khớp giá trị trong JSON.** Dùng `raw(v)` (chỉ đổi `.` thành
`,`), đừng ép số chữ số thập phân: `thuat_toan.py` đã làm tròn sẵn — tần suất và
xác suất 2 chữ số, log-loss 5, p-value 4. Ép thêm chữ số là bịa ra độ chính xác
không có; ép bớt là nói sai.

**SVG không hiểu `var()` trong presentation attribute.** Phải
`style="fill:var(--acc)"`, không `fill="var(--acc)"`. Đây là lỗi im lặng: hình
vẽ ra bình thường nhưng không màu. Cùng một cái bẫy đã gặp ở dashboard cũ.

**Mốc kỳ vọng ngẫu nhiên phải nằm cạnh con số thực tế**, không nằm ở chú thích
cuối trang. Mỗi bảng có hàng `moc` hoặc mỗi biểu đồ có đường nét đứt. Đây là
nguyên tắc của dự án, không phải lựa chọn thẩm mỹ.

**Suy ra thời gian ở phía trình duyệt, không ở lúc build.** Cửa sổ kỳ, kỳ tiếp
theo, "số kỳ đã quay mà trang chưa có" đều tính từ `ky_quay.json` lúc mở trang.
Nếu tính lúc build rồi ghi vào `meta.json` thì chúng cũ đi trong im lặng giữa
hai lần build. Lịch quay là Thứ Ba / Thứ Năm / Thứ Bảy 18:00 giờ VN = 11:00 UTC;
hằng số đó là `NGAY_QUAY` và `GIO_QUAY_UTC` trong JS.

## Thêm một mục mới

Phải kiểm bằng tay **hai danh sách khớp nhau**, cả hai đều là lỗi im lặng nếu
lệch:

1. Mọi `id` mà JS gọi qua `$("#…")` có trong HTML, và không `id` nào trong HTML
   bị bỏ không.
2. Mọi field JS đọc (`r.ten_field`) có thật trong JSON.

Tháng 11/2026 trên dashboard cũ, tám ô màu legend thiếu hàm vẽ và hệ thống báo
`no_function` cho cả tám — không ai thấy cho đến khi chạy kiểm.

### Cách kiểm trước khi push

Ba bước, làm được hết ở máy. Tách JS ra rồi `node --check`:

```bash
python - <<'PY'
import io, re
js = re.findall(r'<script>(.*?)</script>', io.open('docs/index.html',encoding='utf-8').read(), re.S)[0]
io.open('/tmp/core.js','w',encoding='utf-8',newline='\n').write(js)
PY
node --check /tmp/core.js
```

Đối chiếu hai danh sách bằng regex:

```python
ids_html = set(re.findall(r'\bid="([^"]+)"', html))
ids_js   = set(re.findall(r'\$\("#([a-zA-Z0-9_\-]+)"\)', js))
# trừ các id do JS tạo động: b-<tab> và t-<tab> từ mảng TABS
used = set(re.findall(r'\br\.([a-z_][a-z0-9_]*)\b', js))   # so với keys của JSON
```

Và chạy thật hàm `ve(D)` trong Node với một DOM giả — đây là cách duy nhất bắt
được lỗi runtime mà `node --check` không thấy. Cắt IIFE và khối tự chạy ở cuối
`index.html`, nối với một shim chừng 40 dòng cài `document.createElement`,
`querySelector`, `textContent`, `innerHTML`, `appendChild`, `addEventListener`,
rồi gọi `dungTab(); ve(D)` với `D` đọc từ `docs/data/`. Lần dựng trang 09/12/2026
cách này bắt được 6 lỗi, trong đó có hàng mốc in ra `null/100` và nhãn "ngang
mốc" dán lên chính hàng mốc.

Shim nên `throw` khi gán `textContent = undefined` hoặc `appendChild(null)` —
đó là cách bắt lỗi, không phải cho qua. Lưu ý Node ≥21 có `navigator` sẵn nên
`global.navigator = {...}` không ăn; dùng `Object.defineProperty`.

Cuối cùng phục vụ thật và kiểm mã HTTP của trang cùng tất cả file dữ liệu — một
file thiếu chỉ hiện ra ở đây.

## Làm mới dữ liệu

```bash
python .claude/skills/power655/scripts/refresh_655.py --out out   # 8–18 phút
python scripts/lam_trang.py
git add -A && git commit -m "Làm mới dữ liệu sau kỳ XXXXX" && git push
```

Pages dựng lại sau khoảng một phút. `lam_trang.py` từ chối chạy nếu thiếu file
hoặc JSON hỏng — copy mù một file hỏng chỉ cho ra trang trắng mà không báo gì.

Bỏ vài kỳ không mất gì: `fetch()` trong `refresh_655.py` tải theo trang, 8 kỳ
mỗi trang, và chỉ dừng khi gặp một trang **không có kỳ mới nào** — không phải
dừng sau trang đầu. Nên lần chạy sau tải bù hết. `check_lien_tuc()` kiểm mã kỳ
tăng liên tục, nên lỗ hổng dữ liệu sẽ báo chứ không âm thầm.

## Panel "Làm mới dữ liệu"

Nằm ngay dưới thanh trạng thái, trên các ô KPI, nên hiện ở mọi tab. Nó nói trang
đang hiển thị đến kỳ nào, kỳ kế tiếp là kỳ nào ngày nào, và số kỳ đã quay mà
trang chưa có — con số đó lớn hơn 0 thì panel đổi sang `--warn` qua class
`refresh cu`.

Nút chính **mở trang workflow** trên GitHub, ở đó người dùng bấm *Run workflow*.
Nút phụ sao chép ba lệnh chạy ở máy, có đường dự phòng mở `<details>` ra khi
clipboard bị chặn.

**Nút không thể tự tải dữ liệu, và sẽ không bao giờ làm được.** Hai rào cứng:

1. `fetch('https://vietlott.vn/…')` từ `github.io` bị CORS chặn — vietlott không
   gửi `Access-Control-Allow-Origin`, nên trình duyệt không cho JS đọc kết quả.
2. Trang tĩnh không ghi được vào repo. Muốn ghi phải có token GitHub, mà token
   nhúng trong trang công khai thì ai cũng đọc được và chiếm được repo.

Đừng dựng lại ý tưởng này dưới dạng nào. Phiên bản duy nhất chạy được là một
proxy serverless giữ token (Cloudflare Worker, Vercel function) để trang gọi —
tức thêm hạ tầng và thêm một chỗ giữ bí mật, không phải thêm code vào trang.

Nhãn nút đổi sau khi bấm bằng cách bật/tắt `hidden` trên ba `span` chữ cố định
(`.rf-s1` / `.rf-s2` / `.rf-s3`), không ghi `textContent` — chữ cố định thuộc
HTML.

## Tự động hoá bằng GitHub Actions

`.github/workflows/capnhat.yml`: lịch `30 12 * * 2,4,6` (12:30 UTC = 19:30 VN,
sau giờ quay 18:00) cộng `workflow_dispatch` có input `offline`. Nó tải các kỳ
còn thiếu, chạy lại phân tích, dựng `docs/data/`, commit nếu có thay đổi.

Hai điều kiện:

1. **Settings → Actions → General → Workflow permissions** phải là *Read and
   write permissions*, nếu không bước commit đỏ. Workflow đã khai
   `permissions: contents: write` nhưng khai trong workflow chỉ **giảm** được
   quyền, không vượt được mức cài đặt của repo.
2. Runner của GitHub phải ra được vietlott.vn.

**Tính đến 09/12/2026 workflow chưa chạy lần nào.** Chưa biết Cloudflare của
vietlott có cho IP datacenter của GitHub đi qua không — đây là câu hỏi mở, và
đừng nói với người dùng là tự động hoá đã hoạt động trước khi có một lần chạy
xanh. Kiểm bằng:

```bash
curl -s "https://api.github.com/repos/chinhnhpti013/VLgame/actions/workflows/capnhat.yml/runs?per_page=5"
```

Nếu bị chặn: chạy `refresh_655.py` ở máy, push `data/kho_ky_quay.json`, rồi
*Run workflow* với `offline` bật — nó tính lại từ kho và dựng `docs/data/` mà
không gọi mạng.

GitHub có thể hoãn `schedule` vài phút đến vài chục phút vào giờ cao điểm, và tự
tắt workflow theo lịch nếu repo không có hoạt động nào trong 60 ngày.

## Lịch sử: dashboard Artifact, đã bỏ 09/12/2026

Dự án từng hiển thị trên một artifact loại "Data" (`DfF1vLTE5U2Y78JKdsUqeq`),
riêng tư, đọc 13 dataset, trang nằm trong database của artifact và dùng runtime
riêng (`dash.calc`, `dash.draw`, `data-draw`, quy tắc one-writer). Người dùng bỏ
nó ngày 09/12/2026 khi trang web lên, để chỉ còn một nơi hiển thị.

**Đừng đẩy dữ liệu lên artifact nữa, và đừng đề xuất làm vậy.** Ba bài học còn
giá trị:

- **Trang của artifact không copy sang web được.** Nó chạy trên runtime của
  artifact type; bỏ HTML đó lên Pages chỉ cho ra trang trắng vì không có `dash`
  nào tồn tại. Trang web hiện tại được viết mới từ đầu.
- **Routine cloud của Claude không chạy được**, thử 18–19/11/2026. Mẫu "tải
  script từ xa rồi thực thi" bị bộ phân loại quyền chế độ auto từ chối
  (`[Unauthorized Access]`) kể cả khi đã kiểm SHA-256; sửa được bằng cách clone
  repo. Nhưng proxy của môi trường cloud chặn vietlott.vn
  (`Tunnel connection failed: 403 Forbidden`) — cần allowlist egress của tổ
  chức, không sửa được từ script hay từ repo. Đó là rào không vượt được, và là
  lý do GitHub Actions đáng thử: runner của GitHub không đi qua proxy đó.
- **Nút trên trang không gọi được Python ở máy.** Đã kiểm trên artifact: iframe
  sandbox và CSP chặn `fetch`/`XMLHttpRequest`/WebSocket sang mọi host khác, kể
  cả `http://127.0.0.1`. Trên GitHub Pages thì chết ở CORS và ở chuyện không có
  token. Hai môi trường khác nhau, cùng một kết luận.

Routine `trig_01MyYff3GB5SqeppDvaXuXBp` còn tồn tại nhưng đã tắt
(`enabled: false`). API không xoá được routine, chỉ tắt được.
