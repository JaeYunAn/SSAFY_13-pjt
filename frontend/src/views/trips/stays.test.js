import test from 'node:test'
import assert from 'node:assert/strict'
import {
  citiesOf,
  cityNames,
  dayStays,
  isMove,
  nightsOf,
  placeText,
  stayText,
  staysOf,
  withDates,
} from './stays.js'

const trip = {
  start_date: '2027-01-10',
  end_date: '2027-01-14',
  destination: 2,
  destination_name: '부산',
  lodging: 16,
  lodging_name: '호텔',
  stays: [],
}

test('구간이 없으면 여행 전체가 한 구간이다', () => {
  assert.equal(nightsOf(trip), 4)
  const [stay] = staysOf(trip)
  assert.deepEqual([stay.destination, stay.lodging, stay.nights], [2, 16, 4])
  assert.deepEqual([stay.check_in, stay.check_out], ['2027-01-10', '2027-01-14'])
})

test('숙소를 옮기는 날은 아침 구간과 밤 구간이 다르다', () => {
  const stays = withDates(
    [
      { name: '부산', nights: 2 },
      { name: '서울', nights: 2 },
    ],
    '2027-01-10',
  )
  assert.deepEqual(
    stays.map((stay) => [stay.check_in, stay.check_out]),
    [
      ['2027-01-10', '2027-01-12'],
      ['2027-01-12', '2027-01-14'],
    ],
  )
  const [busan, seoul] = stays
  assert.deepEqual(dayStays(stays, '2027-01-10'), { morning: busan, night: busan })
  assert.deepEqual(dayStays(stays, '2027-01-12'), { morning: busan, night: seoul })
  assert.deepEqual(dayStays(stays, '2027-01-14'), { morning: seoul, night: seoul })
  assert.equal(stayText(stays), '부산 2박 → 서울 2박')
  assert.deepEqual(cityNames([...stays, { name: '부산', nights: 1 }]), ['부산', '서울'])
  assert.equal(placeText({ stays }), '부산 · 서울')
  assert.equal(placeText({ stays: [], destination_name: '부산' }), '부산')
})

test('숙소 이동 일정을 알아본다', () => {
  assert.equal(isMove({ attraction: null, title: '숙소 이동: 부산 → 서울' }), true)
  assert.equal(isMove({ attraction: 3, title: '숙소 이동 전망대' }), false)
  assert.equal(isMove({ attraction: null, title: '점심 식사' }), false)
})

test('관광지는 묵는 도시에서만 찾는다', () => {
  assert.deepEqual(citiesOf(trip), [{ id: 2, name: '부산' }])
  assert.deepEqual(citiesOf({ ...trip, destination: null }), [])
  const stays = [
    { destination: 2, destination_name: '부산' },
    { destination: 5, destination_name: '경주' },
    { destination: 2, destination_name: '부산' },
  ]
  assert.deepEqual(citiesOf({ ...trip, stays }), [
    { id: 2, name: '부산' },
    { id: 5, name: '경주' },
  ])
})
