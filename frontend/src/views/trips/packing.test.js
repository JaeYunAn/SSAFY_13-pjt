import test from 'node:test'
import assert from 'node:assert/strict'
import { packingGroups, packingProgress, packingKey, readPacking } from './packing.js'

const trip = { country_code: 'KR', start_date: '2026-12-20', end_date: '2026-12-20' }
test('국내 당일 여행과 해외 숙박 여행의 준비물이 다르다', () => {
  const day = Object.values(packingGroups(trip)).flat()
  assert.ok(!day.includes('여권') && !day.includes('잠옷'))
  const abroad = Object.values(
    packingGroups({
      ...trip,
      country_code: 'JP',
      end_date: '2026-12-23',
      transport: '렌터카',
      purpose: '자연',
    }),
  ).flat()
  for (const item of ['여권', '잠옷', '운전면허증', '물병']) assert.ok(abroad.includes(item))
})
test('빈 목록은 완료가 아니며 제외한 물건은 별 계산에서 빠진다', () => {
  assert.equal(packingProgress([], []).stars, 0)
  const items = ['가', '나', '다', '라']
  assert.deepEqual(packingProgress(items, ['가', '마']), { count: 1, percent: 25, stars: 1 })
  assert.equal(packingProgress(items, items.slice(0, 3)).stars, 2)
  assert.equal(packingProgress(items, items).stars, 3)
})
test('회원과 여행별로 기록이 분리되고 직접 추가한 준비물도 복원된다', () => {
  assert.notEqual(packingKey(1, 2), packingKey(2, 2))
  assert.notEqual(packingKey(1, 2), packingKey(1, 3))
  const saved = { checked: ['카메라'], custom: ['카메라'], hidden: ['잠옷'] }
  assert.deepEqual(readPacking(JSON.stringify(saved)), saved)
  assert.throws(() => readPacking('{}'))
})
