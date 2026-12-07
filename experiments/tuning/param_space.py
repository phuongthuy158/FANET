"""param_space.py — Các tham số cần chọn và các mức thử (sheet "Tham số GĐ1").

Mỗi mục: (mã, các tham số đổi cùng nhau, các mức thử). Mức trùng giá trị đang dùng trong
cấu hình cơ sở là mức mặc định. Muốn thêm/bớt mức thử thì sửa ở đây.
"""
import itertools

# Các mức khớp mục 3.2 của báo cáo (bản 23/11).

GROUPS = {
    # Nhóm A – ngưỡng rời rạc hóa
    "A": [
        ("A1", ["letLow", "letHigh"], [(2, 6), (3, 8), (4, 10)]),
        ("A2", ["letMax"], [10, 15, 20]),
        ("A3", ["congThr"], [0.3, 0.5, 0.7]),
    ],
    # Nhóm B – hàm phần thưởng
    "B": [
        ("B1", ["rGoal"], [5, 10, 20]),
        ("B2", ["w1"], [0.5, 1, 1.5, 2]),
        ("B3", ["w2"], [0.5, 1, 1.5, 2]),
        ("B4", ["w3"], [0.5, 1, 1.5, 2]),
        ("B5", ["cHop"], [0, 0.1, 0.3, 0.5]),
    ],
    # Nhóm C – tham số học
    "C": [
        ("C1", ["alpha"], [0.1, 0.3, 0.5, 0.7, 0.9]),
        ("C2", ["gamma"], [0.5, 0.6, 0.7, 0.8, 0.9]),
        # Q0 = 0 cố định (không chọn ở đây); so sánh với khởi tạo theo η làm riêng ở phase0
        ("C3", ["eps0"], [0.1, 0.3, 0.5]),
        ("C4", ["alphaMode"], ["fixed", "visit"]),
        # hệ số giảm δ của ε: 1 = không giảm (kiểm tra việc giảm ε có giúp ích không)
        ("C5", ["epsDecay"], [0.95, 0.98, 1.0]),
    ],
    # Kiểm tra tương tác giữa các cặp tham số
    "grid": [
        ("G1", ["alpha", "gamma"], list(itertools.product([0.1, 0.3, 0.5, 0.7, 0.9], [0.5, 0.6, 0.7, 0.8, 0.9]))),
        ("G2", ["w2", "w3"], list(itertools.product([0.5, 1, 1.5, 2], [0.5, 1, 1.5, 2]))),
    ],
    # Vòng 2 trên cấu hình sau grid: kiểm lại nhóm A (ngưỡng rời rạc hóa tương tác với
    # phần thưởng; lần chạy trước các lựa chọn A kết hợp làm PDR giảm)
    "D": [
        ("D1", ["letLow", "letHigh"], [(2, 6), (3, 8), (4, 10)]),
        ("D2", ["letMax"], [10, 15, 20]),
        ("D3", ["congThr"], [0.3, 0.5, 0.7]),
    ],
}

# Kịch bản biên cho kiểm tra độ bền: (số UAV, tốc độ m/s)
ROBUST_SCENARIOS = [(20, 10), (20, 40), (50, 10), (50, 40)]
