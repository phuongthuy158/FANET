/*
 * qrouting-app.h — Giao thức định tuyến chạy trên mỗi UAV, ghép năm mô-đun của kiến trúc:
 *   ① phát hiện láng giềng   SendHello / OnHello            (neighbor-table.h)
 *   ② ước lượng trạng thái    Candidates                     (state-estimator.h)
 *   ③ ra quyết định           SelectNextHop: ε-greedy, hòa thì chọn LET lớn hơn
 *   ④ chuyển tiếp             Route / Forward: giảm TTL, thêm vào Visited, gửi; bộ đệm chờ T_hold
 *   ⑤ đánh giá và cập nhật Q  OnAck / AckTimeout             (reward.h, q-table.h)
 *
 * Giao thức chạy ở tầng ứng dụng: mỗi chặng là một gói UDP gửi thẳng cho láng giềng
 * (cùng mạng con, không cần định tuyến IP).
 */
#ifndef FANET_QRL_QROUTING_APP_H
#define FANET_QRL_QROUTING_APP_H

#include "messages.h"
#include "neighbor-table.h"
#include "state-estimator.h"

#include "ns3/application.h"
#include "ns3/event-id.h"
#include "ns3/ipv4-address.h"
#include "ns3/random-variable-stream.h"
#include "ns3/socket.h"
#include "ns3/wifi-net-device.h"

#include <map>
#include <set>
#include <vector>

namespace fanetqrl
{

class QRoutingApp : public ns3::Application
{
public:
  void Setup (uint16_t id, ns3::Ptr<ns3::WifiNetDevice> dev,
              ns3::Ptr<ns3::UniformRandomVariable> rng);
  /** Ứng dụng nguồn tạo một gói dữ liệu mới tới dst. */
  void Originate (uint16_t flow, uint16_t dst, uint32_t seq);

  /** Bảng địa chỉ IP của mọi nút (đặt một lần lúc dựng kịch bản). */
  static std::vector<ns3::Ipv4Address> s_addr;
  static std::map<uint32_t, uint16_t> s_ip2id;

private:
  /** Gói đang chờ ACK từ next-hop. */
  struct Pending
  {
    DataHdr hdr;                // header trước khi gửi (để chọn lại nếu hết T_ack)
    Candidate choice;           // next-hop đã chọn và trạng thái lúc chọn
    double tSend;
    uint32_t attempts;
    std::set<uint16_t> failed;  // các next-hop đã hết T_ack với gói này
    ns3::EventId timeout;
  };
  /** Gói nằm trong bộ đệm chờ vì chưa có next-hop. */
  struct Held
  {
    DataHdr hdr;
    uint32_t attempts;
    std::set<uint16_t> failed;
  };

  void StartApplication () override;
  void StopApplication () override {}
  void Receive (ns3::Ptr<ns3::Socket> s);

  // ① phát hiện láng giềng
  void SendHello ();
  void OnHello (const HelloMsg &m);

  // ② ước lượng trạng thái
  std::vector<Candidate> Candidates (const DataHdr &h, const std::set<uint16_t> &failed);
  uint32_t QueueLen () const;

  // ③ ra quyết định
  const Candidate *SelectNextHop (const std::vector<Candidate> &cand);
  double BestValue (const DataHdr &h);   // V_j(D)

  // ④ chuyển tiếp
  void OnData (DataHdr h, uint16_t from);
  void Route (DataHdr h, uint32_t attempts, std::set<uint16_t> failed);
  void HoldExpire (uint64_t key);

  // ⑤ đánh giá và cập nhật Q
  void SendAck (uint16_t to, uint64_t key, float v, uint8_t status);
  void OnAck (const AckMsg &m);
  void AckTimeout (uint64_t key);
  void Learn (const Candidate &c, double target);

  uint16_t m_id = 0;
  ns3::Ptr<ns3::WifiNetDevice> m_dev;
  ns3::Ptr<ns3::Socket> m_sock;
  ns3::Ptr<ns3::UniformRandomVariable> m_rng;
  uint32_t m_helloSeq = 0;
  NeighborTable m_nb;
  std::map<uint64_t, Pending> m_pending;
  std::map<uint64_t, Held> m_held;
  std::set<uint64_t> m_seen;
};

} // namespace fanetqrl

#endif
