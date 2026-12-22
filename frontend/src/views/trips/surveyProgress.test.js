import test from 'node:test'
import assert from 'node:assert/strict'
import { stageErrors, surveyDetailProgress, unlockedStage } from './surveyProgress.js'
import { ANY, CARDS, NEEDS, optionsOf } from './survey.js'

test('여행지를 정하지 않은 답변과 아직 응답하지 않은 상태를 구별한다', () => {
  const missing = { destination: '도시 선택', purpose: '목적 선택' }
  assert.equal(unlockedStage(5, missing, null), 0)
  assert.equal(unlockedStage(5, missing, true), 0)
  assert.equal(unlockedStage(5, missing, false), 1)
  assert.deepEqual(stageErrors(0, missing, false), {})
})
test('임시 저장한 단계까지만 열고 필수 항목을 지우면 다시 잠근다', () => {
  assert.equal(unlockedStage(3, {}, false), 3)
  for (const field of ['people', 'start_date', 'end_date']) {
    assert.equal(unlockedStage(5, { [field]: '필수' }, true), 2)
  }
  assert.equal(unlockedStage(5, {}, true), 5)
})
test('선택 단계는 답하지 않아도 넘어간다', () => {
  for (const step of [3, 4, 5]) assert.deepEqual(stageErrors(step, {}, false), {})
})
test('여러 도시의 도시 줄은 1단계를, 박 수 합계는 날짜 단계를 잠근다', () => {
  assert.equal(unlockedStage(5, { stay_plan: '2번째 도시를 골라 주세요.' }, true), 0)
  assert.equal(unlockedStage(5, { stay_nights: '12박인데 여행 기간은 10박' }, true), 2)
  assert.deepEqual(stageErrors(2, { stay_nights: '합계' }, true), { stay_nights: '합계' })
})

test('미정이나 상관없음은 구체적인 조건에 포함하지 않는다', () => {
  const form = {
    purpose: ANY,
    start_date: '',
    end_date: '',
    people: '',
    budget: '',
    transport: ANY,
    need_water: 0,
    need_toilet: 0,
    need_internet: 0,
  }
  const { answered, total, level } = surveyDetailProgress(form, {
    extra_purposes: [],
    lodging_types: [],
    lodging_grade: ANY,
    nightly_lodging_budget: null,
    general_safety: 0,
    walk_limit_minutes: null,
  })
  assert.equal(answered, 0)
  assert.ok(total > 0)
  assert.equal(level, 'basic')
})

test('구체적인 조건과 실제 0원 예산은 답변을 고치면 바로 반영한다', () => {
  const form = {
    purpose: '휴식',
    start_date: '2026-12-23',
    end_date: '2026-12-25',
    people: 2,
    budget: 0,
    transport: '대중교통',
    need_water: 2,
  }
  const preferences = { extra_purposes: ['자연'], nightly_lodging_budget: 0 }
  const initial = surveyDetailProgress(form, preferences, 2)
  assert.equal(initial.answered, 9)
  preferences.extra_purposes = ['휴식']
  form.budget = ''
  preferences.nightly_lodging_budget = null
  assert.equal(surveyDetailProgress(form, preferences, 0).answered, 5)
})

test('숙소를 이미 정했거나 당일 여행이면 희망 숙소 문항을 계산에서 뺀다', () => {
  const form = { start_date: '2026-12-23', end_date: '2026-12-25' }
  const preferences = {
    lodging_grade: '고급형',
    lodging_facilities: ['wifi'],
    lodging_area_safety: 2,
  }
  const overnight = surveyDetailProgress(form, preferences)
  const booked = surveyDetailProgress(form, { ...preferences, lodging_status: '정했어요' })
  const dayTrip = surveyDetailProgress({ ...form, end_date: form.start_date }, preferences)
  assert.deepEqual(dayTrip, booked)
  assert.equal(booked.answered, overnight.answered - 3)
  assert.ok(booked.total < overnight.total)
})

test('구체적인 답이 충분해지면 게이지 단계가 올라간다', () => {
  const form = {
    purpose: '휴식',
    start_date: '2026-12-23',
    end_date: '2026-12-25',
    people: 2,
    budget: 200000,
    transport: '대중교통',
    ...Object.fromEntries(NEEDS.map(({ key }) => [key, 2])),
  }
  const preferences = { extra_purposes: ['자연'] }
  const questions = CARDS.flatMap(({ questions }) => questions)
  for (const question of questions) {
    const value = question.type === 'number' ? question.min : optionsOf(question)[0].value
    preferences[question.key] = question.type === 'many' ? [value] : value === 0 ? 1 : value
  }
  const partial = surveyDetailProgress(
    form,
    {
      ...preferences,
      ...Object.fromEntries(questions.slice(10).map(({ key }) => [key, undefined])),
    },
    1,
  )
  const full = surveyDetailProgress(form, preferences, 1)
  assert.equal(partial.level, 'learning')
  assert.equal(full.answered, full.total)
  assert.equal(full.level, 'ready')
})
