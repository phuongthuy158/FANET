#!/usr/bin/env bash
# anim.sh — chạy một lần mô phỏng ngắn và ghi file XML để xem UAV bay bằng NetAnim.
# Chỉ để xem/chụp hình, không ảnh hưởng gì đến kết quả chọn tham số.
#
# Dùng: bash scripts/anim.sh [QROUTING|AODV|OLSR|OLSR_FAST] [thời gian (s), mặc định 60] [file bảng Q]
#   bash scripts/anim.sh                          # Q-routing, bảng Q = 0 (chưa học)
#   bash scripts/anim.sh QROUTING 60 duong/dan/q.csv   # Q-routing với bảng Q đã học
#   bash scripts/anim.sh AODV
# Kết quả: ~/fanet-qrl/anim/<giao thức>.xml  (mở bằng NetAnim: File > Open)
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NS3="${NS3:-$HOME/fanet/ns-3.36.1}"
PROTO="${1:-QROUTING}"
TIME="${2:-60}"
QIN="${3:-}"

# luồng dữ liệu bắt đầu sau warmup = 20 s, nên cần chạy lâu hơn mới thấy gói dữ liệu
awk "BEGIN{exit !($TIME > 30)}" || { echo "Thoi gian phai > 30 s (du lieu bat dau sau 20 s)"; exit 1; }

BIN="$(ls -t "$NS3"/build/scratch/fanet-qrouting/*fanet-qrouting 2>/dev/null | head -1 || true)"
[ -n "$BIN" ] || { echo "Chua bien dich. Chay: bash scripts/install.sh"; exit 1; }

mkdir -p "$REPO/anim"
OUT="$REPO/anim/${PROTO}.xml"
ARGS=(--protocol="$PROTO" --simTime="$TIME" --anim="$OUT" --learn=0 --epsilon=0)
PATHS="$REPO/anim/${PROTO}_duong_di.csv"
ARGS+=(--pathLog="$PATHS")
[ "$PROTO" = "QROUTING" ] && ARGS+=(--decisionLog="$REPO/anim/QROUTING_quyet_dinh.csv")
if [ -n "$QIN" ]; then
  [ -f "$QIN" ] || { echo "Khong thay bang Q: $QIN"; exit 1; }
  ARGS+=(--qIn="$(realpath "$QIN")")
fi

echo "Dang chay $PROTO trong $TIME s ..."
LD_LIBRARY_PATH="$NS3/build/lib" "$BIN" "${ARGS[@]}" | tail -2
echo "Xong: $OUT ($(du -h "$OUT" | cut -f1))"
if [ -f "$PATHS" ]; then
  echo "Duong di cua tung goi: $PATHS. Vai goi dau tien (sau giay 20):"
  awk -F, 'NR>1 && $1>=20 && $6>=2' "$PATHS" | head -8 | \
    awk -F, '{printf "  giay %.2f: luong %s, UAV %s, %s chang, %.1f ms\n", $1, $2, $8, $6, $7}' || true
fi
echo "Mo bang NetAnim: File > Open > chon file tren."
