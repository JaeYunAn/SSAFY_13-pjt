export const DRAFT_KEY = 'tripDraft'

export function emptyDraftBook() {
  return { version: 1, activeId: null, drafts: [] }
}

const isObject = (value) => value !== null && typeof value === 'object' && !Array.isArray(value)

function validDraft(data) {
  return (
    isObject(data) &&
    (data.wanted === undefined || Array.isArray(data.wanted)) &&
    (data.preferences === undefined || isObject(data.preferences))
  )
}

export function readDraftBook(raw) {
  if (!raw) return emptyDraftBook()
  const stored = JSON.parse(raw)
  if (!isObject(stored)) throw new Error('임시 저장 내용을 읽지 못했습니다.')

  // 기존에는 한 개의 설문만 저장했다. 첫 항목으로 옮겨 그대로 이어 쓸 수 있게 한다.
  if (stored.version === undefined && validDraft(stored)) {
    return {
      version: 1,
      activeId: 'legacy',
      drafts: [{ id: 'legacy', updatedAt: null, data: stored }],
    }
  }

  if (stored.version !== 1 || !Array.isArray(stored.drafts)) {
    throw new Error('임시 저장 목록을 읽지 못했습니다.')
  }
  const drafts = stored.drafts.filter(
    (draft) => isObject(draft) && typeof draft.id === 'string' && validDraft(draft.data),
  )
  const activeId = drafts.some((draft) => draft.id === stored.activeId) ? stored.activeId : null
  return { version: 1, activeId, drafts }
}

export function removeDraft(book, id) {
  return {
    ...book,
    activeId: book.activeId === id ? null : book.activeId,
    drafts: book.drafts.filter((draft) => draft.id !== id),
  }
}

export function saveDraftEntry(book, activeId, snapshot, empty, now = Date.now()) {
  if (snapshot === empty) return { ...removeDraft(book, activeId), activeId: null }

  const current = book.drafts.find((draft) => draft.id === activeId)
  if (current && JSON.stringify(current.data) === snapshot) {
    return { ...book, activeId: current.id }
  }

  const id = current?.id ?? `${now.toString(36)}-${Math.random().toString(36).slice(2, 10)}`
  const entry = { id, updatedAt: now, data: JSON.parse(snapshot) }
  return {
    ...book,
    activeId: id,
    drafts: [entry, ...book.drafts.filter((draft) => draft.id !== id)],
  }
}
