/*
 * fanet-qrouting.cc — Kịch bản mô phỏng FANET cho giao thức định tuyến dựa trên Q-Learning
 * và các giao thức đối chứng.
 *
 * Kịch bản (mục 3.1 của báo cáo): UAV bay Gauss-Markov 3D trong 1000 x 1000 x [100, 150] m,
 * Wi-Fi 802.11g ad hoc 6 Mbit/s, tầm phủ r = 250 m, hàng đợi Q_max gói,
 * nFlows luồng UDP CBR 512 byte, 4 gói/s, bắt đầu sau warmup giây.
 *
 * --protocol=QROUTING (mặc định): một lần chạy = một episode huấn luyện (--learn=1 --epsilon=...)
 *   hoặc một lượt đánh giá (--learn=0 --epsilon=0). Bảng Q đọc từ --qIn, ghi ra --qOut.
 * --protocol=AODV | OLSR | OLSR_FAST: chạy giao thức đối chứng trên cùng kịch bản, cùng luồng.
 * Kết quả: hai dòng CSV (tên cột, giá trị) ở cuối stdout.
 *
 *   ./ns3 run --no-build "fanet-qrouting --seed=101 --learn=0 --epsilon=0 --qIn=q.csv"
 *   ./ns3 run --no-build "fanet-qrouting --seed=101 --protocol=AODV"
 *
 * --anim=uav.xml: ghi thêm file cho NetAnim để xem UAV bay và gói tin truyền
 *   (nên chạy ngắn, ví dụ --simTime=60). Chỉ để xem, không dùng khi chọn tham số.
 *
 * Các mô-đun: params (tham số), scenario (di chuyển, Wi-Fi), traffic (luồng dữ liệu),
 * messages (định dạng gói), neighbor-table (①), state-estimator (②),
 * qrouting-app (③ ④ ⑤), reward, q-table, baseline-routing (AODV, OLSR), stats.
 */
#include "baseline-routing.h"
#include "params.h"
#include "q-table.h"
#include "qrouting-app.h"
#include "scenario.h"
#include "stats.h"
#include "traffic.h"

#include "ns3/core-module.h"
#include "ns3/internet-module.h"
#include "ns3/netanim-module.h"

#include <memory>
#include "ns3/network-module.h"
#include "ns3/wifi-module.h"

#include <iostream>

using namespace ns3;
using namespace fanetqrl;

NS_LOG_COMPONENT_DEFINE ("FanetQRouting");

namespace
{

/** Phát một gói của luồng rồi hẹn gói kế tiếp sau FLOW_INTERVAL giây. */
void
SendFlowPacket (Ptr<QRoutingApp> app, uint16_t flow, uint16_t dst, uint32_t seq, double tStop)
{
  app->Originate (flow, dst, seq);
  double next = Simulator::Now ().GetSeconds () + FLOW_INTERVAL;
  if (next < tStop)
    Simulator::Schedule (Seconds (FLOW_INTERVAL), &SendFlowPacket, app, flow, dst, seq + 1, tStop);
}

/** Cài giao thức đề xuất lên mọi UAV. */
std::vector<Ptr<QRoutingApp>>
InstallQRouting (NodeContainer &nodes, NetDeviceContainer &devices, Ipv4InterfaceContainer &ifaces)
{
  std::vector<Ptr<QRoutingApp>> apps;
  for (uint32_t i = 0; i < nodes.GetN (); ++i)
    {
      QRoutingApp::s_addr.push_back (ifaces.GetAddress (i));
      QRoutingApp::s_ip2id[ifaces.GetAddress (i).Get ()] = static_cast<uint16_t> (i);
      Ptr<QRoutingApp> app = CreateObject<QRoutingApp> ();
      Ptr<UniformRandomVariable> rng = CreateObject<UniformRandomVariable> ();
      rng->SetStream (5000 + i);
      app->Setup (static_cast<uint16_t> (i), DynamicCast<WifiNetDevice> (devices.Get (i)), rng);
      nodes.Get (i)->AddApplication (app);
      app->SetStartTime (Seconds (0.0));
      app->SetStopTime (Seconds (P.simTime));
      apps.push_back (app);
    }
  return apps;
}

} // namespace

int
main (int argc, char *argv[])
{
  CommandLine cmd (__FILE__);
  RegisterParams (cmd);
  cmd.Parse (argc, argv);

  RngSeedManager::SetSeed (1);
  RngSeedManager::SetRun (P.seed);

  bool qrouting = (P.protocol == "QROUTING");
  InternetStackHelper internet;
  if (!qrouting && !SetBaselineRouting (internet, P.protocol))
    {
      std::cerr << "Loi: giao thuc " << P.protocol << " chua duoc ho tro (QROUTING, AODV, OLSR, OLSR_FAST)"
                << std::endl;
      return 1;
    }
  if (qrouting)
    {
      QTable::Init ();
      if (!P.qIn.empty () && !QTable::Load (P.qIn))
        {
          std::cerr << "Loi: khong doc duoc bang Q 126 o tu " << P.qIn << std::endl;
          return 1;
        }
    }

  Config::SetDefault ("ns3::WifiMacQueue::MaxSize",
                      QueueSizeValue (QueueSize (std::to_string (P.queueMax) + "p")));

  NodeContainer nodes;
  nodes.Create (P.nNodes);
  InstallMobility (nodes);
  NetDeviceContainer devices = InstallWifi (nodes);

  // QROUTING: không cài định tuyến IP, mọi gói chỉ đi một chặng. AODV/OLSR: định tuyến IP.
  internet.Install (nodes);
  Ipv4AddressHelper address;
  address.SetBase ("10.1.0.0", "255.255.0.0");
  Ipv4InterfaceContainer ifaces = address.Assign (devices);
  FillArpCaches (nodes, devices, ifaces);

  if (qrouting)
    {
      std::vector<Ptr<QRoutingApp>> apps = InstallQRouting (nodes, devices, ifaces);
      for (const Flow &f : MakeFlows ())
        Simulator::Schedule (Seconds (f.tStart), &SendFlowPacket, apps[f.src], f.id,
                             static_cast<uint16_t> (f.dst), 0u, f.tStop);
    }
  else
    {
      CountRoutingPackets (nodes, P.protocol);
      InstallBaselineTraffic (nodes, ifaces, MakeFlows ());
    }

  // NetAnim: chỉ bật khi có --anim. UAV màu xanh dương, nút nguồn xanh lá, nút đích đỏ.
  std::unique_ptr<AnimationInterface> anim;
  if (!P.anim.empty ())
    {
      anim.reset (new AnimationInterface (P.anim));
      anim->SetMobilityPollInterval (Seconds (0.5));
      anim->SetMaxPktsPerTraceFile (5000000);
      for (uint32_t i = 0; i < nodes.GetN (); ++i)
        {
          anim->UpdateNodeDescription (i, "UAV " + std::to_string (i));
          anim->UpdateNodeColor (i, 30, 100, 220);
          anim->UpdateNodeSize (i, 18, 18);
        }
      for (const Flow &f : MakeFlows ())
        {
          anim->UpdateNodeColor (f.src, 0, 170, 0);
          anim->UpdateNodeColor (f.dst, 220, 0, 0);
        }
    }

  Simulator::Stop (Seconds (P.simTime));
  Simulator::Run ();
  anim.reset (); // đóng file XML trước khi hủy mô phỏng

  if (qrouting && !P.qOut.empty ())
    QTable::Save (P.qOut);
  S.PrintCsv (std::cout);

  Simulator::Destroy ();
  return 0;
}
