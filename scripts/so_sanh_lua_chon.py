#!/usr/bin/env python3
"""so_sanh_lua_chon.py — so sánh cách các giao thức chọn chặng kế tiếp cho CÙNG MỘT GÓI.

Mỗi giao thức một cột: bản đồ đường đi của gói, và bảng từng chặng với các đại lượng đo trên cùng một
thước cho mọi giao thức (tính từ vị trí UAV do NS-3 ghi lại):
  - khoảng cách giữa hai UAV của chặng (càng gần tầm phủ 250 m càng dễ đứt),
  - tiến gần đích: khoảng cách tới đích giảm được bao nhiêu mét sau chặng đó,
  - liên kết còn sống: liên kết của chặng đó còn tồn tại bao lâu nữa (theo đường bay thật, tối đa 15 s).
Q-routing chọn theo bảng Q (trạng thái η, Δh, ℓ, c); AODV đi theo đường tìm được bằng RREQ/RREP;
OLSR đi theo đường ngắn nhất tính từ bản đồ topo phát định kỳ.

Dữ liệu: anim/<GIAO_THUC>.xml và anim/<GIAO_THUC>_duong_di.csv (do scripts/anim.sh tạo ra).
Khoảng cách tính trên mặt phẳng (bỏ qua chênh lệch độ cao ≤ 50 m), nên là giá trị xấp xỉ.

Dùng (trong thư mục fanet-qrl):
  python3 scripts/so_sanh_lua_chon.py                       gói đầu tiên mà mọi giao thức đều giao được
  python3 scripts/so_sanh_lua_chon.py --luong 8 --ca-goi-mat lấy cả gói bị mất ở giao thức khác
  python3 scripts/so_sanh_lua_chon.py --luong 4 --goi 30    đúng gói số 30 của luồng 4
  python3 scripts/so_sanh_lua_chon.py --tat-ca-luong --ca-goi-mat  mỗi luồng một hình, trong anim/so_sanh_lua_chon/
  python3 scripts/so_sanh_lua_chon.py --tong-hop            thống kê mọi gói: chặng dài, liên kết sống bao lâu
Kết quả: anim/so_sanh_lua_chon_*.png
"""
import argparse
import csv
import math
import os
import re
import sys
from bisect import bisect_right
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM = os.path.join(REPO, "anim")
RANGE = 250.0
LET_MAX = 15.0
NAMES = {"QROUTING": "Q-routing", "AODV": "AODV", "OLSR": "OLSR (mặc định)", "OLSR_FAST": "OLSR (HELLO 1 s, TC 2 s)"}
RULES = {"QROUTING": "Chọn hàng xóm có Q lớn nhất (học từ η, Δh, ℓ, c)",
         "AODV": "Đi theo đường tìm được bằng RREQ/RREP (thường ít chặng nhất)",
         "OLSR": "Đi theo đường ngắn nhất trên bản đồ topo (HELLO 2 s, TC 5 s)",
         "OLSR_FAST": "Đi theo đường ngắn nhất trên bản đồ topo (HELLO 1 s, TC 2 s)"}


