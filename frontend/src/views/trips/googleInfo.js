// 장소의 평점·리뷰·영업시간, 경로와 숙소 사진·홈페이지를 구글 지도에서 그때그때 받아 온다.
// 받은 내용은 저장하거나 AI에 보내지 않고, 화면에 구글 지도 출처를 표시한다.
import { FLIGHT } from './routeChoice.js'
import { distanceKm, normalizedPlaceName } from './placeIdentity.js'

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
const LODGING_FIELDS = ['displayName', 'location', 'types', 'photos', 'websiteURI', 'googleMapsURI']
const LODGING_TYPES = new Set([
  'lodging',
  'hotel',
  'hostel',
  'guest_house',
  'bed_and_breakfast',
  'motel',
  'resort_hotel',
  'extended_stay_hotel',
  'inn',
  'private_guest_room',
  'cottage',
  'japanese_inn',
  'budget_japanese_inn',
  'farmstay',
])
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

function point(location) {
  return { lat: location.lat(), lng: location.lng() }
}

// 일정의 관광지를 구글 장소로 찾는다. 이름 검색은 번호만 받아 비용이 들지 않게 한다.
export async function findPlace(
  maps,
  name,
  location,
  { fields = DETAIL_FIELDS, maxDistance = SAME_PLACE_KM, includedType } = {},
) {
  const { Place } = await maps.importLibrary('places')
  const { places } = await Place.searchByText({
    textQuery: name,
    fields: ['id'],
    locationBias: location,
    maxResultCount: 1,
    ...(includedType ? { includedType } : {}),
  })
  if (!places?.length) return null
  const { place } = await places[0].fetchFields({ fields })
  if (!place.location || distanceKm(point(place.location), location) > maxDistance) return null
  return place
}

// 같은 이름의 다른 지점이나 근처 호텔 사진을 쓰지 않도록 이름과 좌표를 확인한다.
export async function findLodgingDetails(maps, lodging, cityName) {
  const location = { lat: lodging.latitude, lng: lodging.longitude }
  if (!Number.isFinite(location.lat) || !Number.isFinite(location.lng)) return null
  const query = [lodging.name, cityName, lodging.address].filter(Boolean).join(' ')
  const place = await findPlace(maps, query, location, {
    fields: LODGING_FIELDS,
    maxDistance: 0.5,
    includedType: 'lodging',
  })
  if (!place?.types?.some((type) => LODGING_TYPES.has(type))) return null

  const name = normalizedPlaceName(lodging.name)
  const found = normalizedPlaceName(place.displayName)
  const distance = distanceKm(point(place.location), location)
  const sameName = name && name === found
  const similarName =
    Math.min(name.length, found.length) >= 4 && (name.includes(found) || found.includes(name))
  // 현지어와 번역 이름이 다르면 좌표가 매우 가까운 숙소만 인정한다.
  return sameName || (similarName && distance <= 0.15) || distance <= 0.04 ? place : null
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
