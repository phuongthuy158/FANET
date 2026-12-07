# FANET Q-Routing

Định tuyến cho mạng FANET dựa trên Q-Learning, mô phỏng bằng NS-3 3.36.1. Mã nguồn cho đề tài "Tối ưu giao thức định tuyến trong mạng FANET dựa trên học tăng cường".

Thí nghiệm chia làm ba nhánh chạy nối tiếp. Đầu ra của nhánh trước là đầu vào của nhánh sau:

```
Nhánh 1: CHỌN THAM SỐ      experiments/tuning/      →  selected_params.json
Nhánh 2: HUẤN LUYỆN CHÍNH  experiments/training/    →  final_tables.json + qtables/final_r*.csv
Nhánh 3: SO SÁNH           experiments/comparison/  →  bảng và đồ thị so với AODV, OLSR, OLSR_FAST
```

## Cấu trúc thư mục

Dự án gồm bốn phần: **chương trình mô phỏng** (C++, chạy trong NS-3), **thí nghiệm** (Python, gọi chương trình mô phỏng hàng nghìn lần), **công cụ** (cài đặt, minh họa) và **tài liệu**.

```
fanet-qrl/
├── README.md
├── .gitignore
│
├── ns3/fanet-qrouting/             ① CHƯƠNG TRÌNH MÔ PHỎNG (C++) — cả ba nhánh cùng dùng
│   ├── fanet-qrouting.cc           hàm main: chọn --protocol=QROUTING | AODV | OLSR | OLSR_FAST
│   ├── params.h/.cc                mọi tham số (kịch bản, giao thức, học), đặt được qua dòng lệnh
│   │
│   │   — phần dùng chung cho mọi giao thức (để so sánh công bằng) —
│   ├── scenario.h/.cc              vùng bay 1×1 km, Gauss-Markov 3D, Wi-Fi 802.11g ad hoc, ARP điền sẵn
│   ├── traffic.h/.cc               10 luồng UDP CBR 512 byte; cùng --seed thì cùng cặp nguồn–đích
│   ├── stats.h/.cc                 bộ đếm và dòng kết quả CSV: PDR, độ trễ, NRO, số chặng…
│   │
│   │   — giao thức đề xuất (Q-routing), theo 5 mô-đun của kiến trúc —
│   ├── messages.h/.cc              định dạng gói HELLO, DATA, ACK
│   ├── neighbor-table.h/.cc        ① phát hiện láng giềng (từ HELLO, xóa sau 3·T_H)
│   ├── state-estimator.h/.cc       ② ước lượng trạng thái: LET, η, Δh, ℓ, c
│   ├── qrouting-app.h/.cc          ③ chọn chặng kế tiếp, ④ chuyển tiếp/bộ đệm chờ, ⑤ cập nhật Q khi có ACK
│   ├── reward.h/.cc                hàm phần thưởng R_normal, R_goal, R_fail
│   ├── q-table.h/.cc               bảng Q 126 ô dùng chung: khởi tạo, đọc/ghi CSV, luật cập nhật
│   │
│   │   — giao thức đối chứng —
│   └── baseline-routing.h/.cc      AODV, OLSR, OLSR_FAST (có sẵn trong NS-3), cùng cách đếm
│
├── experiments/                    ② THÍ NGHIỆM (Python)
│   ├── common/                     dùng chung cho cả ba nhánh
│   │   ├── config.py               thiết lập chung (E, seed huấn luyện/kiểm thử), cấu hình cơ sở
│   │   ├── engine.py               chạy song song các lượt huấn luyện/đánh giá, chạy tiếp khi bị ngắt
│   │   ├── simio.py                gọi chương trình NS-3, đọc/ghi CSV
│   │   └── stats.py                trung bình, CI 95%, kiểm định Wilcoxon
│   ├── tuning/                     NHÁNH 1 – chọn tham số
│   │   ├── param_space.py          các tham số và mức thử (nhóm A, B, C, D, lưới)
│   │   ├── tune.py                 check, phase0, group, chain, grid, robust, confirm, export
│   │   └── analyze.py              bảng kết quả, quy tắc chọn, đồ thị
│   ├── training/                   NHÁNH 2 – huấn luyện chính
│   │   ├── train.py                huấn luyện các bảng Q cuối với bộ tham số đã chốt, seed mới
│   │   └── analyze.py              đường cong học, kiểm tra hội tụ, chất lượng từng bảng Q
│   └── comparison/                 NHÁNH 3 – so sánh
│       ├── compare.py              mọi giao thức × 7 kịch bản × 10 seed (301–310)
│       └── analyze.py              bảng kết quả, kiểm định Wilcoxon, 6 đồ thị
│
├── scripts/                        ③ CÔNG CỤ
│   ├── install.sh                  chép mã vào NS-3 và biên dịch (chạy lại mỗi khi sửa C++)
│   ├── install_netanim.sh          cài giao diện NetAnim (một lần)
│   ├── anim.sh                     chạy ngắn một giao thức → anim/<P>.xml, đường đi, quyết định
│   ├── ve_duong_di.py              vẽ đường đi của gói lên bản đồ UAV
│   ├── ve_quyet_dinh.py            vẽ từng bước chọn chặng kế tiếp của Q-routing (ứng viên, trạng thái, Q)
│   ├── so_sanh_lua_chon.py         so sánh chặng được chọn giữa các giao thức (khoảng cách, tiến gần đích, LET)
│   └── lam_video.py                video MP4/GIF gói dữ liệu đi qua các UAV
│
└── docs/                           ④ TÀI LIỆU — hướng dẫn chi tiết từng nhánh
    ├── 1_chon_tham_so.md
    ├── 2_huan_luyen.md
    └── 3_so_sanh.md
```

