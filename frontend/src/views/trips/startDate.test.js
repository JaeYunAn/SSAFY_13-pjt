import test from 'node:test'
import assert from 'node:assert/strict'
import { startProblem } from './startDate.js'

test('지난 출발일이면 다시 고르게 하고, 오늘과 그 뒤는 된다', () => {
  const today = '2026-12-22'
  assert.equal(
    startProblem('2026-12-02', '', today),
    '출발일이 이미 지났습니다. 오늘(2026-12-22)이나 그 뒤의 날짜를 다시 골라 주세요.',
  )
  assert.equal(startProblem('2026-12-22', '', today), '')
  assert.equal(startProblem('2027-01-10', '', today), '')
  assert.equal(startProblem('', '', today), '')
})

test('고치는 여행의 원래 출발일은 지났어도 그대로 둘 수 있다', () => {
  const today = '2026-12-22'
  assert.equal(startProblem('2026-12-02', '2026-12-02', today), '')
  assert.match(startProblem('2026-12-03', '2026-12-02', today), /출발일이 이미 지났습니다/)
})

test('오늘을 주지 않으면 서울 시간의 오늘로 센다', () => {
  assert.equal(startProblem('2000-01-01'), startProblem('2000-01-01', '', undefined))
  assert.match(startProblem('2000-01-01'), /^출발일이 이미 지났습니다. 오늘\(\d{4}-\d{2}-\d{2}\)/)
})
