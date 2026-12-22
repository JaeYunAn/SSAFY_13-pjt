import test from 'node:test'
import assert from 'node:assert/strict'
import { travelDates } from '../src/views/trips/travelDates.js'

test('중간에 일정이 없어도 여행 시작일부터 마지막 날까지 표시한다', () => {
  const days = travelDates({ start_date: '2026-12-25', end_date: '2026-12-27' })
  assert.deepEqual(days, ['2026-12-25', '2026-12-26', '2026-12-27'])
})
test('당일 여행은 하루만 표시한다', () => {
  assert.deepEqual(travelDates({ start_date: '2026-12-25', end_date: '2026-12-25' }), [
    '2026-12-25',
  ])
})
test('연도 변경과 윤일을 포함한다', () => {
  assert.deepEqual(travelDates({ start_date: '2026-12-31', end_date: '2027-01-01' }), [
    '2026-12-31',
    '2027-01-01',
  ])
  assert.equal(travelDates({ start_date: '2028-02-28', end_date: '2028-03-01' })[1], '2028-02-29')
})
test('여행을 불러오기 전이나 기간이 잘못된 경우에는 빈 목록을 반환한다', () => {
  assert.deepEqual(travelDates(null), [])
  assert.deepEqual(travelDates({ start_date: '2026-12-27', end_date: '2026-12-25' }), [])
})