### File và thư mục sinh ra khi chạy

Không đưa lên git (xem `.gitignore`); mỗi máy tự sinh ra, cần sao lưu riêng.

| Vị trí | Sinh ra bởi | Nội dung |
|---|---|---|
| `experiments/settings.json` | lần chạy đầu, `tune.py set` | thiết lập chung (E, số seed…) |
| `experiments/tuning/baseline.json` | `tune.py`, `analyze.py --apply` | bộ tham số hiện tại, cập nhật sau mỗi nhóm |
| `experiments/tuning/selected_params.json` | `tune.py export` | **bộ tham số đã chốt** → đầu vào nhánh 2 |
| `experiments/training/final_tables.json` | `train.py run` | danh sách bảng Q cuối → đầu vào nhánh 3 |
| `experiments/*/qtables/` | huấn luyện | các bảng Q (CSV 126 dòng) |
| `experiments/*/results/` | chạy và `analyze.py` | `train.csv`, `eval.csv`, `summary_*.md`, `decisions.md` |
| `experiments/*/results/fig/` | `analyze.py` | đồ thị PNG cho báo cáo |
| `anim/` | `anim.sh` và các script vẽ | file NetAnim, đường đi, quyết định, hình, video |

### Luồng dữ liệu

```
param_space.py ─┐
config.py ──────┴─► tune.py ─► (NS-3) ─► results/ ─► analyze.py ─► baseline.json ─► … ─► selected_params.json
                                                                                              │
selected_params.json ─► train.py ─► (NS-3, --learn=1) ─► qtables/final_r*.csv + final_tables.json
                                                                                              │
final_tables.json ─► compare.py ─► (NS-3, --learn=0, bảng Q cố định; AODV, OLSR, OLSR_FAST) ─► analyze.py ─► bảng + 6 đồ thị
```

Chương trình NS-3 không biết gì về ba nhánh: mỗi lần gọi là **một episode huấn luyện** (`--learn=1 --epsilon=… --qIn/--qOut`) hoặc **một lượt đánh giá** (`--learn=0 --epsilon=0 --qIn=bang.csv`), in hai dòng CSV kết quả ở cuối. Toàn bộ việc lặp episode, chọn seed, chạy song song và thống kê do phần Python đảm nhận.

## Thứ tự chạy

```
cd experiments/tuning      python3 tune.py check → phase0 → chain A B → chain C → grid → group D → robust → confirm → export
cd experiments/training    python3 train.py run → python3 analyze.py
cd experiments/comparison  python3 compare.py run → python3 analyze.py
```

Seed tách riêng cho từng giai đoạn để kết quả so sánh không dính vào quá trình chọn tham số: kiểm thử khi chọn tham số 101–110, xác nhận 201–210, so sánh 301–310.

## Cài và chạy nhánh 1

Cần môi trường NS-3 3.36.1 đã cài theo tài liệu hướng dẫn cài đặt của nhóm (thư mục `~/fanet/ns-3.36.1`).

```bash
cd ~/fanet-qrl
bash scripts/install.sh
cd experiments/tuning
python3 tune.py check
python3 tune.py phase0
```

