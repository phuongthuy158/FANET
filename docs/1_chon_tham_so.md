# Nhánh 1 – Chọn tham số (chạy trên một máy)

Bộ này gồm (cấu trúc thư mục xem README.md):

- `ns3/fanet-qrouting/`: chương trình NS-3 cài đặt giao thức trong Chương II của báo cáo, với tác nhân Q-Learning viết thẳng trong C++. Mọi tham số của nhóm A, B, C đều đặt được qua dòng lệnh.
- `experiments/tuning/tune.py`: chạy huấn luyện và đánh giá song song. Bị ngắt thì chạy lại đúng lệnh cũ, phần đã xong được bỏ qua.
- `experiments/tuning/analyze.py`: tổng hợp kết quả, tính khoảng tin cậy 95% và kiểm định Wilcoxon, chọn giá trị theo quy tắc trong kế hoạch.

Mọi lệnh dưới đây gõ trong cửa sổ **Ubuntu**.

## 1. Cài (khoảng 10 phút)

Chép cả thư mục `fanet-qrl` vào thư mục nhà của Ubuntu (`~/fanet-qrl`), hoặc `git clone` từ GitHub về đó. Sau đó:

```bash
cd ~/fanet-qrl
bash scripts/install.sh
cd experiments/tuning
python3 tune.py check
```

**Đạt khi** lệnh `check` in ra `Chay lai cung seed: GIONG HET`. Mọi lệnh `tune.py`, `analyze.py` bên dưới đều chạy trong thư mục `~/fanet-qrl/experiments/tuning`.

Nếu muốn có hình vẽ (không bắt buộc): `sudo apt install -y python3-matplotlib`.

Laptop chạy quá nhiều tiến trình sẽ nóng và chậm lại, nên đặt 6 tiến trình song song:

```bash
python3 tune.py set workers=6
```

## 2. Trước khi chạy dài

- Cắm sạc. Vào Settings → System → Power: chọn *Best performance*, và đặt *Sleep* thành *Never*.
- Luôn chạy trong `tmux`: `tmux new -s exp`. Thoát mà không dừng: `Ctrl+B` rồi `D`. Quay lại: `tmux attach -t exp`.
- Mỗi tối chép thư mục `~/fanet-qrl/experiments/tuning/results` và `~/fanet-qrl/experiments/tuning/qtables` lên Drive để phòng hỏng máy.

## 3. Các bước

| Bước | Lệnh | Thời gian ước tính |
|---|---|---|
| 0. Chạy thử cấu hình cơ sở | `python3 tune.py phase0` | 30–60 phút |
| Chốt E | `python3 analyze.py phase0`, rồi `python3 tune.py set E=<số gợi ý>` | 1 phút |
| Nhóm A rồi B (qua đêm) | `python3 tune.py chain A B` | 3–5 giờ |
| Duyệt A, B | Mở `results/summary_A.md`, `summary_B.md`, `decisions.md` | |
| Nhóm C | `python3 tune.py chain C` | 2–3 giờ |
| Hai lưới | `python3 tune.py grid`, rồi `python3 analyze.py grid --apply` | 2–3 giờ |
| Độ bền | `python3 tune.py robust`, rồi `python3 analyze.py robust` | 15–30 phút |
| Xác nhận | `python3 tune.py confirm`, rồi `python3 analyze.py confirm`: cấu hình cuối so với ban đầu, mỗi bên 10 lần huấn luyện, seed huấn luyện và seed kiểm thử mới; so sánh theo từng lần huấn luyện | 45–60 phút |
| Xuất bộ tham số cho nhánh 2 (sau khi họp chốt) | `python3 tune.py export` → `selected_params.json` | |
| Xem tiến độ bất cứ lúc nào | `python3 tune.py status` (mở cửa sổ tmux thứ hai: `Ctrl+B` rồi `C`) | |

Sửa danh sách tham số hoặc mức thử: file `param_space.py`. Thiết lập chung (E, số seed, số tiến trình…) nằm trong `experiments/settings.json`, sửa bằng `python3 tune.py set ...`.

`chain` chạy từng nhóm theo thứ tự. Sau mỗi nhóm, nó tự áp quy tắc chọn rồi ghi giá trị thắng vào `baseline.json`, nhóm sau dùng cấu hình cơ sở mới đó. Muốn chạy từng nhóm và tự duyệt thì dùng `python3 tune.py group A`, xem kết quả bằng `python3 analyze.py A`, đồng ý thì `python3 analyze.py A --apply`.

