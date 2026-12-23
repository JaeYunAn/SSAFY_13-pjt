import { useTemplateRef, watch } from 'vue'

// 로딩 중 사라졌던 목록이 다시 렌더링된 뒤에만 이동한다.
export function usePageChange(change) {
  const start = useTemplateRef('resultsStart')
  let pending = false
  watch(
    start,
    (element) => {
      if (!pending || !element) return
      pending = false
      element.focus({ preventScroll: true })
      element.scrollIntoView({ block: 'start' })
    },
    { flush: 'post' },
  )
  return (page) => {
    pending = true
    change(page)
  }
}
