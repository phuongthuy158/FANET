#!/usr/bin/env python3
"""analyze.py — NHÁNH 1: tổng hợp kết quả chọn tham số và chọn giá trị theo quy tắc đã chốt.

  python3 analyze.py phase0           đường cong học của cấu hình cơ sở, gợi ý E, kiểm tra số seed
  python3 analyze.py A [--apply]      bảng kết quả nhóm A, giá trị được chọn; --apply ghi vào baseline.json
  python3 analyze.py B|C [--apply]
  python3 analyze.py grid [--apply]   hai lưới alpha x gamma, w2 x w3
  python3 analyze.py robust           cấu hình cuối so với cấu hình cơ sở ban đầu ở 4 kịch bản biên
  python3 analyze.py confirm          bước xác nhận: so sánh theo từng lần huấn luyện (10 cặp)

Quy tắc chọn (kế hoạch thực nghiệm):
  1. Mức có PDR trung bình cao nhất.
  2. Mức nào không khác nó có ý nghĩa (Wilcoxon theo cặp seed, p >= 0,05) thì cùng vào vòng sau;
     nhóm C xét tốc độ hội tụ trước, rồi đến độ trễ, rồi NRO (mỗi vòng giữ các mức không khác có ý nghĩa).
  3. Vẫn hòa mà mặc định còn trong nhóm hòa: giữ mặc định.
Mỗi seed lấy trung bình của 3 bảng Q, được 10 giá trị cho mỗi cấu hình.
Giới hạn: kiểm định theo cặp seed loại được độ khó khác nhau giữa các seed nhưng không tính nhiễu do huấn luyện
(chỉ 3 lần), nên "p < 0,05" ở đây nghĩa là "cao hơn nhất quán trên các seed kiểm thử với 3 bảng Q này",
chưa phải bằng chứng chắc chắn. Bước xác nhận (tune.py confirm) so sánh theo từng lần huấn luyện để bù giới hạn này.
Kết quả ghi ra results/summary_<nhóm>.csv và .md; có matplotlib thì vẽ thêm hình vào results/fig/.
"""
import csv
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))

import config as C  # noqa: E402
import tune as T  # noqa: E402
from param_space import GROUPS  # noqa: E402
from simio import read_csv  # noqa: E402
from stats import ci95, mean, wilcoxon  # noqa: E402


# ------------------------------------------------------------------ đọc dữ liệu
def per_seed(ev, cid, s, tag="sweep", episode=None, nNodes=None, speed=None):
    """{seed: {chỉ số: trung bình qua các bảng Q}} và số bảng Q có mặt."""
    episode = str(episode if episode is not None else s["E"])
    nNodes = str(nNodes if nNodes is not None else s["nNodes"])
    speed = str(speed if speed is not None else s["speed"])
    acc = defaultdict(lambda: defaultdict(list))
    reps = set()
    for r in ev:
        if (r["tag"] == tag and r["cfgId"] == cid and r["episode"] == episode
                and r["nNodes"] == nNodes and r["speed"] == speed and int(r["seed"]) in s["evalSeeds"]):
            reps.add(r["rep"])
            for k in ("pdr", "delayMeanMs", "delayP95Ms", "nro", "breakRate", "avgHops"):
                acc[int(r["seed"])][k].append(float(r[k]))
    out = {seed: {k: mean(v) for k, v in m.items()} for seed, m in acc.items()}
    return out, len(reps)


def convergence(tr, cid, tag="sweep"):
    """Episode đầu tiên mà PDR huấn luyện (TB trượt 10 episode, TB qua các lần) nằm trong 1 điểm % quanh giá trị cuối."""
    by_ep = defaultdict(list)
    for r in tr:
        if r["tag"] == tag and r["cfgId"] == cid:
            by_ep[int(r["episode"])].append(float(r["pdr"]))
    if len(by_ep) < 20:
        return None
    eps = sorted(by_ep)
    curve = [mean(by_ep[e]) for e in eps]
    ma = [mean(curve[max(0, i - 9):i + 1]) for i in range(len(curve))]
    final = mean(curve[-10:])
    for i, v in enumerate(ma):
        if i >= 9 and abs(v - final) <= 0.01:
            return eps[i]
    return eps[-1]


