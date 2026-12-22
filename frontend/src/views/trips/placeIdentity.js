export function distanceKm(a, b) {
  const rad = Math.PI / 180
  const half =
    Math.sin(((b.lat - a.lat) * rad) / 2) ** 2 +
    Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(((b.lng - a.lng) * rad) / 2) ** 2
  return 6371 * 2 * Math.asin(Math.sqrt(Math.min(1, half)))
}

export function normalizedPlaceName(name) {
  if (typeof name !== 'string') return ''
  return name
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]/gu, '')
}