Chi tiết từng nhánh: [docs/1_chon_tham_so.md](docs/1_chon_tham_so.md), [docs/2_huan_luyen.md](docs/2_huan_luyen.md), [docs/3_so_sanh.md](docs/3_so_sanh.md).

## Xem UAV bay (NetAnim)

Chỉ để xem và chụp hình cho báo cáo, không ảnh hưởng kết quả (đã kiểm tra: có hay không có `--anim`, PDR giống hệt).

```bash
bash scripts/install_netanim.sh          # một lần: cài Qt5 và biên dịch NetAnim
bash scripts/anim.sh                     # Q-routing 60 s → anim/QROUTING.xml
bash scripts/anim.sh QROUTING 60 <bảng Q đã học>.csv
bash scripts/anim.sh AODV                # → anim/AODV.xml (tương tự OLSR, OLSR_FAST)
~/fanet/ns-allinone-3.36.1/netanim-3.108/NetAnim &   # File > Open > chọn file .xml

python3 scripts/ve_duong_di.py --so-sanh             # cùng một gói qua các giao thức
python3 scripts/ve_quyet_dinh.py --luong 4           # từng bước chọn chặng kế tiếp
python3 scripts/so_sanh_lua_chon.py --tat-ca-luong   # mỗi luồng một hình so sánh
python3 scripts/lam_video.py                         # video giây 20–40
```

UAV màu xanh dương, nút nguồn xanh lá, nút đích đỏ. NetAnim chỉ vẽ mặt phẳng (x, y); độ cao z vẫn được mô phỏng nhưng không hiện.

## Tham số ban đầu và nguồn

| Tham số | Giá trị | Nguồn |
|---|---|---|
| α, γ | 0,5; 0,8 | PARRoT (Sliwa et al., IEEE VTC2021-Spring) |
| R_goal = R_fail | 10 | Evo-QGeo (Drones, 2026) |
| T_H, xóa láng giềng | 1 s; sau 3·T_H | RFC 3561 (AODV) |
| Tầm phủ, hàng đợi | 250 m; 50 gói | Broch et al. (MobiCom 1998) |
| Ngưỡng LET, LET_max, ngưỡng tắc, w1–w3, c_hop, d_max, ε | xem `experiments/common/config.py` | Lựa chọn thiết kế, xác định lại ở nhánh 1 |

## Ghi chú thiết kế

- Giao thức đề xuất chạy ở tầng ứng dụng trên Wi-Fi ad hoc: mỗi chặng là một gói UDP gửi thẳng cho láng giềng, không dùng định tuyến IP. AODV, OLSR chạy trên định tuyến IP của NS-3. Bảng ARP được điền sẵn cho mọi giao thức.
- Một bảng Q dùng chung cho mọi nút (học tập trung, thực thi phân tán). Bảng được cập nhật khi nhận ACK hoặc khi hết T_ack.
- Cùng `--seed` thì mọi giao thức gặp cùng quỹ đạo bay và cùng luồng dữ liệu, vì các bộ sinh ngẫu nhiên của kịch bản dùng stream cố định.
- Một lần chạy chương trình là một episode huấn luyện (`--learn=1 --epsilon=...`) hoặc một lượt đánh giá (`--learn=0 --epsilon=0 --qIn=bang.csv`). Kết quả in ra hai dòng CSV ở cuối.

## Kết quả có sẵn trong repo

Để kiểm lại số liệu trong báo cáo mà không cần chạy lại, repo kèm theo các kết quả cuối:

| Vị trí | Nội dung |
|---|---|
| `experiments/tuning/selected_params.json` | bộ tham số đã chốt |
| `experiments/tuning/results/summary_*.md`, `fig/` | kết quả từng nhóm chọn tham số, bước xác nhận (`summary_confirm.md`) |
| `experiments/training/qtables/final_r1..3.csv` | 3 bảng Q cuối dùng để so sánh |
| `experiments/training/results/` | đường cong học, kiểm tra hội tụ |
| `experiments/comparison/results/` | bảng so sánh với AODV, OLSR, OLSR-fast và 6 đồ thị |
| `docs/hinh/` | hình so sánh chọn đường của luồng 4, luồng 7 và bảng tổng hợp |

Dữ liệu thô (`train.csv`, `eval.csv`), các bảng Q trung gian và file NetAnim không đưa lên vì dung lượng lớn; chạy lại theo hướng dẫn ở trên sẽ sinh ra.
