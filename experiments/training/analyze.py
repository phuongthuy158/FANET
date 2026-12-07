#!/usr/bin/env python3
"""analyze.py — NHÁNH 2: kiểm tra kết quả huấn luyện chính.

  python3 analyze.py

In ra và ghi results/summary_training.md:
  - đường cong học: PDR kiểm thử (5 seed) sau mỗi 10 episode, từng lần huấn luyện và trung bình;
  - kết luận đã hội tụ chưa: 3 lần đánh giá cuối thay đổi dưới 1 điểm %;
  - PDR, độ trễ, NRO của từng bảng Q cuối trên 10 seed kiểm thử (kịch bản cơ sở);
  - kiểm tra bảng Q: đủ 126 ô; ô liên kết sắp đứt (ℓ = 0) có giá trị thấp hơn ô liên kết bền (ℓ = 2).
Có matplotlib thì vẽ results/fig/learning_curve.png.
"""
import csv
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))

import config as C  # noqa: E402
from simio import read_csv  # noqa: E402
from stats import ci95, mean  # noqa: E402

RES = os.path.join(HERE, "results")
FINAL_FILE = os.path.join(HERE, "final_tables.json")


def main():
    if not os.path.exists(FINAL_FILE):
        sys.exit("Chua huan luyen xong (khong co final_tables.json). Chay: python3 train.py run")
    fin = json.load(open(FINAL_FILE))
    s = C.settings()
    E = fin["E"]
    ev = [r for r in read_csv(os.path.join(RES, "eval.csv")) if r["tag"] == "final" and r["cfgId"] == fin["cfgId"]]
    tr = [r for r in read_csv(os.path.join(RES, "train.csv")) if r["tag"] == "final" and r["cfgId"] == fin["cfgId"]]
    md = ["# Huấn luyện chính (E = %d, %d bảng Q)\n" % (E, len(fin["tables"]))]

    # ---- đường cong học (đánh giá giữa chừng trên 5 seed + đánh giá cuối trên cùng 5 seed đó)
    curve = defaultdict(lambda: defaultdict(list))   # episode -> rep -> [pdr]
    for r in ev:
        if int(r["seed"]) in s["phase0Seeds"]:
            curve[int(r["episode"])][r["rep"]].append(float(r["pdr"]))
    eps = sorted(curve)
    reps = sorted({rep for e in eps for rep in curve[e]})
    md.append("## Đường cong học: PDR kiểm thử (%d seed) theo episode\n" % len(s["phase0Seeds"]))
    md.append("| Episode | " + " | ".join("Lần %s" % r for r in reps) + " | Trung bình |")
    md.append("|---" * (len(reps) + 2) + "|")
    avg = []
    for e in eps:
        vals = [mean(curve[e][r]) if curve[e][r] else float("nan") for r in reps]
        a = mean([v for v in vals if v == v])
        avg.append(a)
        md.append("| %d | " % e + " | ".join("%.4f" % v for v in vals) + " | %.4f |" % a)
    if len(avg) >= 4:
        d = [abs(avg[-k] - avg[-k - 1]) for k in (1, 2, 3)]
        ok = all(x < 0.01 for x in d)
        md.append("\nThay đổi PDR trung bình giữa 4 lần đánh giá cuối: %s điểm %%. **%s**\n" % (
            ", ".join("%.2f" % (100 * x) for x in reversed(d)),
            "Đã hội tụ." if ok else "Chưa hội tụ: nên huấn luyện lại với E lớn hơn (python3 train.py run --episodes %d)" % (E + 50)))

    # ---- từng bảng Q cuối trên 10 seed kiểm thử
    md.append("## Bảng Q cuối trên %d seed kiểm thử (%d UAV, %g m/s)\n" % (len(s["evalSeeds"]), s["nNodes"], s["speed"]))
    md.append("| Bảng Q | PDR (TB ± CI 95%) | Độ trễ TB (ms) | NRO | Đứt LK / gói nhận | Số chặng |")
    md.append("|---|---|---|---|---|---|")
    for rep in reps:
        rows = [r for r in ev if r["rep"] == rep and r["episode"] == str(E) and int(r["seed"]) in s["evalSeeds"]
                and r["nNodes"] == str(s["nNodes"]) and r["speed"] == str(s["speed"])]
        if not rows:
            continue
        g = lambda k: [float(r[k]) for r in rows]
        md.append("| final_r%s | %.4f ± %.4f | %.2f | %.3f | %.4f | %.2f |" % (
            rep, mean(g("pdr")), ci95(g("pdr")), mean(g("delayMeanMs")), mean(g("nro")),
            mean(g("breakRate")), mean(g("avgHops"))))

    # ---- kiểm tra bảng Q
    md.append("\n## Kiểm tra bảng Q\n")
    for t in fin["tables"]:
        path = os.path.join(HERE, t)
        cells = list(csv.DictReader(open(path)))
        by_l = defaultdict(list)
        for c in cells:
            by_l[int(c["l"])].append(float(c["q"]))
        ok = len(cells) == 126 and mean(by_l[0]) < mean(by_l[2])
        md.append("- %s: %d ô; Q trung bình theo ℓ: sắp đứt %.2f, trung bình %.2f, bền %.2f → %s" % (
            t, len(cells), mean(by_l[0]), mean(by_l[1]), mean(by_l[2]), "hợp lý" if ok else "CẦN XEM LẠI"))

    out = os.path.join(RES, "summary_training.md")
    with open(out, "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))
    print("Da ghi", out)

    # ---- hình
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        print("(Khong co matplotlib nen khong ve hinh)")
        return
    os.makedirs(os.path.join(RES, "fig"), exist_ok=True)
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    for rep in reps:
        ax[0].plot(eps, [mean(curve[e][rep]) for e in eps], "o-", alpha=0.6, label="Lần %s" % rep)
    ax[0].plot(eps, avg, "k-", lw=2, label="Trung bình")
    ax[0].set_xlabel("Episode")
    ax[0].set_ylabel("PDR kiểm thử")
    ax[0].grid(alpha=0.3)
    ax[0].legend()
    by_ep = defaultdict(list)
    for r in tr:
        by_ep[int(r["episode"])].append(float(r["pdr"]))
    te = sorted(by_ep)
    tp = [mean(by_ep[e]) for e in te]
    ma = [mean(tp[max(0, i - 9):i + 1]) for i in range(len(tp))]
    ax[1].plot(te, tp, color="0.7", lw=0.8, label="PDR huấn luyện")
    ax[1].plot(te, ma, "C0", lw=2, label="Trung bình trượt 10 episode")
    ax[1].set_xlabel("Episode")
    ax[1].set_ylabel("PDR (episode huấn luyện)")
    ax[1].grid(alpha=0.3)
    ax[1].legend()
    fig.tight_layout()
    fig.savefig(os.path.join(RES, "fig", "learning_curve.png"), dpi=150)
    print("Da ve results/fig/learning_curve.png")


if __name__ == "__main__":
    main()
