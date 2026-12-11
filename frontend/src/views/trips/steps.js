// 여행 조건과 여행지를 저장한 뒤에 갈 화면을 정한다.

export const needsLodging = (startDate, endDate, preferences) =>
  (!startDate || startDate !== endDate) && preferences.lodging_status !== '정했어요'

export function nextStep(trip) {
  let name = 'trip-recommend'
  if (trip.destination) {
    const { start_date, end_date, preferences } = trip
    name = needsLodging(start_date, end_date, preferences) ? 'trip-lodging' : 'trip-schedule'
  }
  return { name, params: { id: trip.id } }
}
