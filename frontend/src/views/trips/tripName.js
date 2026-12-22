// 여행 이름을 바꿀 때 보여 줄 예시. 인원, 계절, 도시로 만든다. 회원은 자유롭게 바꿔 쓴다.
const WHO = { 1: '혼자 떠나는', 2: '둘이 떠나는', 3: '셋이 떠나는', 4: '넷이 떠나는' }
const SEASONS = [
  '겨울',
  '겨울',
  '봄',
  '봄',
  '봄',
  '여름',
  '여름',
  '여름',
  '가을',
  '가을',
  '가을',
  '겨울',
]

export function exampleTripName(trip) {
  const people = Number(trip.people) || 1
  const who = WHO[people] ?? `${people}명이 함께하는`
  const month = Number(String(trip.start_date ?? '').slice(5, 7))
  const season = SEASONS[month - 1] ?? ''
  const city = trip.cities?.length > 1 ? trip.cities[0] : trip.destination_name || ''
  return [who, city, season, '여행'].filter(Boolean).join(' ')
}

// 이름을 바꾼 뒤 보여 줄 안내
export const renamedNotice = (title) => `여행 이름을 "${title}"(으)로 바꿨습니다.`

// 저장 전에 확인한다. 서버와 같은 규칙이다(앞뒤 공백을 지우고 1~100자).
export function tripNameProblem(name) {
  const trimmed = name.trim()
  if (!trimmed) return '여행 이름을 입력해 주세요.'
  // 서버(파이썬)처럼 글자 수로 센다. 이모지도 한 글자다.
  if ([...trimmed].length > 100) return '여행 이름은 100자까지 쓸 수 있습니다.'
  return ''
}
