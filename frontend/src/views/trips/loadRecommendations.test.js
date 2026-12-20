import test from 'node:test'
import assert from 'node:assert/strict'
import { loadRecommendations } from './loadRecommendations.js'

for (const minimum of [2000, 2800]) {
  for (const elapsed of [300, 4000]) {
    test('새 추천 최소 ' + minimum + 'ms, 응답 ' + elapsed + 'ms', async (t) => {
      let now = 0
      t.mock.method(performance, 'now', () => now)
      const timers = t.mock.method(globalThis, 'setTimeout', (done) => done())
      const data = [{ rank: 1 }]
      const client = {
        get: async () => ({ data: [] }),
        post: async () => {
          now = elapsed
          return { data }
        },
      }
      assert.equal(await loadRecommendations(client, '/', minimum, () => {}), data)
      assert.deepEqual(
        timers.mock.calls.map((call) => call.arguments[1]),
        elapsed < minimum ? [minimum - elapsed] : [],
      )
    })
  }
}
test('저장된 여행지 추천과 오류는 기다리지 않는다', async (t) => {
  const timers = t.mock.method(globalThis, 'setTimeout', (done) => done())
  const data = [{ rank: 1 }]
  assert.equal(
    await loadRecommendations({ get: async () => ({ data }) }, '/', 2800, assert.fail),
    data,
  )
  await assert.rejects(
    loadRecommendations(
      {
        get: async () => ({ data: [] }),
        post: async () => {
          throw Error('추천 실패')
        },
      },
      '/',
      2800,
      () => {},
    ),
    /추천 실패/,
  )
  assert.equal(timers.mock.callCount(), 0)
})

test('저장된 숙소도 첫 표시부터 2.8초를 채우고 재생성하지 않는다', async (t) => {
  t.mock.method(performance, 'now', () => 1500)
  const timers = t.mock.method(globalThis, 'setTimeout', (done) => done())
  const data = [{ rank: 1 }]
  const result = await loadRecommendations(
    { get: async () => ({ data }) },
    '/',
    2800,
    assert.fail,
    { showIntro: true, painted: Promise.resolve(1200) },
  )
  assert.equal(result, data)
  assert.equal(timers.mock.calls[0].arguments[1], 2500)
})

test('구간별 숙소 추천은 조회와 새 추천에 같은 구간 번호를 보낸다', async () => {
  const calls = []
  const client = {
    get: async (url, config) => {
      calls.push(config.params.stay)
      return { data: [] }
    },
    post: async (url, body, config) => {
      calls.push(config.params.stay)
      return { data: [{ rank: 1 }] }
    },
  }
  await loadRecommendations(client, '/', 0, () => {}, { config: { params: { stay: 42 } } })
  assert.deepEqual(calls, [42, 42])
})
