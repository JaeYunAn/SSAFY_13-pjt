import test from 'node:test'
import assert from 'node:assert/strict'
import { scoredItemCount } from './recommendationCoverage.js'

test('여행지별로 계산된 점수 항목을 센다', () => {
  const items = ['purpose', 'budget', 'season', 'transport', 'hygiene'].map((key) => ({ key }))
  assert.equal(
    scoredItemCount({ purpose: 35, budget: null, season: 0, transport: 15, hygiene: null }, items),
    3,
  )
  assert.equal(scoredItemCount({}, items), 0)
})

test('숙소별로 0점을 포함하고 빠진 항목과 null을 제외한다', () => {
  const items = ['location', 'kind', 'facilities', 'price'].map((key) => ({ key }))
  assert.equal(scoredItemCount({ location: 45, kind: 0, facilities: null }, items), 2)
  assert.equal(
    scoredItemCount({ location: null, kind: null, facilities: null, price: null }, items),
    0,
  )
  assert.equal(scoredItemCount({ location: 45, kind: 20, facilities: 20, price: 15 }, items), 4)
})
