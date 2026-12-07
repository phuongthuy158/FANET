/*
 * baseline-routing.h — Các giao thức đối chứng chạy trên cùng kịch bản và cùng lưu lượng:
 * AODV, OLSR (có sẵn trong NS-3). GPSR không có sẵn trong NS-3 3.36.1: chưa hỗ trợ.
 *
 * Lưu lượng của giao thức đối chứng đi qua định tuyến IP bình thường. Cách đếm giống
 * giao thức đề xuất: gói tạo ra, gói đến đích (đếm một lần), độ trễ đầu cuối, số chặng.
 * Gói điều khiển = mọi gói định tuyến mà các nút phát ra (AODV cổng 654, OLSR cổng 698).
 */
#ifndef FANET_QRL_BASELINE_ROUTING_H
#define FANET_QRL_BASELINE_ROUTING_H

#include "traffic.h"

#include "ns3/internet-module.h"
#include "ns3/network-module.h"

#include <string>
#include <vector>

namespace fanetqrl
{

/** Gắn giao thức định tuyến vào InternetStackHelper. Trả về false nếu chưa hỗ trợ. */
bool SetBaselineRouting (ns3::InternetStackHelper &internet, const std::string &protocol);

/** Đếm gói điều khiển định tuyến mà mọi nút phát ra. */
void CountRoutingPackets (ns3::NodeContainer &nodes, const std::string &protocol);

/** Cài luồng dữ liệu UDP qua định tuyến IP cho giao thức đối chứng. */
void InstallBaselineTraffic (ns3::NodeContainer &nodes, ns3::Ipv4InterfaceContainer &ifaces,
                             const std::vector<Flow> &flows);

} // namespace fanetqrl

#endif
