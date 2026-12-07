/*
 * state-estimator.h — Mô-đun ② ước lượng trạng thái (mục 2.2.1 của báo cáo).
 * Với mỗi láng giềng j: số chặng ước lượng h_jD, Δh_ij, LET_ij, mức tắc nghẽn c_j,
 * rồi rời rạc hóa thành x_ij = (η, Δh, ℓ, c).
 */
#ifndef FANET_QRL_STATE_ESTIMATOR_H
#define FANET_QRL_STATE_ESTIMATOR_H

#include "neighbor-table.h"
#include "q-table.h"

#include "ns3/vector.h"

namespace fanetqrl
{

/** Một hành động có thể chọn: chuyển gói cho láng giềng id. */
struct Candidate
{
  uint16_t id;
  StateKey x;      // trạng thái đã rời rạc hóa
  double let;      // LET_ij (s), đã giới hạn trong [0, LET_max]
  uint32_t qlen;   // độ dài hàng đợi của j (từ HELLO)

  double Q () const { return QTable::Get (x); }
};

/** Thời gian sống liên kết: thời điểm |Δp + Δv·t| = r. Cùng vận tốc thì bằng LET_max. */
double ComputeLet (const ns3::Vector &dp, const ns3::Vector &dv);

/** Số chặng ước lượng: ⌈khoảng cách / r⌉. */
int HopEstimate (const ns3::Vector &a, const ns3::Vector &b);

/**
 * Dựng ứng viên cho láng giềng n khi nút i (vị trí pi, vận tốc vi) giữ gói tới đích dst
 * có vị trí pd trong header.
 */
Candidate MakeCandidate (const Neighbor &n, const ns3::Vector &pi, const ns3::Vector &vi,
                         uint16_t dst, const ns3::Vector &pd, double now);

} // namespace fanetqrl

#endif
