/*
 * scenario.h — Phần kịch bản dùng chung cho mọi giao thức (mục 3.1 của báo cáo):
 * di chuyển Gauss-Markov 3D, Wi-Fi 802.11g ad hoc, bảng ARP điền sẵn.
 * Các bộ sinh ngẫu nhiên được gán stream cố định, nên cùng --seed thì mọi giao thức
 * gặp cùng quỹ đạo bay.
 */
#ifndef FANET_QRL_SCENARIO_H
#define FANET_QRL_SCENARIO_H

#include "ns3/internet-module.h"
#include "ns3/network-module.h"

namespace fanetqrl
{

void InstallMobility (ns3::NodeContainer &nodes);
ns3::NetDeviceContainer InstallWifi (ns3::NodeContainer &nodes);

/**
 * Điền sẵn bảng ARP cho mọi cặp nút (tương đương biết MAC của láng giềng),
 * tránh việc phân giải ARP làm trễ hoặc làm rơi gói. Áp dụng như nhau cho mọi giao thức.
 */
void FillArpCaches (ns3::NodeContainer &nodes, ns3::NetDeviceContainer &devices,
                    ns3::Ipv4InterfaceContainer &ifaces);

} // namespace fanetqrl

#endif
