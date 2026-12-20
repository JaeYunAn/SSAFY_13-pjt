// 일정 생성 기준은 docs/spec.md 6번의 하루 방문 수와 후보 수를 따른다 (backend/trips/schedule_ai.py).
// nearbySights는 근교 여행지(같은 나라, 100km 안)의 관광지 수다. 설문 Q41에서 넣기나 숙소 옮기기를
// 골랐을 때만 센다. 숙소를 옮기며 여러 도시에 묵으면 total과 restaurants는 도시마다 센 수를 더한 값이다.
export function scheduleCapacity(trip, total, restaurants, nearbySights = 0) {
  const days = (Date.parse(trip.end_date) - Date.parse(trip.start_date)) / 86400000 + 1
  const pace = trip.preferences?.pace
  const daily = pace === '여유롭게' ? 3 : pace === '알차게' ? 5 : 4
  const target = daily * days
  const sights = Math.max(0, total - restaurants)
  // 후보는 기본 30곳이고, 여행이 길면 날짜 × 하루 관광지 수 + 맛집 8곳까지(최대 60곳) 늘린다.
  const limit = Math.min(60, Math.max(30, target + 8))
  // 맛집도 후보 자리를 차지한다. 실제 방문 수는 영업시간과 동선에 따라 더 적을 수 있다.
  const meals = Math.min(restaurants, 8)
  const available = Math.min(sights, limit - meals)
  const dayTrip = ['넣기', '숙소 옮기기'].includes(trip.preferences?.day_trip)
  // 근교는 남은 자리를 채우되 적어도 이틀치는 보여 준다.
  const room = Math.min(Math.max(limit - available - meals, daily * 2), 60 - available - meals)
  const nearby = dayTrip ? Math.min(nearbySights, Math.max(room, 0)) : 0
  return {
    days,
    daily,
    target,
    sights,
    available,
    nearby,
    dayTrip,
    limited: available < sights,
    short: available + nearby < target,
  }
}
