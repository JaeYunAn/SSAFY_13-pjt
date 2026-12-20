import assert from 'node:assert/strict'
import { test } from 'node:test'

import { FLIGHT, chooseMode } from './routeChoice.js'

const trip = { people: 2, budget: null, preferences: {}, transport: '대중교통' }
const option = (mode, minutes, detail = '') => ({ mode, minutes, fare: null, detail })

test('먼 거리를 비행기로 어림잡았으면 비행기를 권한다', () => {
  const options = [option('walk', 9000), option('transit', 290, FLIGHT), option('taxi', 442)]
  assert.deepEqual(chooseMode(options, trip), {
    mode: 'transit',
    label: '비행기',
    reason: '먼 거리라 비행기로 가는 것을 권합니다.',
  })
  // 렌터카로 다녀도 비행기를 권한다.
  assert.equal(chooseMode(options, { ...trip, transport: '렌터카' }).label, '비행기')
})

test('비행기가 아닌 대중교통은 그대로 고른다', () => {
  const options = [option('walk', 60), option('transit', 30), option('taxi', 25)]
  assert.equal(chooseMode(options, trip).label, '대중교통')
})
