#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Muoi hai thuat toan du bao cho Power 6/55, kem bang xep hang va kiem dinh.

Chay doc lap (khong goi mang, doc kho data/kho_ky_quay.json):
    python thuat_toan.py --out out
    python thuat_toan.py --out out --quick      # ~1 phut, so lieu KHONG dung duoc

Giao uoc chung cho ca 12 thuat toan
-----------------------------------
Moi thuat toan nhan `hist` = cac ky DUNG TRUOC ky dang xet, va tra ve mot
vector xac suat p[1..55] voi rang buoc sum(p) = 6, vi moi ky quay co dung 6
con so. Moc so sanh la p = 6/55 = 10,909% cho moi con so. Khong thuat toan nao
duoc doc ky dang xet hay bat ky ky sau no — do la loi de mac nhat o day.

Danh gia bang walk-forward tren `--eval` ky cuoi. Bon thuoc do:
  - trung_tb   so con so trung khi lay 6 so diem cao nhat (moc ngau nhien 0,655)
  - log_loss   log-loss Bernoulli tren ca 55 con so (moc 0,34462)
  - brier      Brier score (moc 0,097191)
  - hang_tb    thu hang trung binh cua 6 so that trong bang 55 so (moc 28,0)
Kem z va p-value cho hai thuoc do dau. Log-loss la thuoc do chinh: no cham ca
huong va do tu tin, nen mot mo hinh "doan dung nhung tu tin qua" khong an duoc.

Ba thuat toan phai hoc tham so (A08 logistic, A09 random forest, A10 LSTM)
duoc fit lai moi `--refit` ky thay vi moi ky, neu khong mot lan chay het nua
tieng. Cua so fit luon ket thuc truoc ky du doan.

Seed co dinh: 101 Monte Carlo, 202 random forest, 303 LSTM, 404 chon bo so.
Doi seed thi so lieu nhay moi lan chay va khong ai phan biet duoc ky moi voi
nhieu lay mau.

