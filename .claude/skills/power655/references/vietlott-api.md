# Lấy kết quả Power 6/55 từ vietlott.vn

## Kho kỳ quay: chỉ tải phần còn thiếu

`data/kho_ky_quay.json` là kho tích luỹ mọi kỳ đã tải, dạng
`[{"ky","date","n":[6 số],"b":số phụ}]` xếp theo mã kỳ tăng dần. Nó được git
theo dõi (khác `out/`, đang bị `.gitignore`), nên kho sống lâu hơn từng lần chạy.

`refresh_655.py` tải **từ trang mới nhất về**, và dừng ngay ở trang đầu tiên
không có kỳ nào mới:

```
trang  0: 8 ky doc duoc, 1 ky moi     <- có kỳ mới, tải tiếp
trang  1: 8 ky doc duoc, 0 ky moi     <- hết kỳ mới, dừng
```

Kho đã đầy và chưa có kỳ nào mới thì chỉ mất 2 request (1 lấy `ORenderInfo`,
1 lấy trang 0) thay vì 27. Sau mỗi kỳ quay, một kỳ mới nằm ở trang 0 nên vẫn
chỉ 3 request. Vì vậy đừng lo về Cloudflare trong vận hành thường ngày —
chuyện đó chỉ thành vấn đề khi tải lại từ đầu.

Ba cờ liên quan:

| Cờ | Tác dụng |
|---|---|
| (không có) | tải phần còn thiếu, dừng khi bắt kịp |
| `--full` | bỏ qua kho, tải lại đủ `--draws` kỳ (~27 request) |
| `--offline` | không gọi mạng, chỉ tính lại từ kho |
| `--cache ĐƯỜNG_DẪN` | đổi chỗ kho |

Kho lớn dần nhưng phân tích chỉ lấy `--draws` kỳ cuối (mặc định 200), nên số
liệu trên trang web luôn là một cửa sổ 200 kỳ trượt dần, không phải toàn bộ kho.

Mã kỳ tăng liên tục nên script kiểm được dữ liệu thiếu: lỗ hổng trong dãy mã
sẽ in cảnh báo `canh bao: thieu N ky trong day`. Thấy cảnh báo đó thì chạy
`--full` một lần.

## Điều cần biết trước

Các trang HTML kết quả (`/vi/trung-thuong/ket-qua-trung-thuong/655?id=01425`)
nằm sau Cloudflare. Tải tuần tự khoảng 18 trang là bị chặn, sau đó mọi request
trả **HTTP 429** kèm trang "Just a moment…" trong nhiều giờ, kể cả khi hạ xuống
14 request/phút. Đừng đi đường đó để lấy nhiều kỳ.

Đường dùng được là endpoint **ajaxpro** mà chính trang kết quả của vietlott gọi.
Nó không bị Cloudflare chặn, trả 8 kỳ mỗi request, nên 26 request là đủ 200 kỳ.

## Hai request

### 1. Lấy ORenderInfo

```
POST https://vietlott.vn/ajaxpro/Vietlott.Utility.WebEnvironments,Vietlott.Utility.ashx
X-AjaxPro-Method: ServerSideFrontEndCreateRenderInfo
Content-Type: text/plain; charset=UTF-8

{"SiteId":"main.frontend.vi"}
```

Trả `{"value":{...}}`. Lấy `value`, gán `SiteLang = "vi"`, dùng cho bước 2.

### 2. Lấy một trang kết quả

```
POST https://vietlott.vn/ajaxpro/Vietlott.PlugIn.WebParts.Game655CompareWebPart,Vietlott.PlugIn.WebParts.ashx
X-AjaxPro-Method: ServerSideDrawResult
Content-Type: text/plain; charset=UTF-8

{"ORenderInfo": <value ở bước 1>,
 "Key": "4eb6bee9",
 "GameDrawId": "",
 "ArrayNumbers": [["","",...18 chuỗi rỗng], ...5 mảng],
 "CheckMulti": false,
 "PageIndex": 0}
```

- `GameDrawId: ""` nghĩa là "Toàn bộ" — trả các kỳ mới nhất trước.
- `PageIndex` đếm từ 0, mỗi trang 8 kỳ. `PageIndex: 25` là kỳ thứ 201–208.
- `Key` là chuỗi hằng nhúng trong JS của trang. Nếu một ngày API trả lỗi, mở
  `/vi/trung-thuong/ket-qua-trung-thuong/winning-number-655` và tìm
  `ServerSideDrawResult(RenderInfo, '…'` trong mã nguồn để lấy giá trị mới.

Giãn khoảng 2 giây giữa các request (~30/phút). Mức này đã chạy ổn định.

Trả `{"value":{"HtmlContent":"<html của bảng>", ...}}`.

## Bóc dữ liệu từ HtmlContent

Mỗi kỳ là một `<tr>` theo dạng:

```html
<tr>
  <td>17/11/2026</td>
  <td><a href="...655?id=01425&nocatche=1">01425</a></td>
  <td><div class="day_so_ket_qua_v2">
    <span class="bong_tron ">06</span> ... <span class="bong_tron no-margin-right ">52</span>
    <span class="bong_tron-sperator">|</span>
    <span class="bong_tron no-margin-right">34</span>
  </div></td>
</tr>
```

Hai regex trong `scripts/refresh_655.py`:

```python
ROW_RE  = r'<td>(\d{2}/\d{2}/\d{4})</td>\s*<td><a href="[^"]*id=(\d{5})[^"]*"[^>]*>\d{5}</a></td>(.*?)</tr>'
BALL_RE = r'class="bong_tron[^"]*">\s*(\d{1,2})\s*</span>'
```

`BALL_RE` phải cho đúng **7** số: 6 số chính rồi số phụ. Số nào khác 7 là dấu
hiệu markup đã đổi — bỏ kỳ đó và báo, đừng đoán.

Kiểm tra tối thiểu cho mỗi kỳ: 6 số chính phải khác nhau đôi một và nằm trong
1–55. Script bỏ qua kỳ không đạt và in cảnh báo ra stderr.

## Đối chiếu

Mỗi kỳ cũng có trang riêng `…/655?id=<mã>`, dùng được cho **vài** kỳ lẻ để kiểm
chứng. Lần dựng dữ liệu đầu tiên đã đối chiếu 18 kỳ lấy từ hai đường này và
khớp toàn bộ. Khi nghi ngờ dữ liệu, kiểm 2–3 kỳ theo cách đó, đừng tải lại cả
200 kỳ bằng đường HTML.

## Lịch và mã kỳ

Quay 18:00 Thứ Ba, Thứ Năm, Thứ Bảy. Mã kỳ tăng liên tục, không nhảy: kỳ 01425
là 17/11/2026 (Thứ Ba). Dùng tính chất đó để phát hiện dữ liệu thiếu — 200 kỳ
liên tục phải có mã liên tiếp.
