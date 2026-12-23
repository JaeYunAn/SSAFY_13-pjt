// Django REST framework의 PAGE_SIZE와 같은 값
export const pageSize = 20

export function pageNumbers(page, total, size = 5) {
  const start = Math.max(1, Math.min(page - Math.floor(size / 2), total - size + 1))
  const numbers = Array.from({ length: Math.min(total, size) }, (_, i) => start + i)
  if (size === 3) return numbers
  const end = numbers.at(-1)
  if (start > 2) numbers.unshift(start === 3 ? 2 : '…')
  if (start > 1) numbers.unshift(1)
  if (end < total - 1) numbers.push(end === total - 2 ? total - 1 : '…')
  if (end < total) numbers.push(total)
  return numbers
}
