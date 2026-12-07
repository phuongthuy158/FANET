"""stats.py — Thống kê: trung bình, nửa độ rộng khoảng tin cậy 95%, kiểm định Wilcoxon chính xác."""
import math
from collections import defaultdict

# Giá trị t hai phía 95% theo bậc tự do
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262,
       10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110,
       18: 2.101, 19: 2.093, 20: 2.086, 25: 2.060, 30: 2.042}


def mean(x):
    return sum(x) / len(x) if x else float("nan")


def ci95(x):
    """Nửa độ rộng khoảng tin cậy 95% của trung bình (phân phối t)."""
    n = len(x)
    if n < 2:
        return float("nan")
    m = mean(x)
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    df = n - 1
    t = T95.get(df) or next((T95[k] for k in sorted(T95) if k >= df), 1.96)
    return t * sd / math.sqrt(n)


def wilcoxon(x, y):
    """Kiểm định Wilcoxon hạng có dấu, hai phía, tính chính xác.
    Bỏ các hiệu số bằng 0; hạng trùng nhau lấy hạng trung bình. Trả về p-value."""
    d = [a - b for a, b in zip(x, y) if abs(a - b) > 1e-12]
    n = len(d)
    if n == 0:
        return 1.0
    order = sorted(range(n), key=lambda i: abs(d[i]))
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(abs(d[order[j + 1]]) - abs(d[order[i]])) < 1e-12:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    r2 = [int(round(2 * r)) for r in ranks]          # nhân 2 để hạng trung bình thành số nguyên
    w = sum(r for r, v in zip(r2, d) if v > 0)
    dist = {0: 1}                                    # phân phối tổng hạng dương dưới H0
    for r in r2:
        nd = defaultdict(int)
        for s, c in dist.items():
            nd[s] += c
            nd[s + r] += c
        dist = nd
    total = 2 ** n
    lo = sum(c for s, c in dist.items() if s <= w) / total
    hi = sum(c for s, c in dist.items() if s >= w) / total
    return min(1.0, 2 * min(lo, hi))
