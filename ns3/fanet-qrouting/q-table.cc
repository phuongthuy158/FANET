#include "q-table.h"

#include "params.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <sstream>

namespace fanetqrl
{

QTable::Cell QTable::s_q[7][3][3][2];

double
QTable::InitValue (int eta, int l)
{
  if (P.qInit == "zero")
    {
      return 0.0;
    }
  double v = std::pow (P.gamma, eta) * P.rGoal;
  if (l == 0)
    {
      v -= P.initPen * P.rGoal;
    }
  return v;
}

void
QTable::Init ()
{
  for (int e = 0; e < 7; ++e)
    for (int d = 0; d < 3; ++d)
      for (int l = 0; l < 3; ++l)
        for (int c = 0; c < 2; ++c)
          s_q[e][d][l][c] = {InitValue (e, l), 0};
}

bool
QTable::Load (const std::string &file)
{
  std::ifstream in (file);
  if (!in)
    {
      return false;
    }
  std::string line;
  int count = 0;
  while (std::getline (in, line))
    {
      if (line.empty () || !std::isdigit (static_cast<unsigned char> (line[0])))
        continue;   // dòng tiêu đề hoặc dòng trống
      int e, dh, l, c;
      double q;
      unsigned long n = 0;
      char sep;
      std::istringstream ss (line);
      if (!(ss >> e >> sep >> dh >> sep >> l >> sep >> c >> sep >> q))
        continue;
      if (ss >> sep)
        ss >> n;
      if (e < 0 || e > 6 || dh < -1 || dh > 1 || l < 0 || l > 2 || c < 0 || c > 1)
        continue;
      s_q[e][dh + 1][l][c] = {q, static_cast<uint32_t> (n)};
      ++count;
    }
  return count == 126;
}

void
QTable::Save (const std::string &file)
{
  std::ofstream out (file);
  out << "eta,dh,l,c,q,n\n" << std::setprecision (10);
  for (int e = 0; e < 7; ++e)
    for (int d = 0; d < 3; ++d)
      for (int l = 0; l < 3; ++l)
        for (int c = 0; c < 2; ++c)
          out << e << "," << d - 1 << "," << l << "," << c << "," << s_q[e][d][l][c].q << ","
              << s_q[e][d][l][c].n << "\n";
}

double
QTable::Get (const StateKey &k)
{
  return s_q[k.eta][k.dh + 1][k.l][k.c].q;
}

void
QTable::Update (const StateKey &k, double target)
{
  Cell &cell = s_q[k.eta][k.dh + 1][k.l][k.c];
  double a = P.alpha;
  if (P.alphaMode == "visit")
    a = std::max (0.05, 1.0 / (1.0 + cell.n));
  cell.q += a * (target - cell.q);
  cell.n += 1;
}

} // namespace fanetqrl
