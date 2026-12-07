#!/usr/bin/env python3
"""lam_video.py — làm video mô phỏng từ kết quả NS-3: UAV bay và gói DỮ LIỆU chạy theo đúng đường đi.

Chỉ vẽ gói dữ liệu (bỏ HELLO, ACK, gói điều khiển) cho dễ nhìn. Vị trí UAV lấy từ anim/<GIAO_THUC>.xml,
đường đi của từng gói lấy từ anim/<GIAO_THUC>_duong_di.csv (cả hai do scripts/anim.sh tạo ra).
Mỗi gói được vẽ chạy chậm lại (mặc định 0,4 s mô phỏng cho cả đường đi) để mắt theo kịp; thời gian
thật của gói trong mạng chỉ vài ms đến vài trăm ms.

Dùng (trong thư mục fanet-qrl):
  python3 scripts/lam_video.py                         mọi giao thức đã có trong anim/, giây 20–40
  python3 scripts/lam_video.py --giao-thuc QROUTING    chỉ Q-routing (một khung lớn)
  python3 scripts/lam_video.py --giao-thuc QROUTING,OLSR --tu 25 --den 45
  python3 scripts/lam_video.py --cham 4                chậm hơn (1 s mô phỏng = 4 s video)
Kết quả: anim/video_<các giao thức>.mp4 (không có ffmpeg thì ra .gif)
"""
import argparse
import csv
import math
import os
import re
import shutil
import sys
from bisect import bisect_right
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANIM = os.path.join(REPO, "anim")
RANGE = 250.0            # tầm phủ (m)
FLOW_INTERVAL = 0.25     # 4 gói/s mỗi luồng (như trong NS-3)
NAMES = {"QROUTING": "Q-routing", "AODV": "AODV", "OLSR": "OLSR (mặc định)",
         "OLSR_FAST": "OLSR (HELLO 1 s, TC 2 s)"}
COLORS = ["#e6194b", "#3cb44b", "#f58231", "#911eb4", "#46f0f0", "#f032e6", "#bcf60c", "#008080",
          "#9a6324", "#800000", "#808000", "#000075"]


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
    """Vị trí nội suy tuyến tính giữa hai lần ghi (NetAnim ghi mỗi 0,5 s)."""
    ts, xs, ys = track[i]
    k = bisect_right(ts, t) - 1
    if k < 0:
        return xs[0], ys[0]
    if k >= len(ts) - 1:
        return xs[-1], ys[-1]
    w = (t - ts[k]) / (ts[k + 1] - ts[k]) if ts[k + 1] > ts[k] else 0.0
    return xs[k] + w * (xs[k + 1] - xs[k]), ys[k] + w * (ys[k + 1] - ys[k])


