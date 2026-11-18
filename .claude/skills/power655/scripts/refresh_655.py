#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lam moi toan bo du lieu Power 6/55 cho dashboard.

Chay:  python refresh_655.py [--out DIR] [--draws 200] [--quick]

Buoc 1  Tai 200 ky quay gan nhat tu API noi bo cua vietlott.vn
Buoc 2  Kiem 25 quy luat tren 100 ky gan nhat + mo phong Monte Carlo
Buoc 3  Chon bo 6 so cho ky tiep theo theo quy luat dung nhieu nhat
Buoc 4  Backtest 100 ky
Buoc 5  Ghi 6 file JSON vao DIR (mac dinh ./out)

Tat ca seed ngau nhien deu co dinh nen ket qua tai lap duoc.
Script chi GUI GET/POST doc du lieu den vietlott.vn, khong ghi gi len mang.
"""
import argparse, json, os, random, re, sys, time, urllib.request
from collections import Counter

HOST = 'https://vietlott.vn'
AJAX_ENV = HOST + '/ajaxpro/Vietlott.Utility.WebEnvironments,Vietlott.Utility.ashx'
AJAX_655 = HOST + '/ajaxpro/Vietlott.PlugIn.WebParts.Game655CompareWebPart,Vietlott.PlugIn.WebParts.ashx'
REFERER = HOST + '/vi/trung-thuong/ket-qua-trung-thuong/winning-number-655'
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36')
WD = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật']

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


def fetch(n_draws):
    ri = post(AJAX_ENV, 'ServerSideFrontEndCreateRenderInfo',
              {'SiteId': 'main.frontend.vi'})['value']
    ri['SiteLang'] = 'vi'
    nums = [[''] * 18 for _ in range(5)]
    recs, pages = {}, (n_draws + 7) // 8 + 1
    for p in range(pages):
        out = post(AJAX_655, 'ServerSideDrawResult',
                   {'ORenderInfo': ri, 'Key': '4eb6bee9', 'GameDrawId': '',
                    'ArrayNumbers': nums, 'CheckMulti': False, 'PageIndex': p})
        html = out['value']['HtmlContent']
        found = 0
        for date, kid, body in ROW_RE.findall(html):
            balls = BALL_RE.findall(body)
            if len(balls) != 7:
                print('  bo qua ky %s: doc duoc %d bi' % (kid, len(balls)), file=sys.stderr)
                continue
            main = sorted(int(x) for x in balls[:6])
            if len(set(main)) != 6 or min(main) < 1 or max(main) > 55:
                print('  bo qua ky %s: bo so khong hop le %s' % (kid, main), file=sys.stderr)
                continue
            recs[kid] = {'ky': kid, 'date': date, 'n': main, 'b': int(balls[6])}
            found += 1
        print('  trang %2d: %d ky' % (p, found))
        if found == 0:
            break
        time.sleep(2)                                # ~30 request/phut
    rows = sorted(recs.values(), key=lambda r: int(r['ky']))[-n_draws:]
    if len(rows) < n_draws:
        raise RuntimeError('chi lay duoc %d/%d ky' % (len(rows), n_draws))
    return rows


# -------------------------------------------------------- bo cong cu quy luat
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


def context(hist, bonus5):
    return dict(p1=hist[-1], p2=hist[-2], p3=hist[-3],
                u2=hist[-1] | hist[-2], u3=hist[-1] | hist[-2] | hist[-3],
                u5=set().union(*hist[-5:]), u10=set().union(*hist[-10:]),
                adj={x + d for x in hist[-1] for d in (-1, 1)} & set(range(1, 56)),
                hot15=hotset(hist, 30, 15), hot20=hotset(hist, 30, 20),
                g=gaps(hist[-40:]), bonus5=bonus5)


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
]
FN = {ma: f for ma, _, _, f in RULES}
LAST = 100


def analyse(rows, sims):
    sets = [set(r['n']) for r in rows]
    n = len(rows)
    idxs = list(range(n - LAST, n))
    ctx = {i: context(sets[:i], {rows[j]['b'] for j in range(i - 5, i)}) for i in idxs}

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
        out.append({'ma': ma, 'ten': ten, 'nhom': nhom, 'dung': o,
                    'ky_vong': round(p * 100, 1), 'lech': round(o - p * 100, 1),
                    'z': round((o - LAST * p) / sd, 2) if sd > 0 else 0.0})
    out.sort(key=lambda r: -r['dung'])
    for i, r in enumerate(out, 1):
        r['hang'] = i
    return out, detail, [rows[i]['ky'] for i in idxs]


def score_fn(k, f50, fall, m50, mall):
    def s(x):
        return (1.0 * f50[x] / m50 + 0.5 * fall[x] / mall
                + 0.3 * min(k['g'][x], 20) / 20)
    return s


def pick(rows, quy_luat, samples):
    """Chon bo 6 so cho ky tiep theo. Tra ve 12 bo xep hang cao nhat."""
    sets = [set(r['n']) for r in rows]
    top = quy_luat[0]['ma']
    panel = [r['ma'] for r in quy_luat[:10]]
    w = {r['ma']: r['dung'] / 100 for r in quy_luat}
    k = context(sets, {rows[j]['b'] for j in range(len(rows) - 5, len(rows))})
    f50 = Counter()
    for s in sets[-50:]:
        f50.update(s)
    fall = Counter()
    for s in sets:
        fall.update(s)
    sc = score_fn(k, f50, fall, max(f50.values()), max(fall.values()))

    random.seed(7)
    pool = list(range(1, 56))
    best, seen = [], set()
    for _ in range(samples):
        c = frozenset(random.sample(pool, 6))
        if c in seen:
            continue
        seen.add(c)
        cs = set(c)
        if not FN[top](cs, k):
            continue
        v = sum(w[m] for m in panel if FN[m](cs, k)) + 0.25 * sum(sc(x) for x in cs) / 6
        best.append((round(v, 6), tuple(sorted(c))))
    best.sort(reverse=True)

    du_doan = []
    for i, (v, c) in enumerate(best[:12], 1):
        du_doan.append({'hang': i, 'bo_so': ' · '.join('%02d' % x for x in c),
                        's1': c[0], 's2': c[1], 's3': c[2], 's4': c[3], 's5': c[4], 's6': c[5],
                        'tong': sum(c), 'diem': round(v, 3),
                        'dat_quy_luat': sum(1 for m in panel if FN[m](set(c), k))})
    boi_canh = [{'so': x, 'gan': min(k['g'][x], 41),
                 'nong30': 1 if x in k['hot15'] else 0,
                 'ky_truoc': 1 if x in k['p1'] else 0,
                 'so_phu5': 1 if x in k['bonus5'] else 0,
                 'lan_200': fall[x], 'lan_50': f50[x]} for x in range(1, 56)]
    return du_doan, boi_canh, top, panel, w


def backtest(rows, quy_luat, samples):
    sets = [set(r['n']) for r in rows]
    top = quy_luat[0]['ma']
    panel = [r['ma'] for r in quy_luat[:10]]
    w = {r['ma']: r['dung'] / 100 for r in quy_luat}
    random.seed(11)
    pool = list(range(1, 56))
    hist = Counter()
    n = len(rows)
    for i in range(n - LAST, n):
        h = sets[:i]
        k = context(h, {rows[j]['b'] for j in range(i - 5, i)})
        f50 = Counter()
        for s in h[-50:]:
            f50.update(s)
        fall = Counter()
        for s in h:
            fall.update(s)
        sc = score_fn(k, f50, fall, max(f50.values()), max(fall.values()))
        bestv, bestc = -1.0, None
        for _ in range(samples):
            c = set(random.sample(pool, 6))
            if not FN[top](c, k):
                continue
            v = sum(w[m] for m in panel if FN[m](c, k)) + 0.25 * sum(sc(x) for x in c) / 6
            if v > bestv:
                bestv, bestc = v, c
        hist[len(bestc & sets[i]) if bestc else 0] += 1
    return [{'so_trung': m, 'so_ky': hist.get(m, 0)} for m in range(7)]


# ------------------------------------------------------------------ buoc 5
def write_all(out_dir, rows, quy_luat, detail, kys, du_doan, boi_canh, bt):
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
             'du_doan': du_doan, 'boi_canh': boi_canh, 'backtest': bt}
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
    ap.add_argument('--draws', type=int, default=200)
    ap.add_argument('--quick', action='store_true',
                    help='mo phong it hon, chi de kiem tra duong ong')
    a = ap.parse_args()
    sims = 150 if a.quick else 1500
    samples = 40000 if a.quick else 500000
    bt_samples = 1500 if a.quick else 12000

    print('1/5 Tai %d ky tu vietlott.vn' % a.draws)
    rows = fetch(a.draws)
    print('    %s (%s) -> %s (%s)' % (rows[0]['ky'], rows[0]['date'], rows[-1]['ky'], rows[-1]['date']))

    print('2/5 Kiem 25 quy luat tren %d ky + Monte Carlo %d lan' % (LAST, sims))
    quy_luat, detail, kys = analyse(rows, sims)

    print('3/5 Chon bo so cho ky tiep theo (%d mau)' % samples)
    du_doan, boi_canh, top, panel, _ = pick(rows, quy_luat, samples)

    print('4/5 Backtest %d ky (%d mau/ky)' % (LAST, bt_samples))
    bt = backtest(rows, quy_luat, bt_samples)

    print('5/5 Ghi file vao %s' % a.out)
    write_all(a.out, rows, quy_luat, detail, kys, du_doan, boi_canh, bt)

    tb = sum(r['so_trung'] * r['so_ky'] for r in bt) / max(1, sum(r['so_ky'] for r in bt))
    lech = [r['ma'] for r in quy_luat if abs(r['z']) >= 2]
    print()
    print('KY MOI NHAT     %s  %s  %s | phu %d' %
          (rows[-1]['ky'], rows[-1]['date'],
           ' '.join('%02d' % x for x in rows[-1]['n']), rows[-1]['b']))
    print('QUY LUAT DAU    %s  dung %d/100  ky vong %.1f%%  z=%.2f' %
          (top, quy_luat[0]['dung'], quy_luat[0]['ky_vong'], quy_luat[0]['z']))
    print('LECH >2 SIGMA   %d/25  %s' % (len(lech), ', '.join(lech) if lech else '-'))
    print('BO SO DE XUAT   %s  (tong %d)' % (du_doan[0]['bo_so'], du_doan[0]['tong']))
    print('BACKTEST        %.3f so trung/ky  (ngau nhien 0.655)' % tb)
    print()
    print('Nhac lai: moi ky quay doc lap voi moi ky truoc. Khong quy luat nao')
    print('trong bang co gia tri du doan; backtest o tren la bang chung cho dieu do.')


if __name__ == '__main__':
    main()
