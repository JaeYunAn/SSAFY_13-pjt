import test from 'node:test'
import assert from 'node:assert/strict'
import {
  addNights,
  dropIndex,
  movedTo,
  nightsProblem,
  restoreStops,
  startStops,
  stayPlan,
  stopProblem,
  stopsOf,
  stopsTotal,
  tripNights,
  withStop,
  withoutStop,
} from './surveyStops.js'

const plain = (stops) =>
  stops.map(({ destination, nights, main }) => ({ destination, nights, main }))

test('날짜로 박 수를 세고 박 수로 종료일을 구한다', () => {
  assert.equal(tripNights('2027-01-10', '2027-01-22'), 12)
  assert.equal(tripNights('2027-01-10', '2027-01-10'), 0)
  assert.equal(tripNights('2027-01-10', ''), null)
  assert.equal(tripNights('2027-01-10', '2027-01-09'), null)
  assert.equal(addNights('2027-01-28', 5), '2027-02-02')
})

test('도시를 더하고 빼면 박 수가 여행 기간에 맞게 남는다', () => {
  let stops = startStops(12)
  assert.deepEqual(plain(stops), [
    { destination: null, nights: 11, main: true },
    { destination: null, nights: 1, main: false },
  ])
  stops[1].destination = 7
  stops = withStop(stops, 12)
  assert.deepEqual(
    stops.map((stop) => stop.nights),
    [10, 1, 1],
  )
  assert.equal(stopsTotal(stops), 12)
  assert.equal(new Set(stops.map((stop) => stop.key)).size, 3)

  // 뺀 도시의 1박은 바로 앞 도시에 더한다.
  stops = withoutStop(stops, 2)
  assert.deepEqual(
    stops.map((stop) => stop.nights),
    [10, 2],
  )
  assert.deepEqual(withoutStop(stops, 1), [])
})

test('날짜를 모르면 박 수 칸을 비워 둔다', () => {
  assert.deepEqual(
    startStops(null).map((stop) => stop.nights),
    ['', ''],
  )
  assert.equal(withStop(startStops(null), null).at(-1).nights, '')
})

test('끌어서 옮기면 다니는 순서가 바뀐다', () => {
  const stops = ['가', '나', '다', '라'].map((name) => ({ name }))
  const names = (rows) => rows.map(({ name }) => name).join('')
  assert.equal(names(movedTo(stops, 0, 2)), '나다가라')
  assert.equal(names(movedTo(stops, 3, 0)), '라가나다')
  assert.equal(movedTo(stops, 1, 1), stops)
  assert.equal(movedTo(stops, 1, 9), stops)
})

test('이웃 줄의 가운데를 넘어야 자리를 바꾼다', () => {
  // 높이가 다른 줄: 0~50, 60~160, 170~220
  const rows = [
    { top: 0, height: 50 },
    { top: 60, height: 100 },
    { top: 170, height: 50 },
  ]
  assert.equal(dropIndex(rows, 1, 30), 1)
  assert.equal(dropIndex(rows, 1, 20), 0)
  assert.equal(dropIndex(rows, 0, 115), 1)
  assert.equal(dropIndex(rows, 0, 300), 2)
  assert.equal(dropIndex(rows, 2, -40), 0)
})

test('10곳보다 많은 도시도 되살린다', () => {
  const saved = Array.from({ length: 12 }, (_, index) => ({ destination: index + 1, nights: 1 }))
  assert.equal(restoreStops(saved).length, 12)
})

test('저장한 구간과 임시 저장을 줄로 되살린다', () => {
  const trip = {
    destination: 1,
    stays: [
      { destination: 2, nights: 3 },
      { destination: 1, nights: 9 },
    ],
  }
  assert.deepEqual(plain(stopsOf(trip)), [
    { destination: 2, nights: 3, main: false },
    { destination: null, nights: 9, main: true },
  ])
  assert.deepEqual(stopsOf({ destination: 1, stays: [] }), [])
  assert.deepEqual(restoreStops('망가진 값'), [])
  assert.deepEqual(plain(restoreStops([{ nights: 'x' }, { destination: 3, nights: 2 }])), [
    { destination: null, nights: '', main: true },
    { destination: 3, nights: 2, main: false },
  ])
})

test('고르지 않은 도시, 함께 다닐 수 없는 도시, 잘못 적은 박 수를 알려 준다', () => {
  const name = (id) => ({ 5: '베이징' })[id]
  const stops = [
    { destination: null, nights: 9, main: true },
    { destination: null, nights: 3, main: false },
  ]
  assert.equal(stopProblem(stops, [1, 2], name), '2번째 도시를 골라 주세요.')
  stops[1].destination = 5
  assert.match(stopProblem(stops, [1, 2], name), /^베이징은\(는\) 대표 여행지와 함께/)
  assert.equal(stopProblem(stops, null, name), '')
  stops[1].destination = 2
  stops[0].nights = 0
  assert.equal(stopProblem(stops, [1, 2], name), '1번째 도시의 박 수를 1박 이상으로 적어 주세요.')
})

test('박 수의 합계가 여행 기간과 같아야 한다', () => {
  const stops = [
    { destination: null, nights: 9, main: true },
    { destination: 2, nights: 3, main: false },
  ]
  assert.equal(nightsProblem(stops, 12), '')
  assert.match(nightsProblem(stops, 10), /12박인데 여행 기간은 10박/)
  assert.match(nightsProblem(stops, 0), /2박 이상/)
  assert.equal(nightsProblem(stops, null), '')
  assert.equal(nightsProblem([], 3), '')
  assert.deepEqual(stayPlan(stops, 1), [
    { destination: 1, nights: 9 },
    { destination: 2, nights: 3 },
  ])
})
