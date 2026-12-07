# So sánh giao thức

Giá trị: trung bình ± nửa độ rộng khoảng tin cậy 95% trên các seed kiểm thử. p: kiểm định Wilcoxon theo cặp seed giữa QROUTING và giao thức ở cột đó (p < 0,05: khác biệt có ý nghĩa).

## 20 UAV, 20 m/s

| Chỉ số | QROUTING | AODV | OLSR | OLSR_FAST | p (QROUTING vs AODV) | p (QROUTING vs OLSR) | p (QROUTING vs OLSR_FAST) |
|---|---|---|---|---|---|---|---|
| PDR | 0.4594 ± 0.0460 | 0.4667 ± 0.0458 | 0.1887 ± 0.0221 | 0.2639 ± 0.0293 | 0.232 | 0.002 | 0.002 |
| Độ trễ TB (ms) | 29.96 ± 5.07 | 411.32 ± 69.83 | 1.52 ± 0.20 | 1.86 ± 0.21 | 0.002 | 0.002 | 0.002 |
| NRO | 8.711 ± 0.942 | 2.841 ± 0.155 | 1.898 ± 0.222 | 2.623 ± 0.270 | 0.002 | 0.002 | 0.002 |

Số chặng trung bình: QROUTING 2.84 / AODV 2.54 / OLSR 1.40 / OLSR_FAST 1.73

## 30 UAV, 20 m/s

| Chỉ số | QROUTING | AODV | OLSR | OLSR_FAST | p (QROUTING vs AODV) | p (QROUTING vs OLSR) | p (QROUTING vs OLSR_FAST) |
|---|---|---|---|---|---|---|---|
| PDR | 0.6969 ± 0.0248 | 0.6964 ± 0.0308 | 0.2327 ± 0.0360 | 0.3571 ± 0.0304 | 1.000 | 0.002 | 0.002 |
| Độ trễ TB (ms) | 22.48 ± 3.06 | 209.95 ± 25.11 | 1.82 ± 0.25 | 2.41 ± 0.22 | 0.002 | 0.002 | 0.002 |
| NRO | 7.843 ± 0.489 | 4.418 ± 0.323 | 2.620 ± 0.365 | 3.422 ± 0.315 | 0.002 | 0.002 | 0.002 |

Số chặng trung bình: QROUTING 3.82 / AODV 3.29 / OLSR 1.60 / OLSR_FAST 2.11

## 40 UAV, 20 m/s

| Chỉ số | QROUTING | AODV | OLSR | OLSR_FAST | p (QROUTING vs AODV) | p (QROUTING vs OLSR) | p (QROUTING vs OLSR_FAST) |
|---|---|---|---|---|---|---|---|
| PDR | 0.8300 ± 0.0243 | 0.7703 ± 0.0376 | 0.2347 ± 0.0295 | 0.4046 ± 0.0295 | 0.002 | 0.002 | 0.002 |
| Độ trễ TB (ms) | 16.19 ± 2.12 | 95.43 ± 20.03 | 2.07 ± 0.21 | 2.86 ± 0.30 | 0.002 | 0.002 | 0.002 |
| NRO | 7.350 ± 0.410 | 7.422 ± 0.651 | 3.719 ± 0.477 | 4.443 ± 0.342 | 0.695 | 0.002 | 0.002 |

Số chặng trung bình: QROUTING 4.27 / AODV 3.57 / OLSR 1.80 / OLSR_FAST 2.46

## 50 UAV, 20 m/s

| Chỉ số | QROUTING | AODV | OLSR | OLSR_FAST | p (QROUTING vs AODV) | p (QROUTING vs OLSR) | p (QROUTING vs OLSR_FAST) |
|---|---|---|---|---|---|---|---|
| PDR | 0.9184 ± 0.0114 | 0.7992 ± 0.0257 | 0.2917 ± 0.0243 | 0.4748 ± 0.0259 | 0.002 | 0.002 | 0.002 |
| Độ trễ TB (ms) | 12.76 ± 0.67 | 34.36 ± 11.25 | 2.27 ± 0.29 | 3.02 ± 0.21 | 0.002 | 0.002 | 0.002 |
| NRO | 6.532 ± 0.290 | 10.520 ± 0.481 | 3.938 ± 0.325 | 5.076 ± 0.269 | 0.002 | 0.002 | 0.002 |

Số chặng trung bình: QROUTING 4.18 / AODV 3.35 / OLSR 1.93 / OLSR_FAST 2.50

## 30 UAV, 10 m/s

| Chỉ số | QROUTING | AODV | OLSR | OLSR_FAST | p (QROUTING vs AODV) | p (QROUTING vs OLSR) | p (QROUTING vs OLSR_FAST) |
|---|---|---|---|---|---|---|---|
| PDR | 0.7253 ± 0.0495 | 0.7279 ± 0.0449 | 0.3423 ± 0.0507 | 0.4854 ± 0.0540 | 0.922 | 0.002 | 0.002 |
| Độ trễ TB (ms) | 14.12 ± 1.81 | 102.51 ± 30.76 | 2.39 ± 0.20 | 2.86 ± 0.19 | 0.002 | 0.002 | 0.002 |
| NRO | 7.459 ± 0.993 | 3.256 ± 0.355 | 1.815 ± 0.283 | 2.570 ± 0.291 | 0.002 | 0.002 | 0.002 |

Số chặng trung bình: QROUTING 3.89 / AODV 3.46 / OLSR 2.19 / OLSR_FAST 2.66

## 30 UAV, 30 m/s

| Chỉ số | QROUTING | AODV | OLSR | OLSR_FAST | p (QROUTING vs AODV) | p (QROUTING vs OLSR) | p (QROUTING vs OLSR_FAST) |
|---|---|---|---|---|---|---|---|
| PDR | 0.6787 ± 0.0245 | 0.6556 ± 0.0268 | 0.1745 ± 0.0207 | 0.2745 ± 0.0187 | 0.002 | 0.002 | 0.002 |
| Độ trễ TB (ms) | 31.97 ± 2.96 | 260.99 ± 38.23 | 1.52 ± 0.21 | 2.01 ± 0.13 | 0.002 | 0.002 | 0.002 |
| NRO | 8.351 ± 0.370 | 5.658 ± 0.215 | 3.368 ± 0.347 | 4.362 ± 0.299 | 0.002 | 0.002 | 0.002 |

Số chặng trung bình: QROUTING 3.89 / AODV 3.25 / OLSR 1.41 / OLSR_FAST 1.82

## 30 UAV, 40 m/s

| Chỉ số | QROUTING | AODV | OLSR | OLSR_FAST | p (QROUTING vs AODV) | p (QROUTING vs OLSR) | p (QROUTING vs OLSR_FAST) |
|---|---|---|---|---|---|---|---|
| PDR | 0.6769 ± 0.0159 | 0.6460 ± 0.0279 | 0.1427 ± 0.0177 | 0.2280 ± 0.0198 | 0.014 | 0.002 | 0.002 |
| Độ trễ TB (ms) | 42.87 ± 2.60 | 349.50 ± 36.17 | 1.45 ± 0.22 | 1.80 ± 0.11 | 0.002 | 0.002 | 0.002 |
| NRO | 8.637 ± 0.399 | 6.640 ± 0.310 | 4.019 ± 0.572 | 5.204 ± 0.479 | 0.002 | 0.002 | 0.002 |

Số chặng trung bình: QROUTING 3.96 / AODV 3.20 / OLSR 1.29 / OLSR_FAST 1.62

