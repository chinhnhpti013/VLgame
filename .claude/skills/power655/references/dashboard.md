# Dashboard Artifact

## Toạ độ

| | |
|---|---|
| Artifact | https://claude.ai/artifact/DfF1vLTE5U2Y78JKdsUqeq |
| Loại | Artifact type "Data" (dashboard), `GZLZthZ2sQjn7T16skfdeF` |
| Repo | https://github.com/chinhnhpti013/VLgame (private) |
| Routine | `trig_01MyYff3GB5SqeppDvaXuXBp` — **đã tắt**, xem cuối file |

Trên artifact còn một asset `36e3c6f2ffb613fea7b9027d28c87b84`
(`refresh_655.py.txt`) từ kiến trúc cũ. Không còn gì tham chiếu tới nó; giữ lại
cũng vô hại, xoá được bằng `Artifact` action `delete` với id đó làm `path`.

Artifact ở chế độ riêng tư. Ai mở được nó thì đọc được cả 6 file dữ liệu đính
kèm, bất kể trang hiển thị bao nhiêu.

## Cấu trúc

Artifact loại "Data" không chứa trang do ta viết trong file published — trang và
dữ liệu nằm trong **database của artifact**, đọc/ghi bằng tool `ArtifactData`:

| Document | Nội dung |
|---|---|
| `dash/meta` | `{title, lang}` |
| `datasets/<id>` | một nguồn dữ liệu: title, description, `source`, `updated` |
| `files/index.html` | `{text: "<toàn bộ HTML của trang>"}` |

**Mười ba dataset**, id trùng tên file JSON mà script sinh ra: `ky_quay`,
`quy_luat`, `quy_luat_chi_tiet`, `du_doan`, `boi_canh`, `backtest`,
`chien_luoc`, `ve_cuoc`, `thuat_toan`, `thuat_toan_chi_tiet`, `xac_suat_so`,
`kiem_dinh`, `du_doan_ensemble`.

Hai dataset thêm ngày 29/11/2026:

| Dataset | Nội dung | Mục trên trang |
|---|---|---|
| `chien_luoc` | 5 cách chọn số × số trùng TB/kỳ qua 100 kỳ backtest | "Năm cách chọn số, cùng một bài kiểm tra" |
| `ve_cuoc` | 2 bộ vé × xác suất ăn giải ba, mô phỏng 400.000 kỳ | "Mười vé rời nhau hay mười vé giống nhau?" |

Năm dataset thêm ngày 05/12/2026, tất cả nằm trong tab **"Thuật toán dự báo"**
(`id="thuat-toan"`, tab thứ năm):

| Dataset | Nội dung | Mục trên trang |
|---|---|---|
| `thuat_toan` | 12 thuật toán × 4 thước đo + z, t, p, trọng số | "Xếp hạng theo log-loss" (biểu đồ `tt_chart` + bảng `tt_tbody`) |
| `xac_suat_so` | 55 con số × tần suất, xác suất mô hình, KTC Wilson, kiểm định | "Bảng phân tích xác suất" (biểu đồ `xs_chart` + bảng `xs_tbody`) |
| `kiem_dinh` | 5 kiểm định tổng hợp | "… kiểm định trên toàn bộ dữ liệu" (`kd_tbody`) |
| `du_doan_ensemble` | 10 bộ số từ ensemble | "Bộ số từ ensemble cho kỳ tiếp theo" (`en_pick`, `en_tbody`) |
| `thuat_toan_chi_tiet` | 660 dòng: 12 thuật toán × 55 con số | **chưa có mục nào đọc** — để tải về từ Sources |

Mỗi dataset trỏ tới một file đã upload:

```json
{"source": {"kind": "file", "url": "/_blob/<asset id>",
            "name": "ky_quay.json", "format": "json"}}
```

## Làm mới dữ liệu

1. Chạy script, có `out/*.json` — **13 file**, không còn 8.
2. Upload các file. Trên MCP server `claude-artifacts` thì là `upload_asset`,
   tối đa 10 file một call, nên 13 file là 2 call; kiến trúc cũ dùng tool
   `Artifact` với `asset: true` và một call cho mỗi file. Giữ lại
   `/_blob/<id>` mà mỗi call trả về.
3. `db_list` collection `datasets` để đọc `version` hiện tại của cả 13.
4. `db_write` 13 lệnh `update`, mỗi lệnh kèm `ifVersion` vừa đọc
   (tool cũ: `ArtifactData` `batch` với `if_version`):

```json
{"source": {"kind": "file", "url": "/_blob/<id mới>",
            "name": "<tên>.json", "format": "json"},
 "updated": {"at": "<ISO 8601 có Z>", "by": "..."}}
```

