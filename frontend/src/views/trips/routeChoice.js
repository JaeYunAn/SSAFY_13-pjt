// 두 곳 사이의 이동 방법 중 하나를 추천한다. 기준은 docs/spec.md 5번의 "이동 방법"에 있다.

export const MODE_NAMES = {
  walk: '도보',
  bicycle: '자전거',
  transit: '대중교통',
  taxi: '택시',
}
// 설문에 답하지 않았을 때 한 번에 걷는 시간(분). backend/trips/routes.py와 같은 값이다.
// 이 시간 안에 걸어갈 구간은 아래에서 도보를 추천하므로, 서버는 그 구간에 ODsay를 부르지 않는다.
const DEFAULT_WALK_LIMIT = 15
const NO_TRANSIT_WALK = 30 // 대중교통이 없을 때 이만큼까지는 걷는다.
const TAXI_GROUP = 3 // 이 인원부터 택시 요금을 나눠 내면 대중교통과 비슷해진다.
const TAXI_FARE_RATIO = 1.5 // 택시 요금이 대중교통의 이 배 안이면 "비슷하다"고 본다.
const TAXI_SAVES = 20 // 예산이 넉넉할 때 택시가 이만큼(분) 빠르면 택시
const ROOMY_BUDGET = 150000 // 1인 하루 예산(원)이 이 이상이면 넉넉하다.
const BICYCLE_MAX = 20 // 자전거는 이 시간(분) 안일 때만 권한다.
const BICYCLE_SAVES = 5
// 서버가 비행기로 어림잡은 대중교통의 detail. backend/trips/routes.py의 FLIGHT_DETAIL과 같은 값이다.
export const FLIGHT = '비행기'

// 1인 하루 예산. 예산이 없으면 null
export function dailyBudget(trip) {
  if (trip.budget === null || trip.budget === undefined) return null
  const days = Math.round((new Date(trip.end_date) - new Date(trip.start_date)) / 86400000) + 1
  return Math.floor(trip.budget / Math.max(trip.people, 1) / Math.max(days, 1))
}

// options는 이동 방법 API의 options다. { mode, label, reason }을 돌려준다.
export function chooseMode(options, trip) {
  const by = Object.fromEntries(options.map((option) => [option.mode, option]))
  const { walk, bicycle, transit, taxi } = by
  const preferences = trip.preferences ?? {}
  const walkLimit = preferences.walk_limit_minutes || DEFAULT_WALK_LIMIT
  const pick = (mode, reason) => ({ mode, label: MODE_NAMES[mode], reason })

  const known = (value) => typeof value === 'number'

  if (known(walk?.minutes) && walk.minutes <= walkLimit) {
    return pick('walk', `걸어서 ${walk.minutes}분으로, 한 번에 걷는 시간(${walkLimit}분) 안입니다.`)
  }
  if (transit?.detail === FLIGHT && known(transit.minutes)) {
    return { mode: 'transit', label: '비행기', reason: '먼 거리라 비행기로 가는 것을 권합니다.' }
  }
  if (trip.transport === '렌터카') {
    return { mode: 'taxi', label: '자동차(렌터카)', reason: '렌터카로 다니는 여행입니다.' }
  }
  if (!known(transit?.minutes)) {
    if (known(walk?.minutes) && walk.minutes <= NO_TRANSIT_WALK) {
      return pick('walk', '대중교통 경로가 없고 걸어서 갈 만한 거리입니다.')
    }
    return pick('taxi', '대중교통 경로가 없습니다.')
  }
  if (
    trip.people >= TAXI_GROUP &&
    known(taxi?.fare) &&
    known(transit.fare) &&
    taxi.fare <= transit.fare * TAXI_FARE_RATIO
  ) {
    return pick('taxi', `일행이 ${trip.people}명이라 택시 요금이 대중교통과 비슷합니다.`)
  }
  const budget = dailyBudget(trip)
  const saves = known(taxi?.minutes) ? transit.minutes - taxi.minutes : 0
  if (budget !== null && budget >= ROOMY_BUDGET && saves >= TAXI_SAVES) {
    return pick('taxi', `예산이 넉넉하고 택시가 ${saves}분 빠릅니다.`)
  }
  if (
    known(bicycle?.minutes) &&
    !preferences.accessibility?.length &&
    bicycle.minutes <= BICYCLE_MAX &&
    bicycle.minutes + BICYCLE_SAVES <= transit.minutes
  ) {
    return pick('bicycle', `자전거로 ${bicycle.minutes}분이라 대중교통보다 빠릅니다.`)
  }
  return pick('transit', '예산을 아끼면서 갈 수 있는 방법입니다.')
}

export function formatMinutes(minutes) {
  if (minutes === null || minutes === undefined) return '경로 없음'
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  if (!hours) return `${rest}분`
  return rest ? `${hours}시간 ${rest}분` : `${hours}시간`
}

export function formatFare(option) {
  if (option.fare_text) return option.fare_text
  if (option.fare === null || option.fare === undefined) return '요금 확인 필요'
  if (option.fare === 0) return '무료'
  return new Intl.NumberFormat('ko-KR').format(option.fare) + '원'
}
