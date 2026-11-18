# Dashboard Artifact

## Toạ độ

| | |
|---|---|
| Artifact | https://claude.ai/artifact/DfF1vLTE5U2Y78JKdsUqeq |
| Loại | Artifact type "Data" (dashboard), `GZLZthZ2sQjn7T16skfdeF` |
| Routine làm mới | `trig_01MyYff3GB5SqeppDvaXuXBp`, 20:00 VN Ba/Năm/Bảy |
| Repo routine clone | https://github.com/chinhnhpti013/VLgame (private) |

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

Sáu dataset, id trùng tên file JSON mà script sinh ra: `ky_quay`, `quy_luat`,
`quy_luat_chi_tiet`, `du_doan`, `boi_canh`, `backtest`.

Mỗi dataset trỏ tới một file đã upload:

```json
{"source": {"kind": "file", "url": "/_blob/<asset id>",
            "name": "ky_quay.json", "format": "json"}}
```

## Làm mới dữ liệu

1. Chạy script, có `out/*.json`.
2. Upload từng file: tool `Artifact`, `url` của artifact, `asset: true`,
   `file_path` trỏ tới file. **Một call cho mỗi file JSON** — không gộp được.
   Giữ lại `/_blob/<id>` mà mỗi call trả về.
3. `ArtifactData` `get` từng dataset để đọc `version` hiện tại.
4. `ArtifactData` `batch` sáu lệnh `update`, mỗi lệnh kèm `if_version` vừa đọc:

```json
{"source": {"kind": "file", "url": "/_blob/<id mới>",
            "name": "<tên>.json", "format": "json"},
 "updated": {"at": "<ISO 8601 có Z>", "by": "..."}}
```

Dùng `update`, **không** dùng `set`: `set` sẽ xoá title và description của
dataset. Đừng chạm vào `files/index.html` khi chỉ làm mới dữ liệu.

Không xoá asset cũ. Dung lượng không đáng kể, và phiên bản cũ của trang vẫn trỏ
vào chúng.

## Sửa trang

Trang tuân theo quy tắc **one-writer**: dòng đầu file là
`<meta name="dash-one-writer">`, nghĩa là mọi chữ cố định phải nằm trong HTML, và
script chỉ được ghi nội dung vào các phần tử có `data-draw="tên"`.

Hệ quả khi sửa:

- Ngoài phạm vi một drawing, script chỉ được đặt `class`, `style`, `hidden`,
  `open`, `disabled`, `checked`, `selected`, `value`, `tabindex`, `aria-*`.
  Ghi gì khác là lỗi và hệ thống sẽ báo.
- **Không viết câu khẳng định tĩnh về số liệu.** Câu "không kỳ nào trùng từ 4 số
  trở lên" từng nằm cứng trong HTML và sẽ sai ngay khi routine cập nhật. Đã đổi
  thành một `data-draw` đọc từ dataset `backtest`. Giữ nếp đó.
- Các script chạy trong scope riêng. Thứ dùng chung phải gắn vào `window` —
  trang này dùng `window.P6`.
- `dash.colors` trả về chuỗi dạng `var(--…)`. Presentation attribute của SVG
  không hiểu `var()`, nên phải dùng `.style('fill', …)` chứ không
  `.attr('fill', …)`. Đây là loại lỗi im lặng: hình vẽ ra nhưng không màu.
- Mỗi con số in ra phải có `data-source` (và `data-field` nếu lấy từ bảng) để
  người đọc tra được nguồn. Số nào do script tự tính thì phải là một
  `dash.calc`, không được tính ngầm.

Cách sửa: lấy `files/index.html` ra, sửa, kiểm cú pháp JS, rồi `set` lại kèm
`if_version`:

```bash
node --check <file js tách ra từ các khối script>
```

## Đổi script mà routine chạy

Routine clone repo rồi chạy `.claude/skills/power655/scripts/refresh_655.py`
trong checkout. **Push lên `main` là xong** — lần chạy kế tiếp dùng ngay bản mới,
không có bước đồng bộ nào phải làm tay.

### Kiến trúc cũ và lý do bỏ

Phiên bản đầu của routine tải script từ asset trên artifact, đối chiếu SHA-256
ghi trong prompt, rồi mới chạy. Ý tưởng là routine không bao giờ chạy code chưa
được chấp thuận. Nhưng bộ phân loại quyền của chế độ auto từ chối thẳng:

```
permission_denied Bash [classifier]: [Unauthorized Access]
```

Mẫu "tải file từ xa rồi thực thi" bị chặn kể cả khi đã kiểm hash, nên routine
sẽ bị chặn mọi lần. Đừng quay lại cách đó. Chạy script nằm trong checkout là mẫu
được cho phép, và repo cũng lo luôn chuyện phê duyệt code: thứ chạy là thứ đã
commit.

## Khi routine lỗi

```
RemoteTrigger action=list_runs trigger_id=trig_01MyYff3GB5SqeppDvaXuXBp
RemoteTrigger action=get_run_log session_id=<id>
```

### Đã gặp: proxy chặn vietlott.vn

Lần chạy thử đầu tiên trên môi trường cloud mặc định
(`env_01WjaMRHNqUSL6em59CQC4vj`) thất bại với:

```
RuntimeError: POST ServerSideFrontEndCreateRenderInfo that bai sau 4 lan:
<urlopen error Tunnel connection failed: 403 Forbidden>
```

Sandbox đi qua một proxy chỉ cho ra các domain trong allowlist, và vietlott.vn
không nằm trong đó. 403 ở đây là proxy từ chối lệnh CONNECT, không phải
vietlott.vn từ chối. Phải thêm `vietlott.vn` vào danh sách domain được phép của
môi trường cloud (trong phần cài đặt môi trường ở claude.ai/code, không sửa được
qua `RemoteTrigger`), hoặc dùng một môi trường cho phép domain đó.

Không có cách nào đi vòng từ phía script: proxy chặn ở tầng kết nối.

`post()` đã phân biệt sẵn hai loại thất bại — gặp `URLError` (DNS, refused,
timeout, proxy từ chối) là dừng ngay kèm câu "Khong ket noi duoc", chỉ retry với
`HTTPError`. Nên lần sau trường hợp này sẽ báo trong vài giây thay vì ~100 giây.

Danh sách runs trống **không** chứng minh routine chưa từng chạy — một lần fire
bị bỏ qua trước khi tạo session sẽ không để lại dòng nào. Kiểm bằng
`action=get` để xem `enabled` và `next_run_at`.