def read_paths(csv_path):
    rows = []
    with open(csv_path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            t_arr = float(r["thoiGianToi_s"])
            rows.append({"flow": int(r["luong"]), "seq": int(r["stt"]), "tArr": t_arr,
                         "tSend": t_arr - float(r["doTre_ms"]) / 1000.0,
                         "path": [int(v) for v in r["duongDi"].split(">")]})
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--giao-thuc", help="danh sách cách nhau bởi dấu phẩy (mặc định: mọi giao thức có trong anim/)")
    ap.add_argument("--tu", type=float, default=20.0, help="bắt đầu từ giây mô phỏng (mặc định 20)")
    ap.add_argument("--den", type=float, default=40.0, help="kết thúc ở giây mô phỏng (mặc định 40)")
    ap.add_argument("--cham", type=float, default=2.0, help="1 s mô phỏng = bao nhiêu s video (mặc định 2)")
    ap.add_argument("--fps", type=int, default=20)
    ap.add_argument("--goi-chay", type=float, default=0.4, help="thời gian (s mô phỏng) vẽ một gói chạy hết đường")
    args = ap.parse_args()
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import animation
        from matplotlib.collections import LineCollection
    except ImportError:
        sys.exit("Can matplotlib: pip3 install matplotlib")

    if args.giao_thuc:
        protos = [p.strip().upper() for p in args.giao_thuc.split(",") if p.strip()]
    else:
        protos = [p for p in NAMES if os.path.exists(os.path.join(ANIM, p + ".xml"))]
    data = {}
    for p in protos:
        xml, paths = os.path.join(ANIM, p + ".xml"), os.path.join(ANIM, p + "_duong_di.csv")
        for f in (xml, paths):
            if not os.path.exists(f):
                sys.exit("Chua co %s. Chay truoc: bash scripts/anim.sh %s 60" % (f, p))
        print("Doc %s ..." % p)
        data[p] = {"track": read_positions(xml), "rows": read_paths(paths)}
    if not data:
        sys.exit("Chua co ket qua nao trong anim/. Chay bash scripts/anim.sh truoc.")
    last = max(r["tArr"] for d in data.values() for r in d["rows"])
    t1 = min(args.den, last)
    if t1 <= args.tu:
        sys.exit("Khoang thoi gian khong hop le (mo phong chi den giay %.1f)." % last)

    # số gói đã gửi đến thời điểm t: mỗi luồng gửi đều 4 gói/s từ lúc bắt đầu (ước lượng từ mọi file đường đi)
    start = {}
    for d in data.values():
        for r in d["rows"]:
            s0 = r["tSend"] - r["seq"] * FLOW_INTERVAL
            start[r["flow"]] = min(start.get(r["flow"], s0), s0)

    def sent_until(t):
        return sum(int((t - s0) / FLOW_INTERVAL) + 1 for s0 in start.values() if t >= s0)

    n = len(protos)
    cols = 1 if n == 1 else 2
    nrow = (n + cols - 1) // cols
    size = 7.5 if n == 1 else 5.6
    fig, axes = plt.subplots(nrow, cols, figsize=(size * cols, size * nrow + 0.6), squeeze=False)
    for ax in axes.flat[n:]:
        ax.axis("off")
    panels = []
    for ax, p in zip(axes.flat, protos):
        ax.set_xlim(0, 1000)
        ax.set_ylim(1000, 0)
        ax.set_aspect("equal")
        ax.set_xticks([0, 250, 500, 750, 1000])
        ax.set_yticks([0, 250, 500, 750, 1000])
        ax.tick_params(labelsize=7)
        ax.grid(alpha=0.15)
        ax.set_title(NAMES.get(p, p), fontsize=12, fontweight="bold")
        links = LineCollection([], colors="#e3e3e3", linewidths=0.7, zorder=1)
        ax.add_collection(links)
        trails = LineCollection([], linewidths=2.2, zorder=3)
        ax.add_collection(trails)
        uav = ax.scatter([], [], s=55, color="#1f5fd6", zorder=4)
        dots = ax.scatter([], [], s=70, zorder=6, edgecolors="black", linewidths=0.6)
        hit = ax.scatter([], [], s=320, facecolors="none", edgecolors="#2a9d3a", linewidths=2.5, zorder=5)
        labels = [ax.text(0, 0, str(i), fontsize=7, color="#555555", zorder=4) for i in sorted(data[p]["track"])]
        info = ax.text(0.02, 0.98, "", transform=ax.transAxes, va="top", fontsize=9,
                       bbox=dict(fc="white", ec="#cccccc", alpha=0.9), zorder=7)
        panels.append({"p": p, "links": links, "trails": trails, "uav": uav, "dots": dots, "hit": hit,
                       "labels": labels, "info": info, "nodes": sorted(data[p]["track"])})
    clock = fig.text(0.5, 0.995, "", ha="center", va="top", fontsize=13)
    fig.text(0.5, 0.005, "Chỉ vẽ gói dữ liệu (đã bỏ HELLO/ACK). Mỗi màu là một luồng; chấm tròn là gói đang được "
             "chuyền, vòng xanh là gói vừa tới đích. Gói được vẽ chạy chậm lại cho dễ nhìn.",
             ha="center", va="bottom", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.03, 1, 0.965))

    dt = 1.0 / args.fps / args.cham
    frames = int((t1 - args.tu) / dt) + 1
    travel = args.goi_chay

    def update(k):
        t = args.tu + k * dt
        clock.set_text("Thời gian mô phỏng: %.2f s" % t)
        sent = max(1, sent_until(t))
        artists = [clock]
        for pn in panels:
            d = data[pn["p"]]
            pts = {i: pos_at(d["track"], i, t) for i in pn["nodes"]}
            pn["uav"].set_offsets([pts[i] for i in pn["nodes"]])
            for lab, i in zip(pn["labels"], pn["nodes"]):
                lab.set_position((pts[i][0] + 8, pts[i][1] - 8))
            segs = [[pts[a], pts[b]] for ai, a in enumerate(pn["nodes"]) for b in pn["nodes"][ai + 1:]
                    if math.dist(pts[a], pts[b]) <= RANGE]
            pn["links"].set_segments(segs)
            trail_segs, trail_cols, dot_xy, dot_cols, hits = [], [], [], [], []
            for r in d["rows"]:
                age = t - r["tSend"]
                if age < 0 or age > travel + 0.25:
                    continue
                col = COLORS[r["flow"] % len(COLORS)]
                path = [pts[v] for v in r["path"]]
                nseg = len(path) - 1
                prog = min(age / travel, 1.0) * nseg
                done = int(prog)
                for s in range(min(done, nseg)):
                    trail_segs.append([path[s], path[s + 1]])
                    trail_cols.append(col)
                if prog < nseg:
                    a, b = path[done], path[done + 1]
                    w = prog - done
                    cur = (a[0] + w * (b[0] - a[0]), a[1] + w * (b[1] - a[1]))
                    trail_segs.append([a, cur])
                    trail_cols.append(col)
                    dot_xy.append(cur)
                    dot_cols.append(col)
                else:
                    hits.append(path[-1])
            pn["trails"].set_segments(trail_segs)
            pn["trails"].set_color(trail_cols if trail_cols else "none")
            pn["dots"].set_offsets(dot_xy if dot_xy else [[-100, -100]])
            pn["dots"].set_facecolors(dot_cols if dot_cols else ["none"])
            pn["hit"].set_offsets(hits if hits else [[-100, -100]])
            delivered = sum(1 for r in d["rows"] if r["tArr"] <= t)
            pn["info"].set_text("Gói tới đích: %d / %d đã gửi\nPDR đến lúc này: %.2f" % (delivered, sent, delivered / sent))
            artists += [pn["links"], pn["trails"], pn["uav"], pn["dots"], pn["hit"], pn["info"]] + pn["labels"]
        if k % max(1, frames // 20) == 0:
            print("  khung %d/%d" % (k, frames), flush=True)
        return artists

    os.makedirs(ANIM, exist_ok=True)
    stem = os.path.join(ANIM, "video_" + "_".join(p.lower() for p in protos))
    anim = animation.FuncAnimation(fig, update, frames=frames, blit=False)
    if shutil.which("ffmpeg"):
        out = stem + ".mp4"
        anim.save(out, writer=animation.FFMpegWriter(fps=args.fps, bitrate=2400))
    else:
        out = stem + ".gif"
        print("(Khong co ffmpeg nen xuat GIF. Muon MP4: sudo apt install ffmpeg)")
        anim.save(out, writer=animation.PillowWriter(fps=args.fps))
    print("Da lam video: %s (%.0f giay)" % (out, frames / args.fps))


if __name__ == "__main__":
    main()
