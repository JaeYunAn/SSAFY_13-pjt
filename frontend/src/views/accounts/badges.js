import { packingKey, packingGroups, packingProgress, readPacking } from '../trips/packing.js'

function bestPacking(trips, userId, read) {
  let best = 0
  let unavailable = false
  for (const trip of trips) {
    try {
      const raw = read(packingKey(userId, trip.id))
      if (!raw) continue
      const { checked, hidden, custom } = readPacking(raw)
      const all = new Set([...Object.values(packingGroups(trip)).flat(), ...custom])
      const items = [...all].filter((item) => !hidden.includes(item))
      best = Math.max(best, packingProgress(items, checked).percent)
      if (best === 100) return best
    } catch {
      unavailable = true
    }
  }
  return unavailable ? null : best
}

export function badgesFor(
  { trips, likes, posts, reviews },
  userId,
  read = (key) => localStorage.getItem(key),
) {
  const maxStops = trips.reduce((max, t) => Math.max(max, t.schedule_count), 0)
  const packing = bestPacking(trips, userId, read)
  return [
    ['flag', '첫 발걸음', '여행 만들기', trips.length, 1, '/trips/new'],
    ['heart', '취향 수집가', '관심 관광지 5곳 저장', likes, 5, '/places'],
    ['map', '일정 설계자', '한 여행에 일정 5개', maxStops, 5, '/trips'],
    ['bag', '준비 끝', '한 여행의 짐 100% 챙기기', packing, 100, '/trips'],
    ['pen', '여행 작가', '게시글 쓰기', posts, 1, '/community/new'],
    ['star', '추억 기록가', '여행 후기 쓰기', reviews, 1, '/community/new'],
    ['sign', '길잡이', '여행 코스 공개하기', trips.filter((t) => t.is_public).length, 1, '/trips'],
    ['case', '계획의 달인', '여행 5개 만들기', trips.length, 5, '/trips'],
  ].map(([id, title, goal, value, target, to]) => ({
    id,
    title,
    goal,
    value,
    target,
    to,
    earned: value !== null && value >= target,
  }))
}
