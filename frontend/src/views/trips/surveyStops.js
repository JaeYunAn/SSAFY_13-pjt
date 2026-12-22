// 설문에서 고르는 여러 도시와 박 수(API 17·20의 stay_plan). 저장하면 숙소 구간이 된다.
// 도시 줄은 { key, destination, nights, main }이다. main인 줄은 대표 여행지 줄이고, 도시는 위의
// 여행지 칸을 따른다(destination은 비워 둔다). 줄이 없으면 대표 여행지 한 곳에만 묵는다.
// 날짜는 'YYYY-MM-DD' 글자다.

export const MAX_STOPS = 10 // 서버의 MAX_STAYS와 같다.

const DAY = 24 * 60 * 60 * 1000
let lastKey = 0
const newKey = () => ++lastKey

const isNights = (value) => Number.isInteger(value) && value >= 1

// 두 날짜 사이의 박 수. 날짜가 비었거나 종료일이 더 빠르면 null
export function tripNights(start, end) {
  if (!start || !end || end < start) return null
  return Math.round((Date.parse(end) - Date.parse(start)) / DAY)
}

export const addNights = (start, nights) =>
  new Date(Date.parse(start) + nights * DAY).toISOString().slice(0, 10)

// 적은 박 수의 합계. 비었거나 잘못 적은 칸은 빼고 더한다.
export const stopsTotal = (stops) =>
  stops.reduce((sum, stop) => sum + (isNights(stop.nights) ? stop.nights : 0), 0)

export const nightsReady = (stops) =>
  stops.length > 0 && stops.every((stop) => isNights(stop.nights))

// 임시 저장이나 저장한 여행에서 줄을 다시 만든다. 대표 줄은 꼭 하나다.
export function restoreStops(saved) {
  if (!Array.isArray(saved) || saved.length < 2) return []
  const mainAt = Math.max(
    0,
    saved.findIndex((stop) => stop?.main),
  )
  return saved.slice(0, MAX_STOPS).map((stop, index) => ({
    key: newKey(),
    destination: index !== mainAt && Number.isInteger(stop?.destination) ? stop.destination : null,
    nights: isNights(stop?.nights) ? stop.nights : '',
    main: index === mainAt,
  }))
}

// 저장한 여행의 숙소 구간(API 46)을 줄로 바꾼다. 대표 여행지와 같은 첫 구간이 대표 줄이다.
export function stopsOf(trip) {
  const stays = trip?.stays ?? []
  const mainAt = stays.findIndex((stay) => stay.destination === trip.destination)
  return restoreStops(
    stays.map((stay, index) => ({
      destination: stay.destination,
      nights: stay.nights,
      main: index === mainAt,
    })),
  )
}

// 대표 여행지 줄과 새 도시 줄로 시작한다. 여행 박 수를 알면 새 도시에 1박을 떼어 준다.
export function startStops(nights) {
  const split = Number.isInteger(nights) && nights >= 2
  return [
    { key: newKey(), destination: null, nights: split ? nights - 1 : '', main: true },
    { key: newKey(), destination: null, nights: split ? 1 : '', main: false },
  ]
}

// 도시 줄을 하나 더한다. 박 수가 여행 기간과 맞으면 가장 오래 묵는 도시에서 1박을 떼어 준다.
export function withStop(stops, nights) {
  const longest = stops.reduce(
    (most, stop) => (isNights(stop.nights) && stop.nights > (most?.nights ?? 1) ? stop : most),
    null,
  )
  const fits = Boolean(longest) && nightsReady(stops) && stopsTotal(stops) === nights
  if (fits) longest.nights -= 1
  return [...stops, { key: newKey(), destination: null, nights: fits ? 1 : '', main: false }]
}

// 줄을 뺀다. 뺀 도시의 박 수는 앞 도시(첫 줄이면 다음 도시)에 더한다. 한 도시만 남으면 줄을 없앤다.
export function withoutStop(stops, index) {
  const rest = stops.filter((_, at) => at !== index)
  if (rest.length < 2) return []
  const removed = stops[index].nights
  const neighbor = rest[Math.max(0, index - 1)]
  if (isNights(removed) && isNights(neighbor.nights)) neighbor.nights += removed
  return rest
}

// 줄을 한 칸 앞으로 옮긴다. 다니는 순서가 바뀐다.
export function movedUp(stops, index) {
  if (index < 1) return stops
  const moved = [...stops]
  ;[moved[index - 1], moved[index]] = [moved[index], moved[index - 1]]
  return moved
}

// 여행지 칸(1단계)에서 고칠 곳. 없으면 ''.
// options는 함께 다닐 수 있는 도시 번호 목록이다. 아직 불러오지 못했으면 null로 주고 확인하지 않는다.
export function stopProblem(stops, options, nameOf) {
  for (const [index, stop] of stops.entries()) {
    const label = `${index + 1}번째 도시`
    if (!stop.main && !stop.destination) return `${label}를 골라 주세요.`
    if (!stop.main && options && !options.includes(stop.destination)) {
      return `${nameOf(stop.destination)}은(는) 대표 여행지와 함께 다닐 수 없습니다. 다른 도시를 골라 주세요.`
    }
    if (!isNights(stop.nights)) return `${label}의 박 수를 1박 이상으로 적어 주세요.`
  }
  return ''
}

// 날짜 칸(3단계)에서 고칠 곳. 도시별 박 수의 합계가 여행 기간과 같아야 한다. 없으면 ''.
export function nightsProblem(stops, nights) {
  if (!stops.length || nights === null || !nightsReady(stops)) return ''
  if (nights < 2) {
    return '여러 도시에 묵으려면 2박 이상인 여행이어야 합니다. 날짜를 바꾸거나 여행지에서 도시를 하나만 남겨 주세요.'
  }
  const total = stopsTotal(stops)
  if (total === nights) return ''
  return `여행지에서 고른 도시별 박 수를 더하면 ${total}박인데 여행 기간은 ${nights}박입니다. 날짜나 박 수를 맞춰 주세요.`
}

// 서버에 보낼 stay_plan. 대표 줄에는 대표 여행지를 넣는다.
export const stayPlan = (stops, main) =>
  stops.map((stop) => ({ destination: stop.main ? main : stop.destination, nights: stop.nights }))