Dùng `update`, **không** dùng `set`: `set` sẽ xoá title và description của
dataset. Đừng chạm vào `files/index.html` khi chỉ làm mới dữ liệu.

Hai description có nhắc mã kỳ (`ky_quay`: "từ kỳ … đến kỳ …", `boi_canh`:
"tại thời điểm sau kỳ …") nên phải sửa kèm, nếu không chúng cũ đi trong im
lặng. Đó là chỗ duy nhất trong dataset có số liệu viết tay.

Không xoá asset cũ. Dung lượng không đáng kể, và phiên bản cũ của trang vẫn trỏ
vào chúng.

## Panel "Làm mới dashboard"

Thêm ngày 09/12/2026, nằm ngay dưới đoạn mở đầu, trên các ô KPI. Panel nói
dashboard đang hiển thị đến kỳ nào, kỳ kế tiếp là kỳ nào ngày nào, và **số kỳ
đã quay mà dashboard chưa có** — con số này chuyển màu `--color-warn` khi lớn
hơn 0. Hai nút chỉ sao chép vào clipboard: câu lệnh `refresh_655.py` và lời
nhắc `làm mới dashboard 6/55`.

Nút **không** chạy được gì. Đã kiểm: trang artifact ở trong iframe sandbox và
CSP chặn `fetch`/`XMLHttpRequest`/WebSocket sang mọi host khác, kể cả
`http://127.0.0.1`, nên không có đường nào để một cú nhấn trên trang gọi tới
Python ở máy. Đừng dựng lại ý tưởng "nút gọi local server" — nó chết ở tầng CSP,
không phải ở tầng code. Phía cloud thì đã chết ở proxy (xem cuối file).

Ba `dash.calc` mới, đều lấy `ky_quay` làm input: `ky_tiep_theo` (mã kỳ cuối + 1,
giữ số chữ số), `ngay_ky_tiep` (ngày quay đầu tiên sau kỳ cuối theo lịch
Ba/Năm/Bảy), `so_ky_cho` (đếm ngày quay đã qua 18:00 VN mà dữ liệu chưa có;
mốc tính là 11:00 UTC). Năm `data-draw`: `rf_ky`, `rf_ngay`, `rf_ky_tt`,
`rf_ngay_tt`, `rf_cho`.

Nhãn nút đổi sau khi nhấn bằng cách bật/tắt `hidden` trên ba `span` chữ cố định
(`.rf-s1` / `.rf-s2` / `.rf-s3`) — `hidden` là một trong các thuộc tính script
được phép ghi ngoài phạm vi drawing, nên cách này không phá one-writer. Đừng đổi
thành ghi `textContent`.

## Sửa trang

Trang tuân theo quy tắc **one-writer**: dòng đầu file là
`<meta name="dash-one-writer">`, nghĩa là mọi chữ cố định phải nằm trong HTML, và
script chỉ được ghi nội dung vào các phần tử có `data-draw="tên"`.

Hệ quả khi sửa:

- Ngoài phạm vi một drawing, script chỉ được đặt `class`, `style`, `hidden`,
  `open`, `disabled`, `checked`, `selected`, `value`, `tabindex`, `aria-*`.
  Ghi gì khác là lỗi và hệ thống sẽ báo.
- **Không viết câu khẳng định tĩnh về số liệu.** Câu "không kỳ nào trùng từ 4 số
  trở lên" từng nằm cứng trong HTML và sai ngay ở lần cập nhật sau. Đã đổi
  thành một `data-draw` đọc từ dataset `backtest`. Giữ nếp đó.
- Cả **số lượng** cũng là số liệu. "25 quy luật" và "12 bộ số" từng nằm cứng
  trong tiêu đề và thành sai ngay khi số quy luật lên 45 và số bộ số về 10.
  Nay là các `data-draw` đọc từ calc `so_quy_luat` / `so_bo_de_xuat`. Thêm quy
  luật hay đổi số bộ số thì trang tự theo, không phải sửa HTML.
- Ngoại lệ duy nhất cho phép số cố định: hằng số toán học của 6/55, như
  1/28.989.675 hay phân bố 48,24 / 39,47 / 10,96 / 1,33% của một vé. Chúng
  không phụ thuộc dữ liệu nên không bao giờ cũ. Mọi thứ khác phải là
  `data-draw` hoặc `dash.calc`.
- Các script chạy trong scope riêng. Thứ dùng chung phải gắn vào `window` —
  trang này dùng `window.P6`.
- `dash.colors` trả về chuỗi dạng `var(--…)`. Presentation attribute của SVG
  không hiểu `var()`, nên phải dùng `.style('fill', …)` chứ không
  `.attr('fill', …)`. Đây là loại lỗi im lặng: hình vẽ ra nhưng không màu.
