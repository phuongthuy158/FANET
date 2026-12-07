#include "messages.h"

#include <cstring>

namespace fanetqrl
{

namespace
{

template <typename T>
void
Put (std::vector<uint8_t> &b, const T &v)
{
  const uint8_t *p = reinterpret_cast<const uint8_t *> (&v);
  b.insert (b.end (), p, p + sizeof (T));
}

template <typename T>
T
Get (const uint8_t *&p)
{
  T v;
  std::memcpy (&v, p, sizeof (T));
  p += sizeof (T);
  return v;
}

ns3::Ptr<ns3::Packet>
ToPacket (const std::vector<uint8_t> &b)
{
  return ns3::Create<ns3::Packet> (b.data (), b.size ());
}

} // namespace

ns3::Ptr<ns3::Packet>
EncodeHello (const HelloMsg &m)
{
  std::vector<uint8_t> b;
  Put<uint8_t> (b, MSG_HELLO);
  Put (b, m.id);
  Put (b, m.seq);
  Put (b, static_cast<float> (m.pos.x));
  Put (b, static_cast<float> (m.pos.y));
  Put (b, static_cast<float> (m.pos.z));
  Put (b, static_cast<float> (m.vel.x));
  Put (b, static_cast<float> (m.vel.y));
  Put (b, static_cast<float> (m.vel.z));
  Put (b, m.qlen);
  Put (b, m.tSent);
  return ToPacket (b);
}

ns3::Ptr<ns3::Packet>
EncodeData (const DataHdr &h)
{
  std::vector<uint8_t> b;
  Put<uint8_t> (b, MSG_DATA);
  Put (b, h.src);
  Put (b, h.dst);
  Put (b, h.prev);
  Put (b, h.flow);
  Put (b, h.seq);
  Put (b, h.ttl);
  Put (b, h.dpx);
  Put (b, h.dpy);
  Put (b, h.dpz);
  Put (b, h.tCreated);
  Put<uint8_t> (b, static_cast<uint8_t> (h.visited.size ()));
  for (uint16_t v : h.visited)
    Put (b, v);
  b.resize (b.size () + DATA_PAYLOAD, 0);
  return ToPacket (b);
}

ns3::Ptr<ns3::Packet>
EncodeAck (const AckMsg &m)
{
  std::vector<uint8_t> b;
  Put<uint8_t> (b, MSG_ACK);
  Put (b, m.key);
  Put (b, m.node);
  Put (b, m.v);
  Put (b, m.status);
  return ToPacket (b);
}

uint8_t
PeekType (const std::vector<uint8_t> &buf)
{
  return buf.empty () ? 0 : buf[0];
}

HelloMsg
DecodeHello (const std::vector<uint8_t> &buf)
{
  const uint8_t *p = buf.data () + 1;
  HelloMsg m;
  m.id = Get<uint16_t> (p);
  m.seq = Get<uint32_t> (p);
  m.pos.x = Get<float> (p);
  m.pos.y = Get<float> (p);
  m.pos.z = Get<float> (p);
  m.vel.x = Get<float> (p);
  m.vel.y = Get<float> (p);
  m.vel.z = Get<float> (p);
  m.qlen = Get<uint16_t> (p);
  m.tSent = Get<double> (p);
  return m;
}

DataHdr
DecodeData (const std::vector<uint8_t> &buf)
{
  const uint8_t *p = buf.data () + 1;
  DataHdr h;
  h.src = Get<uint16_t> (p);
  h.dst = Get<uint16_t> (p);
  h.prev = Get<uint16_t> (p);
  h.flow = Get<uint16_t> (p);
  h.seq = Get<uint32_t> (p);
  h.ttl = Get<uint8_t> (p);
  h.dpx = Get<float> (p);
  h.dpy = Get<float> (p);
  h.dpz = Get<float> (p);
  h.tCreated = Get<double> (p);
  uint8_t n = Get<uint8_t> (p);
  for (uint8_t k = 0; k < n; ++k)
    h.visited.push_back (Get<uint16_t> (p));
  return h;
}

AckMsg
DecodeAck (const std::vector<uint8_t> &buf)
{
  const uint8_t *p = buf.data () + 1;
  AckMsg m;
  m.key = Get<uint64_t> (p);
  m.node = Get<uint16_t> (p);
  m.v = Get<float> (p);
  m.status = Get<uint8_t> (p);
  return m;
}

} // namespace fanetqrl
