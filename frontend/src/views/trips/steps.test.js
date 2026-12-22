import test from 'node:test'
import assert from 'node:assert/strict'
import { nextStep } from './steps.js'

const trip = {
  id: 3,
  destination: 1,
  start_date: '2027-01-10',
  end_date: '2027-01-12',
  preferences: {},
}
const next = (changes, hasAllSchedules) => nextStep({ ...trip, ...changes }, hasAllSchedules).name

test('여행지가 없으면 추천, 있으면 숙소로 간다', () => {
  assert.equal(next({ destination: null }), 'trip-recommend')
  assert.deepEqual(nextStep(trip), { name: 'trip-lodging', params: { id: 3 } })
})
test('숙소를 정했거나 당일 여행이면 바로 일정으로 간다', () => {
  assert.equal(next({ preferences: { lodging_status: '정했어요' } }), 'trip-schedule')
  assert.equal(next({ end_date: '2027-01-10' }), 'trip-schedule')
  // 일정 화면에 들어가자마자 AI가 일정을 짠다.
  assert.deepEqual(nextStep({ ...trip, end_date: '2027-01-10' }), {
    name: 'trip-schedule',
    params: { id: 3 },
    query: { auto: '1' },
  })
})
test('일정을 모두 정했으면 숙소 추천을 건너뛰지만 여행지는 먼저 고른다', () => {
  assert.equal(next({}, true), 'trip-schedule')
  assert.equal(nextStep(trip, true).query, undefined) // 다 정한 일정은 AI가 바꾸지 않는다.
  assert.equal(next({ destination: null }, true), 'trip-recommend')
})