Khong co thuat toan nao trong file nay co gia tri du doan. Bang xep hang ma no
sinh ra chinh la bang chung cho dieu do: ca 12 deu phai nam trong khoang +-2
sai so chuan quanh moc ngau nhien. Neu mot ngay nao do mot dong vuot ra, thu
dau tien phai lam la dem xem da chay bao nhieu phep thu.
"""
import argparse, json, math, os, random, sys
from collections import Counter

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass

P0 = 6.0 / 55.0
LL0 = -(6.0 * math.log(P0) + 49.0 * math.log(1.0 - P0)) / 55.0        # 0,34462
BR0 = (6.0 * (1 - P0) ** 2 + 49.0 * P0 ** 2) / 55.0                   # 0,097191
RANK0 = 28.0
NF = 10                      # so dac trung cho moi (ky, con so)
FIT_FROM = 40                # ky dau tien co du lich su de lam dac trung
PMIN, PMAX = 0.004, 0.45     # chan tren/duoi cua xac suat, de log-loss khong vo
PRIMES = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53}


# ------------------------------------------------------------------ toan hoc
def sig(z):
    if z < -35.0:
        return 1e-15
    if z > 35.0:
        return 1.0 - 1e-15
    return 1.0 / (1.0 + math.exp(-z))


def p_hai_duoi(z):
    """p-value hai duoi cua phan phoi chuan."""
    return math.erfc(abs(z) / math.sqrt(2.0))


def _gser(a, x):
    s, t = 1.0 / a, 1.0 / a
    for i in range(1, 300):
        t *= x / (a + i)
        s += t
        if abs(t) < abs(s) * 1e-14:
            break
    return s * math.exp(-x + a * math.log(x) - math.lgamma(a))


def _gcf(a, x):
    tiny = 1e-300
    b, c, d = x + 1.0 - a, 1e300, 1.0 / (x + 1.0 - a)
    h = d
    for i in range(1, 300):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-14:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def p_chi2(x, df):
    """P(chi2_df > x). Ham gamma khong hoan chinh, du chinh xac cho bang nay."""
    if x <= 0:
        return 1.0
    a = df / 2.0
    y = x / 2.0
    return 1.0 - _gser(a, y) if y < a + 1.0 else _gcf(a, y)


def wilson(k, n, z=1.959964):
    """Khoang tin cay 95% Wilson cho mot ty le. Dung thay vi cong thuc chuan
    vi k/n o day nho (~0,109) va n chi vai tram ky."""
    if n == 0:
        return 0.0, 1.0
    p = k / float(n)
    d = 1.0 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4.0 * n * n))
    return max(0.0, (c - r) / d), min(1.0, (c + r) / d)


def norm6(w):
    """Doi vector trong so duong thanh xac suat voi sum = 6, da chan hai dau."""
    tot = sum(w[x] for x in range(1, 56))
    if tot <= 0:
        return {x: P0 for x in range(1, 56)}
    p = {x: 6.0 * max(w[x], 0.0) / tot for x in range(1, 56)}
    for _ in range(3):
        p = {x: min(max(v, PMIN), PMAX) for x, v in p.items()}
        t = sum(p.values())
        if abs(t - 6.0) < 1e-9:
            break
        p = {x: v * 6.0 / t for x, v in p.items()}
    return p


# -------------------------------------------------------- chuan bi dac trung
class Data(object):
    """Moi thu cac thuat toan duoc phep doc, da tinh san va khong ro ri tuong lai.

    feat[i][x]   10 dac trung cua con so x truoc ky i
    y[i][x]      1 neu x ve o ky i (chi co voi i < n)
    cnt[i]       dem tich luy toan bo lich su truoc ky i
    c10/c25/c30/c100[i]  dem trong cua so gan
    es[i]        trung binh truot co trong so mu
    mk[i]        xac suat Markov bac 1
    desc[i]      mo ta trang thai truoc ky i, cho KNN
    """

    __slots__ = ('sets', 'n', 'feat', 'y', 'cnt', 'c10', 'c25', 'c30', 'c100',
                 'es', 'mk', 'desc', 'win', 'sum_mu', 'sum_sd')


def _win_count(sets, i, k):
    c = [0] * 56
    for s in sets[max(0, i - k):i]:
        for x in s:
            c[x] += 1
    return c


def _descriptor(sets, i):
    """Mo ta trang thai truoc ky i bang 6 so lien tuc, da chuan hoa ve ~[0,1].

    Chi dung ky lien truoc va 10 ky gan: KNN can mot khong gian it chieu, neu
    khong moi diem deu cach nhau nhu nhau va lang gieng thanh vo nghia.
    """
    p1 = sorted(sets[i - 1])
    ev = sum(1 for x in p1 if x % 2 == 0)
    lo = sum(1 for x in p1 if x <= 27)
    cons = sum(1 for x in p1 if x + 1 in sets[i - 1])
    span = p1[-1] - p1[0]
    dec = len({min((x - 1) // 10, 5) for x in p1})
    return (sum(p1) / 330.0, ev / 6.0, lo / 6.0, cons / 5.0, span / 54.0, dec / 6.0)


def prepare(rows, lo, hi):
    """Tinh dac trung cho i trong [lo, hi]. i = n nghia la ky TIEP THEO."""
    sets = [set(r['n']) for r in rows]
    n = len(sets)
    D = Data()
    D.sets, D.n = sets, n
    D.feat, D.y, D.cnt = {}, {}, {}
    D.c10, D.c25, D.c30, D.c100 = {}, {}, {}, {}
    D.es, D.mk, D.win = {}, {}, {}
    D.desc = [None] * (hi + 1)

    cnt = [0] * 56
    last = [None] * 56
    trans = [[0] * 56 for _ in range(56)]
    cprev = [0] * 56
    pc = Counter()
    es = [0.0] * 56
    lam = 0.93
    sums = [sum(s) for s in sets]
    D.sum_mu = sum(sums) / float(n)
    D.sum_sd = (sum((v - D.sum_mu) ** 2 for v in sums) / n) ** 0.5

    for i in range(0, hi + 1):
        if i >= 1:
            D.desc[i] = _descriptor(sets, i)
        if i >= lo:
            p1 = sets[i - 1]
            p2 = sets[i - 2]
            adj = {x + d for x in p1 for d in (-1, 1)}
            bon5 = {rows[j]['b'] for j in range(max(0, i - 5), i)}
            dec20 = Counter()
            for s in sets[max(0, i - 20):i]:
                dec20.update(min((x - 1) // 10, 5) for x in s)
            c10 = _win_count(sets, i, 10)
            c25 = _win_count(sets, i, 25)
            c30 = _win_count(sets, i, 30)
            c100 = _win_count(sets, i, 100)
            f = {}
            for x in range(1, 56):
                g = 41 if last[x] is None else min(i - last[x], 41)
                mp = max((pc[(min(x, yy), max(x, yy))] for yy in p1), default=0)
                f[x] = [1.0 if x in p1 else 0.0,
                        1.0 if x in p2 else 0.0,
                        g / 41.0,
                        c10[x] / 10.0,
                        c30[x] / 30.0,
                        cnt[x] / float(max(1, i)),
                        1.0 if x in adj else 0.0,
                        min(mp, 10) / 10.0,
                        1.0 if x in bon5 else 0.0,
                        dec20[min((x - 1) // 10, 5)] / 120.0]
            D.feat[i] = f
            D.cnt[i] = cnt[:]
            D.c10[i], D.c25[i], D.c30[i], D.c100[i] = c10, c25, c30, c100
            D.es[i] = es[:]
            D.win[i] = i
            # Markov bac 1: trung binh cua P(x ve | y ve ky truoc) tren 6 so
            # cua ky truoc, moi uoc luong co dan ve 6/55 voi do manh tau.
            tau = 40.0
            mk = [0.0] * 56
            for x in range(1, 56):
                s = 0.0
                for yy in p1:
                    s += (trans[yy][x] + tau * P0) / (cprev[yy] + tau)
                mk[x] = s / 6.0
            D.mk[i] = mk
        if i < n:
            if i >= 1:
                for yy in sets[i - 1]:
                    cprev[yy] += 1
                    for x in sets[i]:
                        trans[yy][x] += 1
            ss = sorted(sets[i])
            for a in range(6):
                x = ss[a]
                cnt[x] += 1
                last[x] = i
                for b in range(a + 1, 6):
                    pc[(x, ss[b])] += 1
            D.y[i] = {x: (1.0 if x in sets[i] else 0.0) for x in range(1, 56)}
            for x in range(1, 56):
                es[x] = lam * es[x] + (1.0 - lam) * (1.0 if x in sets[i] else 0.0)
    return D


# ---------------------------------------------------------------- thuat toan
class Model(object):
    ma = ten = nguyen_ly = ''
    refit = False

    def fit(self, D, upto, run):
        pass

    def prob(self, D, i):
        raise NotImplementedError


class A01Frequency(Model):
    ma, ten = 'A01', 'Tần suất xuất hiện'
    nguyen_ly = 'Đếm số lần xuất hiện của từng số trên toàn bộ lịch sử'

    def prob(self, D, i):
        c = D.cnt[i]
        return norm6({x: c[x] + 1e-9 for x in range(1, 56)})


class A02Bayes(Model):
    ma, ten = 'A02', 'Xác suất Bayes'
    nguyen_ly = ('Hậu nghiệm Beta–Binomial, tiên nghiệm Beta quanh 6/55 với '
                 'độ mạnh τ=60, cập nhật bằng mọi kỳ đã quay')

    def prob(self, D, i):
        c, w, tau = D.cnt[i], float(D.win[i]), 60.0
        return norm6({x: (c[x] + tau * P0) / (w + tau) for x in range(1, 56)})


class A03Markov(Model):
    ma, ten = 'A03', 'Markov Chain'
    nguyen_ly = ('Chuỗi Markov bậc 1: P(x về | y về ở kỳ liền trước), lấy '
                 'trung bình trên 6 số của kỳ trước, co dãn τ=40')

    def prob(self, D, i):
        mk = D.mk[i]
        return norm6({x: mk[x] for x in range(1, 56)})


class A04MonteCarlo(Model):
    ma, ten = 'A04', 'Monte Carlo Simulation'
    nguyen_ly = ('Mô phỏng N kỳ quay: rút vector tỷ lệ từ hậu nghiệm Dirichlet, '
                 'bốc 6 số không hoàn lại, loại các kỳ có tổng hoặc chẵn/lẻ '
                 'ngoài vùng lịch sử; đếm tần suất mỗi số')

    def __init__(self, sims):
        self.sims = sims

    def prob(self, D, i):
        """Lay mau long: 40 vector ty le tu hau nghiem Dirichlet, moi vector
        mo phong sims/40 ky. Bo 6 so duoc boc khong hoan lai bang meo Gumbel
        (Efraimidis-Spirakis): khoa = -log(U)/w, lay 6 khoa nho nhat. Dung
        chinh xac bang boc tuan tu nhung nhanh hon nhieu lan."""
        rnd = random.Random(101 + i)
        c, tau = D.cnt[i], 60.0
        lo, hi = D.sum_mu - 1.5 * D.sum_sd, D.sum_mu + 1.5 * D.sum_sd
        nums = list(range(1, 56))
        hit = [0] * 56
        done = tries = 0
        n_theta = 40
        per = max(1, self.sims // n_theta)
        while done < self.sims and tries < self.sims * 6:
            g = [rnd.gammavariate(c[x] + tau * P0, 1.0) + 1e-12 for x in nums]
            for _ in range(per):
                if done >= self.sims:
                    break
                tries += 1
                keys = [(-math.log(rnd.random()) / g[t], nums[t]) for t in range(55)]
                keys.sort()
                pick = [x for _, x in keys[:6]]
                if not (lo <= sum(pick) <= hi):
                    continue
                if not (2 <= sum(1 for x in pick if x % 2 == 0) <= 4):
                    continue
                done += 1
                for x in pick:
                    hit[x] += 1
        if done == 0:
            return {x: P0 for x in range(1, 56)}
        return norm6({x: hit[x] + 0.5 for x in range(1, 56)})


class A05MovingAverage(Model):
    ma, ten = 'A05', 'Moving Average'
    nguyen_ly = 'Trung bình trượt đơn giản: tần suất trong 25 kỳ gần nhất'

    def prob(self, D, i):
        c = D.c25[i]
        return norm6({x: c[x] + 0.5 for x in range(1, 56)})


class A06ExpSmoothing(Model):
    ma, ten = 'A06', 'Exponential Smoothing'
    nguyen_ly = ('Làm trơn hàm mũ λ=0,93: kỳ gần nhất có trọng số 0,07, kỳ '
                 'thứ 10 còn 0,035, kỳ thứ 50 còn 0,002')

    def prob(self, D, i):
        es = D.es[i]
        return norm6({x: es[x] + 0.02 for x in range(1, 56)})


class A07Poisson(Model):
    ma, ten = 'A07', 'Poisson Distribution'
    nguyen_ly = ('Số lần về của mỗi số trong 100 kỳ gần nhất coi như Poisson(λ); '
                 'xác suất về ở kỳ tới = 1 − e^(−λ/100)')

    def prob(self, D, i):
        c = D.c100[i]
        w = float(min(100, D.win[i]))
        return norm6({x: 1.0 - math.exp(-(c[x] + 0.5) / w) for x in range(1, 56)})


class A08Logistic(Model):
    ma, ten = 'A08', 'Logistic Regression'
    nguyen_ly = ('Hồi quy logistic 10 đặc trưng (kỳ trước, kỳ N−2, độ gan, tần '
                 'suất 10/30/toàn kỳ, số kề, bạn đồng hành, số phụ, nhóm chục) '
                 'trên mọi cặp (kỳ, con số), L2 = 1e−4')
    refit = True

    def __init__(self, epochs=40):
        self.epochs = epochs
        self.w = [0.0] * (NF + 1)
        self.w[NF] = math.log(P0 / (1 - P0))

    def fit(self, D, upto, run):
        rows = []
        for i in range(FIT_FROM, upto):
            f, y = D.feat[i], D.y[i]
            for x in range(1, 56):
                rows.append((f[x], y[x]))
        if not rows:
            return
        w = [0.0] * (NF + 1)
        w[NF] = math.log(P0 / (1 - P0))
        lr, l2, m = 0.6, 1e-4, float(len(rows))
        for _ep in range(self.epochs):
            g = [0.0] * (NF + 1)
            for f, y in rows:
                z = w[NF]
                for j in range(NF):
                    z += w[j] * f[j]
                e = sig(z) - y
                for j in range(NF):
                    g[j] += e * f[j]
                g[NF] += e
            for j in range(NF + 1):
                w[j] -= lr * (g[j] / m + (l2 * w[j] if j < NF else 0.0))
        self.w = w

    def prob(self, D, i):
        f, w = D.feat[i], self.w
        q = {}
        for x in range(1, 56):
            z = w[NF]
            fx = f[x]
            for j in range(NF):
                z += w[j] * fx[j]
            q[x] = sig(z)
        return norm6(q)


# ---- random forest: cay hoi quy tren histogram, thuan stdlib -------------
def _bin_edges(D, upto, nb):
    ed = []
    for j in range(NF):
        v = sorted(D.feat[i][x][j] for i in range(FIT_FROM, upto, 3)
                   for x in range(1, 56, 3))
        if not v:
            ed.append([0.5])
            continue
        qs = sorted({v[min(len(v) - 1, int(len(v) * t / nb))] for t in range(1, nb)})
        ed.append(qs if qs else [0.5])
    return ed


def _binify(f, ed):
    out = []
    for j in range(NF):
        e, v = ed[j], f[j]
        b = 0
        for t in e:
            if v > t:
                b += 1
            else:
                break
        out.append(b)
    return out


class _Node(object):
    __slots__ = ('j', 'b', 'lo', 'hi', 'val')


def _grow(B, Y, idx, depth, max_depth, min_leaf, nfeat, nbin, rnd):
    nd = _Node()
    s = sum(Y[t] for t in idx)
    nd.val = s / float(len(idx))
    nd.j = -1
    if depth >= max_depth or len(idx) < 2 * min_leaf:
        return nd
    best = None
    for j in rnd.sample(range(NF), nfeat):
        cn = [0] * (nbin + 1)
        cs = [0.0] * (nbin + 1)
        col = B[j]
        for t in idx:
            b = col[t]
            cn[b] += 1
            cs[b] += Y[t]
        tn, ts = float(len(idx)), s
        an = 0.0
        asum = 0.0
        for b in range(nbin):
            an += cn[b]
            asum += cs[b]
            bn = tn - an
            if an < min_leaf or bn < min_leaf:
                continue
            gain = asum * asum / an + (ts - asum) ** 2 / bn - ts * ts / tn
            if best is None or gain > best[0]:
                best = (gain, j, b, asum / an, (ts - asum) / bn)
    if best is None or best[0] <= 1e-12:
        return nd
    _, j, b, _vl, _vr = best
    col = B[j]
    li = [t for t in idx if col[t] <= b]
    ri = [t for t in idx if col[t] > b]
    if len(li) < min_leaf or len(ri) < min_leaf:
        return nd
    nd.j, nd.b = j, b
    nd.lo = _grow(B, Y, li, depth + 1, max_depth, min_leaf, nfeat, nbin, rnd)
    nd.hi = _grow(B, Y, ri, depth + 1, max_depth, min_leaf, nfeat, nbin, rnd)
    return nd


def _pred(nd, bx):
    while nd.j >= 0:
        nd = nd.lo if bx[nd.j] <= nd.b else nd.hi
    return nd.val


class A09Forest(Model):
    ma, ten = 'A09', 'Random Forest'
    nguyen_ly = ('Rừng cây hồi quy trên cùng 10 đặc trưng: 40 cây, sâu 4, '
                 'bootstrap mẫu + chọn ngẫu nhiên 4 đặc trưng mỗi nút')
    refit = True

    def __init__(self, trees=40, depth=4, nbin=10):
        self.trees, self.depth, self.nbin = trees, depth, nbin
        self.ed, self.forest = None, []

    def fit(self, D, upto, run):
        nb = self.nbin
        self.ed = _bin_edges(D, upto, nb)
        B = [[] for _ in range(NF)]
        Y = []
        for i in range(FIT_FROM, upto):
            f, y = D.feat[i], D.y[i]
            for x in range(1, 56):
                bx = _binify(f[x], self.ed)
                for j in range(NF):
                    B[j].append(bx[j])
                Y.append(y[x])
        m = len(Y)
        if m < 200:
            self.forest = []
            return
        rnd = random.Random(202 + run)
        self.forest = []
        for _t in range(self.trees):
            idx = [rnd.randrange(m) for _ in range(m)]
            self.forest.append(
                _grow(B, Y, idx, 0, self.depth, max(50, m // 100), 4, nb, rnd))

    def prob(self, D, i):
        if not self.forest:
            return {x: P0 for x in range(1, 56)}
        f = D.feat[i]
        q = {}
        for x in range(1, 56):
            bx = _binify(f[x], self.ed)
            q[x] = sum(_pred(t, bx) for t in self.forest) / len(self.forest)
        return norm6(q)


# ---- LSTM thuan Python ---------------------------------------------------
LSTM_FEAT = (0, 2, 3, 4, 9)        # ky truoc, do gan, f10, f30, nhom chuc nong


class A10LSTM(Model):
    ma, ten = 'A10', 'Neural Network (LSTM)'
    nguyen_ly = ('LSTM 1 lớp, 6 nơ-ron nhớ, trọng số dùng chung cho cả 55 con '
                 'số; mỗi con số là một chuỗi thời gian 5 đặc trưng, học bằng '
                 'BPTT trên 40 kỳ cuối')
    refit = True

    def __init__(self, H=6, L=40, epochs=8, lr=0.08):
        self.H, self.L, self.epochs, self.lr = H, L, epochs, lr
        self.P = None

    def _init(self, run):
        H, Din = self.H, len(LSTM_FEAT)
        rnd = random.Random(303 + run)
        sc = 1.0 / math.sqrt(H + Din)
        Wx = [[rnd.uniform(-sc, sc) for _ in range(Din)] for _ in range(4 * H)]
        Wh = [[rnd.uniform(-sc, sc) for _ in range(H)] for _ in range(4 * H)]
        b = [0.0] * (4 * H)
        for h in range(H):
            b[H + h] = 1.0                      # cong forget gate len, giu nho lau hon
        v = [rnd.uniform(-sc, sc) for _ in range(H)]
        bv = math.log(P0 / (1 - P0))
        return [Wx, Wh, b, v, bv]

    def _forward(self, P, seq):
        Wx, Wh, b, v, bv = P
        H = self.H
        h = [0.0] * H
        c = [0.0] * H
        cache = []
        for xt in seq:
            z = b[:]
            for g in range(4 * H):
                wx, wh = Wx[g], Wh[g]
                s = z[g]
                for d in range(len(xt)):
                    s += wx[d] * xt[d]
                for k in range(H):
                    s += wh[k] * h[k]
                z[g] = s
            ig = [sig(z[k]) for k in range(H)]
            fg = [sig(z[H + k]) for k in range(H)]
            og = [sig(z[2 * H + k]) for k in range(H)]
            gg = [math.tanh(z[3 * H + k]) for k in range(H)]
            cp = c
            c = [fg[k] * cp[k] + ig[k] * gg[k] for k in range(H)]
            tc = [math.tanh(c[k]) for k in range(H)]
            hp = h
            h = [og[k] * tc[k] for k in range(H)]
            o = bv + sum(v[k] * h[k] for k in range(H))
            cache.append((xt, hp, cp, ig, fg, og, gg, tc, h, sig(o)))
        return cache

    def fit(self, D, upto, run):
        H, Din = self.H, len(LSTM_FEAT)
        P = self._init(run)
        Wx, Wh, b, v, bv = P
        lo = max(FIT_FROM, upto - self.L)
        steps = list(range(lo, upto))
        if len(steps) < 10:
            self.P = P
            return
        mom = [[[0.0] * Din for _ in range(4 * H)],
               [[0.0] * H for _ in range(4 * H)],
               [0.0] * (4 * H), [0.0] * H, 0.0]
        lr = self.lr
        for ep in range(self.epochs):
            for x in range(1, 56):
                seq = [[D.feat[t][x][j] for j in LSTM_FEAT] for t in steps]
                tgt = [D.y[t][x] for t in steps]
                cache = self._forward(P, seq)
                gWx = [[0.0] * Din for _ in range(4 * H)]
                gWh = [[0.0] * H for _ in range(4 * H)]
                gb = [0.0] * (4 * H)
                gv = [0.0] * H
                gbv = 0.0
                dhn = [0.0] * H
                dcn = [0.0] * H
                for t in range(len(seq) - 1, -1, -1):
                    xt, hp, cp, ig, fg, og, gg, tc, hh, yh = cache[t]
                    do_ = yh - tgt[t]
                    gbv += do_
                    dh = dhn[:]
                    for k in range(H):
                        gv[k] += do_ * hh[k]
                        dh[k] += do_ * v[k]
                    dz = [0.0] * (4 * H)
                    dc = dcn[:]
                    for k in range(H):
                        dog = dh[k] * tc[k]
                        dc[k] += dh[k] * og[k] * (1.0 - tc[k] * tc[k])
                        dig = dc[k] * gg[k]
                        dgg = dc[k] * ig[k]
                        dfg = dc[k] * cp[k]
                        dcn[k] = dc[k] * fg[k]
                        dz[k] = dig * ig[k] * (1 - ig[k])
                        dz[H + k] = dfg * fg[k] * (1 - fg[k])
                        dz[2 * H + k] = dog * og[k] * (1 - og[k])
                        dz[3 * H + k] = dgg * (1 - gg[k] * gg[k])
                    nh = [0.0] * H
                    for g in range(4 * H):
                        d = dz[g]
                        if d == 0.0:
                            continue
                        gb[g] += d
                        row = gWx[g]
                        for q in range(Din):
                            row[q] += d * xt[q]
                        row = gWh[g]
                        whg = Wh[g]
                        for k in range(H):
                            row[k] += d * hp[k]
                            nh[k] += whg[k] * d
                    dhn = nh
                nrm = float(len(seq))
                for g in range(4 * H):
                    for q in range(Din):
                        mom[0][g][q] = 0.9 * mom[0][g][q] + gWx[g][q] / nrm
                        Wx[g][q] -= lr * mom[0][g][q]
                    for k in range(H):
                        mom[1][g][k] = 0.9 * mom[1][g][k] + gWh[g][k] / nrm
                        Wh[g][k] -= lr * mom[1][g][k]
                    mom[2][g] = 0.9 * mom[2][g] + gb[g] / nrm
                    b[g] -= lr * mom[2][g]
                for k in range(H):
                    mom[3][k] = 0.9 * mom[3][k] + gv[k] / nrm
                    v[k] -= lr * mom[3][k]
                mom[4] = 0.9 * mom[4] + gbv / nrm
                bv -= lr * mom[4]
                P[4] = bv
            lr *= 0.9
        self.P = P

    def prob(self, D, i):
        if self.P is None:
            return {x: P0 for x in range(1, 56)}
        lo = max(FIT_FROM, i - self.L)
        steps = list(range(lo, i + 1))
        q = {}
        for x in range(1, 56):
            seq = [[D.feat[t][x][j] for j in LSTM_FEAT] for t in steps]
            q[x] = self._forward(self.P, seq)[-1][9]
        return norm6(q)


class A11KNN(Model):
    ma, ten = 'A11', 'K-Nearest Neighbors'
    nguyen_ly = ('Tìm 20 kỳ quá khứ có trạng thái đi trước giống hiện tại nhất '
                 '(tổng, chẵn/lẻ, thấp/cao, cặp liên tiếp, biên độ, số nhóm chục '
                 'của kỳ liền trước), rồi lấy tần suất các số đã về NGAY SAU '
                 'những kỳ đó')

    def __init__(self, k=20):
        self.k = k

    def prob(self, D, i):
        d0 = D.desc[i]
        cand = []
        for j in range(FIT_FROM, i):
            dj = D.desc[j]
            s = 0.0
            for a in range(6):
                t = d0[a] - dj[a]
                s += t * t
            cand.append((s, j))
        cand.sort()
        nb = cand[:self.k]
        if not nb:
            return {x: P0 for x in range(1, 56)}
        c = [0] * 56
        for _, j in nb:
            for x in D.sets[j]:
                c[x] += 1
        k, tau = float(len(nb)), 30.0
        return norm6({x: (c[x] + tau * P0) / (k + tau) for x in range(1, 56)})


class A12Ensemble(Model):
    ma, ten = 'A12', 'Ensemble Learning'
    nguyen_ly = ('Hedge trực tuyến trên 11 thuật toán CỘNG một "chuyên gia" '
                 'mốc ngẫu nhiên 6/55: trọng số ∝ exp(−2·tổng log-loss tích luỹ). '
                 'Thuật toán nào không hơn mốc thì trọng số tụt về 0 và mốc '
                 'chiếm phần lớn — đó là lý do ensemble ở đây hội tụ về 6/55')

    def __init__(self, members, eta=2.0):
        self.members = members
        self.eta = eta
        self.cum = {m.ma: 0.0 for m in members}
        self.cum['BASE'] = 0.0
        self.nrec = 0

    def weights(self):
        keys = list(self.cum.keys())
        if self.nrec == 0:
            return {k: 1.0 / len(keys) for k in keys}
        mn = min(self.cum.values())
        w = {k: math.exp(-self.eta * (self.cum[k] - mn)) for k in keys}
        t = sum(w.values())
        return {k: v / t for k, v in w.items()}

    def combine(self, preds):
        w = self.weights()
        acc = {x: w['BASE'] * P0 for x in range(1, 56)}
        for ma, p in preds.items():
            wm = w.get(ma, 0.0)
            if wm <= 0:
                continue
            for x in range(1, 56):
                acc[x] += wm * p[x]
        return norm6(acc), w

    def record(self, preds, truth):
        for ma, p in preds.items():
            self.cum[ma] += log_loss(p, truth)
        self.cum['BASE'] += LL0
        self.nrec += 1


# -------------------------------------------------------------- thuoc do
def log_loss(p, truth):
    s = 0.0
    for x in range(1, 56):
        q = min(max(p[x], PMIN), 1.0 - PMIN)
        s -= math.log(q) if x in truth else math.log(1.0 - q)
    return s / 55.0


def brier(p, truth):
    s = 0.0
    for x in range(1, 56):
        y = 1.0 if x in truth else 0.0
        s += (p[x] - y) ** 2
    return s / 55.0


def top6(p):
    return set(sorted(range(1, 56), key=lambda x: (-p[x], x))[:6])


def mean_rank(p, truth):
    order = sorted(range(1, 56), key=lambda x: (-p[x], x))
    pos = {x: r for r, x in enumerate(order, 1)}
    return sum(pos[x] for x in truth) / 6.0


# Phuong sai cua so con so trung khi lay 6 trong 55 va 6 so duoc quay:
# sieu boi, Var = n*K/N*(1-K/N)*(N-n)/(N-1)
VAR_HIT = 6 * (6.0 / 55) * (49.0 / 55) * (49.0 / 54)
SD_HIT = VAR_HIT ** 0.5


def danh_gia(rows, eval_n, refit_every, sims, lstm_epochs, verbose=True):
    """Walk-forward tren `eval_n` ky cuoi. Tra ve bang 12 thuat toan va du doan."""
    n = len(rows)
    start = n - eval_n
    if start < FIT_FROM + 20:
        raise RuntimeError('khong du lich su: can it nhat %d ky truoc cua so danh gia'
                           % (FIT_FROM + 20))
    D = prepare(rows, FIT_FROM, n)

    base = [A01Frequency(), A02Bayes(), A03Markov(), A04MonteCarlo(sims),
            A05MovingAverage(), A06ExpSmoothing(), A07Poisson(),
            A08Logistic(), A09Forest(), A10LSTM(epochs=lstm_epochs),
            A11KNN()]
    ens = A12Ensemble(base)
    acc = {m.ma: {'hit': 0, 'll': 0.0, 'br': 0.0, 'rk': 0.0, 'll_list': []}
           for m in base}
    acc[ens.ma] = {'hit': 0, 'll': 0.0, 'br': 0.0, 'rk': 0.0, 'll_list': []}

    run = 0
    for i in range(start, n):
        if (i - start) % refit_every == 0:
            run += 1
            for m in base:
                if m.refit:
                    m.fit(D, i, run)
            if verbose:
                print('    fit lai 3 mo hinh hoc tham so tai ky %s (%d/%d)'
                      % (rows[i]['ky'], i - start + 1, eval_n))
        truth = D.sets[i]
        preds = {}
        for m in base:
            p = m.prob(D, i)
            preds[m.ma] = p
        pe, _w = ens.combine(preds)
        preds_all = dict(preds)
        preds_all[ens.ma] = pe
        for ma, p in preds_all.items():
            a = acc[ma]
            a['hit'] += len(top6(p) & truth)
            ll = log_loss(p, truth)
            a['ll'] += ll
            a['ll_list'].append(ll)
            a['br'] += brier(p, truth)
            a['rk'] += mean_rank(p, truth)
        ens.record(preds, truth)

    # fit lan cuoi tren TOAN BO lich su, roi du doan ky tiep theo
    run += 1
    for m in base:
        if m.refit:
            m.fit(D, n, run)
    final = {}
    for m in base:
        final[m.ma] = m.prob(D, n)
    pe, wfin = ens.combine(final)
    final[ens.ma] = pe

    bang = []
    for m in base + [ens]:
        a = acc[m.ma]
        tb = a['hit'] / float(eval_n)
        z = (tb - 6 * P0) / (SD_HIT / math.sqrt(eval_n))
        ll = a['ll'] / eval_n
        d = [LL0 - v for v in a['ll_list']]
        md = sum(d) / len(d)
        sd = (sum((v - md) ** 2 for v in d) / max(1, len(d) - 1)) ** 0.5
        t = md / (sd / math.sqrt(len(d))) if sd > 0 else 0.0
        bang.append({
            'ma': m.ma, 'ten': m.ten, 'nguyen_ly': m.nguyen_ly,
            'so_ky_danh_gia': eval_n,
            'trung_tb': round(tb, 3), 'trung_moc': 0.655,
            'z_trung': round(z, 2), 'p_trung': round(p_hai_duoi(z), 4),
            'log_loss': round(ll, 5), 'll_moc': round(LL0, 5),
            'loi_ich_ll': round(md, 5), 't_ll': round(t, 2),
            'p_ll': round(p_hai_duoi(t), 4),
            'brier': round(a['br'] / eval_n, 6), 'brier_moc': round(BR0, 6),
            'hang_tb': round(a['rk'] / eval_n, 2), 'hang_moc': RANK0,
            'trong_so_ensemble': (100.0 if m.ma == 'A12'
                                  else round(100.0 * wfin.get(m.ma, 0.0), 2)),
            'trong_so_moc': round(100.0 * wfin.get('BASE', 0.0), 2),
        })
    bang.sort(key=lambda r: r['log_loss'])
    for r, row in enumerate(bang, 1):
        row['hang'] = r
        # Phan biet hai huong lech. Gop chung chung lai la cach doc sai bang
        # nay: "hon moc 2 sigma" la chuyen phai dem so phep thu truoc khi tin,
        # con "kem moc 2 sigma" khong phai may rui — do la cai gia that cua
        # viec nhoi them tin hieu khong co vao mot hien tuong ngau nhien.
        if row['t_ll'] >= 2 or row['z_trung'] >= 2:
            row['huong'] = 'hon'
            row['ket_luan'] = ('tốt hơn mốc ≥2σ — đếm số phép thử (12 thuật '
                               'toán, kỳ vọng 0,55 dòng như vậy) trước khi tin')
        elif row['t_ll'] <= -2 or row['z_trung'] <= -2:
            row['huong'] = 'kem'
            row['ket_luan'] = ('kém mốc ≥2σ — thêm "tín hiệu" vào một hiện '
                               'tượng ngẫu nhiên làm hiệu chỉnh xấu đi thật')
        else:
            row['huong'] = 'ngang'
            row['ket_luan'] = 'không phân biệt được với mốc ngẫu nhiên'
    return D, bang, final, wfin, round(100.0 * wfin.get('BASE', 0.0), 2)


# ------------------------------------------------- bang xac suat theo con so
def bang_xac_suat(rows, D, final, ens_ma='A12'):
    n = len(rows)
    cnt = D.cnt[n]
    pe = final[ens_ma]
    out = []
    sd = (n * P0 * (1 - P0)) ** 0.5
    for x in range(1, 56):
        c = cnt[x]
        z = (c - n * P0) / sd
        p = p_hai_duoi(z)
        lo, hi = wilson(c, n)
        out.append({
            'so': x, 'lan_ve': c, 'so_ky': n,
            'tan_suat': round(100.0 * c / n, 2),
            'tan_suat_moc': round(100.0 * P0, 2),
            'ci_lo': round(100.0 * lo, 2), 'ci_hi': round(100.0 * hi, 2),
            'trong_moc': 1 if lo <= P0 <= hi else 0,
            'xs_mo_hinh': round(100.0 * pe[x], 2),
            'lech_mo_hinh': round(100.0 * (pe[x] - P0), 2),
            'z': round(z, 2), 'p_value': round(p, 4),
            'do_tin_cay': round(100.0 * (1.0 - p), 1),
            'chi2_gop': round((c - n * P0) ** 2 / (n * P0), 3),
            'ket_luan': ('không khác mốc 10,909%' if abs(z) < 2
                         else 'lệch ≥2σ (trong 55 phép thử, kỳ vọng ~2,5 dòng như vậy)'),
        })
    chi_tiet = []
    for ma, p in sorted(final.items()):
        order = sorted(range(1, 56), key=lambda x: (-p[x], x))
        pos = {x: r for r, x in enumerate(order, 1)}
        for x in range(1, 56):
            chi_tiet.append({'ma': ma, 'so': x,
                             'xs': round(100.0 * p[x], 2),
                             'lech': round(100.0 * (p[x] - P0), 2),
                             'hang': pos[x]})
    return out, chi_tiet


def kiem_dinh_tong(rows, D, bang):
    """Cac kiem dinh tren CA bang, de doc cac dong le dung boi canh."""
    n = len(rows)
    cnt = D.cnt[n]
    obs = [cnt[x] for x in range(1, 56)]
    e = n * P0
    chi2 = sum((o - e) ** 2 / e for o in obs)
    p1 = p_chi2(chi2, 54)

    # phan tan Poisson: var/mean cua 55 so dem, ky vong ~1 neu Poisson
    mu = sum(obs) / 55.0
    var = sum((o - mu) ** 2 for o in obs) / 54.0
    disp = var / mu if mu else 0.0
    chi2d = 54.0 * disp
    p2 = p_chi2(chi2d, 54)

    # so dong |z| >= 2 trong bang 55 con so, so voi ky vong 4,55%
    k = sum(1 for r in bang if abs(r['z']) >= 2)
    exp_k = 55 * 0.0455

    # kiem dinh tong 6 so: trung binh so voi ky vong ly thuyet 168
    sums = [sum(r['n']) for r in rows]
    ms = sum(sums) / float(n)
    sd_th = math.sqrt(6 * (55 * 55 - 1) / 12.0 * (49.0 / 54.0))
    zs = (ms - 168.0) / (sd_th / math.sqrt(n))

    # lap lai so voi ky truoc: ky vong 6*6/55 = 0,6545 so/ky
    rep = [len(D.sets[i] & D.sets[i - 1]) for i in range(1, n)]
    mr = sum(rep) / float(len(rep))
    zr = (mr - 6 * P0) / (SD_HIT / math.sqrt(len(rep)))

    return [
        {'ten': 'Chi-square đồng đều 55 con số', 'thong_ke': round(chi2, 2),
         'bac_tu_do': 54, 'p_value': round(p1, 4),
         'moc': 'kỳ vọng ≈54 nếu mọi số đồng xác suất',
         'ket_luan': ('không bác bỏ được giả thuyết đồng đều' if p1 > 0.05
                      else 'bác bỏ ở mức 5% — kiểm lại dữ liệu trước khi kết luận')},
        {'ten': 'Phân tán Poisson (var/mean số lần về)', 'thong_ke': round(disp, 3),
         'bac_tu_do': 54, 'p_value': round(p2, 4),
         'moc': 'kỳ vọng 1,000 nếu đếm theo Poisson',
         'ket_luan': ('khớp Poisson' if p2 > 0.05 else 'lệch Poisson ở mức 5%')},
        {'ten': 'Số con số có |z| ≥ 2', 'thong_ke': k, 'bac_tu_do': 55,
         'p_value': round(p_hai_duoi((k - exp_k) / math.sqrt(55 * .0455 * .9545)), 4),
         'moc': 'kỳ vọng %.1f dòng do thuần may rủi' % exp_k,
         'ket_luan': 'đếm số phép thử trước khi gọi bất kỳ dòng nào là quy luật'},
        {'ten': 'Tổng 6 số, trung bình', 'thong_ke': round(ms, 2), 'bac_tu_do': n - 1,
         'p_value': round(p_hai_duoi(zs), 4), 'moc': 'kỳ vọng lý thuyết 168,0',
         'ket_luan': ('khớp kỳ vọng (z=%.2f)' % zs)},
        {'ten': 'Số trùng với kỳ liền trước, trung bình', 'thong_ke': round(mr, 3),
         'bac_tu_do': n - 2, 'p_value': round(p_hai_duoi(zr), 4),
         'moc': 'kỳ vọng 0,655 nếu hai kỳ độc lập',
         'ket_luan': ('khớp giả thuyết độc lập (z=%.2f)' % zr)},
    ]


# ------------------------------------------------------------ chon bo so
def chon_bo_so(final, ens_ma='A12', want=10, seed=404, samples=200000):
    """`want` bo 6 so theo xac suat ensemble, loc cho cac bo roi nhau nhat.

    Diem cua mot bo = tong log(p_x / (6/55)). Vi ensemble gan nhu bang moc
    ngau nhien, diem cua moi bo gan nhu bang nhau — nen tu do con lai duoc
    dung de phu rong bang so, thu duy nhat do duoc co anh huong thuc.
    """
    p = final[ens_ma]
    lw = {x: math.log(p[x] / P0) for x in range(1, 56)}
    rnd = random.Random(seed)
    per = max(5000, samples // want)
    chon, used = [], set()
    for _ in range(want):
        free = [x for x in range(1, 56) if x not in used]
        pool = free if len(free) >= 6 else list(range(1, 56))
        bv, bc = None, None
        for _k in range(per):
            c = set(rnd.sample(pool, 6))
            if pool is not free and any(len(c & set(b)) > 1 for _, b in chon):
                continue
            v = sum(lw[x] for x in c)
            if bv is None or v > bv:
                bv, bc = v, c
        if bc is None:
            break
        chon.append((bv, tuple(sorted(bc))))
        used |= bc
    out = []
    for r, (v, c) in enumerate(chon, 1):
        cs = set(c)
        out.append({'hang': r, 'bo_so': ' · '.join('%02d' % x for x in c),
                    's1': c[0], 's2': c[1], 's3': c[2], 's4': c[3],
                    's5': c[4], 's6': c[5], 'tong': sum(c),
                    'so_chan': sum(1 for x in c if x % 2 == 0),
                    'so_thap': sum(1 for x in c if x <= 27),
                    'nguyen_to': len(cs & PRIMES),
                    'diem_log': round(v, 4),
                    'xs_tb': round(100.0 * sum(p[x] for x in c) / 6.0, 2),
                    'xs_moc': round(100.0 * P0, 2),
                    'trung_bo_khac': max([len(cs & set(b)) for _, b in chon
                                          if b != c] or [0]),
                    'p_jackpot': '1/28.989.675'})
    return out


# ---------------------------------------------------------------------- IO
def ghi(out_dir, bang, so_bang, chi_tiet, kd, bo_so):
    os.makedirs(out_dir, exist_ok=True)
    files = {'thuat_toan': bang, 'xac_suat_so': so_bang,
             'thuat_toan_chi_tiet': chi_tiet, 'kiem_dinh': kd,
             'du_doan_ensemble': bo_so}
    for name, data in files.items():
        p = os.path.join(out_dir, name + '.json')
        with open(p, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, ensure_ascii=False)
        print('  %-22s %6d dong  %s' % (name, len(data), p))


def chay(rows, out_dir, eval_n=60, refit=12, quick=False, want=10):
    """Toan bo buoc 6 cua duong ong: danh gia, bang xac suat, kiem dinh, bo so.

    refresh_655.py goi ham nay; main() cua file nay cung goi no, nen hai duong
    vao khong bao gio lech nhau.
    """
    sims = 300 if quick else 1200
    ep = 2 if quick else 8
    ev = min(eval_n, 20) if quick else eval_n
    samples = 20000 if quick else 200000

    print('    walk-forward %d ky x 12 thuat toan (fit lai moi %d ky)' % (ev, refit))
    D, bang, final, wfin, w_base = danh_gia(rows, ev, refit, sims, ep)
    so_bang, chi_tiet = bang_xac_suat(rows, D, final)
    kd = kiem_dinh_tong(rows, D, so_bang)
    bo_so = chon_bo_so(final, want=want, samples=samples)
    ghi(out_dir, bang, so_bang, chi_tiet, kd, bo_so)

    print()
    print('XEP HANG 12 THUAT TOAN (sap theo log-loss, thap hon la tot hon)')
    print('  %-4s %-26s %7s %7s %9s %9s %7s' %
          ('ma', 'ten', 'trung', 'z', 'log-loss', 'loi ich', 'hang'))
    for r in bang:
        print('  %-4s %-26s %7.3f %7.2f %9.5f %9.5f %7.2f' %
              (r['ma'], r['ten'][:26], r['trung_tb'], r['z_trung'],
               r['log_loss'], r['loi_ich_ll'], r['hang_tb']))
    print('  %-4s %-26s %7.3f %7s %9.5f %9s %7.1f' %
          ('--', 'MOC NGAU NHIEN 6/55', 0.655, '0', LL0, '0', 28.0))
    print()
    print('Trong so chuyen gia "moc ngau nhien" trong ensemble: %.2f%%' % w_base)
    print('HON moc >=2 sigma: %d/12  (ky vong do may rui ~0,55 dong)'
          % sum(1 for r in bang if r['huong'] == 'hon'))
    print('KEM moc >=2 sigma: %d/12  (khong phai may rui: cai gia cua viec nhoi'
          ' tin hieu khong co)' % sum(1 for r in bang if r['huong'] == 'kem'))
    print()
    print('BO SO KY TIEP THEO (xac suat jackpot moi bo: 1/28.989.675)')
    for r in bo_so:
        print('  %2d  %s   tong %3d  xs TB %.3f%% (moc %.3f%%)'
              % (r['hang'], r['bo_so'], r['tong'], r['xs_tb'], r['xs_moc']))
    return bang, so_bang, kd, bo_so, w_base


def load_rows(cache):
    with open(cache, encoding='utf-8') as fh:
        kho = json.load(fh)
    if isinstance(kho, dict):
        kho = list(kho.values())
    return sorted(kho, key=lambda r: r['ky'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='out')
    ap.add_argument('--cache', default=os.path.join('data', 'kho_ky_quay.json'))
    ap.add_argument('--draws', type=int, default=200)
    ap.add_argument('--eval', type=int, default=60, help='so ky walk-forward')
    ap.add_argument('--refit', type=int, default=12, help='fit lai moi N ky')
    ap.add_argument('--quick', action='store_true')
    a = ap.parse_args()

    rows = load_rows(a.cache)[-a.draws:]
    print('Du lieu: %d ky, %s -> %s (%s)'
          % (len(rows), rows[0]['ky'], rows[-1]['ky'], rows[-1]['date']))
    chay(rows, a.out, a.eval, a.refit, a.quick)
    print()
    print('Nhac lai: moi ky quay doc lap. Xac suat jackpot cua moi bo tren day')
    print('dung bang 1/28.989.675, y nhu mot bo bat ky. Bang xep hang o tren la')
    print('bang chung cho dieu do, khong phai mot thang do do chinh xac.')


if __name__ == '__main__':
    main()
