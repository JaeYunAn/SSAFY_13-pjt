export function accountError(error, fallback) {
  const data = error.response?.data
  if (typeof data?.detail === 'string') return data.detail
  const messages = Object.values(data ?? {})
    .flat()
    .filter((message) => typeof message === 'string')
  return typeof data === 'object' && messages.length ? messages.join(' ') : fallback
}

export function afterLogin(redirect) {
  if (typeof redirect === 'string' && /^\/(?![/\\])/.test(redirect)) return redirect
  return { name: 'home' }
}
