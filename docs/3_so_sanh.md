# Nhánh 3 – So sánh với AODV, OLSR

Chạy giao thức đề xuất (các bảng Q cuối của nhánh 2, cố định: không học tiếp, ε = 0) cùng AODV và OLSR ở 7 kịch bản, mỗi kịch bản 10 seed kiểm thử.

Mọi lệnh chạy trong thư mục `~/fanet-qrl/experiments/comparison`, trong `tmux`.

## Kịch bản

| Trục | Các kịch bản (số UAV, tốc độ) |
|---|---|
| Đổi số UAV, tốc độ 20 m/s | (20, 20), (30, 20), (40, 20), (50, 20) |
| Đổi tốc độ, 30 UAV | (30, 10), (30, 20), (30, 30), (30, 40) |

Khu vực, mô hình bay, Wi-Fi, tầm phủ, lưu lượng, thời gian mô phỏng 300 s và seed 101–110 giống nhau ở mọi giao thức. Cùng một seed thì cả ba giao thức gặp cùng quỹ đạo bay và cùng các cặp nguồn–đích, vì mọi giao thức chạy trên cùng một chương trình (`--protocol=QROUTING|AODV|OLSR`) và các bộ sinh ngẫu nhiên của kịch bản dùng stream cố định.

GPSR không có sẵn trong NS-3 3.36.1 nên chưa có trong phần so sánh.

## Các bước

| Bước | Lệnh | Thời gian ước tính |
|---|---|---|
| Chạy so sánh | `python3 compare.py run` | 1–2 giờ |
| Xem tiến độ | `python3 compare.py status` | |
| Tổng hợp | `python3 analyze.py` | 1 phút |
| Chỉ chạy lại một giao thức | `python3 compare.py run --protocols AODV` | |

Số lượt chạy: giao thức đề xuất 3 bảng Q × 7 kịch bản × 10 seed = 210 lượt; AODV và OLSR mỗi giao thức 7 × 10 = 70 lượt.

## Cách tính chỉ số (như nhau cho mọi giao thức)

- **PDR** = số gói đến đích (mỗi gói đếm một lần) / số gói mà ứng dụng tại nguồn tạo ra, tính từ giây thứ 20.
- **Độ trễ:** trung bình thời gian từ lúc tạo gói đến lúc gói đến đích, chỉ tính gói đến được.
- **NRO** = số gói điều khiển / số gói đến đích.
  - Giao thức đề xuất: HELLO + ACK.
  - AODV: mọi gói định tuyến cổng 654 (RREQ, RREP, RERR, HELLO).
  - OLSR: mọi gói cổng 698 (HELLO, TC…).
- **Số chặng:** trung bình số chặng của các gói đến đích.

Với giao thức đề xuất, mỗi seed lấy trung bình của các bảng Q cuối, rồi so theo cặp seed với từng giao thức đối chứng bằng kiểm định Wilcoxon.

## Kết quả

| File | Nội dung |
|---|---|
| `results/summary_compare.md` | Bảng theo từng kịch bản: PDR, độ trễ, NRO (TB ± CI 95%) của 3 giao thức và p-value Wilcoxon (dùng cho mục 4.2 của báo cáo) |
| `results/summary_compare.csv` | Cùng số liệu, dạng bảng để vẽ lại |
| `results/fig/compare_pdr_nodes.png`, `compare_pdr_speed.png`, `compare_delayMeanMs_*.png`, `compare_nro_*.png` | 6 hình: 3 chỉ số × 2 trục, có thanh sai số 95% |
| `results/eval.csv` | Dữ liệu thô, mỗi lượt một dòng |