def read_positions(xml_path):
    track = defaultdict(lambda: ([], [], []))
    node_re = re.compile(r'<node id="(\d+)"[^>]*locX="([-\d.e]+)" locY="([-\d.e]+)"')
    pos_re = re.compile(r'<nu p="p" t="([-\d.e]+)" id="(\d+)" x="([-\d.e]+)" y="([-\d.e]+)"')
    with open(xml_path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = pos_re.search(line)
            if m:
                ts, xs, ys = track[int(m.group(2))]
                ts.append(float(m.group(1)))
                xs.append(float(m.group(3)))
                ys.append(float(m.group(4)))
                continue
            m = node_re.search(line)
            if m and int(m.group(1)) not in track:
                ts, xs, ys = track[int(m.group(1))]
                ts.append(0.0)
                xs.append(float(m.group(2)))
                ys.append(float(m.group(3)))
    return dict(track)


def pos_at(track, i, t):
    ts, xs, ys = track[i]
    k = bisect_right(ts, t) - 1
    if k < 0:
        return xs[0], ys[0]
    if k >= len(ts) - 1:
        return xs[-1], ys[-1]
    w = (t - ts[k]) / (ts[k + 1] - ts[k]) if ts[k + 1] > ts[k] else 0.0
    return xs[k] + w * (xs[k + 1] - xs[k]), ys[k] + w * (ys[k + 1] - ys[k])


def link_life(track, a, b, t, t_end):
    """Liên kết a–b còn tồn tại bao lâu kể từ t (theo vị trí thật, bước 0,1 s, tối đa LET_MAX)."""
    if math.dist(pos_at(track, a, t), pos_at(track, b, t)) > RANGE:
        return 0.0
    step, s = 0.1, 0.0
    while s < LET_MAX and t + s <= t_end:
        if math.dist(pos_at(track, a, t + s), pos_at(track, b, t + s)) > RANGE:
            return s
        s += step
    return min(s, LET_MAX)


def read_paths(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            t_arr = float(r["thoiGianToi_s"])
            out[(int(r["luong"]), int(r["stt"]))] = {
                "tArr": t_arr, "tSend": t_arr - float(r["doTre_ms"]) / 1000.0, "delay": float(r["doTre_ms"]),
                "path": [int(v) for v in r["duongDi"].split(">")]}
    return out


def hop_metrics(track, r, t_end):
    path, t = r["path"], r["tSend"]
    dst = pos_at(track, path[-1], t)
    hops = []
    for a, b in zip(path, path[1:]):
        pa, pb = pos_at(track, a, t), pos_at(track, b, t)
        hops.append({"a": a, "b": b, "dist": math.dist(pa, pb),
                     "prog": math.dist(pa, dst) - math.dist(pb, dst),
                     "life": link_life(track, a, b, t, t_end)})
    return hops


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--giao-thuc", help="danh sách cách nhau bởi dấu phẩy (mặc định: mọi giao thức có trong anim/)")
    ap.add_argument("--luong", type=int)
    ap.add_argument("--goi", type=int)
    ap.add_argument("--thoi-gian", type=float, default=20.0)
    ap.add_argument("--ca-goi-mat", action="store_true", help="lấy cả gói bị mất ở giao thức khác")
    ap.add_argument("--tong-hop", action="store_true", help="thống kê trên mọi gói thay vì vẽ một gói")
    ap.add_argument("--tat-ca-luong", action="store_true", help="vẽ một hình cho mỗi luồng (để chọn hình đưa vào báo cáo)")
    args = ap.parse_args()
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        sys.exit("Can matplotlib: pip3 install matplotlib")

    if args.giao_thuc:
        protos = [p.strip().upper() for p in args.giao_thuc.split(",")]
    else:
        protos = [p for p in NAMES if os.path.exists(os.path.join(ANIM, p + "_duong_di.csv"))
                  and os.path.exists(os.path.join(ANIM, p + ".xml"))]
    if len(protos) < 2:
        sys.exit("Can it nhat 2 giao thuc da chay anim.sh (anim/<GIAO_THUC>.xml va _duong_di.csv).")
    print("Doc du lieu: %s ..." % ", ".join(protos))
    tracks = {p: read_positions(os.path.join(ANIM, p + ".xml")) for p in protos}
    logs = {p: read_paths(os.path.join(ANIM, p + "_duong_di.csv")) for p in protos}
    t_end = max(r["tArr"] for lg in logs.values() for r in lg.values())

    if args.tong_hop:
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
        rows = []
        for p in protos:
            dists, lives, progs, nh = [], [], [], []
            for r in logs[p].values():
                if r["tSend"] < args.thoi_gian:
                    continue
                hm = hop_metrics(tracks[p], r, t_end)
                nh.append(len(hm))
                for h in hm:
                    dists.append(h["dist"])
                    lives.append(h["life"])
                    progs.append(h["prog"])
            rows.append((p, len(nh), sum(nh) / max(1, len(nh)), sum(dists) / max(1, len(dists)),
                         sum(progs) / max(1, len(progs)), sum(lives) / max(1, len(lives)),
                         sum(1 for v in lives if v < 2.0) / max(1, len(lives))))
            axes[0].hist(dists, bins=25, range=(0, RANGE), histtype="step", lw=2, label=NAMES[p], density=True)
            axes[1].hist(lives, bins=30, range=(0, LET_MAX), histtype="step", lw=2, label=NAMES[p], density=True)
        axes[0].set_title("Độ dài mỗi chặng (m)")
        axes[1].set_title("Liên kết của chặng còn sống bao lâu (s)")
        for ax in axes[:2]:
            ax.legend(fontsize=8)
            ax.grid(alpha=0.3)
        axes[2].axis("off")
        short = {"QROUTING": "Q-routing", "AODV": "AODV", "OLSR": "OLSR", "OLSR_FAST": "OLSR nhanh"}
        cell = [[short.get(p, p), str(n), "%.2f" % h, "%.0f" % d, "%.0f" % pr, "%.1f" % lv, "%.0f%%" % (100 * w)]
                for p, n, h, d, pr, lv, w in rows]
        tb = axes[2].table(cellText=cell, colLabels=["Giao thức", "Gói\ntới đích", "Chặng\nTB", "Dài/chặng\n(m)",
                                                      "Tiến gần\n/chặng (m)", "Liên kết\nsống (s)", "Chặng sống\n< 2 s"],
                           loc="center", cellLoc="center", colWidths=[0.2] + [0.13] * 6)
        tb.auto_set_font_size(False)
        tb.set_fontsize(8)
        tb.scale(1.2, 1.9)
        axes[2].text(0.5, 0.05, "OLSR nhanh: HELLO 1 s, TC 2 s", transform=axes[2].transAxes, ha="center", fontsize=7)
        fig.suptitle("Chất lượng các chặng mà mỗi giao thức chọn (mọi gói tới đích từ giây %.0f)" % args.thoi_gian)
        fig.tight_layout()
        out = os.path.join(ANIM, "so_sanh_lua_chon_tong_hop.png")
        fig.savefig(out, dpi=150)
        print("Da ve:", out)
        for row in rows:
            print("  %-26s goi %4d | chang TB %.2f | dai %.0f m | tien gan %.0f m | lien ket song %.1f s | < 2 s: %.0f%%"
                  % (NAMES[row[0]], row[1], row[2], row[3], row[4], row[5], 100 * row[6]))
        return

    ref = "QROUTING" if "QROUTING" in protos else protos[0]
    if args.tat_ca_luong:
        flows = sorted({k[0] for k in logs[ref]})
        outdir = os.path.join(ANIM, "so_sanh_lua_chon")
        os.makedirs(outdir, exist_ok=True)
        made = []
        for fl in flows:
            print("\n== Luong %d" % fl)
            out = make_figure(plt, args, protos, tracks, logs, t_end, fl, None, outdir)
            if out:
                made.append(out)
        print("\nDa ve %d hinh trong %s" % (len(made), outdir))
        return
    make_figure(plt, args, protos, tracks, logs, t_end, args.luong, args.goi, ANIM)


def fail(msg):
    print(msg)
    return None


def make_figure(plt, args, protos, tracks, logs, t_end, luong, goi, outdir):
    ref = "QROUTING" if "QROUTING" in protos else protos[0]
    if luong is not None and goi is not None:
        key = (luong, goi)
        if not any(key in logs[p] for p in protos):
            return fail("Khong giao thuc nao giao duoc goi nay.")
    else:
        base = [k for k, r in logs[ref].items() if r["tSend"] >= args.thoi_gian
                and (luong is None or k[0] == luong)]
        full = [k for k in base if all(k in logs[p] for p in protos)]
        cand = base if args.ca_goi_mat else (full or base)
        if not cand:
            return fail("Khong tim thay goi phu hop. Thu bo --luong hoac doi --thoi-gian.")
        # ưu tiên gói nhiều giao thức giao được, các giao thức chọn đường khác nhau, đi khoảng 4 chặng
        cand.sort(key=lambda k: (-sum(k in logs[p] for p in protos),
                                 -len({tuple(logs[p][k]["path"]) for p in protos if k in logs[p]}),
                                 abs(len(logs[ref][k]["path"]) - 5), logs[ref][k]["tSend"]))
        key = cand[0]
    any_r = next(logs[p][key] for p in protos if key in logs[p])
    src, dst, t0 = any_r["path"][0], any_r["path"][-1], any_r["tSend"]

    n = len(protos)
    fig, axes = plt.subplots(2, n, figsize=(5.0 * n, 8.4), gridspec_kw={"height_ratios": [1.3, 0.75]}, squeeze=False)
    for col, p in enumerate(protos):
        ax, tb = axes[0][col], axes[1][col]
        tr = tracks[p]
        r = logs[p].get(key)
        t = r["tSend"] if r else t0
        pts = {i: pos_at(tr, i, t) for i in tr}
        for a in pts:
            for b in pts:
                if a < b and math.dist(pts[a], pts[b]) <= RANGE:
                    ax.plot([pts[a][0], pts[b][0]], [pts[a][1], pts[b][1]], color="#e5e5e5", lw=0.7, zorder=1)
        for i, q in pts.items():
            ax.scatter(*q, s=30, color="#1f5fd6", zorder=2)
            ax.annotate(str(i), q, xytext=(3, 3), textcoords="offset points", fontsize=6, color="#555555")
        ax.scatter(*pts[src], s=150, color="#2a9d3a", zorder=5)
        ax.scatter(*pts[dst], s=200, color="#d62828", marker="*", zorder=5)
        ax.set_xlim(0, 1000)
        ax.set_ylim(1000, 0)
        ax.set_aspect("equal")
        ax.tick_params(labelsize=6)
        tb.axis("off")
        if not r:
            ax.set_title("%s\nKHÔNG TỚI ĐÍCH" % NAMES[p], fontsize=11, color="#d62828", fontweight="bold")
            tb.text(0.5, 0.8, "Gói bị mất: giao thức không có\nđường tới đích ở thời điểm này.", ha="center",
                    va="top", fontsize=10, color="#d62828")
            tb.text(0.5, 0.25, RULES.get(p, ""), ha="center", va="top", fontsize=8, color="#555555", wrap=True)
            continue
        hm = hop_metrics(tr, r, t_end)
        for k, h in enumerate(hm, 1):
            a, b = pts[h["a"]], pts[h["b"]]
            col_h = "#2a9d3a" if h["life"] >= 5 else ("#e9a100" if h["life"] >= 2 else "#d62828")
            ax.annotate("", xy=b, xytext=a, zorder=4,
                        arrowprops=dict(arrowstyle="-|>", color=col_h, lw=2.6, shrinkA=5, shrinkB=5))
            ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, str(k), fontsize=8, color="white", ha="center",
                    va="center", zorder=6, bbox=dict(boxstyle="circle,pad=0.15", fc=col_h, ec="none"))
        ax.set_title("%s\n%s\n(%d chặng, %.1f ms)" % (NAMES[p], " → ".join(map(str, r["path"])), len(hm), r["delay"]),
                     fontsize=10, fontweight="bold")
        cell = [["%d→%d" % (h["a"], h["b"]), "%.0f" % h["dist"], "%+.0f" % h["prog"],
                 ("≥ 15" if h["life"] >= LET_MAX else "%.1f" % h["life"])] for h in hm]
        lives = [h["life"] for h in hm]
        cell.append(["Tổng / yếu nhất", "%.0f" % sum(h["dist"] for h in hm), "%+.0f" % sum(h["prog"] for h in hm),
                     "%.1f" % min(lives)])
        tab = tb.table(cellText=cell, colLabels=["Chặng", "Dài (m)", "Tiến gần\nđích (m)", "Liên kết\nsống (s)"],
                       loc="upper center", cellLoc="center")
        tab.auto_set_font_size(False)
        tab.set_fontsize(8)
        tab.scale(1, 1.45)
        for (ri, ci), cl in tab.get_celld().items():
            if ri == 0 or ri == len(cell):
                cl.set_facecolor("#ececec")
                cl.set_text_props(fontweight="bold")
            elif ci == 3:
                v = hm[ri - 1]["life"]
                cl.set_facecolor("#d8f0dc" if v >= 5 else ("#fff0c2" if v >= 2 else "#ffd6d6"))
        tb.set_title(RULES.get(p, ""), fontsize=8, color="#555555")
    fig.suptitle("Cùng một gói: luồng %d, gói số %d, UAV %d (xanh) → UAV %d (sao đỏ), gửi lúc %.2f s"
                 % (key[0], key[1], src, dst, t0), fontsize=12)
    fig.text(0.5, 0.005, "Màu chặng theo thời gian liên kết còn sống: xanh ≥ 5 s, vàng 2–5 s, đỏ < 2 s (sắp đứt). "
             "Đo trên vị trí thật của UAV do NS-3 ghi lại, cùng một thước cho mọi giao thức.",
             ha="center", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    out = os.path.join(outdir, "so_sanh_lua_chon_luong%d_goi%d.png" % key)
    fig.savefig(out, dpi=140)
    print("Da ve:", out)
    for p in protos:
        r = logs[p].get(key)
        if not r:
            print("  %-26s KHONG TOI DICH" % NAMES[p])
            continue
        hm = hop_metrics(tracks[p], r, t_end)
        print("  %-26s %s | %d chang | lien ket yeu nhat song %.1f s" % (
            NAMES[p], " > ".join(map(str, r["path"])), len(hm), min(h["life"] for h in hm)))



    return out


if __name__ == "__main__":
    main()
