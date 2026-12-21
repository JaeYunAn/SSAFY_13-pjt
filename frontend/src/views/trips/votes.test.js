import test from 'node:test'
import assert from 'node:assert/strict'
import { chosenBy, isUnanimous, myOpinions, toVotes } from './votes.js'

const row = (attraction, agree, disagree, result, my_vote = null) => ({
  attraction,
  agree,
  disagree,
  result,
  my_vote,
})

test('고르지 않은 곳은 보내지 않는다', () => {
  const rows = [row(1, 1, 0, 'agree', true), row(2, 0, 1, 'disagree', false), row(3, 0, 0, 'tie')]
  assert.deepEqual(myOpinions(rows), { 1: true, 2: false, 3: null })
  assert.deepEqual(toVotes(rows, myOpinions(rows)), [
    { attraction: 1, agree: true },
    { attraction: 2, agree: false },
  ])
})

test('의견이 갈리거나 동점이면 모두 같은 것이 아니다', () => {
  assert.equal(isUnanimous([row(1, 2, 0, 'agree'), row(2, 0, 2, 'disagree')]), true)
  assert.equal(isUnanimous([row(1, 2, 1, 'agree')]), false)
  assert.equal(isUnanimous([row(1, 0, 0, 'tie')]), false)
  assert.equal(isUnanimous([]), false)
})

test('찬성이 많은 곳과 직접 고른 동점만 들어간다', () => {
  const rows = [
    row(1, 2, 0, 'agree'),
    row(2, 1, 1, 'tie'),
    row(3, 1, 1, 'tie'),
    row(4, 0, 1, 'disagree'),
  ]
  assert.deepEqual(
    chosenBy(rows, [2, 4]).map((item) => item.attraction),
    [1, 2],
  )
})
