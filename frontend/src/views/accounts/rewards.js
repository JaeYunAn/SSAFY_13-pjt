export const rewards = [
  ['map', '머리', '탐험가 모자'],
  ['heart', '머리', '하트 머리핀'],
  ['crown', '머리', '황금 왕관', 'all'],
  ['pen', '얼굴', '동그란 안경'],
  ['sign', '얼굴', '선글라스'],
  ['flag', '목', '빨간 스카프'],
  ['star', '목', '카메라'],
  ['bag', '가방', '등산 백팩'],
  ['case', '가방', '캐리어'],
  ['beanie', '머리', '겨울 털모자', null],
  ['sunhat', '머리', '밀짚모자', 'flag'],
  ['flower', '머리', '꽃 머리장식', 'heart'],
  ['beret', '머리', '베레모', 'pen'],
  ['blush', '얼굴', '복숭아 볼터치', null],
  ['goggles', '얼굴', '스키 고글', 'map'],
  ['monocle', '얼굴', '외눈안경', 'pen'],
  ['star-glasses', '얼굴', '별 선글라스', 'star'],
  ['bow', '목', '리본 타이', null],
  ['compass', '목', '나침반', 'map'],
  ['blue-scarf', '목', '눈꽃 목도리', 'bag'],
  ['shell-necklace', '목', '조개 목걸이', 'heart'],
  ['sailor', '옷', '세일러복', null],
  ['raincoat', '옷', '노란 우비', 'flag'],
  ['denim', '옷', '데님 재킷', 'sign'],
  ['knit', '옷', '겨울 니트', 'bag'],
  ['vest', '옷', '탐험 조끼', 'map'],
  ['tote', '가방', '캔버스 토트백', null],
  ['duffel', '가방', '보스턴백', 'case'],
  ['picnic', '가방', '피크닉 바구니', 'heart'],
  ['satchel', '가방', '크로스백', 'star'],
  ['santa-hat', '머리', '산타 모자', null],
  ['reindeer-antlers', '머리', '루돌프 뿔', null],
  ['santa-beard', '얼굴', '산타 수염', null],
  ['red-nose', '얼굴', '루돌프 빨간 코', null],
  ['christmas-bell', '목', '크리스마스 방울', null],
  ['santa-coat', '옷', '산타 코트', null],
  ['gift-sack', '가방', '선물 보따리', null],
].map(([id, slot, name, unlock = id]) => ({ id, slot, name, unlock }))

export const rewardSlots = ['머리', '얼굴', '목', '옷', '가방']
const achievementRewards = rewards.filter((reward) => reward.unlock === reward.id)
const rewardById = new Map(rewards.map((reward) => [reward.id, reward]))

export function available(badges, id) {
  const reward = rewardById.get(id)
  if (!reward) return false
  if (reward.unlock === null) return true
  if (reward.unlock === 'all') {
    return achievementRewards.every(({ id }) => badges.some((b) => b.id === id && b.earned))
  }
  return badges.some((b) => b.id === reward.unlock && b.earned)
}

export function rewardCondition(badges, id) {
  const reward = rewardById.get(id)
  if (!reward) return ''
  if (reward.unlock === null) return '기본 제공'
  if (reward.unlock === 'all') return `업적 ${achievementRewards.length}개 모두 달성`
  return badges.find((b) => b.id === reward.unlock)?.goal ?? '업적 달성'
}
export function validOutfit(badges, outfit) {
  const valid = {}
  for (const { id, slot } of rewards) {
    if (outfit?.[slot] === id && available(badges, id)) valid[slot] = id
  }
  return valid
}

// 첫 조회는 비교 기준으로만 사용한다.
export function updateQueue(queue, previous, current) {
  if (!previous.length) return []
  const next = queue.filter((item) => available(current, item.id))
  // 한 업적의 여러 아이템은 대표 보상 알림에 함께 표시한다.
  for (const reward of rewards.filter(({ id, unlock }) => unlock === id || unlock === 'all')) {
    if (
      !available(current, reward.id) ||
      available(previous, reward.id) ||
      next.some((item) => item.id === reward.id)
    )
      continue
    const title = current.find((b) => b.id === reward.unlock)?.title ?? '베리의 단짝'
    const extraCount = rewards.filter(
      (item) => item.unlock === reward.unlock && item.id !== reward.id,
    ).length
    next.push({ ...reward, title, extraCount })
  }
  return next
}

export function affectsBadges({ method, url }) {
  if (!['post', 'put', 'delete', 'patch'].includes(method)) return false
  return [
    /^\/trips\/(?:\d+\/(?:schedules\/(?:\d+\/)?|ai-schedules\/|reschedules\/|stays\/)?)?$/,
    /^\/posts\/(?:\d+\/)?$/,
    /^\/courses\/\d+\/copies\/$/,
    /^\/attractions\/\d+\/likes\/$/,
  ].some((pattern) => pattern.test(url))
}
