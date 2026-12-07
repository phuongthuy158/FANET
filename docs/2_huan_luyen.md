# Nhánh 2 – Huấn luyện chính

Huấn luyện lại từ đầu các bảng Q cuối cùng với bộ tham số đã chốt ở nhánh 1. Seed huấn luyện là seed mới (4xxx, 5xxx, 6xxx), khác với seed đã dùng khi chọn tham số. Nhờ vậy kết quả so sánh ở nhánh 3 không dính vào quá trình chọn tham số.

Mọi lệnh chạy trong thư mục `~/fanet-qrl/experiments/training`, trong `tmux`.

## Điều kiện trước khi chạy

Đã họp chốt tham số và đã chạy `python3 tune.py export` ở nhánh 1. Lệnh đó tạo file `experiments/tuning/selected_params.json` (bộ tham số, E, thời gian mỗi episode).

## Các bước

| Bước | Lệnh | Thời gian ước tính |
|---|---|---|
| Huấn luyện 3 bảng Q | `python3 train.py run` | 15–30 phút (3 lần chạy song song) |
| Kiểm tra hội tụ và bảng Q | `python3 analyze.py` | 1 phút |
| Nếu chưa hội tụ: huấn luyện lại với E lớn hơn | `python3 train.py run --episodes 200` | |
| Muốn 5 bảng Q thay vì 3 | `python3 train.py run --reps 5` | |

Trong lúc huấn luyện, cứ 10 episode chương trình đánh giá bảng Q một lần trên 5 seed kiểm thử (101–105) để vẽ đường cong học. Hết E episode, mỗi bảng Q được đánh giá trên đủ 10 seed (101–110) ở kịch bản cơ sở.

## `analyze.py` kiểm tra gì

- **Đường cong học:** PDR kiểm thử theo episode của từng lần huấn luyện và trung bình. Nếu 3 lần đánh giá cuối thay đổi dưới 1 điểm % thì báo **đã hội tụ**, ngược lại gợi ý tăng E.
- **Bảng Q cuối:** PDR (± khoảng tin cậy 95%), độ trễ, NRO, số lần đứt liên kết, số chặng của từng bảng.
- **Kiểm tra hợp lý:** mỗi bảng đủ 126 ô; ô liên kết sắp đứt (ℓ = 0) có giá trị trung bình thấp hơn ô liên kết bền (ℓ = 2).

## Kết quả

| File | Nội dung |
|---|---|
| `qtables/final_r1.csv`, `final_r2.csv`, `final_r3.csv` | Các bảng Q cuối, dùng ở nhánh 3 |
| `final_tables.json` | Danh sách bảng Q cuối kèm bộ tham số; nhánh 3 đọc file này |
| `results/summary_training.md` | Bảng đường cong học, kết luận hội tụ, kết quả từng bảng Q (dùng cho mục 4.1 của báo cáo) |
| `results/fig/learning_curve.png` | Hình đường cong học (cần matplotlib) |
| `results/train.csv`, `results/eval.csv` | Dữ liệu thô |
