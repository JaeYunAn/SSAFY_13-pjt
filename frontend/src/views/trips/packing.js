import { nightsOf } from './stays.js'

export function packingGroups(trip) {
  const abroad = trip.country_code && trip.country_code !== 'KR'
  const basics = ['신분증', '결제 수단', '휴대폰 충전기', '보조배터리']
  const daily = ['편한 신발', '접이식 우산']
  const extras = []
  if (abroad) basics.push('여권', '해외 데이터 준비', '멀티 어댑터')
  if (nightsOf(trip) > 0) daily.push('갈아입을 옷', '세면도구', '잠옷')
  if (trip.transport === '렌터카') extras.push('운전면허증', '렌터카 예약 내역')
  if (trip.transport === '대중교통') extras.push('교통카드 또는 승차권')
  if (['자연', '활동'].includes(trip.purpose)) extras.push('물병', '모자')
  if (trip.purpose === '쇼핑') extras.push('접이식 장바구니')
  if (trip.purpose === '문화') extras.push('관람 예약 내역')
  return { 필수품: basics, '옷과 생활용품': daily, '여행 맞춤': extras }
}

export function packingKey(user, trip) {
  return 'pumja:packing:v1:' + user + ':' + trip
}

export function readPacking(raw) {
  const data = raw ? JSON.parse(raw) : { checked: [], hidden: [], custom: [] }
  for (const key of ['checked', 'hidden', 'custom']) {
    if (!Array.isArray(data[key]) || !data[key].every((item) => typeof item === 'string'))
      throw new Error('준비물 기록을 읽지 못했어요.')
  }
  return data
}

export function packingProgress(items, checked) {
  const count = items.filter((item) => checked.includes(item)).length
  const percent = items.length ? Math.floor((count * 100) / items.length) : 0
  return { count, percent, stars: percent === 100 ? 3 : percent >= 60 ? 2 : percent >= 25 ? 1 : 0 }
}
