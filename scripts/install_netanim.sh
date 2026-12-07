#!/usr/bin/env bash
# install_netanim.sh — cài chương trình NetAnim (giao diện xem mô phỏng) đi kèm ns-allinone-3.36.1.
# Chỉ cần chạy một lần. Cần Windows 11 (hoặc Windows 10 bản mới có WSLg) để WSL hiện được cửa sổ.
# Dùng: bash scripts/install_netanim.sh [thư mục ns-allinone, mặc định ~/fanet/ns-allinone-3.36.1]
set -euo pipefail
ALLIN="${1:-$HOME/fanet/ns-allinone-3.36.1}"

if [ ! -d "$ALLIN" ]; then
  TAR="$HOME/ns-allinone-3.36.1.tar.bz2"
  [ -f "$TAR" ] || { echo "Khong thay $ALLIN va $TAR"; exit 1; }
  echo "Giai nen netanim tu $TAR ..."
  mkdir -p "$HOME/fanet"
  tar -xjf "$TAR" -C "$HOME/fanet" --wildcards "ns-allinone-3.36.1/netanim-*"
fi

NA="$(ls -d "$ALLIN"/netanim-* | head -1)"
echo "Cai thu vien Qt5 (can mat khau sudo) ..."
sudo apt-get update -qq
sudo apt-get install -y qtbase5-dev qt5-qmake qtbase5-dev-tools >/dev/null

cd "$NA"
qmake NetAnim.pro >/dev/null
make -j"$(nproc)" >/dev/null
echo "Xong. Mo NetAnim bang lenh: $NA/NetAnim"
