import test from 'node:test'
import assert from 'node:assert/strict'
import { stayEstimate } from './stayEstimate.js'
test('연도를 넘어가는 여행은 일행의 1박 요금에 숙박일만 곱한다', () => {
  assert.deepEqual(stayEstimate('2026-12-31', '2027-01-02', 125000), { nights: 2, total: 250000 })
})
test('가격 미상과 무료를 구분한다', () => {
  assert.equal(stayEstimate('2026-12-21', '2026-12-22', null).total, null)
  assert.equal(stayEstimate('2026-12-21', '2026-12-22', 0).total, 0)
})
test('당일 여행은 숙박비를 표시하지 않는다', () => {
  assert.equal(stayEstimate('2026-12-21', '2026-12-21', 100000).total, null)
})