def summarize(ev, tr, cid, s):
    ps, nrep = per_seed(ev, cid, s)
    seeds = sorted(ps)
    get = lambda k: [ps[x][k] for x in seeds]
    return {"cfgId": cid, "nRep": nrep, "nSeed": len(seeds), "seeds": seeds,
            "pdr": get("pdr"), "delay": get("delayMeanMs"), "nro": get("nro"),
            "pdrMean": mean(get("pdr")), "pdrCI": ci95(get("pdr")),
            "delayMean": mean(get("delayMeanMs")), "p95Mean": mean(get("delayP95Ms")),
            "nroMean": mean(get("nro")), "breakMean": mean(get("breakRate")),
            "hopsMean": mean(get("avgHops")), "conv": convergence(tr, cid)}


def paired(a, b, key):
    common = sorted(set(a["seeds"]) & set(b["seeds"]))
    ia = {sd: v for sd, v in zip(a["seeds"], a[key])}
    ib = {sd: v for sd, v in zip(b["seeds"], b[key])}
    return [ia[x] for x in common], [ib[x] for x in common]


def tied_with(best, cands, key):
    keep = []
    for c in cands:
        if c is best:
            keep.append(c)
            continue
        x, y = paired(best, c, key)
        if wilcoxon(x, y) >= 0.05:
            keep.append(c)
    return keep


def choose(levels, use_conv):
    """levels: list of dict có summary + isDefault. Trả về (mức chọn, giải thích)."""
    best = max(levels, key=lambda l: l["pdrMean"])
    tie = tied_with(best, levels, "pdr")
    if len(tie) == 1:
        return best, "PDR cao nhất, cao hơn nhất quán trên các seed kiểm thử (Wilcoxon cặp seed, p < 0,05)"
    why = "PDR không khác có ý nghĩa giữa %d mức" % len(tie)
    if use_conv and all(l["conv"] is not None for l in tie):
        fastest = min(l["conv"] for l in tie)
        tie2 = [l for l in tie if l["conv"] - fastest <= 10]
        if len(tie2) < len(tie):
            why += "; ưu tiên hội tụ nhanh"
        tie = tie2
        if len(tie) == 1:
            return tie[0], why
    low = min(tie, key=lambda l: l["delayMean"])
    tie = [l for l in tied_with(low, tie, "delay")]
    if len(tie) == 1:
        return low, why + "; chọn độ trễ thấp hơn"
    lown = min(tie, key=lambda l: l["nroMean"])
    tie = tied_with(lown, tie, "nro")
    if len(tie) == 1:
        return lown, why + "; độ trễ hòa, chọn NRO thấp hơn"
    d = [l for l in tie if l["isDefault"]]
    if d:
        return d[0], why + "; độ trễ và NRO cũng hòa: giữ mặc định"
    return lown, why + "; độ trễ và NRO hòa, mặc định không còn trong nhóm hòa: chọn NRO thấp nhất"


def fmt(v, nd=4):
    return "" if v is None or (isinstance(v, float) and math.isnan(v)) else ("%.*f" % (nd, v) if isinstance(v, float) else str(v))


