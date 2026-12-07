"""engine.py — Bộ máy chạy lượt mô phỏng, dùng chung cho cả ba nhánh.

Một job là một trong hai loại:
  "train":    huấn luyện một bảng Q qua E episode (mỗi episode một lần chạy NS-3 với seed mới),
              rồi đánh giá bảng Q trên các seed kiểm thử.
  "evalonly": đánh giá một bảng Q có sẵn (hoặc một giao thức đối chứng) ở một hay nhiều kịch bản.
Job chạy song song bằng multiprocessing. Mọi kết quả ghi thêm vào CSV trong thư mục res của nhánh,
nên chạy lại cùng lệnh thì phần đã xong được bỏ qua, lượt huấn luyện dở chạy tiếp từ episode đã lưu.
"""
import os
import time
from multiprocessing import Pool

import config as C
from simio import append_rows, done_eval_keys, find_binary, ns3_args, register_cfg, run_sim


def evaluate(job, binary, libdir, qfile, episode, seeds, nNodes, speed, done):
    """Đánh giá bảng Q qfile (ε = 0, không học) trên các seed; bỏ qua lượt đã có."""
    s = job["s"]
    rows = []
    for seed in seeds:
        key = (job["tag"], job["cfgId"], str(job["rep"]), str(episode), str(seed), str(nNodes), str(speed))
        if key in done:
            continue
        args = ns3_args(job["params"]) + ["--seed=%d" % seed, "--simTime=%d" % s["evalTime"],
                                          "--nNodes=%d" % nNodes, "--speed=%g" % speed]
        args += ["--learn=0", "--epsilon=0"]
        if qfile:
            args.append("--qIn=%s" % qfile)
        m = run_sim(binary, libdir, args)
        row = {"tag": job["tag"], "cfgId": job["cfgId"], "rep": job["rep"], "episode": episode,
               "seed": seed, "nNodes": nNodes, "speed": speed, "simTime": s["evalTime"]}
        row.update(m)
        rows.append(row)
    if rows:
        append_rows(os.path.join(job["res"], "eval.csv"), C.EVAL_COLS + C.METRIC_COLS + ["wallSec"], rows)
    return rows


def run_job(job):
    s = job["s"]
    binary, libdir = find_binary(s)
    t0 = time.time()
    done = done_eval_keys(job["res"])
    if job["kind"] == "evalonly":
        rows = []
        for (n, v) in job["scenarios"]:
            rows += evaluate(job, binary, libdir, job.get("qfile"), job["episode"], s["evalSeeds"], n, v, done)
        return job, rows, time.time() - t0

    os.makedirs(job["qdir"], exist_ok=True)
    qfile = os.path.join(job["qdir"], "%s_%s_r%d.csv" % (job["tag"], job["cfgId"], job["rep"]))
    prog = qfile + ".progress"
    E = job["E"]
    start = 0
    if os.path.exists(prog) and os.path.exists(qfile):
        start = int(open(prog).read().strip() or 0)
    params = job["params"]
    every = job.get("evalEvery")
    if every:
        # điểm 0 (bảng Q khởi tạo) và các lần đánh giá giữa chừng bị ngắt trước đó (chạy tiếp sau khi dừng)
        evaluate(job, binary, libdir, None, 0, job["evalEverySeeds"], s["nNodes"], s["speed"], done)
        for e in range(every, min(start, E - 1) + 1, every):
            snap = qfile.replace(".csv", "_ep%d.csv" % e)
            if not os.path.exists(snap) and e == start and os.path.exists(qfile):
                with open(qfile) as a, open(snap, "w") as b:   # bị ngắt ngay sau episode e
                    b.write(a.read())
            if os.path.exists(snap):
                evaluate(job, binary, libdir, snap, e, job["evalEverySeeds"], s["nNodes"], s["speed"], done)
    for ep in range(start, E):
        eps = max(s["epsMin"], params.get("eps0", 0.3) * (params.get("epsDecay", s["epsDecay"]) ** ep))
        seed = job["seedBase"] + ep
        tmp = qfile + ".tmp"
        args = ns3_args(params) + ["--seed=%d" % seed, "--simTime=%d" % s["trainTime"],
                                   "--nNodes=%d" % s["nNodes"], "--speed=%g" % s["speed"],
                                   "--learn=1", "--epsilon=%.6f" % eps, "--qOut=%s" % tmp]
        if ep > 0:
            args.append("--qIn=%s" % qfile)
        m = run_sim(binary, libdir, args)
        os.replace(tmp, qfile)
        row = {"tag": job["tag"], "cfgId": job["cfgId"], "rep": job["rep"], "episode": ep + 1,
               "seed": seed, "epsilon": "%.4f" % eps, "nNodes": s["nNodes"], "speed": s["speed"],
               "simTime": s["trainTime"]}
        row.update(m)
        append_rows(os.path.join(job["res"], "train.csv"), C.TRAIN_COLS + C.METRIC_COLS + ["wallSec"], [row])
        with open(prog, "w") as f:
            f.write(str(ep + 1))
        if every and (ep + 1) % every == 0 and ep + 1 < E:
            snap = qfile.replace(".csv", "_ep%d.csv" % (ep + 1))
            with open(qfile) as a, open(snap, "w") as b:
                b.write(a.read())
            evaluate(job, binary, libdir, snap, ep + 1, job["evalEverySeeds"], s["nNodes"], s["speed"], done)
    rows = evaluate(job, binary, libdir, qfile, E, s["evalSeeds"], s["nNodes"], s["speed"], done)
    return job, rows, time.time() - t0


