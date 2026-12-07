#include "reward.h"

#include "params.h"

#include <algorithm>

namespace fanetqrl
{

double
NormalReward (double delay, int dh, double let, uint32_t qlen)
{
  // qlen không còn dùng trong phần thưởng: mức tắc nghẽn chỉ nằm trong trạng thái (bit c)
  (void) qlen;
  return -P.w1 * std::min (delay / P.dMax, 1.0) + P.w2 * dh -
         P.w3 * (1.0 - std::min (let, P.letMax) / P.letMax) - P.cHop;
}

double
GoalTarget ()
{
  return P.rGoal;
}

double
FailTarget ()
{
  return -P.rGoal;
}

double
ContinueTarget (double delay, int dh, double let, uint32_t qlen, double vNext)
{
  return NormalReward (delay, dh, let, qlen) + P.gamma * vNext;
}

} // namespace fanetqrl
