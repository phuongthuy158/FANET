#!/usr/bin/env python3
"""analyze.py — NHÁNH 3: tổng hợp so sánh giao thức.

  python3 analyze.py

Với mỗi kịch bản và mỗi giao thức: PDR, độ trễ trung bình, NRO (TB ± CI 95% trên 10 seed),
số chặng trung bình. Giao thức đề xuất: mỗi seed lấy trung bình của các bảng Q cuối.
Kiểm định Wilcoxon theo cặp seed giữa giao thức đề xuất và từng giao thức đối chứng.
Ghi results/summary_compare.md, results/summary_compare.csv; có matplotlib thì vẽ 6 hình
results/fig/compare_<chỉ số>_<trục>.png (PDR, độ trễ, NRO theo số UAV và theo tốc độ).
"""
import csv
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))

import config as C  # noqa: E402
from compare import PROTOCOLS, RES, SCENARIOS  # noqa: E402
from simio import read_csv  # noqa: E402
from stats import ci95, mean, wilcoxon  # noqa: E402

METRICS = [("pdr", "PDR", 4), ("delayMeanMs", "Độ trễ TB (ms)", 2), ("nro", "NRO", 3)]


def collect():
    s = C.compare_settings()
    ev = [r for r in read_csv(os.path.join(RES, "eval.csv")) if r["tag"] == "compare"]
    # data[(n, v)][proto][seed][metric] = trung bình qua các bảng Q
    acc = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(list))))
    for r in ev:
        if int(r["seed"]) not in s["evalSeeds"]:
            continue
        key = (int(r["nNodes"]), int(float(r["speed"])))
        for m in ("pdr", "delayMeanMs", "nro", "avgHops", "breakRate"):
            acc[key][r["cfgId"]][int(r["seed"])][m].append(float(r[m]))
    data = {}
    for key, protos in acc.items():
        data[key] = {p: {sd: {m: mean(v) for m, v in ms.items()} for sd, ms in seeds.items()}
                     for p, seeds in protos.items()}
    return data


def main():
    data = collect()
    if not data:
        sys.exit("Chua co ket qua. Chay: python3 compare.py run")
    protos = [p for p in PROTOCOLS if any(p in data[k] for k in data)]
    md = ["# So sánh giao thức\n",
          "Giá trị: trung bình ± nửa độ rộng khoảng tin cậy 95% trên các seed kiểm thử. "
          "p: kiểm định Wilcoxon theo cặp seed giữa QROUTING và giao thức ở cột đó "
          "(p < 0,05: khác biệt có ý nghĩa).\n"]
    rows = []
    for key in SCENARIOS:
        if key not in data:
            continue
        d = data[key]
        md.append("## %d UAV, %d m/s\n" % key)
        md.append("| Chỉ số | " + " | ".join(protos) + " | " +
                  " | ".join("p (QROUTING vs %s)" % p for p in protos if p != "QROUTING") + " |")
        md.append("|---" * (1 + len(protos) + len(protos) - 1) + "|")
        for m, label, nd in METRICS:
            cells, ps = [], []
            for p in protos:
                vals = [d[p][sd][m] for sd in sorted(d.get(p, {}))]
                cells.append("%.*f ± %.*f" % (nd, mean(vals), nd, ci95(vals)) if vals else "")
                rows.append({"nNodes": key[0], "speed": key[1], "protocol": p, "metric": m,
                             "mean": mean(vals) if vals else "", "ci95": ci95(vals) if vals else "", "n": len(vals)})
            for p in protos:
                if p == "QROUTING" or "QROUTING" not in d or p not in d:
                    if p != "QROUTING":
                        ps.append("")
                    continue
                common = sorted(set(d["QROUTING"]) & set(d[p]))
                ps.append("%.3f" % wilcoxon([d["QROUTING"][x][m] for x in common], [d[p][x][m] for x in common]))
            md.append("| %s | " % label + " | ".join(cells) + " | " + " | ".join(ps) + " |")
        hops = " / ".join("%s %.2f" % (p, mean([d[p][sd]["avgHops"] for sd in d[p]])) for p in protos if p in d)
        md.append("\nSố chặng trung bình: %s\n" % hops)
    out = os.path.join(RES, "summary_compare.md")
    with open(out, "w") as f:
        f.write("\n".join(md) + "\n")
    with open(os.path.join(RES, "summary_compare.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["nNodes", "speed", "protocol", "metric", "mean", "ci95", "n"])
        w.writeheader()
        w.writerows(rows)
    print("\n".join(md))
    print("Da ghi", out)
    plot(data, protos)


LABELS = {"QROUTING": "Q-routing", "AODV": "AODV", "OLSR": "OLSR (mặc định)", "OLSR_FAST": "OLSR (HELLO 1 s, TC 2 s)"}


def plot(data, protos):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        print("(Khong co matplotlib nen khong ve hinh)")
        return
    os.makedirs(os.path.join(RES, "fig"), exist_ok=True)
    axes = [("nodes", "Số UAV (tốc độ 20 m/s)", [k for k in SCENARIOS if k[1] == 20], 0),
            ("speed", "Tốc độ trung bình (m/s), 30 UAV", sorted([k for k in SCENARIOS if k[0] == 30], key=lambda k: k[1]), 1)]
    for m, label, _ in METRICS:
        for tag, xlabel, keys, idx in axes:
            fig, ax = plt.subplots(figsize=(5.5, 3.8))
            for p in protos:
                xs, ys, es = [], [], []
                for k in keys:
                    if k in data and p in data[k]:
                        vals = [data[k][p][sd][m] for sd in data[k][p]]
                        xs.append(k[idx])
                        ys.append(mean(vals))
                        es.append(ci95(vals))
                if xs:
                    ax.errorbar(xs, ys, yerr=es, fmt="o-", capsize=4, label=LABELS.get(p, p))
            ax.set_xlabel(xlabel)
            ax.set_ylabel(label)
            if m.startswith("delay"):
                ax.set_yscale("log")   # AODV chậm hơn hàng chục lần, thang log để thấy cả các đường thấp
            ax.grid(alpha=0.3)
            ax.legend()
            fig.tight_layout()
            fig.savefig(os.path.join(RES, "fig", "compare_%s_%s.png" % (m, tag)), dpi=150)
            plt.close(fig)
    print("Da ve 6 hinh trong results/fig/")


if __name__ == "__main__":
    main()
