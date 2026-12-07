#include "neighbor-table.h"

#include "params.h"

namespace fanetqrl
{

ns3::Vector
Neighbor::PositionAt (double now) const
{
  double dt = now - tHello;
  return ns3::Vector (pos.x + vel.x * dt, pos.y + vel.y * dt, pos.z + vel.z * dt);
}

void
NeighborTable::OnHello (const HelloMsg &m)
{
  Neighbor n;
  n.id = m.id;
  n.pos = m.pos;
  n.vel = m.vel;
  n.qlen = m.qlen;
  n.tHello = m.tSent;
  m_nb[n.id] = n;
}

void
NeighborTable::Purge (double now)
{
  for (auto it = m_nb.begin (); it != m_nb.end ();)
    {
      if (now - it->second.tHello > 3 * P.tHello)
        it = m_nb.erase (it);
      else
        ++it;
    }
}

const Neighbor *
NeighborTable::Find (uint16_t id) const
{
  auto it = m_nb.find (id);
  return it == m_nb.end () ? nullptr : &it->second;
}

} // namespace fanetqrl
