import test from 'node:test'
import assert from 'node:assert/strict'
import { affectsBadges, updateQueue, rewards, available, validOutfit } from './rewards.js'

const badges = rewards.filter((r) => r.id !== 'crown').map(({ id }) => ({ id, earned: true }))
test('모든 업적을 달성해야 왕관을 쓸 수 있다', () => {
  assert.equal(available([], 'crown'), false)
  assert.equal(available(badges.slice(1), 'crown'), false)
  assert.equal(available(badges, 'crown'), true)
})
test('달성한 보상만 맞는 위치에 착용한다', () => {
  assert.deepEqual(
    validOutfit([{ id: 'flag', earned: true }], { 목: 'flag', 머리: 'map', 가방: 'flag' }),
    { 목: 'flag' },
  )
  assert.deepEqual(validOutfit(badges, { 목: 'star', 머리: 'crown', 얼굴: 'pen', 가방: 'case' }), {
    목: 'star',
    머리: 'crown',
    얼굴: 'pen',
    가방: 'case',
  })
})

test('처음 조회하면 알리지 않고 새 보상만 순서대로 표시한다', () => {
  const start = badges.map((b) => ({ ...b, earned: b.id !== 'map' && b.id !== 'heart' }))
  assert.deepEqual(updateQueue([], [], start), [])
  const queue = updateQueue([], start, badges)
  assert.deepEqual(
    queue.map((r) => r.id),
    ['map', 'heart', 'crown'],
  )
  assert.deepEqual(updateQueue(queue, badges, badges), queue)
  assert.deepEqual(updateQueue(queue, badges, start), [])
})
test('여행과 글 및 관심 등록 변경만 업적을 다시 확인한다', () => {
  for (const url of [
    '/trips/',
    '/trips/1/schedules/',
    '/trips/2/schedules/1/',
    '/trips/2/ai-schedules/',
    '/courses/3/copies/',
    '/posts/',
    '/attractions/12/likes/',
  ]) {
    assert.ok(affectsBadges({ method: 'post', url }))
    assert.ok(!affectsBadges({ method: 'get', url }))
  }
  for (const url of ['/posts/1/likes/', '/posts/4/comments/', '/accounts/me/achievements/'])
    assert.ok(!affectsBadges({ method: 'post', url }))
})
