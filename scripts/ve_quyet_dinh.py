#!/usr/bin/env python3
"""ve_quyet_dinh.py — vẽ từng lần một UAV chọn chặng kế tiếp (Q-routing): các ứng viên, trạng thái, giá trị Q.

Mỗi hàng của hình là một quyết định: bên trái là bản đồ quanh UAV đang giữ gói (tầm phủ, các hàng xóm
tô màu theo giá trị Q, mũi tên tới hàng xóm được chọn, hướng tới đích); bên phải là bảng các ứng viên
với trạng thái (η, Δh, ℓ, c) và Q. Dữ liệu lấy từ anim/QROUTING.xml và anim/QROUTING_quyet_dinh.csv
(do scripts/anim.sh tạo ra).

Dùng (trong thư mục fanet-qrl):
  python3 scripts/ve_quyet_dinh.py                     một gói đi ≥ 3 chặng sau giây 20, vẽ mọi bước
  python3 scripts/ve_quyet_dinh.py --luong 4           gói đầu tiên của luồng 4 sau giây 20
  python3 scripts/ve_quyet_dinh.py --luong 8 --goi 20  đúng gói số 20 của luồng 8
  python3 scripts/ve_quyet_dinh.py --thoi-gian 30      gói đầu tiên sau giây 30
  python3 scripts/ve_quyet_dinh.py --toi-da 10         vẽ tối đa 10 bước (mặc định 6)
Kết quả: anim/quyet_dinh_luong<L>_goi<S>.png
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
HALF = 380.0            # nửa cạnh khung bản đồ quanh UAV đang giữ gói (m)
DH = {1: "tiến gần", 0: "ngang", -1: "lùi xa"}
LQ = {0: "sắp đứt", 1: "trung bình", 2: "bền"}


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


def read_decisions(path):
    out = defaultdict(list)
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            cands = []
            for part in r["ungVien"].split(";"):
                if not part:
                    continue
                j, eta, dh, l, c, let, q = part.split(":")
                cands.append({"id": int(j), "eta": int(eta), "dh": int(dh), "l": int(l), "c": int(c),
                              "let": float(let), "q": float(q)})
            out[(int(r["luong"]), int(r["stt"]))].append({
                "t": float(r["thoiGian_s"]), "node": int(r["nut"]), "src": int(r["nguon"]), "dst": int(r["dich"]),
                "pick": int(r["chon"]), "explore": r["khamPha"] == "1", "cands": cands})
    return out


def read_paths(path):
    out = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                out[(int(r["luong"]), int(r["stt"]))] = r
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--luong", type=int)
    ap.add_argument("--goi", type=int, help="số thứ tự gói trong luồng")
    ap.add_argument("--thoi-gian", type=float, default=20.0)
    ap.add_argument("--chang-toi-thieu", type=int, default=3)
    ap.add_argument("--toi-da", type=int, default=6, help="vẽ tối đa bao nhiêu bước")
    args = ap.parse_args()
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import cm, colors
    except ImportError:
        sys.exit("Can matplotlib: pip3 install matplotlib")

    xml = os.path.join(ANIM, "QROUTING.xml")
    dec_file = os.path.join(ANIM, "QROUTING_quyet_dinh.csv")
    for f in (xml, dec_file):
        if not os.path.exists(f):
            sys.exit("Chua co %s. Chay truoc: bash scripts/anim.sh QROUTING 60 <bang Q>.csv" % f)
    decisions = read_decisions(dec_file)
    delivered = read_paths(os.path.join(ANIM, "QROUTING_duong_di.csv"))

    if args.luong is not None and args.goi is not None:
        key = (args.luong, args.goi)
        if key not in decisions:
            sys.exit("Khong co quyet dinh nao cho luong %d goi %d." % key)
    else:
        keys = [k for k, d in decisions.items() if d[0]["t"] >= args.thoi_gian
                and (args.luong is None or k[0] == args.luong)]
        # ưu tiên gói đã tới đích, đi đủ nhiều chặng, và có bước có nhiều ứng viên để so sánh
        keys.sort(key=lambda k: (k not in delivered,
                                 len(decisions[k]) < args.chang_toi_thieu,
                                 -max(len(s["cands"]) for s in decisions[k]) >= -2,
                                 decisions[k][0]["t"]))
        if not keys:
            sys.exit("Khong tim thay goi phu hop.")
        key = keys[0]
    steps = decisions[key][:args.toi_da]
    track = read_positions(xml)
    nodes = sorted(track)
    qs = [c["q"] for s in steps for c in s["cands"]]
    norm = colors.Normalize(vmin=min(qs), vmax=max(qs) if max(qs) > min(qs) else min(qs) + 1)
    cmap = matplotlib.colormaps["RdYlGn"] if hasattr(matplotlib, "colormaps") else cm.get_cmap("RdYlGn")

    fig, axes = plt.subplots(len(steps), 2, figsize=(14, 5.6 * len(steps)), squeeze=False,
                             gridspec_kw={"width_ratios": [1, 1.25]})
    for row, s in enumerate(steps):
        ax, tb = axes[row]
        t, me = s["t"], s["node"]
        pts = {i: pos_at(track, i, t) for i in nodes}
        cx, cy = pts[me]
        cand_ids = {c["id"] for c in s["cands"]}
        for a in nodes:
            for b in nodes:
                if a < b and math.dist(pts[a], pts[b]) <= RANGE:
                    ax.plot([pts[a][0], pts[b][0]], [pts[a][1], pts[b][1]], color="#eeeeee", lw=0.7, zorder=1)
        ax.add_patch(plt.Circle((cx, cy), RANGE, fill=True, fc="#fff4e0", ec="#e07b00", ls="--", lw=1.2, zorder=0))
        for i in nodes:
            if i == me or i in cand_ids:
                continue
            inside = math.dist(pts[i], (cx, cy)) <= RANGE
            ax.scatter(*pts[i], s=45, color="#bbbbbb" if not inside else "white",
                       edgecolors="#888888", zorder=2)
            ax.annotate(str(i) + (" (đã đi qua)" if inside else ""), pts[i], xytext=(5, 4),
                        textcoords="offset points", fontsize=7, color="#888888")
        for c in s["cands"]:
            p = pts[c["id"]]
            ax.scatter(*p, s=260, color=cmap(norm(c["q"])), edgecolors="black", lw=0.8, zorder=4)
            ax.annotate("UAV %d\nQ = %.2f" % (c["id"], c["q"]), p, xytext=(9, -4), textcoords="offset points",
                        fontsize=8, fontweight="bold" if c["id"] == s["pick"] else "normal", zorder=6)
        ax.annotate("", xy=pts[s["pick"]], xytext=(cx, cy), zorder=5,
                    arrowprops=dict(arrowstyle="-|>", color="#1f5fd6", lw=3, shrinkA=10, shrinkB=12))
        ax.scatter(cx, cy, s=380, color="#e07b00", edgecolors="black", zorder=5)
        ax.annotate("UAV %d\n(đang giữ gói)" % me, (cx, cy), xytext=(-12, 14), textcoords="offset points",
                    fontsize=8, ha="right", fontweight="bold", zorder=6)
        dx, dy = pts[s["dst"]]
        dist = math.dist((dx, dy), (cx, cy))
        if abs(dx - cx) <= HALF and abs(dy - cy) <= HALF:
            ax.scatter(dx, dy, s=300, color="#d62828", marker="*", zorder=6)
            ax.annotate("ĐÍCH UAV %d" % s["dst"], (dx, dy), xytext=(8, 8), textcoords="offset points",
                        fontsize=8, color="#d62828", fontweight="bold")
        else:   # đích ở ngoài khung: vẽ mũi tên chỉ hướng
            ux, uy = (dx - cx) / dist, (dy - cy) / dist
            k = 0.92 * HALF / max(abs(ux), abs(uy))
            ax.annotate("", xy=(cx + ux * k, cy + uy * k), xytext=(cx + ux * k * 0.55, cy + uy * k * 0.55),
                        arrowprops=dict(arrowstyle="-|>", color="#d62828", lw=2, ls="--"), zorder=6)
            ax.text(cx + ux * k * 0.75, cy + uy * k * 0.75, "hướng tới đích\nUAV %d (%.0f m)" % (s["dst"], dist),
                    fontsize=8, color="#d62828", ha="center", va="center",
                    bbox=dict(fc="white", ec="none", alpha=0.8), zorder=6)
        ax.set_xlim(cx - HALF, cx + HALF)
        ax.set_ylim(cy + HALF, cy - HALF)
        ax.set_aspect("equal")
        ax.tick_params(labelsize=7)
        ax.set_title("Bước %d – t = %.3f s: UAV %d chọn chặng kế tiếp" % (row + 1, t, me), fontsize=11,
                     fontweight="bold")

        rows = sorted(s["cands"], key=lambda c: -c["q"])
        cell = [["UAV %d" % c["id"], str(c["eta"]), DH.get(c["dh"], c["dh"]),
                 "%s (%.1f s)" % (LQ.get(c["l"], c["l"]), c["let"]), "có" if c["c"] else "không",
                 "%.3f" % c["q"]] for c in rows]
        tb.axis("off")
        table = tb.table(cellText=cell, colLabels=["Hàng xóm", "η (chặng\ncòn lại)", "Δh", "ℓ (LET)", "Tắc?", "Q"],
                         loc="upper center", cellLoc="center", colLoc="center")
        table.auto_set_font_size(False)
        table.set_fontsize(9)
        table.scale(1, 1.6)
        for (r, cidx), cl in table.get_celld().items():
            if r == 0:
                cl.set_facecolor("#e8e8e8")
                cl.set_text_props(fontweight="bold")
            elif rows[r - 1]["id"] == s["pick"]:
                cl.set_facecolor("#cfe3ff")
                cl.set_text_props(fontweight="bold")
            if r > 0 and cidx == 5:
                cl.set_facecolor(cmap(norm(rows[r - 1]["q"])))
        qmax = max(c["q"] for c in s["cands"])
        ties = [c for c in s["cands"] if abs(c["q"] - qmax) <= 1e-9]
        if s["explore"]:
            why = "Chọn ngẫu nhiên (khám phá, ε > 0)"
        elif len(ties) > 1 and len({round(c["let"], 3) for c in ties}) == 1:
            why = ("%d hàng xóm cùng Q lớn nhất (%.3f) và cùng LET: chọn UAV %d (ứng viên đầu tiên)"
                   % (len(ties), qmax, s["pick"]))
        elif len(ties) > 1:
            why = ("%d hàng xóm cùng Q lớn nhất (%.3f): chọn UAV %d vì liên kết sống lâu nhất (LET %.1f s)"
                   % (len(ties), qmax, s["pick"], max(c["let"] for c in ties)))
        else:
            why = "Chọn UAV %d vì có Q lớn nhất (%.3f)" % (s["pick"], qmax)
        if len(s["cands"]) == 1:
            why = ("Đích UAV %d ở ngay trong tầm phủ: gửi thẳng cho đích" % s["dst"] if s["pick"] == s["dst"]
                   else "Chỉ còn một hàng xóm hợp lệ: UAV %d" % s["pick"])
        if row + 1 < len(steps) and steps[row + 1]["node"] == me:
            why += "\n→ Không nhận được ACK kịp thời, UAV %d chọn lại (bước sau)" % me
        tb.set_title(why, fontsize=10, color="#1f5fd6", loc="left")
    r = delivered.get(key)
    head = "Luồng %d, gói số %d: UAV %d → UAV %d" % (key[0], key[1], steps[0]["src"], steps[0]["dst"])
    if r:
        head += "  |  đường đi: %s (%s chặng, %.1f ms)" % (r["duongDi"], r["soChang"], float(r["doTre_ms"]))
    else:
        head += "  |  gói không tới đích"
    fig.suptitle(head, fontsize=12, y=0.999)
    fig.text(0.5, 0.0, "η: số chặng ước lượng còn lại từ hàng xóm tới đích; Δh: hàng xóm làm gói tiến gần / đi ngang / "
             "lùi xa đích; ℓ: độ bền liên kết theo LET; Q: giá trị học được của trạng thái đó. "
             "Hàng xóm trắng 'đã đi qua' bị loại để tránh vòng lặp.", ha="center", va="bottom", fontsize=8,
             color="#555555", wrap=True)
    fig.tight_layout(rect=(0, 0.02, 1, 0.985))
    out = os.path.join(ANIM, "quyet_dinh_luong%d_goi%d.png" % key)
    fig.savefig(out, dpi=130)
    print("Da ve:", out)
    for k, s in enumerate(steps, 1):
        print("  Buoc %d (t=%.3f): UAV %d chon UAV %d trong %d ung vien: %s" % (
            k, s["t"], s["node"], s["pick"], len(s["cands"]),
            ", ".join("%d(Q=%.2f)" % (c["id"], c["q"]) for c in sorted(s["cands"], key=lambda c: -c["q"]))))


if __name__ == "__main__":
    main()
