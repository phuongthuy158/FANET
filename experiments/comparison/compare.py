#!/usr/bin/env python3
"""compare.py — NHÁNH 3: so sánh giao thức đề xuất với AODV, OLSR.

Chạy trong thư mục experiments/comparison:
  python3 compare.py run      chạy mọi giao thức ở 7 kịch bản × 10 seed kiểm thử (301–310, chưa dùng ở nhánh 1)
  python3 compare.py status   xem tiến độ
  python3 analyze.py          bảng kết quả, kiểm định Wilcoxon, 6 đồ thị
Tùy chọn: --workers N, --dry, --protocols QROUTING,AODV,OLSR,OLSR_FAST (mặc định tất cả).

Giao thức đề xuất dùng các bảng Q cuối của nhánh 2 (../training/final_tables.json), cố định:
không học tiếp, ε = 0. Mỗi bảng Q chạy đủ 10 seed ở mỗi kịch bản.
AODV, OLSR chạy trên cùng chương trình (--protocol=AODV|OLSR): cùng seed thì cùng quỹ đạo bay,
cùng cặp nguồn–đích, cùng cách tính PDR, độ trễ, NRO.
GPSR không có sẵn trong NS-3 3.36.1 nên chưa có trong danh sách.

Đầu ra: results/eval.csv (mỗi lượt một dòng, cột cfgId = tên giao thức).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))

import config as C  # noqa: E402
from engine import execute  # noqa: E402
from simio import read_csv  # noqa: E402

RES = os.path.join(HERE, "results")
FINAL_FILE = os.path.join(HERE, "..", "training", "final_tables.json")

# 7 kịch bản: (số UAV, tốc độ m/s). Trục 1: đổi số UAV ở 20 m/s; trục 2: đổi tốc độ với 30 UAV.
SCENARIOS = [(20, 20), (30, 20), (40, 20), (50, 20), (30, 10), (30, 30), (30, 40)]
PROTOCOLS = ["QROUTING", "AODV", "OLSR", "OLSR_FAST"]
# OLSR: chu kỳ mặc định của NS-3 (HELLO 2 s, TC 5 s); OLSR_FAST: HELLO 1 s, TC 2 s (chỉnh cho UAV bay nhanh)


def build_jobs(s, protocols):
    jobs = []
    if "QROUTING" in protocols:
        if not os.path.exists(FINAL_FILE):
            sys.exit("Chua co bang Q cuoi (%s). Chay nhanh 2: cd ../training && python3 train.py run" % FINAL_FILE)
        fin = json.load(open(FINAL_FILE))
        for rep, t in enumerate(fin["tables"], 1):
            q = os.path.normpath(os.path.join(os.path.dirname(FINAL_FILE), t))
            jobs.append({"kind": "evalonly", "tag": "compare", "cfgId": "QROUTING", "rep": rep, "s": s,
                         "params": dict(fin["params"]), "qfile": q, "episode": 0, "scenarios": SCENARIOS,
                         "label": "QROUTING bang %d" % rep, "res": RES})
    for p in protocols:
        if p == "QROUTING":
            continue
        jobs.append({"kind": "evalonly", "tag": "compare", "cfgId": p, "rep": 0, "s": s,
                     "params": {"protocol": p}, "qfile": None, "episode": 0, "scenarios": SCENARIOS,
                     "label": p, "res": RES})
    return jobs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["run", "status"])
    ap.add_argument("--protocols", default=",".join(PROTOCOLS))
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    os.makedirs(RES, exist_ok=True)
    s = C.compare_settings()
    protocols = [p.strip().upper() for p in args.protocols.split(",") if p.strip()]
    bad = [p for p in protocols if p not in PROTOCOLS]
    if bad:
        sys.exit("Chua ho tro: %s (ho tro: %s)" % (", ".join(bad), ", ".join(PROTOCOLS)))

    if args.cmd == "status":
        ev = [r for r in read_csv(os.path.join(RES, "eval.csv")) if r["tag"] == "compare"]
        ntab = len(json.load(open(FINAL_FILE))["tables"]) if os.path.exists(FINAL_FILE) else 0
        for p in protocols:
            n = sum(1 for r in ev if r["cfgId"] == p)
            per = len(SCENARIOS) * len(s["evalSeeds"]) * (ntab if p == "QROUTING" else 1)
            print("%-10s %d/%d luot" % (p, n, per))
        return

    jobs = build_jobs(s, protocols)
    # chia nhỏ theo kịch bản để chạy song song tốt hơn
    split = []
    for j in jobs:
        for sc in j["scenarios"]:
            k = dict(j)
            k["scenarios"] = [sc]
            k["label"] = "%s %d UAV %d m/s" % (j["label"], sc[0], sc[1])
            split.append(k)
    ok = execute(split, args.workers or s["workers"], args.dry, RES)
    if ok and not args.dry:
        print("Xong. Tong hop: python3 analyze.py")


if __name__ == "__main__":
    main()
