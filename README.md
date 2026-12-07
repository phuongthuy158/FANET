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