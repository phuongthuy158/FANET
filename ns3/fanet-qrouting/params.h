/*
 * params.h — Tham số của kịch bản, giao thức và tác nhân học.
 * Mọi tham số đều đặt được qua dòng lệnh (tên trùng với tên biến).
 */
#ifndef FANET_QRL_PARAMS_H
#define FANET_QRL_PARAMS_H

#include "ns3/command-line.h"

#include <cstdint>
#include <string>

namespace fanetqrl
{

struct Params
{
  // ---- giao thức chạy: QROUTING (đề xuất), AODV, OLSR
  std::string protocol = "QROUTING";

  // ---- kịch bản
  uint32_t nNodes = 30;      // số UAV
  double speed = 20.0;       // tốc độ trung bình (m/s)
  uint32_t seed = 101;       // run number của bộ sinh ngẫu nhiên
  double simTime = 300.0;    // thời gian mô phỏng (s)
  double warmup = 20.0;      // luồng dữ liệu bắt đầu sau warmup (s)
  uint32_t nFlows = 10;      // số luồng UDP CBR
  double range = 250.0;      // tầm phủ r (m)
  uint32_t queueMax = 50;    // Q_max: kích thước hàng đợi MAC (gói)

  // ---- giao thức
  double tHello = 1.0;       // chu kỳ HELLO T_H (s)
  double tAck = 0.050;       // thời gian chờ ACK T_ack (s)
  double tHold = 1.0;        // thời gian giữ gói khi chưa có next-hop T_hold (s)
  uint32_t ttl = 15;         // TTL ban đầu
  uint32_t maxRetry = 2;     // số lần chọn lại next-hop khi hết T_ack

  // ---- nhóm A: ngưỡng rời rạc hóa
  double letLow = 3.0;       // LET dưới ngưỡng này: liên kết sắp đứt (l = 0)
  double letHigh = 8.0;      // LET từ ngưỡng này: liên kết bền (l = 2)
  double letMax = 15.0;      // LET_max
  double congThr = 0.5;      // hàng đợi >= congThr * Q_max: nút tắc (c = 1)

  // ---- nhóm B: hàm phần thưởng
  double rGoal = 10.0;       // R_goal = R_fail
  double w1 = 1.0;           // độ trễ
  double w2 = 1.0;           // tiến về đích
  double w3 = 1.0;           // liên kết yếu
  double cHop = 0.1;         // phạt mỗi chặng
  double dMax = 0.100;       // d_max (s)

  // ---- nhóm C: tham số học
  double alpha = 0.5;                // tốc độ học (PARRoT)
  std::string alphaMode = "fixed";   // fixed | visit: α = max(0.05, 1/(1+N))
  double gamma = 0.8;                // hệ số chiết khấu (PARRoT, γ0)
  std::string qInit = "zero";        // zero: Q0 = 0 mọi ô (mặc định) | eta: γ^η R_goal (chỉ để so sánh)
  double initPen = 0.5;              // chỉ dùng khi qInit = eta: phạt liên kết sắp đứt = initPen * R_fail
  double epsilon = 0.0;              // ε của lần chạy này (lịch giảm tính ở run.py)
  bool learn = false;                // true: cập nhật bảng Q
  std::string qIn;                   // file bảng Q đầu vào (trống: khởi tạo)
  std::string qOut;                  // file bảng Q đầu ra

  // ---- trực quan hóa (không ảnh hưởng kết quả)
  std::string anim;                  // file XML cho NetAnim (trống: không ghi)
  std::string decisionLog;           // file CSV các lần chọn next-hop của Q-routing (ứng viên, trạng thái, Q)
  std::string pathLog;               // file CSV đường đi của từng gói dữ liệu tới đích (mọi giao thức)
};

/** Tham số dùng chung cho toàn bộ chương trình. */
extern Params P;

/** Đăng ký mọi tham số với CommandLine của NS-3. */
void RegisterParams (ns3::CommandLine &cmd);

} // namespace fanetqrl

#endif
