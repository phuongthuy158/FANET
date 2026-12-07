#!/usr/bin/env bash
# install.sh — chép mã nguồn giao thức vào NS-3 và biên dịch.
# Dùng: bash scripts/install.sh [đường dẫn NS-3, mặc định ~/fanet/ns-3.36.1]
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NS3="${1:-$HOME/fanet/ns-3.36.1}"

[ -x "$NS3/ns3" ] || { echo "Khong thay NS-3 tai $NS3"; exit 1; }

# bản cũ một file (nếu có) trùng tên chương trình: bỏ đi
rm -f "$NS3/scratch/fanet-qrouting.cc"
rm -rf "$NS3/scratch/fanet-qrouting"
cp -r "$REPO/ns3/fanet-qrouting" "$NS3/scratch/"

cd "$NS3"
./ns3 configure --build-profile=release --enable-examples \
  --enable-modules="wifi;mobility;internet;applications;aodv;olsr;flow-monitor;netanim" >/dev/null
./ns3 build fanet-qrouting
echo "Xong. Kiem tra: cd $REPO/experiments/tuning && python3 tune.py check"
