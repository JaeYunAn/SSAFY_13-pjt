// 일정 생성 기준은 docs/spec.md의 하루 방문 수와 후보 제한을 따른다.
export function scheduleCapacity(trip, total, restaurants) {
  const days = (Date.parse(trip.end_date) - Date.parse(trip.start_date)) / 86400000 + 1
  const pace = trip.preferences?.pace
  const daily = pace === '여유롭게' ? 3 : pace === '알차게' ? 5 : 4
  const target = daily * days
  const sights = Math.max(0, total - restaurants)
  const limit = 30
  // 맛집도 후보 자리를 차지한다. 실제 방문 수는 영업시간과 동선에 따라 더 적을 수 있다.
  const available = Math.min(sights, limit - Math.min(restaurants, 8))
  return {
    days,
    daily,
    target,
    sights,
    available,
    limited: available < sights,
    short: available < target,
  }
}
