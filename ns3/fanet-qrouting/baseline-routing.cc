#include "baseline-routing.h"

#include "messages.h"
#include "params.h"
#include "stats.h"

#include "ns3/aodv-module.h"
#include "ns3/core-module.h"
#include "ns3/ipv4-l3-protocol.h"
#include "ns3/olsr-module.h"
#include "ns3/udp-header.h"
#include "ns3/udp-socket-factory.h"

#include <cstring>
#include <fstream>
#include <map>
#include <sstream>
#include <vector>

using namespace ns3;

namespace fanetqrl
{

namespace
{

const uint16_t DATA_PORT = 9000;
const uint8_t DEFAULT_TTL = 64;   // TTL mặc định của gói IP trong NS-3
uint16_t g_ctrlPort = 0;

void
OnIpTx (Ptr<const Packet> p, Ptr<Ipv4> ipv4, uint32_t iface)
{
  Ptr<Packet> c = p->Copy ();
  Ipv4Header ip;
  if (!c->RemoveHeader (ip) || ip.GetProtocol () != 17)
    return;
  UdpHeader udp;
  if (!c->PeekHeader (udp))
    return;
  if (udp.GetDestinationPort () == g_ctrlPort || udp.GetSourcePort () == g_ctrlPort)
    ++S.routingCtrl;
}

// --pathLog: các nút một gói dữ liệu đã đi qua (nguồn + các nút chuyển tiếp), theo khóa luồng/số thứ tự
std::map<uint64_t, std::vector<uint16_t>> g_hops;

uint64_t
KeyOf (uint16_t flow, uint32_t seq)
{
  return (static_cast<uint64_t> (flow) << 32) | seq;
}

/** Gói được chuyển tiếp ở tầng IP (AODV/OLSR): ghi nút chuyển tiếp nếu là gói dữ liệu. */
void
OnForward (uint32_t node, const Ipv4Header &ip, Ptr<const Packet> p, uint32_t)
{
  if (ip.GetProtocol () != 17)
    return;
  Ptr<Packet> c = p->Copy ();
  UdpHeader udp;
  if (!c->RemoveHeader (udp) || udp.GetDestinationPort () != DATA_PORT || c->GetSize () < 6)
    return;
  uint8_t buf[6];
  c->CopyData (buf, 6);
  uint16_t flow;
  uint32_t seq;
  std::memcpy (&flow, buf, 2);
  std::memcpy (&seq, buf + 2, 4);
  auto it = g_hops.find (KeyOf (flow, seq));
  // AODV: gói chờ tìm đường được đưa lại vào nút nguồn qua loopback, không tính là một chặng
  if (it != g_hops.end () && it->second.back () != node)
    it->second.push_back (static_cast<uint16_t> (node));
}

void
LogBaselinePath (uint16_t flow, uint32_t seq, uint16_t dst, double tCreated)
{
  static std::ofstream f;
  static bool opened = false;
  auto it = g_hops.find (KeyOf (flow, seq));
  if (P.pathLog.empty () || it == g_hops.end ())
    return;
  if (!opened)
    {
      f.open (P.pathLog);
      f << "thoiGianToi_s,luong,stt,nguon,dich,soChang,doTre_ms,duongDi\n";
      opened = true;
    }
  std::ostringstream path;
  for (uint16_t v : it->second)
    path << v << " > ";
  path << dst;
  double now = Simulator::Now ().GetSeconds ();
  f << now << "," << flow << "," << seq << "," << it->second.front () << "," << dst << ","
    << it->second.size () << "," << (now - tCreated) * 1000.0 << "," << path.str () << "\n";
  g_hops.erase (it);
}

/** Nội dung gói dữ liệu: luồng, số thứ tự, thời điểm tạo; phần còn lại để trống (512 byte). */
Ptr<Packet>
MakePayload (uint16_t flow, uint32_t seq, double t)
{
  std::vector<uint8_t> b (DATA_PAYLOAD, 0);
  std::memcpy (b.data (), &flow, 2);
  std::memcpy (b.data () + 2, &seq, 4);
  std::memcpy (b.data () + 6, &t, 8);
  return Create<Packet> (b.data (), b.size ());
}

void
SendBaseline (Ptr<Socket> sock, Ipv4Address dst, uint16_t flow, uint32_t seq, double tStop)
{
  ++S.generated;
  if (!P.pathLog.empty ())
    g_hops[KeyOf (flow, seq)] = {static_cast<uint16_t> (sock->GetNode ()->GetId ())};
  sock->SendTo (MakePayload (flow, seq, Simulator::Now ().GetSeconds ()), 0,
                InetSocketAddress (dst, DATA_PORT));
  double next = Simulator::Now ().GetSeconds () + FLOW_INTERVAL;
  if (next < tStop)
    Simulator::Schedule (Seconds (FLOW_INTERVAL), &SendBaseline, sock, dst, flow, seq + 1, tStop);
}

void
ReceiveBaseline (Ptr<Socket> sock)
{
  Address from;
  Ptr<Packet> p;
  while ((p = sock->RecvFrom (from)))
    {
      if (p->GetSize () < 14)
        continue;
      uint8_t buf[14];
      p->CopyData (buf, 14);
      uint16_t flow;
      uint32_t seq;
      double t;
      std::memcpy (&flow, buf, 2);
      std::memcpy (&seq, buf + 2, 4);
      std::memcpy (&t, buf + 6, 8);
      uint32_t hops = 0;
      SocketIpTtlTag tag;
      if (p->RemovePacketTag (tag))
        hops = DEFAULT_TTL - tag.GetTtl () + 1;
      uint64_t key = (static_cast<uint64_t> (flow) << 32) | seq;
      S.Deliver (key, Simulator::Now ().GetSeconds () - t, hops);
      LogBaselinePath (flow, seq, static_cast<uint16_t> (sock->GetNode ()->GetId ()), t);
    }
}

} // namespace

bool
SetBaselineRouting (InternetStackHelper &internet, const std::string &protocol)
{
  static AodvHelper aodv;
  static OlsrHelper olsr;       // chu kỳ mặc định của NS-3: HELLO 2 s, TC 5 s
  static OlsrHelper olsrFast;   // chu kỳ ngắn cho mạng di chuyển nhanh: HELLO 1 s (như AODV và Q-routing), TC 2 s
  if (protocol == "AODV")
    {
      internet.SetRoutingHelper (aodv);
      return true;
    }
  if (protocol == "OLSR")
    {
      internet.SetRoutingHelper (olsr);
      return true;
    }
  if (protocol == "OLSR_FAST")
    {
      // thời gian giữ thông tin hàng xóm / topo trong NS-3 tính theo chu kỳ (3 × HELLO, 3 × TC)
      olsrFast.Set ("HelloInterval", TimeValue (Seconds (1.0)));
      olsrFast.Set ("TcInterval", TimeValue (Seconds (2.0)));
      olsrFast.Set ("MidInterval", TimeValue (Seconds (2.0)));
      olsrFast.Set ("HnaInterval", TimeValue (Seconds (2.0)));
      internet.SetRoutingHelper (olsrFast);
      return true;
    }
  return false;
}

void
CountRoutingPackets (NodeContainer &nodes, const std::string &protocol)
{
  g_ctrlPort = (protocol == "AODV") ? 654 : 698;
  for (uint32_t i = 0; i < nodes.GetN (); ++i)
    {
      Ptr<Ipv4L3Protocol> ip = nodes.Get (i)->GetObject<Ipv4L3Protocol> ();
      ip->TraceConnectWithoutContext ("Tx", MakeCallback (&OnIpTx));
      if (!P.pathLog.empty ())
        ip->TraceConnectWithoutContext ("UnicastForward", MakeBoundCallback (&OnForward, i));
    }
}

void
InstallBaselineTraffic (NodeContainer &nodes, Ipv4InterfaceContainer &ifaces,
                        const std::vector<Flow> &flows)
{
  // mỗi nút có một socket nhận ở cổng dữ liệu
  for (uint32_t i = 0; i < nodes.GetN (); ++i)
    {
      Ptr<Socket> rx = Socket::CreateSocket (nodes.Get (i), UdpSocketFactory::GetTypeId ());
      rx->Bind (InetSocketAddress (Ipv4Address::GetAny (), DATA_PORT));
      rx->SetIpRecvTtl (true);
      rx->SetRecvCallback (MakeCallback (&ReceiveBaseline));
    }
  for (const Flow &f : flows)
    {
      Ptr<Socket> tx = Socket::CreateSocket (nodes.Get (f.src), UdpSocketFactory::GetTypeId ());
      tx->Bind ();
      Simulator::Schedule (Seconds (f.tStart), &SendBaseline, tx, ifaces.GetAddress (f.dst), f.id,
                           0u, f.tStop);
    }
}

} // namespace fanetqrl
