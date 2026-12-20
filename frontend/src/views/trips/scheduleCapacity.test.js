import test from 'node:test'
import assert from 'node:assert/strict'
import { scheduleCapacity } from './scheduleCapacity.js'

const trip = { start_date: '2026-12-25', end_date: '2027-01-07' }

test('14일 여행에서 15곳만 등록된 도시라면 생성 전에 안내한다', () => {
  const result = scheduleCapacity(trip, 15, 0)
  assert.equal(result.days, 14)
  assert.equal(result.target, 56)
  assert.equal(result.available, 15)
  assert.equal(result.short, true)
  assert.equal(result.limited, false)
})

test('윤일을 포함한 3일 여행에서 설문별 방문 목표와 경계를 확인한다', () => {
  for (const [pace, goal] of [
    ['여유롭게', 9],
    ['보통', 12],
    ['알차게', 15],
    ['상관없음', 12],
  ]) {
    const dates = { start_date: '2028-02-28', end_date: '2028-03-01', preferences: { pace } }
    assert.equal(scheduleCapacity(dates, goal, 0).short, false)
    assert.equal(scheduleCapacity(dates, goal - 1, 0).short, true)
  }
})

test('맛집과 후보 제한을 반영하고 식당만 있는 도시를 구분한다', () => {
  // 14일 여행은 후보가 60곳까지 늘어난다. 3일 여행은 30곳이다.
  assert.equal(scheduleCapacity(trip, 40, 10).available, 30)
  const short = { start_date: '2027-01-10', end_date: '2027-01-12' }
  assert.equal(scheduleCapacity(short, 40, 10).available, 22)
  assert.equal(scheduleCapacity(trip, 100, 0).limited, true)
  assert.equal(scheduleCapacity(trip, 15, 3).sights, 12)
  assert.equal(scheduleCapacity(trip, 0, 0).available, 0)
  assert.equal(scheduleCapacity(trip, 2, 2).sights, 0)
})

test('근교 당일치기를 고르면 근교 관광지도 세고, 고르지 않으면 세지 않는다', () => {
  const asked = { ...trip, preferences: { day_trip: '넣기' } }
  const result = scheduleCapacity(asked, 15, 0, 30)
  assert.equal(result.nearby, 30)
  assert.equal(result.short, true) // 15 + 30 < 56
  assert.equal(scheduleCapacity(asked, 15, 0, 50).short, false)
  assert.equal(scheduleCapacity(trip, 15, 0, 50).nearby, 0)
  // 여행지에 관광지가 넉넉해도 근교는 이틀치(하루 4곳 × 2)까지 보여 준다.
  const full = {
    start_date: '2027-01-10',
    end_date: '2027-01-12',
    preferences: { day_trip: '넣기' },
  }
  assert.equal(scheduleCapacity(full, 30, 0, 20).nearby, 8)
  // 숙소를 옮기며 여러 도시를 다니겠다고 해도 근교 관광지를 센다.
  const moving = { ...full, preferences: { day_trip: '숙소 옮기기' } }
  assert.equal(scheduleCapacity(moving, 30, 0, 20).nearby, 8)
})
