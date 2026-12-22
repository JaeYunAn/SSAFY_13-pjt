import test from 'node:test'
import assert from 'node:assert/strict'
import { emptyDraftBook, readDraftBook, removeDraft, saveDraftEntry } from './surveyDrafts.js'
import { restoreStops, stayPlan } from './surveyStops.js'

const empty = JSON.stringify({ decided: null, reached: 0, wanted: [] })
const first = JSON.stringify({ decided: false, reached: 2, wanted: [], people: 2 })
const second = JSON.stringify({ decided: true, destination: 5, reached: 3, wanted: [], people: 1 })

test('이전 한 개짜리 임시 저장 기록을 목록에서 그대로 복원한다', () => {
  const book = readDraftBook(first)
  assert.equal(book.drafts.length, 1)
  assert.equal(book.activeId, book.drafts[0].id)
  assert.deepEqual(book.drafts[0].data, JSON.parse(first))
  assert.equal(book.drafts[0].updatedAt, null)
})

test('새로 쓰고 저장하면 기존 설문과 새 설문이 각각 남는다', () => {
  const book = saveDraftEntry(emptyDraftBook(), null, first, empty, 100)
  const newBook = saveDraftEntry(book, null, second, empty, 200)
  assert.notEqual(newBook.activeId, book.activeId)
  assert.deepEqual(
    newBook.drafts.map((draft) => draft.data),
    [JSON.parse(second), JSON.parse(first)],
  )
  assert.equal(newBook.drafts[0].updatedAt, 200)
})

test('같은 설문을 수정하면 같은 항목을 갱신하고 중복 생성하지 않는다', () => {
  const book = saveDraftEntry(emptyDraftBook(), null, first, empty, 100)
  const updated = saveDraftEntry(book, book.activeId, second, empty, 200)
  assert.equal(updated.activeId, book.activeId)
  assert.equal(updated.drafts.length, 1)
  assert.deepEqual(updated.drafts[0].data, JSON.parse(second))
  const unchanged = saveDraftEntry(updated, updated.activeId, second, empty, 300)
  assert.equal(unchanged.drafts[0].updatedAt, 200)
})

test('새로 쓰기의 빈 설문 저장과 선택한 설문 삭제는 다른 저장 내용을 보존한다', () => {
  const book = saveDraftEntry(emptyDraftBook(), null, first, empty, 100)
  const newBook = saveDraftEntry(book, null, second, empty, 200)
  const blank = saveDraftEntry(newBook, null, empty, empty, 300)
  assert.equal(blank.activeId, null)
  assert.equal(blank.drafts.length, 2)

  const removed = removeDraft(newBook, newBook.activeId)
  assert.equal(removed.activeId, null)
  assert.deepEqual(removed.drafts, book.drafts)
  assert.deepEqual(readDraftBook(JSON.stringify(removed)), removed)
})

test('저장 목록을 읽을 때 삭제된 현재 항목과 잘못된 항목을 무시한다', () => {
  const book = readDraftBook(JSON.stringify({ version: 1, activeId: 'wrong', drafts: [null] }))
  assert.deepEqual(book, emptyDraftBook())
})

test('임시 저장한 여러 도시의 순서와 박 수를 그대로 복원한다', () => {
  const snapshot = JSON.stringify({
    decided: true,
    destination: 5,
    reached: 3,
    stops: [
      { destination: 6, nights: 2, main: false },
      { destination: null, nights: 3, main: true },
    ],
  })
  const book = saveDraftEntry(emptyDraftBook(), null, snapshot, empty, 100)
  const loaded = readDraftBook(JSON.stringify(book)).drafts[0].data
  assert.deepEqual(stayPlan(restoreStops(loaded.stops), loaded.destination), [
    { destination: 6, nights: 2 },
    { destination: 5, nights: 3 },
  ])
})
