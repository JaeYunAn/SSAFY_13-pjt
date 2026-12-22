import { START_LOCATION } from 'vue-router'

// 다시 로그인한 뒤 돌아올 페이지. 첫 화면을 그리기 전에는 router가 아직 시작 위치('/')에 있으므로
// 주소창의 주소(가려던 페이지)를 쓴다. 예: /trips를 새로 열자마자 로그인이 만료된 경우
export function returnTo(router) {
  const current = router.currentRoute.value
  return current === START_LOCATION ? router.resolve(router.options.history.location) : current
}
