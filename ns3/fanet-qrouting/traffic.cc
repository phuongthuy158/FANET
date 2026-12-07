#include "traffic.h"

#include "params.h"

#include "ns3/random-variable-stream.h"

using namespace ns3;

namespace fanetqrl
{

std::vector<Flow>
MakeFlows ()
{
  Ptr<UniformRandomVariable> pick = CreateObject<UniformRandomVariable> ();
  pick->SetStream (3000);
  Ptr<UniformRandomVariable> jitter = CreateObject<UniformRandomVariable> ();
  jitter->SetStream (3001);
  std::vector<Flow> flows;
  for (uint32_t f = 0; f < P.nFlows; ++f)
    {
      uint32_t src = pick->GetInteger (0, P.nNodes - 1);
      uint32_t dst = pick->GetInteger (0, P.nNodes - 1);
      while (dst == src)
        dst = pick->GetInteger (0, P.nNodes - 1);
      Flow fl;
      fl.id = static_cast<uint16_t> (f);
      fl.src = src;
      fl.dst = dst;
      fl.tStart = P.warmup + jitter->GetValue (0.0, 1.0);
      fl.tStop = P.simTime - 1.0;
      flows.push_back (fl);
    }
  return flows;
}

} // namespace fanetqrl
