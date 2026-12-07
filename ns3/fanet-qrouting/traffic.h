/*
 * traffic.h — Lưu lượng dùng chung cho mọi giao thức: nFlows luồng UDP CBR 512 byte, 4 gói/s.
 * Cặp nguồn–đích và thời điểm bắt đầu lấy từ stream ngẫu nhiên cố định (3000, 3001),
 * nên cùng --seed thì mọi giao thức có cùng luồng.
 */
#ifndef FANET_QRL_TRAFFIC_H
#define FANET_QRL_TRAFFIC_H

#include <cstdint>
#include <vector>

namespace fanetqrl
{

struct Flow
{
  uint16_t id;
  uint32_t src, dst;
  double tStart, tStop;
};

const double FLOW_INTERVAL = 0.25;   // 4 gói/s

/** Sinh danh sách luồng (gọi đúng một lần mỗi lần chạy). */
std::vector<Flow> MakeFlows ();

} // namespace fanetqrl

#endif
