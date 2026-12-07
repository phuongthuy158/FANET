"""simio.py — Gọi chương trình NS-3 fanet-qrouting và đọc/ghi file CSV kết quả."""
import csv
import fcntl
import glob
import json
import os
import subprocess
import sys
import time



def find_binary(s):
    """Tìm file chạy fanet-qrouting mới nhất trong build/scratch (kể cả thư mục con)."""
    ns3 = os.path.expanduser(s["ns3"])
    cands = [p for p in glob.glob(os.path.join(ns3, "build", "scratch", "**", "*fanet-qrouting*"), recursive=True)
             if os.path.isfile(p) and os.access(p, os.X_OK)]
    if not cands:
        sys.exit("Khong tim thay chuong trinh fanet-qrouting trong %s/build/scratch.\n"
                 "Chay scripts/install.sh hoac: ./ns3 build fanet-qrouting" % ns3)
    return max(cands, key=os.path.getmtime), os.path.join(ns3, "build", "lib")


def ns3_args(params):
    """Tham số cấu hình -> tham số dòng lệnh (eps0, epsDecay do Python dùng để tính ε, không truyền cho NS-3)."""
    return ["--%s=%s" % (k, v) for k, v in params.items() if k not in ("eps0", "epsDecay")]


def run_sim(binary, libdir, args):
    """Chạy một lần mô phỏng, trả về dict các chỉ số ở dòng CSV cuối và thời gian chạy."""
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = libdir + ":" + env.get("LD_LIBRARY_PATH", "")
    t0 = time.time()
    p = subprocess.run([binary] + args, capture_output=True, text=True, env=env)
    if p.returncode != 0:
        raise RuntimeError("Loi khi chay %s %s:\n%s" % (os.path.basename(binary), " ".join(args),
                                                        p.stderr[-2000:]))
    lines = [l for l in p.stdout.strip().splitlines() if l]
    head, vals = lines[-2].split(","), lines[-1].split(",")
    out = dict(zip(head, vals))
    out["wallSec"] = "%.2f" % (time.time() - t0)
    return out


def append_rows(path, cols, rows):
    """Ghi thêm dòng vào CSV, có khóa file để nhiều tiến trình ghi cùng lúc."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", newline="") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        if f.tell() == 0:
            f.write(",".join(cols) + "\n")
        w = csv.writer(f)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])
        f.flush()
        fcntl.flock(f, fcntl.LOCK_UN)


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def done_eval_keys(res):
    """Các lượt đánh giá đã có trong res/eval.csv (để bỏ qua khi chạy lại)."""
    return {(r["tag"], r["cfgId"], r["rep"], r["episode"], r["seed"], r["nNodes"], r["speed"])
            for r in read_csv(os.path.join(res, "eval.csv"))}


def register_cfg(res, cid, params):
    """Ghi tham số của cấu hình vào res/configs.csv."""
    path = os.path.join(res, "configs.csv")
    known = {r["cfgId"] for r in read_csv(path)}
    if cid not in known:
        append_rows(path, ["cfgId", "params"], [{"cfgId": cid, "params": json.dumps(params, sort_keys=True)}])
