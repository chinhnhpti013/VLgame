#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lam moi du lieu Power 6/55 cho dashboard.

Chay:  python refresh_655.py [--out DIR] [--draws 200] [--quick] [--full]

Buoc 1  Tai cac ky MOI (chua co trong kho) tu API noi bo cua vietlott.vn.
        Kho nam o data/kho_ky_quay.json va lon dan theo thoi gian; mac dinh
        chi 2 request la xong neu kho da day. --full de tai lai tu dau.
Buoc 2  Kiem 45 quy luat tren 100 ky gan nhat + mo phong Monte Carlo
Buoc 3  Chon bo so cho ky tiep theo: cong log-ty-le (Naive Bayes) cua cac
        quy luat co bang chung, roi loc ra 10 bo PHU TRUM NHAU IT NHAT
Buoc 4  Backtest 100 ky cho 5 chien luoc, de doi chieu voi chon bua
Buoc 5  Ghi 8 file JSON + 1 CSV vao DIR (mac dinh ./out)
Buoc 6  Chay 12 thuat toan du bao (thuat_toan.py): walk-forward, xep hang,
        bang xac suat theo con so, kiem dinh, va bo so tu ensemble.
        Ghi them 5 file JSON. Bo qua bang --no-ml.

Tat ca seed ngau nhien deu co dinh nen ket qua tai lap duoc.
Script chi GUI GET/POST doc du lieu den vietlott.vn, khong ghi gi len mang.
"""
import argparse, json, math, os, random, re, sys, time, urllib.request
from collections import Counter

# Vai dong in ra co ten chien luoc / bo ve bang tieng Viet. Khi stdout bi
# pipe tren Windows, Python chon cp1252 va cac dong do lam script chet giua
# duong (UnicodeEncodeError), sau buoc 3 va truoc khi ghi file. Ep UTF-8.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass

HOST = 'https://vietlott.vn'
AJAX_ENV = HOST + '/ajaxpro/Vietlott.Utility.WebEnvironments,Vietlott.Utility.ashx'
AJAX_655 = HOST + '/ajaxpro/Vietlott.PlugIn.WebParts.Game655CompareWebPart,Vietlott.PlugIn.WebParts.ashx'
REFERER = HOST + '/vi/trung-thuong/ket-qua-trung-thuong/winning-number-655'
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36')
WD = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật']
CACHE = os.path.join('data', 'kho_ky_quay.json')
P0 = 6.0 / 55.0                       # xac suat mot con so cu the ve trong mot ky

ROW_RE = re.compile(
    r'<td>(\d{2}/\d{2}/\d{4})</td>\s*<td><a href="[^"]*id=(\d{5})[^"]*"[^>]*>\d{5}</a></td>(.*?)</tr>',
    re.S)
BALL_RE = re.compile(r'class="bong_tron[^"]*">\s*(\d{1,2})\s*</span>')


# ---------------------------------------------------------------- buoc 1: tai
def post(url, method, body, tries=3):
    """Mot POST ajaxpro.

    Phan biet hai loai that bai, vi cach xu ly khac nhau han:
    - HTTPError (429, 500...) la loi tam thoi cua server -> doi roi thu lai.
    - URLError (DNS, refused, timeout) nghia la khong ra duoc Internet ->
      thu lai chi keo dai vo ich. Moi truong cloud chan egress se bi ket o
      day, nen dung ngay va noi ro ly do.
    """
    data = json.dumps(body).encode('utf-8')
    last = None
    for i in range(tries):
        req = urllib.request.Request(url, data=data, method='POST')
        req.add_header('X-AjaxPro-Method', method)
        req.add_header('Content-Type', 'text/plain; charset=UTF-8')
        req.add_header('User-Agent', UA)
        req.add_header('Referer', REFERER)
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            last = 'HTTP %s' % e.code
            if i + 1 < tries:
                time.sleep(8 * (i + 1))
        except urllib.error.URLError as e:
            raise RuntimeError(
                'Khong ket noi duoc tới %s (%s). Moi truong nay co the chan '
                'ket noi ra Internet; script dung lai thay vi thu lai vo ich.'
                % (HOST, e.reason)) from e
        except Exception as e:                      # noqa: BLE001
            last = e
            if i + 1 < tries:
                time.sleep(8 * (i + 1))
    raise RuntimeError('POST %s that bai sau %d lan: %s' % (method, tries, last))


def parse_page(html):
    """Boc cac ky tu HtmlContent cua mot trang. Bo qua ky khong hop le."""
    out = {}
    for date, kid, body in ROW_RE.findall(html):
        balls = BALL_RE.findall(body)
        if len(balls) != 7:
            print('  bo qua ky %s: doc duoc %d bi' % (kid, len(balls)), file=sys.stderr)
            continue
        main = sorted(int(x) for x in balls[:6])
        if len(set(main)) != 6 or min(main) < 1 or max(main) > 55:
            print('  bo qua ky %s: bo so khong hop le %s' % (kid, main), file=sys.stderr)
            continue
        out[kid] = {'ky': kid, 'date': date, 'n': main, 'b': int(balls[6])}
    return out


def load_kho(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as fh:
        rows = json.load(fh)
    return {r['ky']: r for r in rows}


def save_kho(path, kho):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    rows = sorted(kho.values(), key=lambda r: int(r['ky']))
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)
    return rows


def fetch(n_draws, kho, full=False):
    """Tai cac ky con thieu, dung ngay khi gap mot trang khong co ky moi.

    Tra ve (kho da cap nhat, so ky moi). Kho day va khong co ky moi ->
    chi mot request trang (cong mot request lay ORenderInfo).
    """
    ri = post(AJAX_ENV, 'ServerSideFrontEndCreateRenderInfo',
              {'SiteId': 'main.frontend.vi'})['value']
    ri['SiteLang'] = 'vi'
    nums = [[''] * 18 for _ in range(5)]
    moi, page, hard_cap = 0, 0, (n_draws + 7) // 8 + 2
    while page < hard_cap:
        out = post(AJAX_655, 'ServerSideDrawResult',
                   {'ORenderInfo': ri, 'Key': '4eb6bee9', 'GameDrawId': '',
                    'ArrayNumbers': nums, 'CheckMulti': False, 'PageIndex': page})
        recs = parse_page(out['value']['HtmlContent'])
        new = [k for k in recs if k not in kho]
        kho.update(recs)
        moi += len(new)
        print('  trang %2d: %d ky doc duoc, %d ky moi' % (page, len(recs), len(new)))
        if not recs:
            break
        if not full and not new and len(kho) >= n_draws:
            break                                   # da bat kip, khong tai nua
        page += 1
        time.sleep(2)                                # ~30 request/phut
    if len(kho) < n_draws:
        raise RuntimeError('kho chi co %d/%d ky' % (len(kho), n_draws))
    return kho, moi


def check_lien_tuc(rows):
    """Ma ky tang lien tuc, nen lo hong la dau hieu thieu du lieu."""
    thieu = []
    for a, b in zip(rows, rows[1:]):
        for m in range(int(a['ky']) + 1, int(b['ky'])):
            thieu.append('%05d' % m)
    if thieu:
        print('  canh bao: thieu %d ky trong day: %s'
              % (len(thieu), ', '.join(thieu[:10]) + ('…' if len(thieu) > 10 else '')),
              file=sys.stderr)
    return thieu


# -------------------------------------------------------- bo cong cu quy luat
PRIMES = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53}


def hotset(hist, window, topk):
    c = Counter()
    for s in hist[-window:]:
        c.update(s)
    return {n for n, _ in c.most_common(topk)}


def gaps(hist):
    g = {}
    for x in range(1, 56):
        g[x] = len(hist) + 1
        for i in range(len(hist) - 1, -1, -1):
            if x in hist[i]:
                g[x] = len(hist) - i
                break
    return g


def maxgap(c):
    s = sorted(c)
    return max(b - a for a, b in zip(s, s[1:]))


def co_cap(c, pair5):
    s = sorted(c)
    for i in range(6):
        for j in range(i + 1, 6):
            if (s[i], s[j]) in pair5:
                return True
    return False


def sd6(c):
    m = sum(c) / 6.0
    return (sum((x - m) ** 2 for x in c) / 6.0) ** 0.5


def paircounts(hist):
    pc = Counter()
    for s in hist:
        ss = sorted(s)
        for i in range(6):
            for j in range(i + 1, 6):
                pc[(ss[i], ss[j])] += 1
    return pc


def context(hist, bonus5, bonus1):
    """Dung san moi tap ma cac quy luat can, tinh mot lan cho moi ky.

    Chi duoc doc `hist` — tuc cac ky DUNG TRUOC ky dang xet. Nhin ra ngoai
    la ro ri tuong lai, loi de mac nhat khi sua file nay.
    """
    pc = paircounts(hist)
    pair5 = {p for p, v in pc.items() if v >= 5}
    p1 = hist[-1]
    partner = set()
    for y in range(1, 56):
        if y in p1:
            continue
        for x in p1:
            if pc.get((min(x, y), max(x, y)), 0) >= 5:
                partner.add(y)
                break
    sums = [sum(s) for s in hist]
    mu = sum(sums) / len(sums)
    sd = (sum((v - mu) ** 2 for v in sums) / len(sums)) ** 0.5
    fall = Counter()
    for s in hist:
        fall.update(s)
    med = sorted(fall.get(x, 0) for x in range(1, 56))[27]
    dec = Counter()
    for s in hist[-20:]:
        dec.update(min((x - 1) // 10, 5) for x in s)
    return dict(p1=p1, p2=hist[-2], p3=hist[-3],
                u2=hist[-1] | hist[-2], u3=hist[-1] | hist[-2] | hist[-3],
                u5=set().union(*hist[-5:]), u10=set().union(*hist[-10:]),
                adj={x + d for x in hist[-1] for d in (-1, 1)} & set(range(1, 56)),
                hot15=hotset(hist, 30, 15), hot20=hotset(hist, 30, 20),
                hot10_15=hotset(hist, 15, 10),
                g=gaps(hist[-40:]), bonus5=bonus5, bonus1=bonus1,
                pair5=pair5, partner=partner,
                tong_lo=mu - sd, tong_hi=mu + sd,
                tren_tb={x for x in range(1, 56) if fall.get(x, 0) > med},
                dec_hot={d for d, _ in dec.most_common(2)})


RULES = [
 ('R01', 'Lặp ≥1 số từ kỳ liền trước', 'Lặp lại', lambda c, k: len(c & k['p1']) >= 1),
 ('R02', 'Lặp ≥2 số từ kỳ liền trước', 'Lặp lại', lambda c, k: len(c & k['p1']) >= 2),
 ('R03', 'Lặp ≥1 số trong 2 kỳ trước', 'Lặp lại', lambda c, k: len(c & k['u2']) >= 1),
 ('R04', 'Lặp ≥2 số trong 3 kỳ trước', 'Lặp lại', lambda c, k: len(c & k['u3']) >= 2),
 ('R05', 'Lặp ≥3 số trong 5 kỳ trước', 'Lặp lại', lambda c, k: len(c & k['u5']) >= 3),
 ('R06', 'Lặp ≥4 số trong 10 kỳ trước', 'Lặp lại', lambda c, k: len(c & k['u10']) >= 4),
 ('R07', 'Không lặp số nào với kỳ liền trước', 'Lặp lại', lambda c, k: len(c & k['p1']) == 0),
 ('R08', 'Có ≥1 số kề (±1) số của kỳ trước', 'Lặp lại', lambda c, k: len(c & k['adj']) >= 1),
 ('R09', 'Có ≥1 cặp số liên tiếp trong kỳ', 'Hình dạng', lambda c, k: any(x + 1 in c for x in c)),
 ('R10', 'Chẵn/lẻ chia đúng 3-3', 'Cân bằng', lambda c, k: sum(1 for x in c if x % 2 == 0) == 3),
 ('R11', 'Chẵn/lẻ không cực đoan (2–4 số chẵn)', 'Cân bằng', lambda c, k: 2 <= sum(1 for x in c if x % 2 == 0) <= 4),
 ('R12', 'Thấp/cao không cực đoan (2–4 số ≤27)', 'Cân bằng', lambda c, k: 2 <= sum(1 for x in c if x <= 27) <= 4),
 ('R13', 'Tổng 6 số trong 130–206', 'Cân bằng', lambda c, k: 130 <= sum(c) <= 206),
 ('R14', 'Phủ ≥4 nhóm chục', 'Hình dạng', lambda c, k: len({min((x - 1) // 10, 5) for x in c}) >= 4),
 ('R15', 'Có ≥2 số trùng chữ số đuôi', 'Hình dạng', lambda c, k: max(Counter(x % 10 for x in c).values()) >= 2),
 ('R16', 'Có ≥1 số gan ≥15 kỳ chưa về', 'Nóng / Gan', lambda c, k: any(k['g'][x] >= 15 for x in c)),
 ('R17', 'Có ≥2 số gan ≥10 kỳ chưa về', 'Nóng / Gan', lambda c, k: sum(1 for x in c if k['g'][x] >= 10) >= 2),
 ('R18', 'Có ≥2 số nóng (top 15 của 30 kỳ)', 'Nóng / Gan', lambda c, k: len(c & k['hot15']) >= 2),
 ('R19', 'Có ≥3 số nóng (top 20 của 30 kỳ)', 'Nóng / Gan', lambda c, k: len(c & k['hot20']) >= 3),
 ('R20', 'Khoảng cách max giữa 2 số kề ≤20', 'Hình dạng', lambda c, k: maxgap(c) <= 20),
 ('R21', 'Có cả số ≤10 và số ≥46', 'Hình dạng', lambda c, k: any(x <= 10 for x in c) and any(x >= 46 for x in c)),
 ('R22', 'Lặp ≥1 số từ kỳ N−2', 'Lặp lại', lambda c, k: len(c & k['p2']) >= 1),
 ('R23', 'Có ≥1 số trùng số phụ của 5 kỳ trước', 'Nóng / Gan', lambda c, k: len(c & k['bonus5']) >= 1),
 ('R24', 'Tổng 6 số là số chẵn', 'Cân bằng', lambda c, k: sum(c) % 2 == 0),
 ('R25', 'Có ≥5 số mới (không có trong 3 kỳ trước)', 'Lặp lại', lambda c, k: len(c - k['u3']) >= 5),
 # ---- thêm 29/11/2026: mở rộng để đo nhiều dạng "quy luật" hơn ----
 ('R26', 'Lặp ≥1 số từ kỳ N−3', 'Lặp lại', lambda c, k: len(c & k['p3']) >= 1),
 ('R27', 'Cả 6 số đều mới so với 5 kỳ trước', 'Lặp lại', lambda c, k: not (c & k['u5'])),
 ('R28', 'Có ≥2 cặp số liên tiếp', 'Hình dạng', lambda c, k: sum(1 for x in c if x + 1 in c) >= 2),
 ('R29', 'Không có cặp số liên tiếp nào', 'Hình dạng', lambda c, k: not any(x + 1 in c for x in c)),
 ('R30', 'Có số trùng số phụ kỳ liền trước', 'Nóng / Gan', lambda c, k: k['bonus1'] in c),
 ('R31', 'Có ≥2 số trong top 10 của 15 kỳ gần nhất', 'Nóng / Gan', lambda c, k: len(c & k['hot10_15']) >= 2),
 ('R32', 'Số nhỏ nhất ≤12', 'Hình dạng', lambda c, k: min(c) <= 12),
 ('R33', 'Số lớn nhất ≥44', 'Hình dạng', lambda c, k: max(c) >= 44),
 ('R34', 'Trung vị 6 số trong 20–36', 'Cân bằng', lambda c, k: 20 <= sum(sorted(c)[2:4]) / 2.0 <= 36),
 ('R35', 'Độ phân tán vừa (SD 12–20)', 'Cân bằng', lambda c, k: 12 <= sd6(c) <= 20),
 ('R36', 'Có 1–3 số nguyên tố', 'Cân bằng', lambda c, k: 1 <= len(c & PRIMES) <= 3),
 ('R37', 'Không nhóm chục nào chứa ≥3 số', 'Hình dạng', lambda c, k: max(Counter(min((x - 1) // 10, 5) for x in c).values()) <= 2),
 ('R38', 'Cả ba vùng 1–18 / 19–37 / 38–55 đều có số', 'Hình dạng', lambda c, k: len({0 if x <= 18 else (1 if x <= 37 else 2) for x in c}) == 3),
 ('R39', 'Có ≥1 cặp từng về cùng nhau ≥5 lần', 'Đồng hành', lambda c, k: co_cap(c, k['pair5'])),
 ('R40', 'Có ≥2 số hay về cùng số của kỳ trước', 'Đồng hành', lambda c, k: len(c & k['partner']) >= 2),
 ('R41', 'Tổng 6 số trong ±1σ của tổng lịch sử', 'Cân bằng', lambda c, k: k['tong_lo'] <= sum(c) <= k['tong_hi']),
 ('R42', 'Có ≥1 số gan ≥25 kỳ chưa về', 'Nóng / Gan', lambda c, k: any(k['g'][x] >= 25 for x in c)),
 ('R43', 'Không số nào gan ≥20 kỳ', 'Nóng / Gan', lambda c, k: all(k['g'][x] < 20 for x in c)),
 ('R44', 'Có ≥4 số trên trung vị tần suất lịch sử', 'Nóng / Gan', lambda c, k: len(c & k['tren_tb']) >= 4),
 ('R45', 'Có ≥3 số thuộc 2 nhóm chục đông nhất 20 kỳ', 'Đồng hành', lambda c, k: sum(1 for x in c if min((x - 1) // 10, 5) in k['dec_hot']) >= 3),
]
FN = {ma: f for ma, _, _, f in RULES}
LAST = 100


def analyse(rows, sims):
    sets = [set(r['n']) for r in rows]
    n = len(rows)
    idxs = list(range(n - LAST, n))
    ctx = {i: context(sets[:i], {rows[j]['b'] for j in range(i - 5, i)}, rows[i - 1]['b'])
           for i in idxs}

    obs, detail = {}, {}
    for ma, _, _, f in RULES:
        d = [bool(f(sets[i], ctx[i])) for i in idxs]
        obs[ma] = sum(d)
        detail[ma] = d

    random.seed(42)
    pool = list(range(1, 56))
    exp = {ma: 0 for ma, _, _, _ in RULES}
    for _ in range(sims):
        for i in idxs:
            c = set(random.sample(pool, 6))
            k = ctx[i]
            for ma, _, _, f in RULES:
                if f(c, k):
                    exp[ma] += 1

    out = []
    for ma, ten, nhom, _ in RULES:
        o = obs[ma]
        p = exp[ma] / (sims * LAST)
        sd = (LAST * p * (1 - p)) ** 0.5
        z = (o - LAST * p) / sd if sd > 0 else 0.0
        out.append({'ma': ma, 'ten': ten, 'nhom': nhom, 'dung': o,
                    'ky_vong': round(p * 100, 1), 'lech': round(o - p * 100, 1),
                    'z': round(z, 2), 'trong_so': round(llr_pos(o / LAST, p, z), 3)})
    out.sort(key=lambda r: -r['dung'])
    for i, r in enumerate(out, 1):
        r['hang'] = i
    return out, detail, [rows[i]['ky'] for i in idxs], ctx


# --------------------------------------------------- buoc 3: logic chon so
def shrink(z):
    """He so tin cay theo bang chung: 0 khi |z| nho, tien ve 1 khi |z| lon.

    |z|=0,5 -> 0,06   |z|=1 -> 0,20   |z|=2 -> 0,50   |z|=4 -> 0,80

    Khong co he so nay, moi quy luat "dung 83/100" deu duoc coi la tin hieu
    du ky vong ngau nhien cung 80%. Day la cho phan biet lech that voi nhieu.
    """
    z2 = float(z) * float(z)
    return z2 / (z2 + 4.0)


def clip(p):
    return min(max(p, 0.01), 0.99)


def llr_pos(p_obs, p_exp, z):
    """log(thuc te / ngau nhien) khi quy luat DUNG, da nhan he so tin cay."""
    return math.log(clip(p_obs) / clip(p_exp)) * shrink(z)


def llr_neg(p_obs, p_exp, z):
    """Nhanh con lai: log cua ty le khi quy luat SAI."""
    return math.log(clip(1 - p_obs) / clip(1 - p_exp)) * shrink(z)


def rule_terms(quy_luat, eps=0.01):
    """Doi bang quy luat thanh cac so hang cong don kieu Naive Bayes.

    Voi moi quy luat: base cong llr_neg, con satisfy thi cong them delta.
    Quy luat nao co |delta| duoi eps thi bo han — no khong phan biet duoc bo
    so nay voi bo so khac, va bo di giup vong lay mau nhanh len nhieu lan.
    """
    base, terms = 0.0, []
    for r in quy_luat:
        p_obs, p_exp, z = r['dung'] / float(LAST), r['ky_vong'] / 100.0, r['z']
        wp, wn = llr_pos(p_obs, p_exp, z), llr_neg(p_obs, p_exp, z)
        base += wn
        if abs(wp - wn) >= eps:
            terms.append((r['ma'], FN[r['ma']], wp - wn))
    return base, terms


def number_terms(hist):
    """log-ty-le cho tung con so, co co dan theo bang chung.

    p_hat la trung binh hau nghiem voi tien nghiem P0 = 6/55 va do manh tau:
    mot so ve 30 lan trong 200 ky khong duoc coi la "hon" so ve 14 lan nhieu
    hon muc ma 200 ky cho phep ket luan.
    """
    w, tau = len(hist), 60.0
    fall = Counter()
    for s in hist:
        fall.update(s)
    sd = (w * P0 * (1 - P0)) ** 0.5
    t = {}
    for x in range(1, 56):
        c = fall.get(x, 0)
        p_hat = (c + tau * P0) / (w + tau)
        z = (c - w * P0) / sd if sd > 0 else 0.0
        t[x] = math.log(p_hat / P0) * shrink(z)
    return t, fall


def score_of(c, k, base, terms, nt):
    s = base + sum(nt[x] for x in c)
    for _, f, d in terms:
        if f(c, k):
            s += d
    return s


def da_dang(k, base, terms, nt, samples, want=10, seed=7):
    """Chon `want` bo, moi bo lay tu cac con so CHUA dung o cac bo truoc.

    Bo thu nhat la bo diem cao nhat tren ca 55 so. Moi bo sau la bo diem cao
    nhat trong so con lai, nen 9 bo dau roi hoan toan. 10 bo roi hoan toan
    can 60 con so ma chi co 55, nen bo thu 10 duoc phep trung toi da 1 so
    voi moi bo da chon.

    Lam vay vi diem cua cac bo dau bang chenh nhau khong dang ke, nen dung
    cho tu do ay de phu rong bang so thi co ich hon — 12 bo cua ban cu chi
    phu 15 con so, gan nhu la mot ve nhan ban 12 lan.
    """
    random.seed(seed)
    per = max(3000, samples // want)
    chon, used = [], set()
    for _ in range(want):
        free = [x for x in range(1, 56) if x not in used]
        pool = free if len(free) >= 6 else list(range(1, 56))
        bv, bc = None, None
        for _ in range(per):
            c = set(random.sample(pool, 6))
            if pool is not free and any(len(c & set(b)) > 1 for _, b in chon):
                continue
            v = score_of(c, k, base, terms, nt)
            if bv is None or v > bv:
                bv, bc = v, c
        if bc is None:
            break
        chon.append((bv, tuple(sorted(bc))))
        used |= bc
    return chon


def top_khong_loc(k, base, terms, nt, samples, want=10, seed=7):
    """`want` bo diem cao nhat tren ca 55 so, KHONG loc trung nhau.

    Day la cach cu: cac bo dau bang luon dung chung phan lon con so, vi
    chung deu la bien the quanh vai con so diem cao. Giu lai de doi chieu
    voi ban da loc o bang "muoi ve roi nhau hay muoi ve giong nhau".
    """
    random.seed(seed)
    pool = list(range(1, 56))
    best = []
    for _ in range(samples):
        c = set(random.sample(pool, 6))
        t = tuple(sorted(c))
        v = score_of(c, k, base, terms, nt)
        if len(best) < 200 or v > best[-1][0]:
            if all(t != b for _, b in best):
                best.append((v, t))
                best.sort(reverse=True)
                del best[200:]
    return best[:want]


def danh_gia_ve(bo_ve, draws, seed=23):
    """Mo phong: mot bo ve thi thang giai ba (trung >=3 so) bao nhieu lan.

    Ky vong so con so trung cong don khong phu thuoc vao chuyen cac ve co
    trung nhau hay khong — do la tinh tuyen tinh cua ky vong. Nhung xac
    suat "co it nhat mot ve an giai" thi phu thuoc: 10 ve roi nhau rai 6
    con so ra 6 ve khac nhau, con 10 ve giong nhau thi cung an hoac cung
    truot. Bang nay do dung cho khac biet ay.
    """
    random.seed(seed)
    pool = list(range(1, 56))
    acc = {ma: [0, 0, 0, 0] for ma, _, _ in bo_ve}     # any3, any2, tong_trung, so_ve_an
    for _ in range(draws):
        d = set(random.sample(pool, 6))
        for ma, _, ves in bo_ve:
            a = acc[ma]
            n3 = n2 = 0
            for t in ves:
                m = len(d & t)
                a[2] += m
                if m >= 3:
                    n3 += 1
                if m >= 2:
                    n2 = 1
            if n3:
                a[0] += 1
            a[1] += n2
            a[3] += n3
    out = []
    for ma, ten, ves in bo_ve:
        a = acc[ma]
        phu = {x for t in ves for x in t}
        out.append({'ma': ma, 'ten': ten, 'so_ve': len(ves),
                    'phu_con_so': len(phu),
                    'trung_toi_da': trung_toi_da([(0, tuple(sorted(t))) for t in ves]),
                    'tong_trung_tb': round(a[2] / float(draws), 3),
                    'p_giai_ba': round(100.0 * a[0] / draws, 2),
                    'p_co_2_so': round(100.0 * a[1] / draws, 2),
                    'so_mo_phong': draws})
    return out


def trung_toi_da(chon):
    return max([len(set(a) & set(b))
                for i, (_, a) in enumerate(chon) for _, b in chon[i + 1:]] or [0])


def pick(rows, quy_luat, samples, want=10):
    """Chon bo so cho ky tiep theo. Tra ve `want` bo da loc do da dang."""
    sets = [set(r['n']) for r in rows]
    k = context(sets, {rows[j]['b'] for j in range(len(rows) - 5, len(rows))},
                rows[-1]['b'])
    base, terms = rule_terms(quy_luat)
    nt, fall = number_terms(sets)
    f50 = Counter()
    for s in sets[-50:]:
        f50.update(s)

    chon = da_dang(k, base, terms, nt, samples, want)
    cap = trung_toi_da(chon)
    cu = top_khong_loc(k, base, terms, nt, samples, want)

    du_doan = []
    for i, (v, c) in enumerate(chon, 1):
        cs = set(c)
        du_doan.append({'hang': i, 'bo_so': ' · '.join('%02d' % x for x in c),
                        's1': c[0], 's2': c[1], 's3': c[2], 's4': c[3], 's5': c[4], 's6': c[5],
                        'tong': sum(c), 'diem': round(v, 3),
                        'dat_quy_luat': sum(1 for ma, _, _, f in RULES if f(cs, k)),
                        'tong_quy_luat': len(RULES),
                        'trung_bo_khac': max([len(cs & set(b)) for _, b in chon if b != c] or [0])})
    boi_canh = [{'so': x, 'gan': min(k['g'][x], 41),
                 'nong30': 1 if x in k['hot15'] else 0,
                 'ky_truoc': 1 if x in k['p1'] else 0,
                 'so_phu5': 1 if x in k['bonus5'] else 0,
                 'lan_200': fall[x], 'lan_50': f50[x],
                 'trong_so': round(nt[x], 3)} for x in range(1, 56)]
    phu = sorted({x for _, b in chon for x in b})
    ve_cuoc = [('V1', '%d bộ đã lọc trùng (đang dùng)' % want, [set(b) for _, b in chon]),
               ('V2', '%d bộ điểm cao nhất, không lọc trùng' % want, [set(b) for _, b in cu])]
    return du_doan, boi_canh, terms, cap, phu, ve_cuoc


# ------------------------------------------------- buoc 4: backtest 5 cach
CHIEN_LUOC = [
 ('S1', 'Chọn bừa (mốc so sánh)'),
 ('S2', '6 số nóng nhất 50 kỳ'),
 ('S3', '6 số gan nhất'),
 ('S4', 'Điểm theo tần suất quy luật (cách cũ)'),
 ('S5', 'Cộng log-tỷ-lệ có hệ số tin cậy (cách mới)'),
]


def backtest(rows, quy_luat, samples):
    """Chay lai 5 cach chon so tren 100 ky, moi ky chi dung du lieu qua khu.

    Ca 5 cach cham diem tren CUNG mot tap mau ngau nhien moi ky, nen chenh
    lech giua chung khong lan voi chenh lech do lay mau khac nhau.
    """
    sets = [set(r['n']) for r in rows]
    base, terms = rule_terms(quy_luat)
    panel = [r['ma'] for r in quy_luat[:10]]          # cach cu: 10 quy luat dung nhieu nhat
    wcu = {r['ma']: r['dung'] / float(LAST) for r in quy_luat}
    top = quy_luat[0]['ma']
    random.seed(11)
    pool = list(range(1, 56))
    hist = {ma: Counter() for ma, _ in CHIEN_LUOC}
    n = len(rows)
    for i in range(n - LAST, n):
        h = sets[:i]
        k = context(h, {rows[j]['b'] for j in range(i - 5, i)}, rows[i - 1]['b'])
        nt, fall = number_terms(h)
        f50 = Counter()
        for s in h[-50:]:
            f50.update(s)
        m50, mall = max(f50.values()), max(fall.values())

        nong = tuple(sorted(sorted(range(1, 56), key=lambda x: (-f50[x], -fall[x], x))[:6]))
        gan = tuple(sorted(sorted(range(1, 56), key=lambda x: (-k['g'][x], x))[:6]))
        bua = None
        b4v, b4c, b5v, b5c = -1e9, None, -1e9, None
        for _ in range(samples):
            c = set(random.sample(pool, 6))
            if bua is None:
                bua = tuple(sorted(c))
            v5 = score_of(c, k, base, terms, nt)
            if v5 > b5v:
                b5v, b5c = v5, c
            if FN[top](c, k):
                v4 = (sum(wcu[m] for m in panel if FN[m](c, k))
                      + 0.25 * sum(1.0 * f50[x] / m50 + 0.5 * fall[x] / mall
                                   + 0.3 * min(k['g'][x], 20) / 20 for x in c) / 6)
                if v4 > b4v:
                    b4v, b4c = v4, c
        for ma, c in (('S1', set(bua)), ('S2', set(nong)), ('S3', set(gan)),
                      ('S4', b4c), ('S5', b5c)):
            hist[ma][len(c & sets[i]) if c else 0] += 1

    bt = [{'so_trung': m, 'so_ky': hist['S5'].get(m, 0)} for m in range(7)]
    chien_luoc = []
    for ma, ten in CHIEN_LUOC:
        h = hist[ma]
        tong = sum(h.values())
        tb = sum(m * v for m, v in h.items()) / max(1, tong)
        r = {'ma': ma, 'ten': ten, 'trung_binh': round(tb, 3),
             'ky_co_trung': sum(v for m, v in h.items() if m >= 1),
             'cao_nhat': max([m for m, v in h.items() if v] or [0]),
             'moc_ngau_nhien': 0.655, 'so_ky': tong}
        # Phan bo phai la cot phang. Dataset cua dashboard bien mang long
        # thanh chuoi JSON, nen mot cot kieu [41, 51, ...] se lam trang loi
        # khi script doc no nhu mang — da dinh dung loi do ngay 29/11/2026.
        for m in range(7):
            r['tr%d' % m] = h.get(m, 0)
        chien_luoc.append(r)
    return bt, chien_luoc


# ------------------------------------------------------------------ buoc 5
def write_all(out_dir, rows, quy_luat, detail, kys, du_doan, boi_canh, bt, chien_luoc, ve_cuoc):
    import datetime
    os.makedirs(out_dir, exist_ok=True)
    ky_quay = []
    for r in rows:
        d = datetime.datetime.strptime(r['date'], '%d/%m/%Y')
        n = r['n']
        ky_quay.append({'ky': r['ky'], 'ngay': d.strftime('%Y-%m-%d'), 'thu': WD[d.weekday()],
                        's1': n[0], 's2': n[1], 's3': n[2], 's4': n[3], 's5': n[4], 's6': n[5],
                        'so_phu': r['b'], 'tong': sum(n),
                        'so_chan': sum(1 for x in n if x % 2 == 0),
                        'so_thap': sum(1 for x in n if x <= 27)})
    chi_tiet = [{'ma': ma, 'ky': k, 'dung': int(v)}
                for ma, d in detail.items() for k, v in zip(kys, d)]

    files = {'ky_quay': ky_quay, 'quy_luat': quy_luat, 'quy_luat_chi_tiet': chi_tiet,
             'du_doan': du_doan, 'boi_canh': boi_canh, 'backtest': bt,
             'chien_luoc': chien_luoc, 've_cuoc': ve_cuoc}
    for name, data in files.items():
        p = os.path.join(out_dir, name + '.json')
        with open(p, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, ensure_ascii=False)
        print('  %-22s %6d dong  %s' % (name, len(data), p))

    import csv
    with open(os.path.join(out_dir, 'power655_200ky.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
        wr = csv.writer(fh)
        wr.writerow(['ky', 'ngay', 's1', 's2', 's3', 's4', 's5', 's6', 'so_phu'])
        for r in rows:
            wr.writerow([r['ky'], r['date']] + r['n'] + [r['b']])
    return ky_quay


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='out')
    ap.add_argument('--draws', type=int, default=200, help='so ky dua vao phan tich')
    ap.add_argument('--cache', default=CACHE, help='kho ky quay tich luy')
    ap.add_argument('--full', action='store_true', help='tai lai tu dau, bo qua kho')
    ap.add_argument('--offline', action='store_true', help='chi dung kho, khong goi mang')
    ap.add_argument('--quick', action='store_true',
                    help='mo phong it hon, chi de kiem tra duong ong')
    ap.add_argument('--no-ml', action='store_true',
                    help='bo buoc 6 (12 thuat toan du bao)')
    ap.add_argument('--eval', type=int, default=60,
                    help='buoc 6: so ky walk-forward')
    ap.add_argument('--refit', type=int, default=12,
                    help='buoc 6: fit lai cac mo hinh hoc tham so moi N ky')
    a = ap.parse_args()
    sims = 150 if a.quick else 1500
    samples = 40000 if a.quick else 500000
    bt_samples = 1200 if a.quick else 10000
    ve_draws = 20000 if a.quick else 400000

    kho = {} if a.full else load_kho(a.cache)
    print('1/6 Kho co %d ky; tai cac ky moi tu vietlott.vn' % len(kho))
    if a.offline:
        if len(kho) < a.draws:
            raise RuntimeError('kho chi co %d/%d ky, khong chay offline duoc'
                               % (len(kho), a.draws))
        moi = 0
        print('    --offline: khong goi mang')
    else:
        kho, moi = fetch(a.draws, kho, a.full)
    all_rows = save_kho(a.cache, kho)
    rows = all_rows[-a.draws:]
    check_lien_tuc(rows)
    print('    %d ky moi; phan tich %d ky: %s -> %s (%s)'
          % (moi, len(rows), rows[0]['ky'], rows[-1]['ky'], rows[-1]['date']))

    print('2/6 Kiem %d quy luat tren %d ky + Monte Carlo %d lan' % (len(RULES), LAST, sims))
    quy_luat, detail, kys, _ = analyse(rows, sims)

    print('3/6 Chon bo so cho ky tiep theo (%d mau)' % samples)
    du_doan, boi_canh, terms, cap, phu, bo_ve = pick(rows, quy_luat, samples)
    print('    %d quy luat con trong so sau khi co dan; %d bo, trung toi da %d so, phu %d con so'
          % (len(terms), len(du_doan), cap, len(phu)))
    print('    So sanh bo ve (%d lan mo phong)' % ve_draws)
    ve_cuoc = danh_gia_ve(bo_ve, ve_draws)
    for r in ve_cuoc:
        print('      %-44s phu %2d so, trung toi da %d, an giai ba %.2f%% cac ky'
              % (r['ten'], r['phu_con_so'], r['trung_toi_da'], r['p_giai_ba']))

    print('4/6 Backtest %d ky x %d chien luoc (%d mau/ky)' % (LAST, len(CHIEN_LUOC), bt_samples))
    bt, chien_luoc = backtest(rows, quy_luat, bt_samples)

    print('5/6 Ghi file vao %s' % a.out)
    write_all(a.out, rows, quy_luat, detail, kys, du_doan, boi_canh, bt, chien_luoc, ve_cuoc)

    if not a.no_ml:
        print('6/6 Muoi hai thuat toan du bao + bang kiem dinh')
        import thuat_toan
        thuat_toan.chay(rows, a.out, a.eval, a.refit, a.quick)

    lech = [r['ma'] for r in quy_luat if abs(r['z']) >= 2]
    print()
    print('KY MOI NHAT     %s  %s  %s | phu %d' %
          (rows[-1]['ky'], rows[-1]['date'],
           ' '.join('%02d' % x for x in rows[-1]['n']), rows[-1]['b']))
    print('QUY LUAT DAU    %s  dung %d/100  ky vong %.1f%%  z=%.2f' %
          (quy_luat[0]['ma'], quy_luat[0]['dung'], quy_luat[0]['ky_vong'], quy_luat[0]['z']))
    print('LECH >2 SIGMA   %d/%d  %s' % (len(lech), len(RULES), ', '.join(lech) if lech else '-'))
    print('BO SO DAU BANG  %s  (tong %d)' % (du_doan[0]['bo_so'], du_doan[0]['tong']))
    print('BACKTEST 5 CACH')
    for r in chien_luoc:
        print('  %-42s %.3f so trung/ky  %d/100 ky co trung  cao nhat %d'
              % (r['ten'], r['trung_binh'], r['ky_co_trung'], r['cao_nhat']))
    print('  %-42s %.3f' % ('mốc ly thuyet cua chon bua', 6 * P0))
    print()
    print('Nhac lai: moi ky quay doc lap voi moi ky truoc. Khong quy luat nao')
    print('trong bang co gia tri du doan; bang backtest o tren la bang chung.')


if __name__ == '__main__':
    main()
