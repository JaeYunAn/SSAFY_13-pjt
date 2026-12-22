import { nextTick, onBeforeUnmount, ref } from 'vue'
import { dropIndex, movedTo } from './surveyStops.js'

// 도시 줄의 손잡이를 끌어(마우스와 손가락 모두) 순서를 바꾼다. 손잡이에서 위·아래 화살표 키로도 옮긴다.
// 설문의 여러 도시와 숙소 화면의 숙소 옮기기가 함께 쓴다.
// rows: 줄 목록 ref(줄마다 key), list: 줄(li)을 담은 목록 요소 ref, nameOf: 순서를 알릴 때 쓰는 줄 이름.
// 줄에는 data-stop="key"를, 손잡이에는 class="handle"을 단다.
export function useRowDrag(rows, list, nameOf) {
  const dragKey = ref(null) // 끌고 있는 줄
  const moveNotice = ref('') // 화면 읽기 프로그램에 알리는 순서 변경

  function move(from, to) {
    const moved = movedTo(rows.value, from, to)
    if (moved === rows.value) return false
    rows.value = moved
    moveNotice.value = `${nameOf(moved[to])}을(를) ${to + 1}번째로 옮겼습니다.`
    return true
  }

  function onMove(event) {
    const from = rows.value.findIndex((row) => row.key === dragKey.value)
    if (from < 0 || !list.value) return
    const boxes = [...list.value.children].map((row) => row.getBoundingClientRect())
    move(from, dropIndex(boxes, from, event.clientY))
  }

  function dragEnd() {
    dragKey.value = null
    window.removeEventListener('pointermove', onMove)
    window.removeEventListener('pointerup', dragEnd)
    window.removeEventListener('pointercancel', dragEnd)
  }

  function dragStart(event, row) {
    if (event.button !== 0) return
    event.preventDefault()
    dragKey.value = row.key
    window.addEventListener('pointermove', onMove)
    window.addEventListener('pointerup', dragEnd)
    window.addEventListener('pointercancel', dragEnd)
  }

  // 옮긴 뒤에도 같은 줄의 손잡이에 초점을 둔다.
  async function dragKeys(event, index) {
    const to = { ArrowUp: index - 1, ArrowDown: index + 1 }[event.key]
    if (to === undefined) return
    event.preventDefault()
    const { key } = rows.value[index]
    if (!move(index, to)) return
    await nextTick()
    list.value?.querySelector(`[data-stop="${key}"] .handle`)?.focus()
  }

  onBeforeUnmount(dragEnd)
  return { dragKey, moveNotice, dragStart, dragKeys }
}