- Mỗi con số in ra phải có `data-source` (và `data-field` nếu lấy từ bảng) để
  người đọc tra được nguồn. Số nào do script tự tính thì phải là một
  `dash.calc`, không được tính ngầm.

Cách sửa: lấy `files/index.html` ra, sửa, kiểm cú pháp JS, rồi ghi lại.

```bash
node --check <file js tách ra từ các khối script>
```

Trang nay đã khoảng 52 KB. `db_write` `set` cả file có nguy cơ vượt giới hạn
64 KB cho một call sau khi JSON escape, nên **dùng `db_str_replace`** trên
field `text`: mỗi khối một call, chỉ gửi phần thay đổi. Ngày 05/12/2026 tab
thứ năm được thêm bằng 6 call như vậy (CSS, ô KPI, nút tab, HTML của section,
các `dash.calc`, các `dash.draw`).

Thêm một mục mới thì phải kiểm bằng tay hai danh sách khớp nhau: mỗi
`data-draw` trong HTML có đúng một `dash.draw` đăng ký, và mỗi `data-source`
trỏ tới một dataset hoặc một `dash.calc` đã khai. Thiếu là lỗi im lặng —
tháng 11/2026 tám ô màu legend thiếu `dash.draw` và `runs` báo `no_function`
cho cả tám.

Độ chính xác của số in ra phải khớp với giá trị lưu trong JSON, vì marks so
chữ in với ô dữ liệu. `thuat_toan.py` đã làm tròn sẵn cho mục đích đó: tần
suất và xác suất 2 chữ số, log-loss 5, p-value 4. Cột `thong_ke` của
`kiem_dinh` có độ chính xác khác nhau theo từng dòng nên in nguyên giá trị
(`TT_RAW`), không ép số chữ số thập phân.

## Routine tự động: đã thử, đã bỏ

Ngày 18–19/11/2026 đã thử dựng một routine cloud chạy 20:00 VN các ngày
Ba/Năm/Bảy. Phải bỏ. Ghi lại ở đây để không ai mất thời gian làm lại từ đầu.

**Rào thứ nhất — classifier chặn.** Routine đầu tiên tải script từ asset trên
artifact, đối chiếu SHA-256 ghi trong prompt, rồi mới chạy. Ý tưởng là routine
không bao giờ chạy code chưa được chấp thuận. Bộ phân loại quyền của chế độ auto
từ chối thẳng:

```
permission_denied Bash [classifier]: [Unauthorized Access]
```

Mẫu "tải file từ xa rồi thực thi" bị chặn kể cả khi đã kiểm hash. Sửa được: cho
routine clone repo và chạy script trong checkout — mẫu đó được cho phép, và repo
cũng lo luôn chuyện phê duyệt code vì thứ chạy là thứ đã commit.

**Rào thứ hai — proxy chặn vietlott.vn.** Không vượt được. Môi trường cloud
`env_01WjaMRHNqUSL6em59CQC4vj` đi qua một proxy chỉ cho ra các domain trong
allowlist:

```
RuntimeError: Khong ket noi duoc tới https://vietlott.vn
(Tunnel connection failed: 403 Forbidden)
```

403 ở đây là proxy từ chối lệnh CONNECT, không phải vietlott.vn từ chối — ở máy
local thì bình thường. Phải thêm `vietlott.vn` vào allowlist egress của tổ chức
(theo tài liệu: Organization settings → Capabilities → Code execution → "Allow
network egress", chọn danh sách domain tuỳ ý; có thể cần quyền owner). Không sửa
được từ phía script, từ `RemoteTrigger`, hay từ trong repo: proxy chặn ở tầng
kết nối.

Routine `trig_01MyYff3GB5SqeppDvaXuXBp` vẫn tồn tại nhưng `enabled: false`, và
prompt của nó đã trỏ đúng vào repo. Nếu allowlist được mở, bật lại là chạy:

```
RemoteTrigger action=update trigger_id=trig_01MyYff3GB5SqeppDvaXuXBp
                body={"enabled": true}
```

API không xoá được routine, chỉ tắt được. Muốn xoá hẳn thì vào
https://claude.ai/code/routines

### Đọc log một lần chạy

```
RemoteTrigger action=list_runs trigger_id=trig_01MyYff3GB5SqeppDvaXuXBp
RemoteTrigger action=get_run_log session_id=<id>
```

Hai điều đã gặp khi dùng hai lệnh này. Log có thể trả về thiếu các event cuối
trong lúc session còn chạy — `list_runs` với `worker_status` và `last_event_at`
đáng tin hơn để biết đã xong chưa. Và danh sách runs trống **không** chứng minh
routine chưa từng chạy: một lần fire bị bỏ qua trước khi tạo session sẽ không để
lại dòng nào; kiểm bằng `action=get` để xem `enabled` và `next_run_at`.
