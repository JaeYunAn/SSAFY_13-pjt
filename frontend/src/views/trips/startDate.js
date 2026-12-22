import { koreanDate } from '../community/travel.js'

// 출발일 확인. 서버의 trips/dates.py와 같은 규칙과 문구다. 오늘은 서울 시간으로 센다.
// saved는 고치고 있는 여행의 원래 출발일이다. 이미 떠난 여행도 출발일을 그대로 두면 다른 것을 고칠 수 있다.
export function startProblem(start, saved = '', today = koreanDate()) {
  if (!start || start >= today || start === saved) return ''
  return `출발일이 이미 지났습니다. 오늘(${today})이나 그 뒤의 날짜를 다시 골라 주세요.`
}

export { koreanDate as today }
