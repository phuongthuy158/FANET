#include "scenario.h"

#include "params.h"

#include "ns3/arp-cache.h"
#include "ns3/core-module.h"
#include "ns3/ipv4-interface.h"
#include "ns3/ipv4-l3-protocol.h"
#include "ns3/mobility-module.h"
#include "ns3/wifi-module.h"

#include <algorithm>
#include <sstream>

using namespace ns3;

namespace fanetqrl
{

void
InstallMobility (NodeContainer &nodes)
{
  MobilityHelper mobility;
  Ptr<RandomBoxPositionAllocator> pos = CreateObject<RandomBoxPositionAllocator> ();
  pos->SetAttribute ("X", StringValue ("ns3::UniformRandomVariable[Min=0|Max=1000]"));
  pos->SetAttribute ("Y", StringValue ("ns3::UniformRandomVariable[Min=0|Max=1000]"));
  pos->SetAttribute ("Z", StringValue ("ns3::UniformRandomVariable[Min=100|Max=150]"));
  pos->AssignStreams (100);
  mobility.SetPositionAllocator (pos);
  std::ostringstream vel;
  vel << "ns3::UniformRandomVariable[Min=" << std::max (0.0, P.speed - 10.0)
      << "|Max=" << P.speed + 10.0 << "]";
  mobility.SetMobilityModel ("ns3::GaussMarkovMobilityModel",
                             "Bounds", BoxValue (Box (0, 1000, 0, 1000, 100, 150)),
                             "TimeStep", TimeValue (Seconds (0.5)),
                             "Alpha", DoubleValue (0.85),
                             "MeanVelocity", StringValue (vel.str ()),
                             "MeanDirection", StringValue ("ns3::UniformRandomVariable[Min=0|Max=6.283185307]"),
                             "MeanPitch", StringValue ("ns3::UniformRandomVariable[Min=-0.05|Max=0.05]"),
                             "NormalVelocity", StringValue ("ns3::NormalRandomVariable[Mean=0.0|Variance=0.0|Bound=0.0]"),
                             "NormalDirection", StringValue ("ns3::NormalRandomVariable[Mean=0.0|Variance=0.2|Bound=0.4]"),
                             "NormalPitch", StringValue ("ns3::NormalRandomVariable[Mean=0.0|Variance=0.02|Bound=0.04]"));
  mobility.Install (nodes);
  mobility.AssignStreams (nodes, 200);
}

NetDeviceContainer
InstallWifi (NodeContainer &nodes)
{
  YansWifiChannelHelper channel;
  channel.SetPropagationDelay ("ns3::ConstantSpeedPropagationDelayModel");
  channel.AddPropagationLoss ("ns3::RangePropagationLossModel", "MaxRange", DoubleValue (P.range));
  YansWifiPhyHelper phy;
  phy.SetChannel (channel.Create ());
  WifiHelper wifi;
  wifi.SetStandard (WIFI_STANDARD_80211g);
  wifi.SetRemoteStationManager ("ns3::ConstantRateWifiManager",
                                "DataMode", StringValue ("ErpOfdmRate6Mbps"),
                                "ControlMode", StringValue ("ErpOfdmRate6Mbps"));
  WifiMacHelper mac;
  mac.SetType ("ns3::AdhocWifiMac");
  NetDeviceContainer devices = wifi.Install (phy, mac, nodes);
  wifi.AssignStreams (devices, 1000);
  return devices;
}

void
FillArpCaches (NodeContainer &nodes, NetDeviceContainer &devices, Ipv4InterfaceContainer &ifaces)
{
  for (uint32_t i = 0; i < nodes.GetN (); ++i)
    {
      Ptr<ArpCache> cache =
          nodes.Get (i)->GetObject<Ipv4L3Protocol> ()->GetInterface (1)->GetArpCache ();
      for (uint32_t j = 0; j < nodes.GetN (); ++j)
        {
          if (i == j)
            continue;
          ArpCache::Entry *e = cache->Add (ifaces.GetAddress (j));
          e->SetMacAddress (devices.Get (j)->GetAddress ());
          e->MarkPermanent ();
        }
    }
}

} // namespace fanetqrl
