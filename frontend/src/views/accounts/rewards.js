export const rewards = [
  ['map', '머리', '탐험가 모자'],
  ['heart', '머리', '하트 머리핀'],
  ['crown', '머리', '황금 왕관'],
  ['pen', '얼굴', '동그란 안경'],
  ['sign', '얼굴', '선글라스'],
  ['flag', '목', '빨간 스카프'],
  ['star', '목', '카메라'],
  ['bag', '가방', '등산 백팩'],
  ['case', '가방', '캐리어'],
].map(([id, slot, name]) => ({ id, slot, name }))

export function available(badges, id) {
  if (id === 'crown') return badges.length === rewards.length - 1 && badges.every((b) => b.earned)
  return badges.some((b) => b.id === id && b.earned)
}
export function validOutfit(badges, outfit) {
  const valid = {}
  for (const { id, slot } of rewards) {
    if (outfit?.[slot] === id && available(badges, id)) valid[slot] = id
  }
  return valid
}
