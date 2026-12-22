import test from 'node:test'
import assert from 'node:assert/strict'
import {
  affectsBadges,
  updateQueue,
  rewards,
  available,
  validOutfit,
  rewardCondition,
  rewardSlots,
} from './rewards.js'

const badges = rewards.filter((r) => r.unlock === r.id).map(({ id }) => ({ id, earned: true }))
test('모든 업적을 달성해야 왕관을 쓸 수 있다', () => {
  assert.equal(available([], 'crown'), false)
  assert.equal(available(badges.slice(1), 'crown'), false)
  assert.equal(available(badges, 'crown'), true)
  assert.equal(available(badges.slice(1).concat({ id: 'beanie', earned: true }), 'crown'), false)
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

test('처음부터 다섯 꾸미기 위치의 기본 제공 아이템을 착용할 수 있다', () => {
  const starters = rewards.filter(({ unlock }) => unlock === null)
  assert.equal(rewards.length, 37)
  assert.equal(starters.length, 12)
  assert.deepEqual([...new Set(starters.map(({ slot }) => slot))], rewardSlots)
  const selected = Object.fromEntries(starters.map(({ id, slot }) => [slot, id]))
  assert.deepEqual(validOutfit([], selected), selected)
  assert.equal(rewardCondition([], 'beanie'), '기본 제공')
  assert.equal(available([], 'unknown'), false)
})

test('산타와 루돌프 아이템은 업적 없이 함께 착용할 수 있다', () => {
  const santa = {
    머리: 'santa-hat',
    얼굴: 'santa-beard',
    목: 'christmas-bell',
    옷: 'santa-coat',
    가방: 'gift-sack',
  }
  assert.deepEqual(validOutfit([], santa), santa)
  const rudolph = { ...santa, 머리: 'reindeer-antlers', 얼굴: 'red-nose' }
  assert.deepEqual(validOutfit([], rudolph), rudolph)
})

test('하나의 업적을 달성하면 연결된 새 아이템도 맞는 위치에 착용할 수 있다', () => {
  const earned = [{ id: 'map', earned: true, goal: '한 여행에 일정 5개' }]
  for (const id of ['map', 'goggles', 'compass', 'vest']) assert.equal(available(earned, id), true)
  assert.equal(available(earned, 'denim'), false)
  assert.equal(rewardCondition(earned, 'vest'), '한 여행에 일정 5개')
  assert.deepEqual(
    validOutfit(earned, { 머리: 'map', 옷: 'vest', 얼굴: 'goggles', 가방: 'compass' }),
    {
      머리: 'map',
      얼굴: 'goggles',
      옷: 'vest',
    },
  )
})

test('처음 조회하면 알리지 않고 새 보상만 순서대로 표시한다', () => {
  const start = badges.map((b) => ({ ...b, earned: b.id !== 'map' && b.id !== 'heart' }))
  assert.deepEqual(updateQueue([], [], start), [])
  const queue = updateQueue([], start, badges)
  assert.deepEqual(
    queue.map((r) => r.id),
    ['map', 'heart', 'crown'],
  )
  assert.equal(queue.find((r) => r.id === 'map').extraCount, 3)
  assert.equal(queue.find((r) => r.id === 'heart').extraCount, 3)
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
