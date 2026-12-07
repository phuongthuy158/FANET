# Huấn luyện chính (E = 60, 3 bảng Q)

## Đường cong học: PDR kiểm thử (5 seed) theo episode

| Episode | Lần 1 | Lần 2 | Lần 3 | Trung bình |
|---|---|---|---|---|
| 0 | 0.5035 | 0.5035 | 0.5035 | 0.5035 |
| 10 | 0.6845 | 0.7190 | 0.7254 | 0.7096 |
| 20 | 0.7092 | 0.6818 | 0.7280 | 0.7063 |
| 30 | 0.7264 | 0.7153 | 0.7012 | 0.7143 |
| 40 | 0.7084 | 0.6802 | 0.6758 | 0.6881 |
| 50 | 0.7043 | 0.7164 | 0.6899 | 0.7035 |
| 60 | 0.7048 | 0.7303 | 0.7126 | 0.7159 |

Thay đổi PDR trung bình giữa 4 lần đánh giá cuối: 2.62, 1.54, 1.24 điểm %. **Chưa hội tụ: nên huấn luyện lại với E lớn hơn (python3 train.py run --episodes 110)**

## Bảng Q cuối trên 10 seed kiểm thử (30 UAV, 20 m/s)

| Bảng Q | PDR (TB ± CI 95%) | Độ trễ TB (ms) | NRO | Đứt LK / gói nhận | Số chặng |
|---|---|---|---|---|---|
| final_r1 | 0.6991 ± 0.0218 | 20.30 | 7.836 | 0.1391 | 3.76 |
| final_r2 | 0.7257 ± 0.0228 | 19.16 | 7.264 | 0.1387 | 3.64 |
| final_r3 | 0.7071 ± 0.0226 | 19.42 | 7.576 | 0.1307 | 3.68 |

## Kiểm tra bảng Q

- qtables/final_r1.csv: 126 ô; Q trung bình theo ℓ: sắp đứt -0.76, trung bình 0.04, bền 0.36 → hợp lý
- qtables/final_r2.csv: 126 ô; Q trung bình theo ℓ: sắp đứt -0.41, trung bình 0.32, bền 0.63 → hợp lý
- qtables/final_r3.csv: 126 ô; Q trung bình theo ℓ: sắp đứt -0.56, trung bình 0.21, bền 0.28 → hợp lý
