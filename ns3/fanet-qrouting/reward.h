/*
 * reward.h — Hàm phần thưởng (mục 2.2.2 của báo cáo) và giá trị đích của luật cập nhật Q.
 *   j là đích:            R_goal
 *   mất gói / hết T_ack:  −R_fail
 *   còn lại:              R_normal + γ·V_j(D),
 *   R_normal = −w1·d/d_max + w2·Δh − w3·(1 − LET/LET_max) − c_hop
 */
#ifndef FANET_QRL_REWARD_H
#define FANET_QRL_REWARD_H

#include <cstdint>

namespace fanetqrl
{

double NormalReward (double delay, int dh, double let, uint32_t qlen);
double GoalTarget ();
double FailTarget ();
double ContinueTarget (double delay, int dh, double let, uint32_t qlen, double vNext);

} // namespace fanetqrl

#endif
