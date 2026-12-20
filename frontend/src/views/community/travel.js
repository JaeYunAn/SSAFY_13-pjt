const dateFormat = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Seoul' })

export function koreanDate(value = new Date()) {
  return dateFormat.format(new Date(value))
}

export function selectableTrips(trips, category, today = koreanDate()) {
  if (category === '후기') return trips.filter((trip) => trip.end_date < today)
  if (category === '코스') return trips.filter((trip) => trip.is_public)
  return []
}

export function schedulesByDay(schedules) {
  const groups = {}
  for (const item of schedules) (groups[item.date] ??= []).push(item)
  return groups
}
