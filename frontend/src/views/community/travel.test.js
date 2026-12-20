import test from 'node:test'
import assert from 'node:assert/strict'
import { koreanDate, selectableTrips, schedulesByDay } from './travel.js'

test('한국 시간 자정부터 다음 날이 된다', () => {
  assert.equal(koreanDate('2026-12-19T14:59:59Z'), '2026-12-19')
  assert.equal(koreanDate('2026-12-19T15:00:00Z'), '2026-12-20')
})

const past = { end_date: '2026-12-19', is_public: false }
const today = { end_date: '2026-12-20', is_public: true }
const future = { end_date: '2026-12-21', is_public: false }
const trips = [past, today, future]

test('후기는 공개 여부에 관계없이 어제까지 끝난 여행만 선택한다', () => {
  assert.deepEqual(selectableTrips(trips, '후기', '2026-12-20'), [past])
})

test('코스 글은 공개한 여행만 선택하고 자유 글은 여행을 연결하지 않는다', () => {
  assert.deepEqual(selectableTrips(trips, '코스'), [today])
  assert.deepEqual(selectableTrips(trips, '자유'), [])
})

test('같은 날짜의 일정은 서버에서 받은 시간 순서대로 묶는다', () => {
  const morning = { date: '2026-12-20', title: '산책' }
  const lunch = { date: '2026-12-20', title: '점심' }
  const next = { date: '2026-12-21', title: '관광' }
  assert.deepEqual(schedulesByDay([morning, lunch, next]), {
    '2026-12-20': [morning, lunch],
    '2026-12-21': [next],
  })
})
