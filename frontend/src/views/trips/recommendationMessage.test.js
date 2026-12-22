import test from 'node:test'
import assert from 'node:assert/strict'
import { recommendationMessage } from './recommendationMessage.js'

test('여행지와 숙소 추천에 프로필 닉네임을 넣는다', () => {
  assert.equal(
    recommendationMessage('현서', 'destination'),
    '베리가 현서님에게 딱 맞는 여행지를 찾고 있어요!',
  )
  assert.equal(
    recommendationMessage('현서', 'lodging'),
    '베리가 현서님을 위해 편안하게 머물 수 있는 숙소를 찾고 있어요!',
  )
})

test('닉네임이 없으면 여행자님이라고 부른다', () => {
  for (const nickname of [undefined, null, '', '  ']) {
    assert.equal(
      recommendationMessage(nickname, 'destination'),
      '베리가 여행자님에게 딱 맞는 여행지를 찾고 있어요!',
    )
    assert.equal(
      recommendationMessage(nickname, 'lodging'),
      '베리가 여행자님을 위해 편안하게 머물 수 있는 숙소를 찾고 있어요!',
    )
  }
})

test('닉네임이 님으로 끝나면 존칭을 중복하지 않는다', () => {
  assert.equal(
    recommendationMessage('  베리님  ', 'destination'),
    '베리가 베리님에게 딱 맞는 여행지를 찾고 있어요!',
  )
})