Nếu cả nhóm duyệt và muốn giữ hoặc đổi một giá trị khác với script đã chọn, sửa trực tiếp `baseline.json` trước khi chạy nhóm tiếp theo.

## 4. Kết quả nằm ở đâu

| File | Nội dung |
|---|---|
| `results/summary_<nhóm>.md` | Bảng kết quả mỗi nhóm: PDR (TB ± CI 95%), p so với mặc định, độ trễ, NRO, số lần đứt liên kết, số chặng, episode hội tụ, mức được chọn |
| `results/decisions.md` | Giá trị chọn ở từng nhóm và lý do |
| `results/eval.csv`, `results/train.csv` | Dữ liệu thô của mọi lượt chạy (một dòng một lượt) |
| `results/fig/` | Hình (nếu đã cài matplotlib) |
| `baseline.json` | Bộ tham số hiện tại, sau nhóm cuối là bộ tham số được chọn |
| `selected_params.json` | Bộ tham số đã chốt (sau `export`), là đầu vào của nhánh 2 – huấn luyện chính |
| `qtables/` | Các bảng Q đã học (126 dòng: `eta,dh,l,c,q,n`) |

## 5. Gặp lỗi

| Gặp | Cách xử lý |
|---|---|
| `Khong tim thay chuong trinh fanet-qrouting` | Chạy lại `bash scripts/install.sh` |
| Dòng `LOI ...` khi đang chạy | Các lượt khác vẫn chạy tiếp. Xong thì chạy lại đúng lệnh cũ, chỉ lượt lỗi được chạy lại. Lỗi lặp lại thì gửi dòng lỗi cho nhóm |
| Mất điện, đóng máy, lỡ tắt cửa sổ | Mở lại Ubuntu, `cd ~/fanet-qrl/experiments/tuning` rồi chạy lại đúng lệnh cũ |
| Máy chậm hẳn | Giảm số tiến trình: `python3 tune.py set workers=4` |

## 6. Ghi chú kỹ thuật (để viết báo cáo)

- Giao thức chạy ở tầng ứng dụng trên Wi-Fi ad hoc: mỗi chặng là một gói UDP gửi thẳng cho láng giềng, nên NS-3 không chạy giao thức định tuyến IP nào khác. Gói HELLO và ACK được đếm vào NRO.
- Bảng ARP được điền sẵn cho mọi nút, tương đương giả định mỗi nút biết địa chỉ MAC của láng giềng qua HELLO. Nếu không điền, việc phân giải ARP làm rơi gói và gây hết T_ack giả.
- Một bảng Q dùng chung cho mọi nút, cập nhật mỗi khi nhận ACK hoặc hết T_ack (học tập trung, thực thi phân tán).
- Mỗi episode huấn luyện là 100 s mô phỏng với một seed mới (lần huấn luyện r dùng seed r·1000 + episode). Mỗi lượt đánh giá là 300 s mô phỏng với ε = 0 và bảng Q cố định, trên seed 101–110.
- ε giảm theo episode: ε = max(0,02; ε₀·0,98^episode).
- PDR = số gói đến đích / số gói ứng dụng tạo ra. Thống kê tính từ giây thứ 20, lúc các luồng bắt đầu phát.

## Ghi chú: khởi tạo bảng Q và bước 0

Giao thức dùng Q0 = 0 ở mọi ô (`qInit = zero`), không chọn lại trong nhóm C. `python3 tune.py phase0` chạy cùng lúc hai cấu hình, mỗi cấu hình 3 lần huấn luyện:

- cấu hình ban đầu với Q0 = 0 (lần chính, dùng để chốt E);
- cùng cấu hình nhưng khởi tạo Q theo η (đối chứng).

Cả hai luôn dùng cấu hình **ban đầu** (`baseline_initial.json`), nên chạy lại sau các nhóm A, B, C cũng không bị lệch; phần đã chạy được bỏ qua, phần bị ngắt được bù. Mỗi lần có đánh giá trước khi học (episode 0). `python3 analyze.py phase0` chốt E theo lần chính và vẽ cả hai đường (Q0 = 0 màu cam, η màu xanh) vào `results/fig/phase0_curve.png`.
