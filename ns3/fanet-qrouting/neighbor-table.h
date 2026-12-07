/*
 * neighbor-table.h — Mô-đun ① phát hiện láng giềng: bảng láng giềng cập nhật từ HELLO.
 * Láng giềng bị xóa khi không nghe HELLO trong 3·T_H, hoặc khi mô-đun ⑤ báo liên kết đứt.
 */
#ifndef FANET_QRL_NEIGHBOR_TABLE_H
#define FANET_QRL_NEIGHBOR_TABLE_H

#include "messages.h"

#include "ns3/vector.h"

#include <cstdint>
#include <map>

namespace fanetqrl
{

struct Neighbor
{
  uint16_t id;
  ns3::Vector pos, vel;   // lúc phát HELLO
  uint32_t qlen;          // độ dài hàng đợi lúc phát HELLO
  double tHello;          // thời điểm phát HELLO

  /** Vị trí ngoại suy tới thời điểm now theo vận tốc trong HELLO. */
  ns3::Vector PositionAt (double now) const;
};

class NeighborTable
{
public:
  void OnHello (const HelloMsg &m);
  /** Xóa láng giềng không nghe HELLO trong 3·T_H. */
  void Purge (double now);
  void Remove (uint16_t id) { m_nb.erase (id); }
  const Neighbor *Find (uint16_t id) const;
  const std::map<uint16_t, Neighbor> &All () const { return m_nb; }

private:
  std::map<uint16_t, Neighbor> m_nb;
};

} // namespace fanetqrl

#endif
