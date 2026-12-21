// 동행인 의견 모으기(API 49~54)의 화면 도우미. 결과 규칙은 서버(trips/votes.py)와 같다.

export const RESULT_TEXT = {
  agree: '찬성이 많아 넣어요',
  disagree: '반대가 많아 빼요',
}

// 서버가 준 내 의견을 고를 수 있는 값으로 바꾼다. {관광지 번호: true | false | null}
export const myOpinions = (candidates) =>
  Object.fromEntries(candidates.map((row) => [row.attraction, row.my_vote]))

// 서버에 보낼 내 의견. 고르지 않은 곳은 보내지 않는다.
export const toVotes = (candidates, opinions) =>
  candidates
    .map((row) => ({ attraction: row.attraction, agree: opinions[row.attraction] }))
    .filter((vote) => typeof vote.agree === 'boolean')

// 의견이 갈리거나 동점인 곳이 하나도 없는지
export const isUnanimous = (candidates) =>
  candidates.length > 0 &&
  candidates.every((row) => row.result !== 'tie' && !(row.agree && row.disagree))

// 결과를 반영했을 때 가고 싶은 관광지에 들어갈 후보
export const chosenBy = (candidates, ties) =>
  candidates.filter(
    (row) => row.result === 'agree' || (row.result === 'tie' && ties.includes(row.attraction)),
  )
