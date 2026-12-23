import test from 'node:test'
import assert from 'node:assert/strict'
import { pageNumbers } from '../src/components/pageNumbers.js'

test('첫 페이지와 중간, 마지막 구간에서 생략 표시를 구분한다', () => {
  assert.deepEqual(pageNumbers(1, 32), [1, 2, 3, 4, 5, '…', 32])
  assert.deepEqual(pageNumbers(8, 32), [1, '…', 6, 7, 8, 9, 10, '…', 32])
  assert.deepEqual(pageNumbers(32, 32), [1, '…', 28, 29, 30, 31, 32])
  assert.deepEqual(pageNumbers(5, 9), [1, 2, 3, 4, 5, 6, 7, 8, 9])
})
test('좁은 화면에서 현재 페이지 주변 숫자를 최대 세 개 표시한다', () => {
  assert.deepEqual(pageNumbers(1, 2, 3), [1, 2])
  assert.deepEqual(pageNumbers(5, 9, 3), [4, 5, 6])
  assert.deepEqual(pageNumbers(9, 9, 3), [7, 8, 9])
})
