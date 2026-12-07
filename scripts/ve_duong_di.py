#!/usr/bin/env python3
"""ve_duong_di.py — vẽ đường đi của gói dữ liệu lên bản đồ vị trí UAV (dễ nhìn hơn NetAnim).

Đọc vị trí UAV từ file NetAnim (anim/<GIAO_THUC>.xml) và đường đi từ anim/<GIAO_THUC>_duong_di.csv
(cả hai do scripts/anim.sh tạo ra), rồi vẽ ra ảnh PNG.

Dùng (trong thư mục fanet-qrl):
  python3 scripts/ve_duong_di.py --so-sanh                 CÙNG MỘT GÓI qua mọi giao thức đã chạy anim.sh
  python3 scripts/ve_duong_di.py --so-sanh --luong 8       như trên, chọn gói của luồng 8
  python3 scripts/ve_duong_di.py --so-sanh --ca-goi-mat    lấy cả gói bị mất ở giao thức khác (thấy OLSR làm mất gói)
  python3 scripts/ve_duong_di.py --luong 4 --so-goi 4      4 gói liên tiếp của luồng 4 với Q-routing
  python3 scripts/ve_duong_di.py --giao-thuc AODV --luong 4 --so-goi 4
  Tùy chọn: --thoi-gian 30 (chỉ lấy gói tới đích từ giây 30), --chang-toi-thieu 2
Kết quả: anim/duong_di_*.png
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
RANGE = 250.0     # tầm phủ (m), như trong kịch bản


def read_positions(xml_path):
    """{id: ([t...], [(x, y)...])} từ các dòng <node .../> và <nu p="p" .../> của NetAnim."""
    track = defaultdict(lambda: ([], []))
    node_re = re.compile(r'<node id="(\d+)"[^>]*locX="([-\d.e]+)" locY="([-\d.e]+)"')
    pos_re = re.compile(r'<nu p="p" t="([-\d.e]+)" id="(\d+)" x="([-\d.e]+)" y="([-\d.e]+)"')
    with open(xml_path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = pos_re.search(line)
            if m:
                t, i, x, y = float(m.group(1)), int(m.group(2)), float(m.group(3)), float(m.group(4))
                ts, ps = track[i]
                ts.append(t)
                ps.append((x, y))
                continue
            m = node_re.search(line)
            if m and int(m.group(1)) not in track:
                i = int(m.group(1))
                track[i][0].append(0.0)
                track[i][1].append((float(m.group(2)), float(m.group(3))))
    return track


def pos_at(track, i, t):
    ts, ps = track[i]
    k = max(0, bisect_right(ts, t) - 1)
    return ps[k]


def read_paths(csv_path):
    rows = []
    with open(csv_path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["t"] = float(r["thoiGianToi_s"])
            r["path"] = [int(v) for v in r["duongDi"].split(">")]
            rows.append(r)
    return rows


def draw(ax, plt, track, r, title):
    nodes = sorted(track)
    t_send = r["t"] - float(r["doTre_ms"]) / 1000.0
    path = r["path"]
    pts = {i: pos_at(track, i, t_send) for i in nodes}
    # nền: liên kết giữa các cặp UAV trong tầm phủ lúc gói được gửi
    for a in nodes:
        for b in nodes:
            if a < b and math.dist(pts[a], pts[b]) <= RANGE:
                ax.plot([pts[a][0], pts[b][0]], [pts[a][1], pts[b][1]], color="#dddddd", lw=0.8, zorder=1)
    for i in nodes:
        ax.scatter(*pts[i], s=70, color="#1f5fd6", zorder=3)
        ax.annotate(str(i), pts[i], xytext=(4, 4), textcoords="offset points", fontsize=8, color="#333333")
    ax.add_patch(plt.Circle(pts[path[0]], RANGE, fill=False, ls="--", color="#2a9d3a", alpha=0.5))
    for k in range(len(path) - 1):
        a, b = pts[path[k]], pts[path[k + 1]]
        ax.annotate("", xy=b, xytext=a, zorder=4,
                    arrowprops=dict(arrowstyle="-|>", color="#e07b00", lw=2.4, shrinkA=6, shrinkB=6))
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, str(k + 1), fontsize=9, color="white", ha="center",
                va="center", zorder=5, bbox=dict(boxstyle="circle,pad=0.2", fc="#e07b00", ec="none"))
    ax.scatter(*pts[path[0]], s=160, color="#2a9d3a", zorder=6, label="nguồn (UAV %d)" % path[0])
    ax.scatter(*pts[path[-1]], s=160, color="#d62828", zorder=6, label="đích (UAV %d)" % path[-1])
    for i in path[1:-1]:
        ax.scatter(*pts[i], s=110, facecolors="none", edgecolors="#e07b00", lw=2, zorder=6)
    ax.set_xlim(0, 1000)
    ax.set_ylim(1000, 0)     # cùng chiều trục y với NetAnim
    ax.set_aspect("equal")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title("%s\ngửi lúc %.2f s: %s\n(%s chặng, %.1f ms)" % (
        title, t_send, " → ".join(str(v) for v in path), r["soChang"], float(r["doTre_ms"])), fontsize=10)
    ax.legend(loc="lower left", fontsize=8)
    ax.grid(alpha=0.2)


NAMES = {"QROUTING": "Q-routing", "AODV": "AODV", "OLSR": "OLSR (mặc định)", "OLSR_FAST": "OLSR (HELLO 1 s, TC 2 s)"}


def files(proto):
    return os.path.join(ANIM, proto + ".xml"), os.path.join(ANIM, proto + "_duong_di.csv")


def grid(plt, n):
    cols = min(n, 2)
    rows = (n + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(6.2 * cols, 6.3 * rows), squeeze=False)
    for ax in axes.flat[n:]:
        ax.axis("off")
    return fig, list(axes.flat)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--so-sanh", action="store_true", help="vẽ cùng một gói qua các giao thức")
    ap.add_argument("--ca-goi-mat", action="store_true", help="khi so sánh: lấy cả gói bị mất ở giao thức khác")
    ap.add_argument("--giao-thuc", default="QROUTING", help="QROUTING, AODV, OLSR, OLSR_FAST")
    ap.add_argument("--luong", type=int, help="chỉ lấy gói của luồng này")
    ap.add_argument("--thoi-gian", type=float, default=20.0, help="lấy gói tới đích từ thời điểm này (s)")
    ap.add_argument("--so-goi", type=int, default=1, help="số gói liên tiếp cần vẽ")
    ap.add_argument("--chang-toi-thieu", type=int, default=3, help="với Q-routing: chỉ lấy gói đi ít nhất từng này chặng")
    args = ap.parse_args()
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        sys.exit("Can matplotlib: pip3 install matplotlib")

    if args.so_sanh:
        protos = [p for p in NAMES if all(os.path.exists(f) for f in files(p))]
        if len(protos) < 2:
            sys.exit("Can it nhat 2 giao thuc da chay anim.sh (co ca .xml va _duong_di.csv trong anim/).")
        logs = {p: {(r["luong"], r["stt"]): r for r in read_paths(files(p)[1])} for p in protos}
        # gói (luồng, số thứ tự) lấy theo Q-routing; mặc định chỉ lấy gói tới đích ở mọi giao thức,
        # --ca-goi-mat: cho phép gói bị mất ở giao thức khác (vẽ bản đồ và ghi "không tới đích")
        ref = "QROUTING" if "QROUTING" in protos else protos[0]
        base = [k for k, r in logs[ref].items() if r["t"] >= args.thoi_gian
                and (args.luong is None or int(r["luong"]) == args.luong)]
        cand = base if args.ca_goi_mat else [k for k in base if all(k in logs[p] for p in protos)]
        if not cand and base:
            print("Khong co goi nao toi dich o moi giao thuc: ve ca giao thuc lam mat goi.")
            cand = base
        if not cand:
            sys.exit("Khong tim thay goi phu hop. Thu bo --luong hoac doi --thoi-gian.")
        cand.sort(key=lambda k: (int(logs[ref][k]["soChang"]) < args.chang_toi_thieu, logs[ref][k]["t"]))
        key = cand[0]
        t_ref = logs[ref][key]["t"] - float(logs[ref][key]["doTre_ms"]) / 1000.0
        fig, axes = grid(plt, len(protos))
        for ax, p in zip(axes, protos):
            track = read_positions(files(p)[0])
            if key in logs[p]:
                draw(ax, plt, track, logs[p][key], NAMES[p])
            else:
                src, dst = logs[ref][key]["path"][0], logs[ref][key]["path"][-1]
                pts = {i: pos_at(track, i, t_ref) for i in track}
                for a in pts:
                    for b in pts:
                        if a < b and math.dist(pts[a], pts[b]) <= RANGE:
                            ax.plot([pts[a][0], pts[b][0]], [pts[a][1], pts[b][1]], color="#dddddd", lw=0.8, zorder=1)
                for i in pts:
                    ax.scatter(*pts[i], s=70, color="#1f5fd6", zorder=3)
                    ax.annotate(str(i), pts[i], xytext=(4, 4), textcoords="offset points", fontsize=8)
                ax.scatter(*pts[src], s=160, color="#2a9d3a", zorder=6, label="nguồn (UAV %d)" % src)
                ax.scatter(*pts[dst], s=160, color="#d62828", zorder=6, label="đích (UAV %d)" % dst)
                ax.set_xlim(0, 1000)
                ax.set_ylim(1000, 0)
                ax.set_aspect("equal")
                ax.legend(loc="lower left", fontsize=8)
                ax.grid(alpha=0.2)
                ax.set_title("%s\ngửi lúc %.2f s: KHÔNG TỚI ĐÍCH (gói bị mất)" % (NAMES[p], t_ref),
                             fontsize=10, color="#d62828")
        fig.suptitle("Cùng một gói (luồng %s, gói số %s) qua %d giao thức" % (key[0], key[1], len(protos)), fontsize=12)
        fig.tight_layout()
        out = os.path.join(ANIM, "so_sanh_duong_di_luong%s_goi%s.png" % key)
        fig.savefig(out, dpi=150)
        print("Da ve:", out)
        for p in protos:
            r = logs[p].get(key)
            print("  %-26s %s" % (NAMES[p], "%s (%s chang, %.1f ms)" % (" > ".join(map(str, r["path"])), r["soChang"],
                  float(r["doTre_ms"])) if r else "KHONG TOI DICH"))
        missing = [p for p in NAMES if p not in protos]
        if missing:
            print("(Chua co: %s. Chay bash scripts/anim.sh <GIAO_THUC> 60 de them.)" % ", ".join(missing))
        return

    proto = args.giao_thuc.upper()
    xml, paths = files(proto)
    for p in (xml, paths):
        if not os.path.exists(p):
            sys.exit("Chua co %s. Chay truoc: bash scripts/anim.sh %s 60" % (p, proto))
    min_hops = args.chang_toi_thieu if proto == "QROUTING" else 1
    rows = [r for r in read_paths(paths) if r["t"] >= args.thoi_gian and int(r["soChang"]) >= min_hops
            and (args.luong is None or int(r["luong"]) == args.luong)][:args.so_goi]
    if not rows:
        sys.exit("Khong co goi nao thoa dieu kien.")
    track = read_positions(xml)
    fig, axes = grid(plt, len(rows))
    for ax, r in zip(axes, rows):
        draw(ax, plt, track, r, "%s – luồng %s, gói %s" % (NAMES.get(proto, proto), r["luong"], r["stt"]))
    fig.tight_layout()
    out = os.path.join(ANIM, "duong_di_%s_luong%s_%.0fs.png" % (proto, rows[0]["luong"], rows[0]["t"]))
    fig.savefig(out, dpi=150)
    print("Da ve:", out)
    for r in rows:
        print("  luong %s goi %s: %s (%s chang, %.1f ms)" % (r["luong"], r["stt"], " > ".join(map(str, r["path"])),
                                                         r["soChang"], float(r["doTre_ms"])))


if __name__ == "__main__":
    main()
