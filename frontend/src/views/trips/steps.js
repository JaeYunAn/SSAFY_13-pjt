// 여행 조건과 여행지를 저장한 뒤에 갈 화면을 정한다.

export const needsLodging = (startDate, endDate, preferences) =>
  (!startDate || startDate !== endDate) && preferences.lodging_status !== '정했어요'

// 일정을 모두 정한 회원은 추천을 건너뛰고 일정부터 넣는다 (Q11).
// 숙소를 고를 필요가 없으면 일정 화면에 들어가자마자 AI가 일정을 짠다(auto).
export function nextStep(trip, hasAllSchedules = false) {
  if (!trip.destination) return { name: 'trip-recommend', params: { id: trip.id } }
  if (hasAllSchedules) return { name: 'trip-schedule', params: { id: trip.id } }
  const { start_date, end_date, preferences } = trip
  if (needsLodging(start_date, end_date, preferences)) {
    return { name: 'trip-lodging', params: { id: trip.id } }
  }
  return { name: 'trip-schedule', params: { id: trip.id }, query: { auto: '1' } }
}
