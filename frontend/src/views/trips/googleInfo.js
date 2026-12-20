// 해외 여행의 평점·리뷰·영업시간과 경로를 구글 지도에서 그때그때 받아 온다.
// 구글 약관에 따라 받은 내용은 저장하지 않고, AI에 보내지 않으며, 구글 지도 위에만 보여 준다.
import { FLIGHT } from './routeChoice'

const SAME_PLACE_KM = 1 // 이름으로 찾은 곳이 이보다 멀면 다른 곳으로 본다.
const NEARBY_RADIUS = 800 // 근처 식당을 찾는 반경(m)
export const GOOD_RATING = 4.0
export const ENOUGH_REVIEWS = 50
const DETAIL_FIELDS = [
  'displayName',
  'location',
  'rating',
  'userRatingCount',
  'regularOpeningHours',
  'reviews',
  'googleMapsURI',
]
const NEARBY_FIELDS = [
  'id',
  'displayName',
  'location',
  'rating',
  'userRatingCount',
  'regularOpeningHours',
  'googleMapsURI',
]
const ROUTE_FIELDS = ['durationMillis', 'distanceMeters', 'legs', 'travelAdvisory']
const WEEK = 7 * 24 * 60

function km(a, b) {
  const rad = Math.PI / 180
  const half =
    Math.sin(((b.lat - a.lat) * rad) / 2) ** 2 +
    Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(((b.lng - a.lng) * rad) / 2) ** 2
  return 6371 * 2 * Math.asin(Math.sqrt(half))
}

function point(location) {
  return { lat: location.lat(), lng: location.lng() }
}

// 일정의 관광지를 구글 장소로 찾는다. 이름 검색은 번호만 받아 비용이 들지 않게 한다.
export async function findPlace(maps, name, location) {
  const { Place } = await maps.importLibrary('places')
  const { places } = await Place.searchByText({
    textQuery: name,
    fields: ['id'],
    locationBias: location,
    maxResultCount: 1,
  })
  if (!places?.length) return null
  const { place } = await places[0].fetchFields({ fields: DETAIL_FIELDS })
  if (!place.location || km(point(place.location), location) > SAME_PLACE_KM) return null
  return place
}

// 식사 시간에 문을 열고 평이 좋은 근처 식당. 평점이 높은 순으로 3곳
export async function nearbyRestaurants(maps, location, date, start, end) {
  const { Place } = await maps.importLibrary('places')
  const { places } = await Place.searchNearby({
    locationRestriction: { center: location, radius: NEARBY_RADIUS },
    includedPrimaryTypes: ['restaurant'],
    maxResultCount: 10,
    fields: NEARBY_FIELDS,
  })
  return (places ?? [])
    .filter(
      (place) =>
        place.rating >= GOOD_RATING &&
        place.userRatingCount >= ENOUGH_REVIEWS &&
        openDuring(place.regularOpeningHours, date, start, end) !== false,
    )
    .sort((a, b) => b.rating - a.rating || b.userRatingCount - a.userRatingCount)
    .slice(0, 3)
}

function minutesOf(time) {
  const [hour, minute] = time.split(':').map(Number)
  return hour * 60 + minute
}

function weekMinutes(at) {
  return at.day * 24 * 60 + (at.hour ?? at.hours ?? 0) * 60 + (at.minute ?? at.minutes ?? 0)
}

// 일정 시간 내내 문을 여는지. 영업시간을 모르면 undefined
export function openDuring(hours, date, start, end) {
  const periods = hours?.periods
  if (!periods?.length) return undefined
  const day = new Date(`${date}T00:00`).getDay() // 0이 일요일
  const visitStart = day * 24 * 60 + minutesOf(start)
  const visitEnd = day * 24 * 60 + minutesOf(end)
  return periods.some((period) => {
    if (!period.close) return true // 24시간 영업
    const open = weekMinutes(period.open)
    let close = weekMinutes(period.close)
    if (close <= open) close += WEEK
    return [0, WEEK].some((shift) => open <= visitStart + shift && visitEnd + shift <= close)
  })
}

function ceilMinutes(millis) {
  return Math.max(1, Math.ceil(millis / 60000))
}

function lineNames(route) {
  const names = []
  for (const leg of route.legs ?? []) {
    for (const step of leg.steps ?? []) {
      const line = step.transitDetails?.transitLine
      const name = line?.shortName || line?.name
      if (name && names.at(-1) !== name) names.push(name)
    }
  }
  return names.join(' → ')
}

function fareText(route) {
  const fare = route.travelAdvisory?.transitFare
  if (!fare?.currencyCode) return ''
  const amount = Number(fare.units ?? 0) + (fare.nanos ?? 0) / 1e9
  return new Intl.NumberFormat('ko-KR', { style: 'currency', currency: fare.currencyCode }).format(
    amount,
  )
}

async function computeRoute(Route, start, goal, travelMode) {
  const { routes } = await Route.computeRoutes({
    origin: start,
    destination: goal,
    travelMode,
    fields: ROUTE_FIELDS,
  })
  return routes?.[0] ?? null
}

// 서버가 거리로 추정한 값(options)을 구글 경로로 바꾼다. 실패한 수단은 추정을 그대로 둔다.
// 구글 대중교통은 비행기를 모르므로, 서버의 비행기 추정이 더 빠르면 비행기 추정을 그대로 둔다.
export async function googleRouteOptions(maps, start, goal, options, people) {
  const { Route } = await maps.importLibrary('routes')
  const modes = { transit: 'TRANSIT', walk: 'WALKING', taxi: 'DRIVING' }
  const found = await Promise.allSettled(
    Object.values(modes).map((mode) => computeRoute(Route, start, goal, mode)),
  )
  const routes = Object.fromEntries(Object.keys(modes).map((name, index) => [name, found[index]]))
  return options.map((option) => {
    const result = routes[option.mode]
    if (!result || result.status === 'rejected') return option
    const route = result.value
    const flight = option.mode === 'transit' && option.detail === FLIGHT
    if (!route) {
      if (option.mode !== 'transit' || flight) return option
      return { ...option, minutes: null, source: 'Google', note: '대중교통 경로가 없습니다.' }
    }
    const minutes = ceilMinutes(route.durationMillis)
    if (flight && minutes >= option.minutes) return option
    const changed = { ...option, minutes, source: 'Google' }
    if (option.mode === 'transit') {
      const fare = fareText(route)
      changed.detail = lineNames(route)
      changed.fare_text = fare ? `1명 ${fare}${people > 1 ? ` × ${people}명` : ''}` : ''
      changed.note = '지금 출발 기준입니다.'
    }
    if (option.mode === 'taxi') changed.note = '자동차 시간입니다. 택시 요금은 확인이 필요합니다.'
    return changed
  })
}
