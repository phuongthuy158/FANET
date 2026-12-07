"""config.py — Thiết lập dùng chung cho cả ba nhánh (chọn tham số, huấn luyện chính, so sánh).

Thiết lập lưu ở experiments/settings.json (tạo ra lần chạy đầu, sửa bằng lệnh `set` của tune.py).
Cấu hình cơ sở ban đầu là các giá trị trong báo cáo.
"""
import hashlib
import json
import os

COMMON = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(COMMON)                     # thư mục experiments/
SETTINGS_FILE = os.path.join(EXP, "settings.json")

DEFAULT_SETTINGS = {
    "ns3": "~/fanet/ns-3.36.1",
    "workers": max(1, (os.cpu_count() or 2) - 2),
    "E": 150,                 # số episode mỗi lượt huấn luyện (chốt sau phase0)
    "trainTime": 100,         # thời gian mô phỏng 1 episode huấn luyện (s)
    "evalTime": 300,          # thời gian mô phỏng 1 lượt đánh giá (s)
    "reps": 3,                # số lần huấn luyện độc lập mỗi cấu hình
    "evalSeeds": list(range(101, 111)),
    "phase0Episodes": 150,
    "phase0EvalEvery": 10,
    "phase0Seeds": list(range(101, 106)),
    # nhánh 3 dùng seed kiểm thử riêng, chưa dùng khi chọn tham số (101–110) hay xác nhận (201–210)
    "compareSeeds": list(range(301, 311)),
    "epsMin": 0.02,
    "epsDecay": 0.98,
    "nNodes": 30,
    "speed": 20,
}

# Tên = tham số dòng lệnh của fanet-qrouting. eps0, epsDecay do Python dùng để tính lịch giảm ε.
# Nguồn giá trị ban đầu:
#   alpha = 0.5, gamma = 0.8: PARRoT (Sliwa et al., IEEE VTC2021-Spring), bảng tham số
#   rGoal = R_fail = 10: Evo-QGeo (Drones, 2026), phần thưởng +10 / -10
#   w1 = w2 = w3 = 1: các số hạng của phần thưởng đã chuẩn hóa về [0, 1] (hoặc {-1, 0, 1}),
#     trọng số bằng nhau = chưa ưu tiên mục tiêu nào; giá trị cuối do thực nghiệm chọn.
#   qInit = zero: bảng Q bắt đầu bằng 0 (Q-learning chuẩn, Watkins & Dayan 1992); khởi tạo theo η
#     chỉ dùng để so sánh ở phase0 (tune.py base qInit=eta). initPen chỉ có tác dụng khi qInit = eta.
#   các giá trị còn lại: lựa chọn thiết kế, xác định lại bằng thí nghiệm độ nhạy
DEFAULT_BASELINE = {
    "letLow": 3, "letHigh": 8, "letMax": 15, "congThr": 0.5,
    "rGoal": 10, "w1": 1, "w2": 1, "w3": 1, "cHop": 0.1,
    "alpha": 0.5, "gamma": 0.8, "initPen": 0.5, "qInit": "zero", "alphaMode": "fixed",
    "eps0": 0.3, "epsDecay": 0.98,   # ε_k = max(ε_min, ε0·δ^k), δ = epsDecay; ε_min ở settings
}

TRAIN_COLS = ["tag", "cfgId", "rep", "episode", "seed", "epsilon", "nNodes", "speed", "simTime"]
EVAL_COLS = ["tag", "cfgId", "rep", "episode", "seed", "nNodes", "speed", "simTime"]
METRIC_COLS = ["generated", "received", "pdr", "delayMeanMs", "delayP95Ms", "ctrlPkts", "nro",
               "ackTimeouts", "breakRate", "avgHops", "dropTtl", "dropHold", "dropRetry",
               "dropDup", "qUpdates", "lateAcks"]


def load_json(path, default):
    if os.path.exists(path):
        with open(path) as f:
            data = json.load(f)
        merged = dict(default)
        merged.update(data)
        return merged
    return dict(default)


def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def compare_settings():
    """Thiết lập cho nhánh 3: thay seed kiểm thử bằng bộ seed riêng."""
    s = settings()
    return dict(s, evalSeeds=s.get("compareSeeds") or list(range(301, 311)))


def settings():
    if not os.path.exists(SETTINGS_FILE):
        save_json(SETTINGS_FILE, DEFAULT_SETTINGS)
    return load_json(SETTINGS_FILE, DEFAULT_SETTINGS)


def set_values(pairs):
    """pairs: ["E=120", "workers=6", ...] -> cập nhật settings.json."""
    s = settings()
    for kv in pairs:
        k, v = kv.split("=", 1)
        if k not in DEFAULT_SETTINGS:
            raise SystemExit("Khong co thiet lap %s. Cac thiet lap: %s" % (k, ", ".join(DEFAULT_SETTINGS)))
        s[k] = json.loads(v) if v[:1] in "[0123456789-" else v
    save_json(SETTINGS_FILE, s)
    return {kv.split("=")[0]: s[kv.split("=")[0]] for kv in pairs}


def cfg_id(params, s):
    """Mã 8 ký tự của một cấu hình: cùng tham số, cùng E và cùng thời gian episode thì cùng mã."""
    key = json.dumps({"p": params, "E": s["E"], "trainTime": s["trainTime"]}, sort_keys=True)
    return hashlib.sha1(key.encode()).hexdigest()[:8]
