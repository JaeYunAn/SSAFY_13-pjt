// 0점도 계산된 점수다. 자료가 없거나 선택하지 않은 항목은 null이다.
export function scoredItemCount(detail, items) {
  return items.filter(({ key }) => Number.isFinite(detail?.[key])).length
}
