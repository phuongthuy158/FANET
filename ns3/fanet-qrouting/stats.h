/*
 * stats.h — Bộ đếm toàn mô phỏng và dòng kết quả CSV.
 * PDR = số gói đến đích (đếm một lần) / số gói ứng dụng tạo ra.
 * NRO = số gói điều khiển đã gửi / số gói đến đích. Giao thức đề xuất: HELLO + ACK;
 * giao thức đối chứng: mọi gói định tuyến (RREQ, RREP, RERR, HELLO, TC...).
 */
#ifndef FANET_QRL_STATS_H
#define FANET_QRL_STATS_H

#include <cstdint>
#include <ostream>
#include <set>
#include <vector>

namespace fanetqrl
{

struct Stats
{
  uint64_t generated = 0;
  uint64_t received = 0;
  uint64_t helloSent = 0;
  uint64_t ackSent = 0;
  uint64_t routingCtrl = 0;   // gói định tuyến của giao thức đối chứng (AODV, OLSR)
  uint64_t ackTimeouts = 0;   // số lần hết T_ack (coi là đứt liên kết)
  uint64_t dropTtl = 0;
  uint64_t dropHold = 0;      // hết T_hold mà chưa có next-hop
  uint64_t dropRetry = 0;     // hết số lần chọn lại
  uint64_t dropDup = 0;       // gói trùng tại nút trung gian
  uint64_t hopsSum = 0;
  uint64_t qUpdates = 0;
  uint64_t lateAcks = 0;      // ACK đến sau khi đã hết T_ack
  std::vector<double> delays;
  std::set<uint64_t> delivered;

  /** Ghi nhận gói đến đích; trả về false nếu là bản trùng. */
  bool Deliver (uint64_t key, double delay, uint32_t hops);
  void PrintCsv (std::ostream &os) const;
};

extern Stats S;

} // namespace fanetqrl

#endif
