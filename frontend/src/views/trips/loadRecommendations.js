// 새 추천과 숙소 다시 보기에서는 화면이 그려진 뒤 남은 시간만 기다린다.
export async function loadRecommendations(
  client,
  url,
  minimumMs,
  onCreate,
  { showIntro = false, painted = performance.now() } = {},
) {
  let { data } = await client.get(url)
  if (data.length) {
    if (!showIntro) return data
  } else {
    onCreate()
    data = (await client.post(url)).data
  }
  const start = await painted
  const remaining = minimumMs - (performance.now() - start)
  if (remaining > 0) await new Promise((resolve) => setTimeout(resolve, remaining))
  return data
}
