#include "state-estimator.h"

#include "params.h"

#include <algorithm>
#include <cmath>

namespace fanetqrl
{

double
ComputeLet (const ns3::Vector &dp, const ns3::Vector &dv)
{
  double a = dv.x * dv.x + dv.y * dv.y + dv.z * dv.z;
  double b = 2 * (dp.x * dv.x + dp.y * dv.y + dp.z * dv.z);
  double c = dp.x * dp.x + dp.y * dp.y + dp.z * dp.z - P.range * P.range;
  if (c > 0)
    return 0.0;              // đã ra khỏi vùng phủ
  if (a < 1e-12)
    return P.letMax;         // cùng vận tốc: không đứt do chuyển động
  double disc = b * b - 4 * a * c;
  double t = (-b + std::sqrt (std::max (0.0, disc))) / (2 * a);
  return std::min (std::max (t, 0.0), P.letMax);
}

int
HopEstimate (const ns3::Vector &a, const ns3::Vector &b)
{
  double d = ns3::CalculateDistance (a, b);
  return static_cast<int> (std::ceil (d / P.range - 1e-9));
}

Candidate
MakeCandidate (const Neighbor &n, const ns3::Vector &pi, const ns3::Vector &vi, uint16_t dst,
               const ns3::Vector &pd, double now)
{
  ns3::Vector pj = n.PositionAt (now);
  int hi = HopEstimate (pi, pd);
  int hj = (n.id == dst) ? 0 : std::max (1, HopEstimate (pj, pd));
  Candidate c;
  c.id = n.id;
  c.x.eta = std::min (hj, 6);
  c.x.dh = (hj < hi) ? 1 : (hj == hi ? 0 : -1);
  c.let = ComputeLet (pi - pj, vi - n.vel);
  c.x.l = (c.let < P.letLow) ? 0 : (c.let < P.letHigh ? 1 : 2);
  c.qlen = n.qlen;
  c.x.c = (n.qlen >= P.congThr * P.queueMax) ? 1 : 0;
  return c;
}

} // namespace fanetqrl
