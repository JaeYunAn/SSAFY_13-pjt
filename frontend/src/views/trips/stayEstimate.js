// API의 1박 요금은 필요한 객실 수가 이미 반영된 일행 전체 금액이다.
export function stayEstimate(start, end, nightly) {
  const nights = (Date.parse(end) - Date.parse(start)) / 86400000
  if (!Number.isInteger(nights) || nights <= 0) return { nights: 0, total: null }
  return { nights, total: nightly == null ? null : nightly * nights }
}
