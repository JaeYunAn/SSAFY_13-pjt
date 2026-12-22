import { ANY, CARDS, NEEDS, PURPOSES, TRANSPORTS, optionsOf } from './survey.js'
import { needsLodging } from './steps.js'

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
function specificAnswer(question, answer) {
  if (question.type === 'number') {
    return (
      Number.isInteger(answer) &&
      answer >= question.min &&
      (question.max === undefined || answer <= question.max)
    )
  }
  return optionsOf(question).some(({ value }) => {
    if (value === ANY || value === 0) return false
    return question.type === 'many'
      ? Array.isArray(answer) && answer.includes(value)
      : answer === value
  })
}

// 추천과 일정 작성에 참고할 수 있는 구체적인 조건의 수를 센다.
export function surveyDetailProgress(form, preferences, wantedCount = 0) {
  const lodging = needsLodging(form.start_date, form.end_date, preferences)
  const questions = CARDS.filter((card) => lodging || !card.lodging)
    .flatMap((card) => card.questions)
    .filter(({ key }) => lodging || key !== 'lodging_area_safety')
  const answers = [
    PURPOSES.includes(form.purpose),
    Array.isArray(preferences.extra_purposes) &&
      preferences.extra_purposes.some(
        (purpose) => PURPOSES.includes(purpose) && purpose !== form.purpose,
      ),
    Boolean(form.start_date && form.end_date && form.start_date <= form.end_date),
    Number.isInteger(form.people) && form.people >= 1,
    Number.isInteger(form.budget) && form.budget >= 0,
    TRANSPORTS.includes(form.transport) && form.transport !== ANY,
    wantedCount > 0,
    ...NEEDS.map((question) => specificAnswer(question, form[question.key])),
    ...questions.map((question) => specificAnswer(question, preferences[question.key])),
  ]
  const answered = answers.filter(Boolean).length
  const total = answers.length
  const level = answered * 3 < total ? 'basic' : answered * 3 < total * 2 ? 'learning' : 'ready'
  return { answered, total, level }
}
