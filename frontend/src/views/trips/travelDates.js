const colors = ['#28654d', '#325d94', '#924925', '#75518e', '#096870']

export function routeStyle(index) {
  return { '--route-color': colors[Math.max(0, index) % colors.length] }
}

// 날짜만 있는 ISO 문자열은 UTC 기준으로 계산해 현지 시차와 서머타임 영향을 피한다.
export function travelDates(trip) {
  if (!trip?.start_date || !trip.end_date) return []
  const dates = []
  const end = Date.parse(trip.end_date)
  for (let day = Date.parse(trip.start_date); day <= end; day += 86400000) {
    dates.push(new Date(day).toISOString().slice(0, 10))
  }
  return dates
}
