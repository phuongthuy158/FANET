#include "qrouting-app.h"

#include "params.h"
#include "q-table.h"
#include "reward.h"
#include "stats.h"

#include "ns3/inet-socket-address.h"
#include "ns3/mobility-model.h"
#include "ns3/node-list.h"
#include "ns3/simulator.h"
#include "ns3/udp-socket-factory.h"
#include "ns3/wifi-mac-queue.h"
#include "ns3/wifi-mac.h"

#include <cmath>
#include <fstream>
#include <sstream>

using namespace ns3;

namespace fanetqrl
{

std::vector<Ipv4Address> QRoutingApp::s_addr;
std::map<uint32_t, uint16_t> QRoutingApp::s_ip2id;

void
QRoutingApp::Setup (uint16_t id, Ptr<WifiNetDevice> dev, Ptr<UniformRandomVariable> rng)
{
  m_id = id;
  m_dev = dev;
  m_rng = rng;
}

void
QRoutingApp::StartApplication ()
{
  m_sock = Socket::CreateSocket (GetNode (), UdpSocketFactory::GetTypeId ());
  m_sock->Bind (InetSocketAddress (Ipv4Address::GetAny (), PROTOCOL_PORT));
  m_sock->SetAllowBroadcast (true);
  m_sock->SetRecvCallback (MakeCallback (&QRoutingApp::Receive, this));
  Simulator::Schedule (Seconds (m_rng->GetValue (0.0, P.tHello)), &QRoutingApp::SendHello, this);
}

void
QRoutingApp::Receive (Ptr<Socket> s)
{
  Address from;
  Ptr<Packet> pkt;
  while ((pkt = s->RecvFrom (from)))
    {
      std::vector<uint8_t> buf (pkt->GetSize ());
      pkt->CopyData (buf.data (), buf.size ());
      uint16_t sender = s_ip2id[InetSocketAddress::ConvertFrom (from).GetIpv4 ().Get ()];
      switch (PeekType (buf))
        {
        case MSG_HELLO:
          OnHello (DecodeHello (buf));
          break;
        case MSG_DATA:
          OnData (DecodeData (buf), sender);
          break;
        case MSG_ACK:
          OnAck (DecodeAck (buf));
          break;
        default:
          break;
        }
    }
}

// ============================================================ ① phát hiện láng giềng

void
QRoutingApp::SendHello ()
{
  Ptr<MobilityModel> mm = GetNode ()->GetObject<MobilityModel> ();
  HelloMsg m;
  m.id = m_id;
  m.seq = m_helloSeq++;
  m.pos = mm->GetPosition ();
  m.vel = mm->GetVelocity ();
  m.qlen = static_cast<uint16_t> (QueueLen ());
  m.tSent = Simulator::Now ().GetSeconds ();
  m_sock->SendTo (EncodeHello (m), 0, InetSocketAddress (Ipv4Address ("255.255.255.255"), PROTOCOL_PORT));
  ++S.helloSent;
  // phát lại sau T_H, lệch ngẫu nhiên ±5% để các UAV không phát cùng lúc
  double next = P.tHello + m_rng->GetValue (-0.05, 0.05) * P.tHello;
  Simulator::Schedule (Seconds (next), &QRoutingApp::SendHello, this);
}

void
QRoutingApp::OnHello (const HelloMsg &m)
{
  m_nb.OnHello (m);
  // có thông tin láng giềng mới: thử lại các gói đang nằm trong bộ đệm chờ
  std::vector<uint64_t> keys;
  for (auto &kv : m_held)
    keys.push_back (kv.first);
  for (uint64_t k : keys)
    {
      auto it = m_held.find (k);
      if (it == m_held.end ())
        continue;
      if (!Candidates (it->second.hdr, it->second.failed).empty ())
        {
          Held hd = it->second;
          m_held.erase (it);
          Route (hd.hdr, hd.attempts, hd.failed);
        }
    }
}

// ============================================================ ② ước lượng trạng thái

uint32_t
QRoutingApp::QueueLen () const
{
  Ptr<WifiMacQueue> q = m_dev->GetMac ()->GetTxopQueue (AC_BE_NQOS);
  return q ? q->GetNPackets () : 0;
}

std::vector<Candidate>
QRoutingApp::Candidates (const DataHdr &h, const std::set<uint16_t> &failed)
{
  double now = Simulator::Now ().GetSeconds ();
  m_nb.Purge (now);
  Ptr<MobilityModel> mm = GetNode ()->GetObject<MobilityModel> ();
  Vector pi = mm->GetPosition (), vi = mm->GetVelocity ();
  Vector pd (h.dpx, h.dpy, h.dpz);
  std::vector<Candidate> out;

  // đích là láng giềng: tập hành động chỉ gồm đích
  const Neighbor *d = m_nb.Find (h.dst);
  if (d && !failed.count (h.dst))
    {
      out.push_back (MakeCandidate (*d, pi, vi, h.dst, pd, now));
      return out;
    }
  // A(s) = N_i(t) \ {prev} \ Visited \ (các next-hop đã hết T_ack với gói này)
  std::set<uint16_t> excl (h.visited.begin (), h.visited.end ());
  excl.insert (h.prev);
  excl.insert (failed.begin (), failed.end ());
  for (auto &kv : m_nb.All ())
    if (!excl.count (kv.first))
      out.push_back (MakeCandidate (kv.second, pi, vi, h.dst, pd, now));
  return out;
}

// ============================================================ ③ ra quyết định

const Candidate *
QRoutingApp::SelectNextHop (const std::vector<Candidate> &cand)
{
  if (P.epsilon > 0 && m_rng->GetValue (0.0, 1.0) < P.epsilon)
    return &cand[m_rng->GetInteger (0, cand.size () - 1)];   // khám phá
  const Candidate *pick = nullptr;                             // khai thác
  for (const Candidate &c : cand)
    if (!pick || c.Q () > pick->Q () + 1e-12 ||
        (std::fabs (c.Q () - pick->Q ()) <= 1e-12 && c.let > pick->let))
      pick = &c;
  return pick;
}

double
QRoutingApp::BestValue (const DataHdr &h)
{
  std::vector<Candidate> cand = Candidates (h, {});
  if (cand.empty ())
    return 0.0;   // chưa có next-hop: không có giá trị tương lai
  double best = cand[0].Q ();
  for (const Candidate &c : cand)
    best = std::max (best, c.Q ());
  return best;
}

// ============================================================ ④ chuyển tiếp

void
QRoutingApp::Originate (uint16_t flow, uint16_t dst, uint32_t seq)
{
  ++S.generated;
  DataHdr h;
  h.src = m_id;
  h.dst = dst;
  h.flow = flow;
  h.seq = seq;
  h.ttl = static_cast<uint8_t> (P.ttl);
  Vector pd = NodeList::GetNode (dst)->GetObject<MobilityModel> ()->GetPosition ();
  h.dpx = pd.x;   // nút nguồn ghi vị trí đích vào header (giả định 7)
  h.dpy = pd.y;
  h.dpz = pd.z;
  h.tCreated = Simulator::Now ().GetSeconds ();
  m_seen.insert (h.Key ());
  Route (h, 0, {});
}

namespace
{
/** --pathLog: ghi đường đi của mỗi gói dữ liệu tới đích (để xem cùng NetAnim). */
void
LogPath (const DataHdr &h, uint16_t dst)
{
  static std::ofstream f;
  static bool opened = false;
  if (P.pathLog.empty ())
    return;
  if (!opened)
    {
      f.open (P.pathLog);
      f << "thoiGianToi_s,luong,stt,nguon,dich,soChang,doTre_ms,duongDi\n";
      opened = true;
    }
  std::ostringstream path;
  int last = -1, hops = 0;
  for (uint16_t v : h.visited)
    {
      if (v == last)
        continue;                 // gửi lại ở cùng nút (chưa nhận ACK) chỉ tính một lần
      path << v << " > ";
      last = v;
      ++hops;
    }
  path << dst;
  double now = Simulator::Now ().GetSeconds ();
  f << now << "," << h.flow << "," << h.seq << "," << h.src << "," << dst << "," << hops << ","
    << (now - h.tCreated) * 1000.0 << "," << path.str () << "\n";
}
} // namespace

/** --decisionLog: mỗi lần chọn next-hop ghi các ứng viên (trạng thái, Q) và ứng viên được chọn. */
static void
LogDecision (const DataHdr &h, const std::vector<Candidate> &cand, const Candidate &pick, uint16_t me)
{
  static std::ofstream f;
  static bool opened = false;
  if (P.decisionLog.empty ())
    return;
  if (!opened)
    {
      f.open (P.decisionLog);
      f << "thoiGian_s,nut,luong,stt,nguon,dich,chon,khamPha,ungVien\n";
      opened = true;
    }
  const Candidate *best = nullptr;           // cùng quy tắc với SelectNextHop khi khai thác
  for (const Candidate &c : cand)
    if (!best || c.Q () > best->Q () + 1e-12 ||
        (std::fabs (c.Q () - best->Q ()) <= 1e-12 && c.let > best->let))
      best = &c;
  f << Simulator::Now ().GetSeconds () << "," << me << "," << h.flow << "," << h.seq << "," << h.src << ","
    << h.dst << "," << pick.id << "," << (best && best->id != pick.id ? 1 : 0) << ",";
  for (size_t k = 0; k < cand.size (); ++k)
    {
      const Candidate &c = cand[k];
      f << (k ? ";" : "") << c.id << ":" << c.x.eta << ":" << c.x.dh << ":" << c.x.l << ":" << c.x.c << ":"
        << c.let << ":" << c.Q ();
    }
  f << "\n";
}

void
QRoutingApp::OnData (DataHdr h, uint16_t from)
{
  uint64_t key = h.Key ();
  if (h.dst == m_id)
    {
      SendAck (from, key, 0.0f, ACK_AT_DEST);
      LogPath (h, m_id);
      S.Deliver (key, Simulator::Now ().GetSeconds () - h.tCreated, h.visited.size ());
      return;
    }
  if (m_seen.count (key))
    {
      ++S.dropDup;
      SendAck (from, key, 0.0f, ACK_DROPPED);
      return;
    }
  m_seen.insert (key);
  if (h.ttl == 0)
    {
      ++S.dropTtl;
      SendAck (from, key, 0.0f, ACK_DROPPED);
      return;
    }
  SendAck (from, key, static_cast<float> (BestValue (h)), ACK_CONTINUE);
  Route (h, 0, {});
}

void
QRoutingApp::Route (DataHdr h, uint32_t attempts, std::set<uint16_t> failed)
{
  if (h.ttl == 0)
    {
      ++S.dropTtl;
      return;
    }
  std::vector<Candidate> cand = Candidates (h, failed);
  if (cand.empty ())
    {
      // bộ đệm chờ: giữ tối đa T_hold, thử lại mỗi khi nhận HELLO mới
      uint64_t key = h.Key ();
      if (!m_held.count (key))
        {
          m_held[key] = {h, attempts, failed};
          Simulator::Schedule (Seconds (P.tHold), &QRoutingApp::HoldExpire, this, key);
        }
      return;
    }
  const Candidate *pick = SelectNextHop (cand);
  LogDecision (h, cand, *pick, m_id);

  Pending pd;
  pd.hdr = h;
  pd.choice = *pick;
  pd.tSend = Simulator::Now ().GetSeconds ();
  pd.attempts = attempts;
  pd.failed = failed;
  uint64_t key = h.Key ();
  pd.timeout = Simulator::Schedule (Seconds (P.tAck), &QRoutingApp::AckTimeout, this, key);
  m_pending[key] = pd;

  h.prev = m_id;
  h.visited.push_back (m_id);
  h.ttl -= 1;
  m_sock->SendTo (EncodeData (h), 0, InetSocketAddress (s_addr[pick->id], PROTOCOL_PORT));
}

void
QRoutingApp::HoldExpire (uint64_t key)
{
  if (m_held.erase (key))
    ++S.dropHold;
}

// ============================================================ ⑤ đánh giá và cập nhật Q

void
QRoutingApp::SendAck (uint16_t to, uint64_t key, float v, uint8_t status)
{
  AckMsg m;
  m.key = key;
  m.node = m_id;
  m.v = v;
  m.status = status;
  m_sock->SendTo (EncodeAck (m), 0, InetSocketAddress (s_addr[to], PROTOCOL_PORT));
  ++S.ackSent;
}

void
QRoutingApp::Learn (const Candidate &c, double target)
{
  if (!P.learn)
    return;
  QTable::Update (c.x, target);
  ++S.qUpdates;
}

void
QRoutingApp::OnAck (const AckMsg &m)
{
  auto it = m_pending.find (m.key);
  if (it == m_pending.end () || it->second.choice.id != m.node)
    {
      ++S.lateAcks;   // ACK đến muộn sau khi đã hết T_ack
      return;
    }
  Pending pd = it->second;
  m_pending.erase (it);
  Simulator::Cancel (pd.timeout);
  double target;
  if (m.status == ACK_AT_DEST)
    target = GoalTarget ();
  else if (m.status == ACK_DROPPED)
    target = FailTarget ();
  else
    target = ContinueTarget (Simulator::Now ().GetSeconds () - pd.tSend, pd.choice.x.dh,
                             pd.choice.let, pd.choice.qlen, m.v);
  Learn (pd.choice, target);
}

void
QRoutingApp::AckTimeout (uint64_t key)
{
  auto it = m_pending.find (key);
  if (it == m_pending.end ())
    return;
  Pending pd = it->second;
  m_pending.erase (it);
  ++S.ackTimeouts;
  Learn (pd.choice, FailTarget ());
  m_nb.Remove (pd.choice.id);   // coi như liên kết đã đứt
  if (pd.attempts < P.maxRetry)
    {
      pd.failed.insert (pd.choice.id);
      Route (pd.hdr, pd.attempts + 1, pd.failed);
    }
  else
    {
      ++S.dropRetry;
    }
}

} // namespace fanetqrl
