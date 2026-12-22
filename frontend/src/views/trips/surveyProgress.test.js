import test from 'node:test'
import assert from 'node:assert/strict'
import { stageErrors, unlockedStage } from './surveyProgress.js'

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
