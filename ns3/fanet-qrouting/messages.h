/*
 * messages.h — Định dạng ba loại gói của giao thức (mục 2.1 của báo cáo):
 *   HELLO: định danh, số thứ tự, vị trí, vận tốc, độ dài hàng đợi, thời điểm phát
 *   DATA:  phần header bổ sung (đích, vị trí đích, TTL, prev, Visited) + 512 byte dữ liệu
 *   ACK:   mã gói, định danh nút xác nhận, V_j(D), cờ trạng thái
 */
#ifndef FANET_QRL_MESSAGES_H
#define FANET_QRL_MESSAGES_H

#include "ns3/packet.h"
#include "ns3/vector.h"

#include <cstdint>
#include <vector>

namespace fanetqrl
{

enum MsgType : uint8_t
{
  MSG_HELLO = 1,
  MSG_DATA = 2,
  MSG_ACK = 3
};

/** Cờ trạng thái trong ACK */
enum AckStatus : uint8_t
{
  ACK_CONTINUE = 0,   // j sẽ chuyển tiếp tiếp
  ACK_AT_DEST = 1,    // j là đích
  ACK_DROPPED = 2     // gói bị hủy tại j (hết TTL, trùng lặp)
};

const uint16_t NO_NODE = 0xFFFF;
const uint16_t PROTOCOL_PORT = 7000;
const uint32_t DATA_PAYLOAD = 512;

struct HelloMsg
{
  uint16_t id = 0;
  uint32_t seq = 0;
  ns3::Vector pos, vel;
  uint16_t qlen = 0;
  double tSent = 0;
};

struct DataHdr
{
  uint16_t src = 0, dst = 0, prev = NO_NODE;
  uint16_t flow = 0;
  uint32_t seq = 0;
  uint8_t ttl = 0;
  float dpx = 0, dpy = 0, dpz = 0;   // vị trí đích, ghi lúc tạo gói
  double tCreated = 0;
  std::vector<uint16_t> visited;

  /** Khóa duy nhất của gói: (luồng, số thứ tự) */
  uint64_t Key () const { return (static_cast<uint64_t> (flow) << 32) | seq; }
};

struct AckMsg
{
  uint64_t key = 0;
  uint16_t node = 0;
  float v = 0;       // V_j(D)
  uint8_t status = ACK_CONTINUE;
};

ns3::Ptr<ns3::Packet> EncodeHello (const HelloMsg &m);
ns3::Ptr<ns3::Packet> EncodeData (const DataHdr &h);
ns3::Ptr<ns3::Packet> EncodeAck (const AckMsg &m);

/** Đọc loại gói rồi nội dung. p trỏ ngay sau byte loại gói. */
uint8_t PeekType (const std::vector<uint8_t> &buf);
HelloMsg DecodeHello (const std::vector<uint8_t> &buf);
DataHdr DecodeData (const std::vector<uint8_t> &buf);
AckMsg DecodeAck (const std::vector<uint8_t> &buf);

} // namespace fanetqrl

#endif