# ------------------------------------------------------------------ nhóm A, B, C, lưới
def run_group(group, apply=False):
    s = C.settings()
    plan_file = os.path.join(T.RES, "plan_%s.json" % group)
    if not os.path.exists(plan_file):
        sys.exit("Chua chay nhom %s (khong co %s)" % (group, plan_file))
    plan = json.load(open(plan_file))
    if plan.get("E") != s["E"]:
        print("CANH BAO: nhom %s chay voi E = %s, settings hien tai E = %s" % (group, plan.get("E"), s["E"]))
    ev = read_csv(os.path.join(T.RES, "eval.csv"))
    tr = read_csv(os.path.join(T.RES, "train.csv"))
    base = plan["baseline"]
    rows, md, decisions = [], [], {}
    md.append("# Kết quả nhóm %s (E = %s, %d bảng Q x %d seed kiểm thử)\n" % (group, plan.get("E"), s["reps"], len(s["evalSeeds"])))
    cache = {}
    missing = False
    for code in plan["codes"]:
        levels = []
        for lv in code["levels"]:
            if lv["cfgId"] not in cache:
                cache[lv["cfgId"]] = summarize(ev, tr, lv["cfgId"], s)
            sm = dict(cache[lv["cfgId"]])
            sm.update(lv)
            if sm["nRep"] < s["reps"] or sm["nSeed"] < len(s["evalSeeds"]):
                missing = True
            levels.append(sm)
        if any(l["nSeed"] == 0 for l in levels):
            md.append("## %s: chưa đủ kết quả\n" % code["code"])
            continue
        default = next((l for l in levels if l["isDefault"]), levels[0])
        chosen, why = choose(levels, use_conv=group in ("C", "grid"))
        decisions[code["code"]] = {"keys": code["keys"], "level": chosen["level"], "why": why,
                                   "changed": not chosen["isDefault"]}
        md.append("## %s (%s)\n" % (code["code"], ", ".join(code["keys"])))
        md.append("| Mức | PDR (TB ± CI 95%) | p so với mặc định | Độ trễ TB (ms) | Độ trễ P95 (ms) | NRO | Đứt LK / gói nhận | Số chặng | Hội tụ (episode) | |")
        md.append("|---|---|---|---|---|---|---|---|---|---|")
        for l in levels:
            p = 1.0 if l is default else wilcoxon(*paired(l, default, "pdr"))
            mark = ("mặc định" if l["isDefault"] else "") + (" **← chọn**" if l is chosen else "")
            md.append("| %s | %.4f ± %.4f | %s | %.2f | %.2f | %.3f | %.4f | %.2f | %s | %s |" % (
                "/".join(str(v) for v in l["level"]), l["pdrMean"], l["pdrCI"], fmt(p, 3), l["delayMean"],
                l["p95Mean"], l["nroMean"], l["breakMean"], l["hopsMean"], fmt(l["conv"]), mark.strip()))
            rows.append({"group": group, "code": code["code"], "keys": "+".join(code["keys"]),
                         "level": "/".join(str(v) for v in l["level"]), "cfgId": l["cfgId"],
                         "isDefault": l["isDefault"], "chosen": l is chosen, "nRep": l["nRep"], "nSeed": l["nSeed"],
                         "pdrMean": fmt(l["pdrMean"]), "pdrCI95": fmt(l["pdrCI"]), "pVsDefault": fmt(p, 4),
                         "delayMeanMs": fmt(l["delayMean"], 3), "delayP95Ms": fmt(l["p95Mean"], 3),
                         "nro": fmt(l["nroMean"], 4), "breakRate": fmt(l["breakMean"], 4),
                         "avgHops": fmt(l["hopsMean"], 3), "convEpisode": fmt(l["conv"])})
        md.append("\nChọn **%s**: %s.\n" % ("/".join(str(v) for v in chosen["level"]), why))
        if code.get("skipped"):
            md.append("Không chạy %d mức vi phạm ràng buộc 0,5·w1 + w2 + w3 + c_hop < R_fail: %s.\n" % (
                len(code["skipped"]), ", ".join("/".join(str(v) for v in lv) for lv in code["skipped"])))

    if missing:
        md.insert(1, "> CẢNH BÁO: còn cấu hình chưa đủ 3 bảng Q hoặc đủ seed. Chạy lại `python3 tune.py group %s` trước khi chốt.\n" % group)
    out_md = os.path.join(T.RES, "summary_%s.md" % group)
    with open(out_md, "w") as f:
        f.write("\n".join(md) + "\n")
    if rows:
        with open(os.path.join(T.RES, "summary_%s.csv" % group), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print("\n".join(md))
    print("Da ghi %s" % out_md)
    plot_group(group, plan, cache)

    if apply:
        if missing:
            sys.exit("Khong cap nhat co so vi con thieu ket qua.")
        new = dict(T.baseline())
        log = []
        if group == "grid":
            for code, d in decisions.items():
                lvls = next(c for c in plan["codes"] if c["code"] == code)["levels"]
                cur = next(l for l in lvls if l["isDefault"])
                ch = next(l for l in lvls if l["level"] == d["level"])
                p = wilcoxon(*paired(cache[ch["cfgId"]], cache[cur["cfgId"]], "pdr"))
                if d["changed"] and p < 0.05 and cache[ch["cfgId"]]["pdrMean"] > cache[cur["cfgId"]]["pdrMean"]:
                    for k, v in zip(d["keys"], d["level"]):
                        new[k] = v
                    log.append("%s: đổi %s = %s (tốt hơn ô hiện tại có ý nghĩa, p = %.3f)" % (code, "+".join(d["keys"]), d["level"], p))
                else:
                    log.append("%s: giữ %s = %s (ô tốt nhất không hơn ô hiện tại có ý nghĩa)" % (code, "+".join(d["keys"]), [base[k] for k in d["keys"]]))
        else:
            for code, d in decisions.items():
                for k, v in zip(d["keys"], d["level"]):
                    new[k] = v
                log.append("%s: %s = %s (%s)" % (code, "+".join(d["keys"]), d["level"], d["why"]))
        C.save_json(T.BASELINE_FILE, new)
        with open(os.path.join(T.RES, "decisions.md"), "a") as f:
            f.write("\n## Nhóm %s\n" % group + "\n".join("- " + x for x in log) + "\n")
        print("\nDa cap nhat baseline.json:")
        print("\n".join("  " + x for x in log))
    return decisions


# ------------------------------------------------------------------ bước 0
def phase0_curve(rows, s):
    """PDR trung bình theo episode của một lần phase0 (episode 0 = chưa học)."""
    by_ep = defaultdict(list)
    for r in rows:
        if int(r["seed"]) in s["phase0Seeds"]:
            by_ep[int(r["episode"])].append(float(r["pdr"]))
    return by_ep


def run_phase0():
    s = C.settings()
    ev = read_csv(os.path.join(T.RES, "eval.csv"))
    tr = read_csv(os.path.join(T.RES, "train.csv"))
    allrows = [r for r in ev if r["tag"] == "phase0"]
    if not allrows:
        sys.exit("Chua co ket qua phase0. Chay: python3 tune.py phase0")
    cfgs = {r["cfgId"]: json.loads(r["params"]) for r in read_csv(os.path.join(T.RES, "configs.csv"))}
    order = []
    for r in allrows:
        if r["cfgId"] not in order:
            order.append(r["cfgId"])
    base = T.phase0_params()
    match = [c for c in order if cfgs.get(c) == base]
    cid = match[-1] if match else order[-1]   # lần phase0 của cấu hình cơ sở hiện tại
    rows = [r for r in allrows if r["cfgId"] == cid]
    by_ep = phase0_curve(rows, s)
    print("Cau hinh: qInit = %s" % cfgs.get(cid, {}).get("qInit", "?"))
    if 0 in by_ep:
        print("Chua hoc (bang Q khoi tao): PDR %.4f  (%d luot)" % (mean(by_ep[0]), len(by_ep[0])))
    eps = sorted(e for e in by_ep if e > 0)
    print("PDR kiem thu theo episode (TB %s seed x cac bang Q):" % len(s["phase0Seeds"]))
    for e in eps:
        print("  episode %4d: %.4f  (%d luot)" % (e, mean(by_ep[e]), len(by_ep[e])))
    curve = [mean(by_ep[e]) for e in eps]
    E = None
    for i in range(1, len(eps) - 2):
        if all(abs(curve[i + k] - curve[i + k - 1]) < 0.01 for k in range(3)):
            E = eps[i + 2]
            break
    if E is None:
        print("PDR chua on dinh theo tieu chi < 1 diem %% trong 3 lan lien tiep (trong %d episode)." % eps[-1])
        E = s["phase0Episodes"]
    E = min(s["phase0Episodes"], int(math.ceil(E / 10.0) * 10))
    # Tiêu chí bổ sung theo nhiễu đo: episode đầu tiên mà PDR từ đó trở đi nằm trong
    # ± nửa độ rộng CI95 của mức cuối (trung bình 3 điểm cuối)
    ps, _ = per_seed(ev, cid, s, tag="phase0", episode=s["phase0Episodes"])
    h = None
    if ps:
        pd = [ps[x]["pdr"] for x in sorted(ps)]
        h = ci95(pd)
        level = mean(curve[-3:])
        E2 = next((eps[i] for i in range(len(eps)) if all(abs(c - level) <= h for c in curve[i:])), eps[-1])
        print("Muc cuoi (TB 3 diem cuoi) %.4f; tu episode %d tro di PDR nam trong ± %.4f (nhieu do)" % (level, E2, h))
    print("\nGoi y E = %d theo tieu chi chat   (dat bang: python3 tune.py set E=...)" % E)
    if ps:
        print("Cuoi phase0, %d seed kiem thu: PDR %.4f ± %.4f (nua do rong CI 95%%)" % (len(pd), mean(pd), h))
    w = [float(r["wallSec"]) for r in tr if r["tag"] == "phase0" and r["cfgId"] == cid]
    we = [float(r["wallSec"]) for r in rows]
    if w and we:
        print("Thoi gian TB: 1 episode huan luyen %.1f s, 1 luot danh gia %.1f s" % (mean(w), mean(we)))
    # so sánh các lần phase0 (ví dụ qInit = eta và qInit = zero)
    curves = []
    for c in order:
        be = phase0_curve([r for r in allrows if r["cfgId"] == c], s)
        lab = "Q0 = 0" if cfgs.get(c, {}).get("qInit") == "zero" else "Q0 theo η"
        ee = sorted(be)
        curves.append((lab, ee, [mean(be[e]) for e in ee]))
    if len(curves) > 1:
        print("\nSo sanh cac lan phase0:")
        for lab, ee, cc in curves:
            first = "%.4f" % cc[0] if ee[0] == 0 else "  -   "
            print("  %-10s chua hoc %s -> episode %d: %.4f" % (lab, first, ee[-1], cc[-1]))
    plot_curve(curves)


# ------------------------------------------------------------------ độ bền
def run_robust():
    s = C.settings()
    plan = json.load(open(os.path.join(T.RES, "plan_robust.json")))
    ev = read_csv(os.path.join(T.RES, "eval.csv"))
    md = ["# Kiểm tra độ bền: cấu hình cuối so với cấu hình cơ sở ban đầu\n",
          "| Kịch bản (UAV, m/s) | PDR cơ sở ban đầu | PDR cấu hình cuối | p | Độ trễ cơ sở (ms) | Độ trễ cuối (ms) |",
          "|---|---|---|---|---|---|"]
    for n, v in plan["scenarios"]:
        a, _ = per_seed(ev, plan["initial"], s, tag="robust", nNodes=n, speed=v)
        b, _ = per_seed(ev, plan["final"], s, tag="robust", nNodes=n, speed=v)
        common = sorted(set(a) & set(b))
        if not common:
            md.append("| %d, %d | chưa có | | | | |" % (n, v))
            continue
        pa = [a[x]["pdr"] for x in common]
        pb = [b[x]["pdr"] for x in common]
        md.append("| %d, %d | %.4f ± %.4f | %.4f ± %.4f | %.3f | %.2f | %.2f |" % (
            n, v, mean(pa), ci95(pa), mean(pb), ci95(pb), wilcoxon(pb, pa),
            mean([a[x]["delayMeanMs"] for x in common]), mean([b[x]["delayMeanMs"] for x in common])))
    with open(os.path.join(T.RES, "summary_robust.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


def per_rep(ev, cid, s, tag):
    """{rep: {chỉ số: trung bình qua các seed kiểm thử}}, chỉ lấy lần huấn luyện đã đánh giá đủ seed."""
    acc = defaultdict(lambda: defaultdict(list))
    for r in ev:
        if (r["tag"] == tag and r["cfgId"] == cid and r["episode"] == str(s["E"])
                and r["nNodes"] == str(s["nNodes"]) and r["speed"] == str(s["speed"])
                and int(r["seed"]) in s["evalSeeds"]):
            for k in ("pdr", "delayMeanMs", "nro", "avgHops"):
                acc[int(r["rep"])][k].append(float(r[k]))
    return {rep: {k: mean(v) for k, v in m.items()} for rep, m in acc.items()
            if len(m["pdr"]) == len(s["evalSeeds"])}


def run_confirm():
    s = T.confirm_settings()
    path = os.path.join(T.RES, "plan_confirm.json")
    if not os.path.exists(path):
        sys.exit("Chua chay: python3 tune.py confirm")
    plan = json.load(open(path))
    ev = read_csv(os.path.join(T.RES, "eval.csv"))
    a = per_rep(ev, plan["initial"], s, "confirm")
    b = per_rep(ev, plan["final"], s, "confirm")
    reps = sorted(set(a) & set(b))
    if len(reps) < 2:
        sys.exit("Moi co %d cap lan huan luyen du ket qua, chua tong hop duoc." % len(reps))
    changed = {k: (plan["paramsInitial"].get(k), v) for k, v in plan["paramsFinal"].items()
               if plan["paramsInitial"].get(k) != v}
    md = ["# Bước xác nhận: cấu hình cuối so với cấu hình ban đầu\n",
          "Mỗi cấu hình huấn luyện %d lần độc lập (E = %s), seed huấn luyện và %d seed kiểm thử (%d–%d) đều mới, "
          "không dùng khi chọn tham số. Lần huấn luyện thứ r của hai cấu hình dùng cùng seed huấn luyện, nên so sánh "
          "theo cặp; đơn vị so sánh là một lần huấn luyện (PDR = trung bình trên các seed kiểm thử).\n"
          % (plan["reps"], plan["E"], len(plan["evalSeeds"]), plan["evalSeeds"][0], plan["evalSeeds"][-1]),
          "Tham số khác nhau: " + (", ".join("%s: %s → %s" % (k, x, y) for k, (x, y) in changed.items()) or "không có") + "\n",
          "| Chỉ số | Ban đầu (TB ± CI95) | Cấu hình cuối (TB ± CI95) | Chênh lệch TB (CI95) | p (Wilcoxon cặp) | Số lần cuối tốt hơn |",
          "|---|---|---|---|---|---|"]
    verdict = None
    for k, name, better in [("pdr", "PDR", 1), ("delayMeanMs", "Độ trễ TB (ms)", -1), ("nro", "NRO", -1),
                            ("avgHops", "Số chặng TB", -1)]:
        xa = [a[r][k] for r in reps]
        xb = [b[r][k] for r in reps]
        d = [y - x for x, y in zip(xa, xb)]
        p = wilcoxon(xb, xa)
        wins = sum(1 for v in d if v * better > 0)
        md.append("| %s | %.4f ± %.4f | %.4f ± %.4f | %+.4f (± %.4f) | %.3f | %d/%d |" % (
            name, mean(xa), ci95(xa), mean(xb), ci95(xb), mean(d), ci95(d), p, wins, len(reps)))
        if k == "pdr":
            if p < 0.05 and mean(d) > 0:
                verdict = "Cấu hình cuối cho PDR cao hơn cấu hình ban đầu có ý nghĩa thống kê (p = %.3f, %d/%d lần huấn luyện)." % (p, wins, len(reps))
            elif p < 0.05:
                verdict = "Cấu hình cuối cho PDR THẤP hơn cấu hình ban đầu có ý nghĩa thống kê (p = %.3f): nên giữ cấu hình ban đầu." % p
            else:
                verdict = ("Chưa đủ bằng chứng cấu hình cuối khác cấu hình ban đầu về PDR (p = %.3f, chênh %+.1f điểm %%); "
                           "kết luận nên viết là các tham số đã chọn cho hiệu năng tương đương cấu hình ban đầu." % (p, 100 * mean(d)))
    md += ["", "**Kết luận:** " + verdict, "",
           "Chi tiết từng lần huấn luyện (PDR): " + ", ".join("r%d: %.3f → %.3f" % (r, a[r]["pdr"], b[r]["pdr"]) for r in reps)]
    if len(reps) < plan["reps"]:
        md.append("\n(Mới có %d/%d cặp, kết quả chưa đầy đủ.)" % (len(reps), plan["reps"]))
    with open(os.path.join(T.RES, "summary_confirm.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))
    print("\nDa ghi results/summary_confirm.md")


# ------------------------------------------------------------------ hình (tùy chọn)
def _plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        os.makedirs(os.path.join(T.RES, "fig"), exist_ok=True)
        return plt
    except Exception:
        return None


def plot_group(group, plan, cache):
    plt = _plt()
    if not plt:
        print("(Khong co matplotlib nen khong ve hinh: pip install matplotlib)")
        return
    if group == "grid":
        for code in plan["codes"]:
            k1, k2 = code["keys"]
            v1 = sorted({l["level"][0] for l in code["levels"]})
            v2 = sorted({l["level"][1] for l in code["levels"]})
            grid = [[float("nan")] * len(v2) for _ in v1]
            for l in code["levels"]:
                sm = cache.get(l["cfgId"])
                if sm and sm["nSeed"]:
                    grid[v1.index(l["level"][0])][v2.index(l["level"][1])] = sm["pdrMean"]
            fig, ax = plt.subplots(figsize=(5, 4))
            im = ax.imshow(grid, cmap="viridis", origin="lower")
            ax.set_xticks(range(len(v2)), [str(x) for x in v2])
            ax.set_yticks(range(len(v1)), [str(x) for x in v1])
            ax.set_xlabel(k2)
            ax.set_ylabel(k1)
            for i in range(len(v1)):
                for j in range(len(v2)):
                    if not math.isnan(grid[i][j]):
                        ax.text(j, i, "%.3f" % grid[i][j], ha="center", va="center", color="w", fontsize=8)
            fig.colorbar(im, label="PDR")
            ax.set_title("PDR: %s x %s" % (k1, k2))
            fig.tight_layout()
            fig.savefig(os.path.join(T.RES, "fig", "grid_%s.png" % code["code"]), dpi=150)
            plt.close(fig)
        return
    codes = plan["codes"]
    cols = 3
    rws = int(math.ceil(len(codes) / cols))
    fig, axes = plt.subplots(rws, cols, figsize=(4 * cols, 3.2 * rws), squeeze=False)
    for ax, code in zip(sum(axes.tolist(), []), codes):
        xs, ys, es = [], [], []
        for l in code["levels"]:
            sm = cache.get(l["cfgId"])
            if not sm or not sm["nSeed"]:
                continue
            xs.append("/".join(str(v) for v in l["level"]))
            ys.append(sm["pdrMean"])
            es.append(0 if math.isnan(sm["pdrCI"]) else sm["pdrCI"])
        ax.errorbar(range(len(xs)), ys, yerr=es, fmt="o-", capsize=4)
        ax.set_xticks(range(len(xs)), xs)
        ax.set_title("%s (%s)" % (code["code"], ", ".join(code["keys"])))
        ax.set_ylabel("PDR")
        ax.grid(alpha=0.3)
    for ax in sum(axes.tolist(), [])[len(codes):]:
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(T.RES, "fig", "group_%s.png" % group), dpi=150)
    plt.close(fig)
    print("Da ve results/fig/group_%s.png" % group)


def plot_curve(curves):
    plt = _plt()
    if not plt:
        return
    fig, ax = plt.subplots(figsize=(6, 3.5))
    color = {"Q0 theo η": "tab:blue", "Q0 = 0": "tab:orange"}   # màu cố định cho mỗi cách khởi tạo
    for lab, ee, cc in sorted(curves, key=lambda c: c[0] != "Q0 theo η"):
        ax.plot(ee, cc, "o-", ms=3, label=lab, color=color.get(lab))
    ax.set_xlabel("Episode huấn luyện (0 = chưa học)")
    ax.set_ylabel("PDR kiểm thử")
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(T.RES, "fig", "phase0_curve.png"), dpi=150)
    plt.close(fig)
    print("Da ve results/fig/phase0_curve.png")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    what = sys.argv[1]
    apply = "--apply" in sys.argv
    if what == "phase0":
        run_phase0()
    elif what == "robust":
        run_robust()
    elif what == "confirm":
        run_confirm()
    elif what in GROUPS:
        run_group(what, apply)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
