// 여행 조건과 여행지를 저장한 뒤에 갈 화면을 정한다.

export const needsLodging = (startDate, endDate, preferences) =>
  (!startDate || startDate !== endDate) && preferences.lodging_status !== '정했어요'

// 일정을 모두 정한 회원은 추천을 건너뛰고 일정부터 넣는다 (Q11).
export function nextStep(trip, hasAllSchedules = false) {
  let name = 'trip-recommend'
  if (trip.destination && hasAllSchedules) name = 'trip-schedule'
  else if (trip.destination) {
    const { start_date, end_date, preferences } = trip
    name = needsLodging(start_date, end_date, preferences) ? 'trip-lodging' : 'trip-schedule'
  }
  return { name, params: { id: trip.id } }
}
