export function recommendationMessage(nickname, kind) {
  const name = nickname?.trim() || '여행자'
  const traveler = name.endsWith('님') ? name : `${name}님`
  return kind === 'lodging'
    ? `베리가 ${traveler}을 위해 편안하게 머물 수 있는 숙소를 찾고 있어요!`
    : `베리가 ${traveler}에게 딱 맞는 여행지를 찾고 있어요!`
}
