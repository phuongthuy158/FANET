# Bước xác nhận: cấu hình cuối so với cấu hình ban đầu

Mỗi cấu hình huấn luyện 10 lần độc lập (E = 60), seed huấn luyện và 10 seed kiểm thử (201–210) đều mới, không dùng khi chọn tham số. Lần huấn luyện thứ r của hai cấu hình dùng cùng seed huấn luyện, nên so sánh theo cặp; đơn vị so sánh là một lần huấn luyện (PDR = trung bình trên các seed kiểm thử).

Tham số khác nhau: w2: 1 → 2, w3: 1 → 1.5, alpha: 0.5 → 0.1, alphaMode: fixed → visit

| Chỉ số | Ban đầu (TB ± CI95) | Cấu hình cuối (TB ± CI95) | Chênh lệch TB (CI95) | p (Wilcoxon cặp) | Số lần cuối tốt hơn |
|---|---|---|---|---|---|
| PDR | 0.6232 ± 0.0239 | 0.6863 ± 0.0097 | +0.0631 (± 0.0260) | 0.004 | 9/10 |
| Độ trễ TB (ms) | 25.2492 ± 0.8459 | 23.9170 ± 0.2303 | -1.3322 (± 0.7312) | 0.004 | 9/10 |
| NRO | 9.5259 ± 0.6150 | 8.1685 ± 0.2215 | -1.3574 (± 0.6527) | 0.004 | 9/10 |
| Số chặng TB | 3.9850 ± 0.0673 | 3.9378 ± 0.0527 | -0.0472 (± 0.0694) | 0.105 | 8/10 |

**Kết luận:** Cấu hình cuối cho PDR cao hơn cấu hình ban đầu có ý nghĩa thống kê (p = 0.004, 9/10 lần huấn luyện).

Chi tiết từng lần huấn luyện (PDR): r1: 0.644 → 0.699, r2: 0.645 → 0.692, r3: 0.631 → 0.684, r4: 0.590 → 0.680, r5: 0.645 → 0.695, r6: 0.657 → 0.701, r7: 0.617 → 0.676, r8: 0.579 → 0.692, r9: 0.657 → 0.655, r10: 0.567 → 0.689
