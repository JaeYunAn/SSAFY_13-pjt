export const required = [['destination'], ['purpose'], ['start_date', 'end_date', 'people']]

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
