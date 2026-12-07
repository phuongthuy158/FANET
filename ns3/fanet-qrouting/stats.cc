#include "stats.h"

#include <algorithm>
#include <cmath>
#include <iomanip>

namespace fanetqrl
{

Stats S;

bool
Stats::Deliver (uint64_t key, double delay, uint32_t hops)
{
  if (delivered.count (key))
    return false;
  delivered.insert (key);
  ++received;
  delays.push_back (delay);
  hopsSum += hops;
  return true;
}

void
Stats::PrintCsv (std::ostream &os) const
{
  double pdr = generated ? double (received) / generated : 0.0;
  double dMean = 0, dP95 = 0;
  if (!delays.empty ())
    {
      std::vector<double> d = delays;
      std::sort (d.begin (), d.end ());
      for (double x : d)
        dMean += x;
      dMean /= d.size ();
      dP95 = d[std::min (d.size () - 1, static_cast<size_t> (std::ceil (0.95 * d.size ())) - 1)];
    }
  uint64_t ctrl = helloSent + ackSent + routingCtrl;
  double rx = std::max<uint64_t> (received, 1);
  os << "generated,received,pdr,delayMeanMs,delayP95Ms,ctrlPkts,nro,ackTimeouts,breakRate,"
        "avgHops,dropTtl,dropHold,dropRetry,dropDup,qUpdates,lateAcks\n";
  os << generated << "," << received << "," << std::fixed << std::setprecision (6) << pdr << ","
     << std::setprecision (3) << dMean * 1000 << "," << dP95 * 1000 << "," << ctrl << ","
     << std::setprecision (4) << ctrl / rx << "," << ackTimeouts << "," << ackTimeouts / rx << ","
     << (received ? double (hopsSum) / received : 0.0) << "," << dropTtl << "," << dropHold << ","
     << dropRetry << "," << dropDup << "," << qUpdates << "," << lateAcks << std::endl;
}

} // namespace fanetqrl
