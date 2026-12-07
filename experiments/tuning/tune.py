#!/usr/bin/env python3
"""tune.py — NHÁNH 1: chọn tham số.

Chạy trong thư mục experiments/tuning:
  python3 tune.py check            kiểm tra chương trình NS-3, chạy thử 2 lần cùng seed
  python3 tune.py set E=120        đổi thiết lập dùng chung (experiments/settings.json)
  python3 tune.py base qInit=zero  đổi tham số của cấu hình cơ sở (baseline.json), dùng trước phase0
  python3 tune.py phase0           bước 0: cấu hình ban đầu (Q0 = 0, dùng để chốt E) và đối chứng khởi tạo theo η,
                                   mỗi cấu hình 3 lần huấn luyện, chạy song song; analyze vẽ cả hai đường
  python3 tune.py group A          quét nhóm A (tương tự B, C)
  python3 tune.py chain A B        quét A, tự chọn giá trị (analyze --apply), rồi quét B, ...
  python3 tune.py grid             lưới alpha x gamma và w2 x w3
  python3 tune.py group D          vòng 2: kiểm lại nhóm A và mở rộng w2 trên cấu hình sau grid
  python3 tune.py robust           cấu hình cuối so với cấu hình ban đầu ở 4 kịch bản biên
  python3 tune.py confirm          xác nhận: cấu hình cuối so với cấu hình ban đầu, mỗi bên 10 lần huấn luyện
                                   độc lập với seed huấn luyện và seed kiểm thử MỚI (không dùng khi chọn tham số)
  python3 tune.py export           ghi bộ tham số đã chọn ra selected_params.json cho nhánh huấn luyện
  python3 tune.py status           xem tiến độ
Tùy chọn: --workers N (số tiến trình song song), --dry (chỉ liệt kê, không chạy).

Đầu vào:  param_space.py (các mức thử), cấu hình cơ sở trong common/config.py.
Đầu ra:   baseline.json (bộ tham số hiện tại, cập nhật sau mỗi nhóm),
          results/ (eval.csv, train.csv, summary_*.md, decisions.md), qtables/,
          selected_params.json (sau lệnh export).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))

import config as C  # noqa: E402
from engine import execute, train_jobs  # noqa: E402
from param_space import GROUPS, ROBUST_SCENARIOS  # noqa: E402
from simio import find_binary, read_csv, run_sim  # noqa: E402

RES = os.path.join(HERE, "results")
QDIR = os.path.join(HERE, "qtables")
BASELINE_FILE = os.path.join(HERE, "baseline.json")
BASELINE0_FILE = os.path.join(HERE, "baseline_initial.json")
SELECTED_FILE = os.path.join(HERE, "selected_params.json")

# Bước xác nhận: đơn vị so sánh là một lần huấn luyện (không phải một seed kiểm thử), nên cần nhiều lần
# huấn luyện; seed huấn luyện và seed kiểm thử đều mới để tránh thiên lệch do đã dùng chúng khi chọn tham số.
CONFIRM_REPS = 10
CONFIRM_SEED_OFFSET = 100            # lần r dùng seed huấn luyện (r + 100)·1000 + episode
CONFIRM_EVAL_SEEDS = list(range(201, 211))


def baseline():
    if not os.path.exists(BASELINE_FILE):
        C.save_json(BASELINE_FILE, C.DEFAULT_BASELINE)
    return C.load_json(BASELINE_FILE, C.DEFAULT_BASELINE)


def phase0_params():
    """Bước 0 luôn dùng cấu hình ban đầu (trước khi chọn tham số), kể cả khi chạy lại sau các nhóm."""
    return C.load_json(BASELINE0_FILE, C.DEFAULT_BASELINE) if os.path.exists(BASELINE0_FILE) else baseline()


def run_phase0(cfgs, s, args):
    jobs = train_jobs("phase0", cfgs, s, RES, QDIR, eval_every=s["phase0EvalEvery"],
                      E=s["phase0Episodes"])
    execute(jobs, args.workers or s["workers"], args.dry, RES)
    # bổ sung điểm "chưa học" (episode 0) cho các lần phase0 cũ chưa có (chạy bằng code cũ)
    ev = read_csv(os.path.join(RES, "eval.csv"))
    cfgs = {r["cfgId"]: json.loads(r["params"]) for r in read_csv(os.path.join(RES, "configs.csv"))}
    have0 = {r["cfgId"] for r in ev if r["tag"] == "phase0" and r["episode"] == "0"}
    miss = sorted({r["cfgId"] for r in ev if r["tag"] == "phase0"} - have0)
    s0 = dict(s, evalSeeds=s["phase0Seeds"])
    extra = [{"kind": "evalonly", "tag": "phase0", "cfgId": c, "rep": rep, "s": s0, "params": cfgs[c],
              "qfile": None, "episode": 0, "scenarios": [(s["nNodes"], s["speed"])],
              "label": "chua hoc", "res": RES}
             for c in miss if c in cfgs for rep in range(1, s["reps"] + 1)]
    if extra:
        print("Bo sung diem chua hoc cho %d lan phase0 cu:" % len(miss))
        execute(extra, args.workers or s["workers"], args.dry, RES)
    print("Xong. Xem ket qua: python3 analyze.py phase0")


# Thành phần độ trễ lớn nhất của R_normal: d < T_ack = 50 ms, d_max = 100 ms -> d/d_max < 0,5
DELAY_TERM_MAX = 0.5


def reward_ok(p):
    """Ràng buộc thiết kế: phạt lớn nhất của một chặng < R_fail và thưởng lớn nhất của một chặng < R_goal,
    để làm mất gói luôn bị phạt nặng hơn mọi bước chuyển tiếp (R_fail = R_goal trong code)."""
    worst = DELAY_TERM_MAX * p["w1"] + p["w2"] + p["w3"] + p["cHop"]
    best = p["w2"] - p["cHop"]
    return worst < p["rGoal"] and best < p["rGoal"]


def group_plan(group, s, base):
    """Mọi cấu hình của nhóm: mỗi mức của mỗi mã, các tham số khác giữ như cấu hình cơ sở."""
    plan = {"group": group, "baseline": base, "codes": []}
    cfgs = {}
    for code, keys, levels in GROUPS[group]:
        entry = {"code": code, "keys": keys, "levels": []}
        seen = set()
        for lv in levels:
            lv = lv if isinstance(lv, tuple) else (lv,)
            if base.get("alphaMode") == "visit" and "alpha" in keys and code != "C1":
                # α = max(0,05; 1/(1+N)) khi alphaMode = visit: giá trị α không dùng, khỏi chạy lặp
                lv = tuple(base["alpha"] if k == "alpha" else v for k, v in zip(keys, lv))
            if lv in seen:
                continue
            seen.add(lv)
            p = dict(base)
            for k, v in zip(keys, lv):
                p[k] = v
            is_default = all(base[k] == v for k, v in zip(keys, lv))
            if not is_default and not reward_ok(p):
                entry.setdefault("skipped", []).append(list(lv))   # vi phạm ràng buộc phần thưởng
                continue
            cid = C.cfg_id(p, s)
            label = "%s=%s" % (code, "/".join(str(v) for v in lv))
            entry["levels"].append({"level": list(lv), "cfgId": cid,
                                    "isDefault": all(base[k] == v for k, v in zip(keys, lv))})
            cfgs.setdefault(cid, (label, p))
        plan["codes"].append(entry)
    return plan, list(cfgs.values())


def cmd_group(group, args):
    s = C.settings()
    base = baseline()
    if not os.path.exists(BASELINE0_FILE):
        C.save_json(BASELINE0_FILE, base)
    plan, cfgs = group_plan(group, s, base)
    plan["E"] = s["E"]
    C.save_json(os.path.join(RES, "plan_%s.json" % group), plan)
    print("Nhom %s: %d cau hinh khac nhau (tinh ca cau hinh co so) x %d lan huan luyen, E = %d"
          % (group, len(cfgs), s["reps"], s["E"]))
    for code in plan["codes"]:
        if code.get("skipped"):
            print("  %s: bo qua %d muc vi pham 0,5*w1 + w2 + w3 + c_hop < R_fail: %s"
                  % (code["code"], len(code["skipped"]), code["skipped"]))
    return execute(train_jobs("sweep", cfgs, s, RES, QDIR), args.workers or s["workers"], args.dry, RES)


def cmd_robust(args):
    s = C.settings()
    base0 = C.load_json(BASELINE0_FILE, C.DEFAULT_BASELINE)
    base = baseline()
    jobs = []
    for label, p in [("co so ban dau", base0), ("cau hinh cuoi", base)]:
        cid = C.cfg_id(p, s)
        for rep in range(1, s["reps"] + 1):
            q = os.path.join(QDIR, "sweep_%s_r%d.csv" % (cid, rep))
            if not os.path.exists(q):
                sys.exit("Chua co bang Q %s (%s). Cau hinh nay phai duoc huan luyen truoc." % (q, label))
            jobs.append({"kind": "evalonly", "tag": "robust", "cfgId": cid, "rep": rep, "s": s, "params": p,
                         "qfile": q, "episode": s["E"], "scenarios": ROBUST_SCENARIOS, "label": label,
                         "res": RES, "qdir": QDIR})
    C.save_json(os.path.join(RES, "plan_robust.json"),
                {"initial": C.cfg_id(base0, s), "final": C.cfg_id(base, s), "scenarios": ROBUST_SCENARIOS})
    execute(jobs, args.workers or s["workers"], args.dry, RES)


def confirm_settings():
    return dict(C.settings(), evalSeeds=CONFIRM_EVAL_SEEDS)


def cmd_confirm(args):
    s = confirm_settings()
    base0 = C.load_json(BASELINE0_FILE, C.DEFAULT_BASELINE)
    base = baseline()
    if base0 == base:
        print("Luu y: cau hinh cuoi trung cau hinh ban dau, buoc xac nhan chi do do lap lai.")
    C.save_json(os.path.join(RES, "plan_confirm.json"),
                {"initial": C.cfg_id(base0, s), "final": C.cfg_id(base, s), "E": s["E"], "reps": CONFIRM_REPS,
                 "seedOffset": CONFIRM_SEED_OFFSET, "evalSeeds": CONFIRM_EVAL_SEEDS,
                 "paramsInitial": base0, "paramsFinal": base})
    print("Xac nhan: 2 cau hinh x %d lan huan luyen, E = %d, seed kiem thu %d-%d"
          % (CONFIRM_REPS, s["E"], CONFIRM_EVAL_SEEDS[0], CONFIRM_EVAL_SEEDS[-1]))
    jobs = train_jobs("confirm", [("co so ban dau", base0), ("cau hinh cuoi", base)], s, RES, QDIR,
                      seed_offset=CONFIRM_SEED_OFFSET, reps=CONFIRM_REPS)
    return execute(jobs, args.workers or s["workers"], args.dry, RES)


def cmd_status():
    s = C.settings()
    tr = read_csv(os.path.join(RES, "train.csv"))
    ev = read_csv(os.path.join(RES, "eval.csv"))
    print("Episode huan luyen da chay: %d, luot danh gia: %d" % (len(tr), len(ev)))
    if tr:
        w = [float(r["wallSec"]) for r in tr[-50:]]
        print("Thoi gian TB 1 episode huan luyen (50 gan nhat): %.1f s" % (sum(w) / len(w)))
    if ev:
        w = [float(r["wallSec"]) for r in ev[-50:]]
        print("Thoi gian TB 1 luot danh gia (50 gan nhat): %.1f s" % (sum(w) / len(w)))
    for g in ["A", "B", "C", "grid", "D"]:
        path = os.path.join(RES, "plan_%s.json" % g)
        if os.path.exists(path):
            plan = json.load(open(path))
            ids = {lv["cfgId"] for c in plan["codes"] for lv in c["levels"]}
            done = {(r["cfgId"], r["rep"]) for r in ev if r["tag"] == "sweep" and r["episode"] == str(plan["E"])
                    and r["nNodes"] == str(s["nNodes"]) and r["speed"] == str(s["speed"])}
            n = sum(1 for i in ids for rep in range(1, s["reps"] + 1) if (i, str(rep)) in done)
            print("Nhom %-4s: %d/%d lan huan luyen co ket qua danh gia" % (g, n, len(ids) * s["reps"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd")
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    os.makedirs(RES, exist_ok=True)
    os.makedirs(QDIR, exist_ok=True)
    s = C.settings()
    if s["trainTime"] < 60 and args.cmd not in ("set", "base", "status"):
        sys.exit("trainTime phai tu 60 s tro len: luong du lieu chi bat dau sau 20 s mo phong.")

    if args.cmd == "check":
        binary, libdir = find_binary(s)
        print("Chuong trinh:", binary)
        m = run_sim(binary, libdir, ["--seed=101", "--simTime=60"])
        print("Chay thu 60 s: PDR = %s, %s giay" % (m["pdr"], m["wallSec"]))
        m2 = run_sim(binary, libdir, ["--seed=101", "--simTime=60"])
        same = m2["pdr"] == m["pdr"] and m2["received"] == m["received"]
        print("Chay lai cung seed:", "GIONG HET" if same else "KHAC (loi tai lap!)")
        print("So tien trinh song song se dung:", args.workers or s["workers"])
    elif args.cmd == "set":
        print("Da luu:", C.set_values(args.rest))
    elif args.cmd == "base":
        base = baseline()
        for kv in args.rest:
            k, v = kv.split("=", 1)
            if k not in C.DEFAULT_BASELINE:
                sys.exit("Khong co tham so %s. Cac tham so: %s" % (k, ", ".join(C.DEFAULT_BASELINE)))
            base[k] = v if isinstance(C.DEFAULT_BASELINE[k], str) else json.loads(v)
        C.save_json(BASELINE_FILE, base)
        if os.path.exists(BASELINE0_FILE):
            C.save_json(BASELINE0_FILE, base)
        print("Cau hinh co so:", json.dumps(base, ensure_ascii=False))
    elif args.cmd == "phase0":
        run_phase0([("Q0 = 0", phase0_params()),
                    ("doi chung Q0 theo eta", dict(phase0_params(), qInit="eta"))], s, args)
    elif args.cmd == "group":
        if not args.rest or args.rest[0] not in GROUPS:
            sys.exit("Dung: python3 tune.py group A|B|C")
        cmd_group(args.rest[0], args)
        print("Xong. Tong hop: python3 analyze.py %s   (them --apply de cap nhat cau hinh co so)" % args.rest[0])
    elif args.cmd == "chain":
        import analyze
        for g in args.rest:
            if g not in GROUPS:
                sys.exit("Khong co nhom %s" % g)
            ok = cmd_group(g, args)
            if args.dry:
                continue
            if not ok:
                sys.exit("Nhom %s co luot loi: chay lai lenh cu, khong tu cap nhat co so." % g)
            analyze.run_group(g, apply=True)
    elif args.cmd == "grid":
        cmd_group("grid", args)
        print("Xong. Tong hop: python3 analyze.py grid --apply")
    elif args.cmd == "robust":
        cmd_robust(args)
        print("Xong. Tong hop: python3 analyze.py robust")
    elif args.cmd == "confirm":
        cmd_confirm(args)
        print("Xong. Tong hop: python3 analyze.py confirm")
    elif args.cmd == "export":
        out = {"params": baseline(), "E": s["E"], "trainTime": s["trainTime"],
               "note": "Bo tham so chon o nhanh 1 (tuning). Nhanh 2 (training) doc file nay."}
        C.save_json(SELECTED_FILE, out)
        print("Da ghi %s:" % SELECTED_FILE)
        print(json.dumps(out["params"], indent=2))
    elif args.cmd == "status":
        cmd_status()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
