# Dashboard Artifact

## Toạ độ

| | |
|---|---|
| Artifact | https://claude.ai/artifact/DfF1vLTE5U2Y78JKdsUqeq |
| Loại | Artifact type "Data" (dashboard), `GZLZthZ2sQjn7T16skfdeF` |
| Routine làm mới | `trig_01MyYff3GB5SqeppDvaXuXBp`, 20:00 VN Ba/Năm/Bảy |
| Script trên artifact | asset `36e3c6f2ffb613fea7b9027d28c87b84` (`refresh_655.py.txt`) |
| SHA-256 script | `7b9b43d1315ade0c4a621847526b34a870ca7b20ec76b70a0a8ded39213d7ed0` |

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

Routine cố tình **không** chạy bản trong repo. Nó tải bản lưu trên artifact và
đối chiếu SHA-256 ghi trong prompt của chính nó, để không bao giờ chạy code chưa
được người dùng chấp thuận.

Nên khi sửa `scripts/refresh_655.py` mà muốn routine dùng bản mới, phải làm cả
ba việc, thiếu một việc là routine sẽ dừng với lỗi hash:

1. Copy script thành `refresh_655.py.txt` (đuôi `.py` bị từ chối upload) và
   upload lên artifact bằng `Artifact` + `asset: true`. Ghi lại asset id mới.
2. Tính `sha256sum` của script.
3. `RemoteTrigger` `update` routine, thay asset id và hash trong prompt.

Rồi cập nhật bảng toạ độ ở đầu file này.

## Khi routine lỗi

```
RemoteTrigger action=list_runs trigger_id=trig_01MyYff3GB5SqeppDvaXuXBp
RemoteTrigger action=get_run_log session_id=<id>
```

Hai nguyên nhân đáng nghi trước tiên: môi trường cloud chặn kết nối ra
vietlott.vn, hoặc script bị sửa ở một đầu mà hash không được cập nhật ở đầu kia.

Danh sách runs trống **không** chứng minh routine chưa từng chạy — một lần fire
bị bỏ qua trước khi tạo session sẽ không để lại dòng nào. Kiểm bằng
`action=get` để xem `enabled` và `next_run_at`.
