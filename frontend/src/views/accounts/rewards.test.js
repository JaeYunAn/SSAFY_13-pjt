import test from 'node:test'
import assert from 'node:assert/strict'
import { rewards, available, validOutfit } from './rewards.js'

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
