import test from 'node:test'
import assert from 'node:assert/strict'
import { badgesFor } from './badges.js'
import { packingGroups, packingKey } from '../trips/packing.js'

const empty = { trips: [], likes: 0, posts: 0, reviews: 0 }
const trip = { id: 4, schedule_count: 3, start_date: '2026-12-20', end_date: '2026-12-21' }
test('빈 프로필은 모두 잠기고 일정은 여행별로 센다', () => {
  assert.equal(badgesFor(empty, 1).filter((b) => b.earned).length, 0)
  const badges = badgesFor(
    { ...empty, trips: [trip, { ...trip, id: 5 }], likes: 5, posts: 1 },
    1,
    () => null,
  )
  assert.deepEqual(
    badges.filter((b) => b.earned).map((b) => b.id),
    ['flag', 'heart', 'pen'],
  )
})
test('준비물은 본인 여행의 직접 추가 및 제외 항목을 반영한다', () => {
  const stats = { ...empty, trips: [trip] }
  const items = Object.values(packingGroups(trip)).flat()
  const saved = { custom: ['책'], hidden: [items[0]], checked: items.slice(1) }
  const read = (key) => (key === packingKey(1, 4) ? JSON.stringify(saved) : null)
  const bag = (id) => badgesFor(stats, id, read).find((b) => b.id === 'bag')
  assert.equal(bag(1).earned, false)
  saved.checked.push('책')
  assert.equal(bag(1).earned, true)
  assert.equal(bag(2).value, 0)
  assert.equal(badgesFor(stats, 1, () => '{').find((b) => b.id === 'bag').value, null)
})
test('공개 코스와 후기, 여행 다섯 개, 일정 다섯 개 달성', () => {
  const trips = Array.from({ length: 5 }, (_, id) => ({
    ...trip,
    id,
    is_public: true,
    schedule_count: 5,
  }))
  const earned = badgesFor({ ...empty, trips, posts: 1, reviews: 1 }, 1, () => null).filter(
    (b) => b.earned,
  )
  assert.deepEqual(
    earned.map((b) => b.id),
    ['flag', 'map', 'pen', 'star', 'sign', 'case'],
  )
})
