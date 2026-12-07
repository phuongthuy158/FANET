/*
 * q-table.h — Bảng Q dùng chung: 7 (η) x 3 (Δh) x 3 (ℓ) x 2 (c) = 126 ô.
 * Khởi tạo, đọc/ghi file và luật cập nhật (mục 2.2.3 của báo cáo).
 * Mọi nút dùng chung một bảng (học tập trung, thực thi phân tán).
 */
#ifndef FANET_QRL_Q_TABLE_H
#define FANET_QRL_Q_TABLE_H

#include <cstdint>
#include <string>

namespace fanetqrl
{

/** Chỉ số một ô của bảng Q (vector đặc trưng x_ij đã rời rạc hóa). */
struct StateKey
{
  int eta;  // 0..6: số chặng ước lượng còn lại từ j đến đích (0 khi j là đích)
  int dh;   // -1, 0, +1: lùi xa / đi ngang / tiến gần đích
  int l;    // 0, 1, 2: liên kết sắp đứt / trung bình / bền
  int c;    // 0, 1: j không tắc / đang tắc
};

class QTable
{
public:
  /** Khởi tạo theo qInit: zero (mặc định) -> Q0 = 0 mọi ô; eta (chỉ để so sánh) -> γ^η R_goal − initPen·R_fail·1[ℓ = 0]. */
  static void Init ();
  /** Đọc file CSV 126 dòng eta,dh,l,c,q,n. Trả về false nếu thiếu ô. */
  static bool Load (const std::string &file);
  static void Save (const std::string &file);
  static double Get (const StateKey &k);
  /** Q ← Q + α (target − Q); α cố định hoặc giảm theo số lần thăm ô. */
  static void Update (const StateKey &k, double target);

private:
  struct Cell
  {
    double q;
    uint32_t n;   // số lần ô đã được cập nhật
  };
  static Cell s_q[7][3][3][2];
  static double InitValue (int eta, int l);
};

} // namespace fanetqrl

#endif
