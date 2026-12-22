// 단계마다 채워야 하는 항목. stay_plan은 여러 도시의 도시와 박 수, stay_nights는 그 합계와 여행 기간이다.
export const required = [
  ['destination', 'stay_plan'],
  ['purpose'],
  ['start_date', 'end_date', 'stay_nights', 'people'],
]

export function stageErrors(index, missing, decided) {
  // 도시 미정은 유효한 답이다. 여러 도시를 선택한 경우 등은 최종 저장 때 따로 확인한다.
  if (index === 0 && decided === false) return {}
  return Object.fromEntries(
    (required[index] ?? []).filter((key) => missing[key]).map((key) => [key, missing[key]]),
  )
}

export function unlockedStage(reached, missing, decided) {
  const firstMissing = required.findIndex(
    (_, index) => Object.keys(stageErrors(index, missing, decided)).length,
  )
  return firstMissing < 0 ? reached : Math.min(firstMissing, reached)
}
