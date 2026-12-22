// 숙소 구간(API 46~48). 구간이 없으면 여행 전체가 대표 여행지와 고른 숙소 한 구간이다.
// 날짜는 'YYYY-MM-DD' 글자라서 글자끼리 비교한다.

const DAY = 24 * 60 * 60 * 1000

export const nightsOf = (trip) =>
  Math.max(0, Math.round((Date.parse(trip.end_date) - Date.parse(trip.start_date)) / DAY))

export function staysOf(trip) {
  if (trip.stays?.length) return trip.stays
  return [
    {
      id: null,
      destination: trip.destination,
      destination_name: trip.destination_name,
      nights: nightsOf(trip),
      check_in: trip.start_date,
      check_out: trip.end_date,
      lodging: trip.lodging,
      lodging_name: trip.lodging_name,
      lodging_location: trip.lodging_location,
      lodging_address: trip.lodging_address,
    },
  ]
}

// 그날 아침에 머문 구간과 그날 밤에 묵는 구간. 첫날 아침과 마지막 날 밤은 같은 구간으로 본다.
export function dayStays(stays, date) {
  const night = stays.find((stay) => stay.check_in <= date && date < stay.check_out) ?? stays.at(-1)
  const morning = stays.find((stay) => stay.check_in < date && date <= stay.check_out) ?? night
  return { morning, night }
}

export const cityNames = (stays) => [
  ...new Set(stays.map((stay) => stay.destination_name ?? stay.name).filter(Boolean)),
]

// 여행에서 묵는 도시. 관광지를 이 도시들에서 찾는다. [{ id, name }]
export function citiesOf(trip) {
  const found = new Map(
    staysOf(trip)
      .filter((stay) => stay.destination)
      .map((stay) => [stay.destination, stay.destination_name]),
  )
  return [...found].map(([id, name]) => ({ id, name }))
}

export const stayText = (stays) =>
  stays.map((stay) => `${stay.destination_name ?? stay.name} ${stay.nights}박`).join(' → ')

// 숙소 이동은 AI 일정을 만들 때 코드가 넣는 일정이다(위치 없음).
export const isMove = (item) => !item.attraction && item.title.startsWith('숙소 이동')

// 공개 코스처럼 박 수만 있는 구간에 날짜를 붙인다.
export function withDates(stays, startDate) {
  let day = Date.parse(startDate)
  return stays.map((stay) => {
    const check_in = new Date(day).toISOString().slice(0, 10)
    day += stay.nights * DAY
    return { ...stay, check_in, check_out: new Date(day).toISOString().slice(0, 10) }
  })
}

const countries = new Intl.DisplayNames(['ko'], { type: 'region' })

// 함께 다닐 도시가 다른 나라(유럽 등)면 그 나라 이름. 같은 나라거나 나라 코드가 없으면 ''.
// 홍콩·마카오는 나라 이름에 도시 이름이 들어 있어서 쓰지 않는다.
export function countryOf(city, homeCountry) {
  const code = city.country_code
  if (!code || code === homeCountry) return ''
  const country = countries.of(code) ?? code
  return country.includes(city.name) ? '' : country
}

// 다른 나라 도시에는 나라 이름을 붙인다: 런던(영국)
export function cityLabel(city, homeCountry) {
  const country = countryOf(city, homeCountry)
  return country ? `${city.name}(${country})` : city.name
}

// 목록에 보여 줄 도시. 숙소를 옮기며 여러 도시에 묵었으면 도시를 모두 적는다.
export const placeText = (trip, empty = '여행 코스') =>
  trip.stays?.length ? cityNames(trip.stays).join(' · ') : trip.destination_name || empty
