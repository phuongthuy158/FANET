#include "params.h"

namespace fanetqrl
{

Params P;

void
RegisterParams (ns3::CommandLine &cmd)
{
  cmd.AddValue ("protocol", "QROUTING (đề xuất), AODV, OLSR hoặc OLSR_FAST (HELLO 1 s, TC 2 s)", P.protocol);
  cmd.AddValue ("nNodes", "Số UAV", P.nNodes);
  cmd.AddValue ("speed", "Tốc độ trung bình (m/s)", P.speed);
  cmd.AddValue ("seed", "Seed của kịch bản (run number)", P.seed);
  cmd.AddValue ("simTime", "Thời gian mô phỏng (s)", P.simTime);
  cmd.AddValue ("warmup", "Luồng dữ liệu bắt đầu sau (s)", P.warmup);
  cmd.AddValue ("nFlows", "Số luồng UDP", P.nFlows);
  cmd.AddValue ("range", "Tầm phủ r (m)", P.range);
  cmd.AddValue ("queueMax", "Q_max: kích thước hàng đợi MAC (gói)", P.queueMax);
  cmd.AddValue ("tHello", "Chu kỳ HELLO T_H (s)", P.tHello);
  cmd.AddValue ("tAck", "Thời gian chờ ACK T_ack (s)", P.tAck);
  cmd.AddValue ("tHold", "Thời gian giữ gói T_hold (s)", P.tHold);
  cmd.AddValue ("ttl", "TTL ban đầu", P.ttl);
  cmd.AddValue ("maxRetry", "Số lần chọn lại khi hết T_ack", P.maxRetry);
  cmd.AddValue ("letLow", "Ngưỡng LET sắp đứt (s)", P.letLow);
  cmd.AddValue ("letHigh", "Ngưỡng LET bền (s)", P.letHigh);
  cmd.AddValue ("letMax", "LET_max (s)", P.letMax);
  cmd.AddValue ("congThr", "Ngưỡng tắc nghẽn (phần của Q_max)", P.congThr);
  cmd.AddValue ("rGoal", "R_goal = R_fail", P.rGoal);
  cmd.AddValue ("w1", "Trọng số độ trễ", P.w1);
  cmd.AddValue ("w2", "Trọng số tiến về đích", P.w2);
  cmd.AddValue ("w3", "Trọng số liên kết yếu", P.w3);
  cmd.AddValue ("cHop", "Phạt mỗi chặng", P.cHop);
  cmd.AddValue ("dMax", "d_max (s)", P.dMax);
  cmd.AddValue ("alpha", "Tốc độ học α", P.alpha);
  cmd.AddValue ("alphaMode", "fixed hoặc visit (α = max(0.05, 1/(1+N)))", P.alphaMode);
  cmd.AddValue ("gamma", "Hệ số chiết khấu γ", P.gamma);
  cmd.AddValue ("initPen", "Phạt khởi tạo liên kết sắp đứt, tính theo phần của R_fail", P.initPen);
  cmd.AddValue ("qInit", "zero (mặc định, Q0 = 0) hoặc eta (so sánh)", P.qInit);
  cmd.AddValue ("epsilon", "ε của lần chạy này", P.epsilon);
  cmd.AddValue ("learn", "1 = cập nhật bảng Q", P.learn);
  cmd.AddValue ("qIn", "File bảng Q đầu vào (bỏ trống = khởi tạo)", P.qIn);
  cmd.AddValue ("qOut", "File bảng Q đầu ra", P.qOut);
  cmd.AddValue ("anim", "Ghi file XML để xem bằng NetAnim (bỏ trống = không ghi)", P.anim);
  cmd.AddValue ("decisionLog", "Ghi mỗi lần chọn next-hop (ứng viên, trạng thái, Q) ra file CSV", P.decisionLog);
  cmd.AddValue ("pathLog", "Ghi đường đi của từng gói dữ liệu tới đích ra file CSV", P.pathLog);
}

} // namespace fanetqrl
