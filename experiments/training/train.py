#!/usr/bin/env python3
"""train.py — NHÁNH 2: huấn luyện chính.

Huấn luyện lại từ đầu các bảng Q cuối cùng với bộ tham số đã chọn ở nhánh 1, dùng seed huấn luyện
mới (4xxx, 5xxx, 6xxx…) để kết quả so sánh không dính vào quá trình chọn tham số.

Chạy trong thư mục experiments/training:
  python3 train.py run [--reps 3] [--episodes E]   huấn luyện, cứ 10 episode đánh giá giữa chừng để vẽ đường cong học
  python3 train.py status                         xem tiến độ
  python3 analyze.py                              đường cong học, kiểm tra hội tụ, kiểm tra bảng Q
Tùy chọn: --workers N, --dry, --params <file> (mặc định ../tuning/selected_params.json).

Đầu vào:  ../tuning/selected_params.json (tạo bằng `python3 tune.py export` ở nhánh 1).
Đầu ra:   qtables/final_r1.csv, final_r2.csv, … (bảng Q cuối, nhánh 3 dùng),
          final_tables.json (danh sách bảng Q + tham số), results/ (train.csv, eval.csv).
"""
import argparse
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))

import config as C  # noqa: E402
from engine import execute, train_jobs  # noqa: E402
from simio import read_csv  # noqa: E402

RES = os.path.join(HERE, "results")
QDIR = os.path.join(HERE, "qtables")
DEFAULT_PARAMS = os.path.join(HERE, "..", "tuning", "selected_params.json")
FINAL_FILE = os.path.join(HERE, "final_tables.json")
SEED_OFFSET = 3          # lần huấn luyện r dùng seed (r + 3)·1000 + episode: 4xxx, 5xxx, 6xxx…
EVAL_EVERY = 10


def load_selected(path):
    if not os.path.exists(path):
        sys.exit("Chua co %s.\nChot tham so o nhanh 1 roi chay: cd ../tuning && python3 tune.py export" % path)
    sel = json.load(open(path))
    return sel["params"], int(sel["E"]), int(sel["trainTime"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["run", "status"])
    ap.add_argument("--params", default=DEFAULT_PARAMS)
    ap.add_argument("--reps", type=int, default=0, help="so lan huan luyen doc lap (mac dinh: reps trong settings.json)")
    ap.add_argument("--episodes", type=int, default=0, help="doi E cho rieng lan huan luyen cuoi (vi du khi chua hoi tu)")
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    os.makedirs(RES, exist_ok=True)
    os.makedirs(QDIR, exist_ok=True)

    s = dict(C.settings())
    params, E, train_time = load_selected(args.params)
    s["E"] = args.episodes or E
    s["trainTime"] = train_time
    reps = args.reps or s["reps"]

    if args.cmd == "status":
        tr = [r for r in read_csv(os.path.join(RES, "train.csv")) if r["tag"] == "final"]
        ev = [r for r in read_csv(os.path.join(RES, "eval.csv")) if r["tag"] == "final"]
        print("Episode da chay: %d / %d, luot danh gia: %d" % (len(tr), reps * s["E"], len(ev)))
        return

    print("Bo tham so (tu %s):" % os.path.relpath(args.params, HERE))
    print("  " + ", ".join("%s=%s" % kv for kv in params.items()))
    print("E = %d episode, moi episode %d s mo phong, %d lan huan luyen, seed %d001..." % (
        s["E"], s["trainTime"], reps, SEED_OFFSET + 1))
    jobs = train_jobs("final", [("bang Q cuoi", params)], s, RES, QDIR, seed_offset=SEED_OFFSET,
                      eval_every=EVAL_EVERY, reps=reps, eval_every_seeds=s["phase0Seeds"])
    ok = execute(jobs, args.workers or s["workers"], args.dry, RES)
    if args.dry or not ok:
        return

    # chép bảng Q cuối ra tên cố định cho nhánh 3
    cid = jobs[0]["cfgId"]
    tables = []
    for rep in range(1, reps + 1):
        src = os.path.join(QDIR, "final_%s_r%d.csv" % (cid, rep))
        dst = os.path.join(QDIR, "final_r%d.csv" % rep)
        shutil.copyfile(src, dst)
        tables.append(os.path.relpath(dst, HERE))
    C.save_json(FINAL_FILE, {"cfgId": cid, "params": params, "E": s["E"], "trainTime": s["trainTime"],
                             "tables": tables})
    print("Xong. Bang Q cuoi: %s" % ", ".join(tables))
    print("Kiem tra hoi tu: python3 analyze.py")


if __name__ == "__main__":
    main()