def job_finished(job, done):
    s = job["s"]
    if job["kind"] == "evalonly":
        return all((job["tag"], job["cfgId"], str(job["rep"]), str(job["episode"]), str(seed), str(n), str(v)) in done
                   for (n, v) in job["scenarios"] for seed in s["evalSeeds"])
    key = lambda ep, seed: (job["tag"], job["cfgId"], str(job["rep"]), str(ep), str(seed), str(s["nNodes"]), str(s["speed"]))
    if not all(key(job["E"], seed) in done for seed in s["evalSeeds"]):
        return False
    every = job.get("evalEvery")
    if every:   # đường cong học phải đủ điểm (episode 0 và các bản chụp còn file)
        qfile = os.path.join(job["qdir"], "%s_%s_r%d.csv" % (job["tag"], job["cfgId"], job["rep"]))
        eps = [0] + [e for e in range(every, job["E"], every)
                     if os.path.exists(qfile.replace(".csv", "_ep%d.csv" % e))]
        return all(key(e, seed) in done for e in eps for seed in job["evalEverySeeds"])
    return True


def safe_job(job):
    try:
        job, rows, dt = run_job(job)
        return job, rows, dt, None
    except Exception as e:  # ghi lỗi, các lượt khác vẫn chạy
        return job, [], 0, str(e)[-500:]


def execute(jobs, workers, dry, res):
    """Chạy các job chưa xong. Trả về False nếu có job lỗi."""
    done = done_eval_keys(res)
    todo = [j for j in jobs if not job_finished(j, done)]
    print("Tong %d luot, da xong %d, con %d. Chay song song %d tien trinh."
          % (len(jobs), len(jobs) - len(todo), len(todo), workers))
    if dry:
        for j in todo:
            print("  ", j["tag"], j["cfgId"], "rep", j["rep"], j.get("label", ""))
        return True
    if not todo:
        return True
    t0 = time.time()
    ok = True
    with Pool(workers) as pool:
        for k, res_ in enumerate(pool.imap_unordered(safe_job, todo), 1):
            job, rows, dt, err = res_
            if err:
                ok = False
                print("[%d/%d] LOI %s %s rep %s: %s" % (k, len(todo), job["tag"], job["cfgId"], job["rep"], err))
                continue
            pdr = [float(r["pdr"]) for r in rows]
            print("[%d/%d] xong %-6s %s rep %d %-22s PDR TB %.4f  (%.1f phut, tong %.1f phut)"
                  % (k, len(todo), job["tag"], job["cfgId"], job["rep"], job.get("label", ""),
                     sum(pdr) / len(pdr) if pdr else float("nan"), dt / 60, (time.time() - t0) / 60),
                  flush=True)
    return ok


def train_jobs(tag, cfgs, s, res, qdir, seed_offset=0, eval_every=None, reps=None, E=None, eval_every_seeds=None):
    """Mỗi cấu hình (label, params) huấn luyện reps lần; lần r dùng seed (r + seed_offset)·1000 + episode.
    eval_every: cứ bao nhiêu episode thì đánh giá giữa chừng (trên eval_every_seeds) để vẽ đường cong học."""
    jobs = []
    for label, params in cfgs:
        cid = C.cfg_id(params, dict(s, E=E or s["E"]))   # mã theo số episode thực tế của job
        register_cfg(res, cid, params)
        for rep in range(1, (reps or s["reps"]) + 1):
            j = {"kind": "train", "tag": tag, "cfgId": cid, "rep": rep, "params": params, "s": s,
                 "E": E or s["E"], "seedBase": (rep + seed_offset) * 1000, "label": label,
                 "res": res, "qdir": qdir}
            if eval_every:
                j.update({"evalEvery": eval_every, "evalEverySeeds": eval_every_seeds or s["phase0Seeds"]})
            jobs.append(j)
    return jobs
