import test from 'node:test'
import assert from 'node:assert/strict'
import { exampleTripName, renamedNotice, tripNameProblem } from './tripName.js'

test('예시 이름은 인원, 도시, 계절로 만든다', () => {
  assert.equal(
    exampleTripName({ people: 2, start_date: '2027-01-10', destination_name: '두바이' }),
    '둘이 떠나는 두바이 겨울 여행',
  )
  assert.equal(
    exampleTripName({ people: 1, start_date: '2027-07-01', destination_name: '부산' }),
    '혼자 떠나는 부산 여름 여행',
  )
  assert.equal(
    exampleTripName({ people: 6, start_date: '2027-04-05', destination_name: '로스앤젤레스' }),
    '6명이 함께하는 로스앤젤레스 봄 여행',
  )
  // 숙소를 옮기는 여행은 첫 도시, 여행지가 없으면 도시를 빼고 만든다.
  assert.equal(
    exampleTripName({ people: 3, start_date: '2027-10-01', cities: ['오사카', '교토'] }),
    '셋이 떠나는 오사카 가을 여행',
  )
  assert.equal(exampleTripName({ people: 2, start_date: '' }), '둘이 떠나는 여행')
})

test('이름은 앞뒤 공백을 빼고 1~100자', () => {
  assert.equal(tripNameProblem('   '), '여행 이름을 입력해 주세요.')
  assert.equal(tripNameProblem('가'.repeat(101)), '여행 이름은 100자까지 쓸 수 있습니다.')
  assert.equal(tripNameProblem(` ${'가'.repeat(100)} `), '')
  assert.equal(tripNameProblem('친구 셋이 떠나는 부산 먹방'), '')
})

test('이름을 바꾸면 새 이름을 넣어 알린다', () => {
  assert.equal(renamedNotice('엄마랑 두바이'), '여행 이름을 "엄마랑 두바이"(으)로 바꿨습니다.')
})
