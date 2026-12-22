// 위키미디어 공용(Commons) 사진의 작가와 라이선스를 화면에서 확인한다.
// 사진마다 이용 조건이 달라서, 원본 파일 페이지에 적힌 작가와 라이선스를 그대로 보여 준다.
// 받은 내용은 이 화면을 쓰는 동안만 기억하고 서버에 저장하지 않는다.
const COMMONS_API = 'https://commons.wikimedia.org/w/api.php'
const COMMONS_FILE = 'https://commons.wikimedia.org/wiki/File:'
// 한 번에 묻는 파일 수와 주소 길이 한도. 한국어 파일 이름은 주소에서 길어진다.
const MAX_FILES = 50
const MAX_TITLE_LENGTH = 3000

// HTML이 섞인 작가 이름(링크 등)에서 글자만 남긴다.
export function text(value) {
  if (!value) return ''
  if (typeof DOMParser === 'undefined')
    return String(value)
      .replace(/<[^>]+>/g, '')
      .trim()
  return new DOMParser().parseFromString(String(value), 'text/html').body.textContent.trim()
}

// 알려진 HTTPS 주소만 링크로 쓴다. host를 주면 그 주소인지도 본다.
export function secureUrl(value, host) {
  try {
    const url = new URL(value)
    if (
      url.protocol === 'https:' &&
      !url.username &&
      !url.password &&
      (!host || url.hostname === host)
    )
      return url.href
  } catch {
    // 주소가 아니면 링크를 만들지 않는다.
  }
  return ''
}

// 공용 파일 정보(extmetadata)에서 작가, 라이선스, 라이선스 주소를 꺼낸다.
export function creditFromMetadata(meta = {}) {
  return {
    author: text(meta.Attribution?.value) || text(meta.Artist?.value),
    license: text(meta.LicenseShortName?.value),
    licenseUrl: secureUrl(String(meta.LicenseUrl?.value ?? '').replace(/^http:/, 'https:')),
  }
}

// 카드에 넣기에 긴 작가 글(사용 안내까지 적은 경우 등)은 줄인다. 전체 글은 공용 파일 페이지에 있다.
export function shortAuthor(author, max = 60) {
  const line = author.replace(/\s+/g, ' ').trim()
  return line.length > max ? line.slice(0, max - 1).trimEnd() + '…' : line
}

// 사진 주소에서 공용 파일 이름을 꺼낸다. 공용 사진이 아니면 빈 글자.
// 예: https://commons.wikimedia.org/wiki/Special:FilePath/Busan%20Tower.jpg?width=800 → 'Busan Tower.jpg'
export function commonsFileName(imageUrl) {
  let url
  try {
    url = new URL(imageUrl)
  } catch {
    return ''
  }
  let file = ''
  if (url.hostname === 'commons.wikimedia.org') {
    file = url.pathname.match(/^\/wiki\/Special:FilePath\/(.+)$/i)?.[1] ?? ''
  } else if (
    url.hostname === 'upload.wikimedia.org' &&
    url.pathname.startsWith('/wikipedia/commons/')
  ) {
    const parts = url.pathname.split('/')
    file = parts.at(parts.includes('thumb') ? -2 : -1)
  }
  try {
    return decodeURIComponent(file).replaceAll('_', ' ').trim()
  } catch {
    return ''
  }
}

// 공용 파일 페이지 주소. 작가와 라이선스 원문이 있는 곳이다.
export function commonsFilePage(fileName) {
  return COMMONS_FILE + encodeURIComponent(fileName.replaceAll(' ', '_'))
}

// 주소가 너무 길어지지 않게 파일 이름을 나눠 묻는다.
function chunks(titles) {
  const parts = []
  let part = []
  let size = 0
  for (const title of titles) {
    const length = encodeURIComponent(title).length + 3
    if (part.length && (part.length >= MAX_FILES || size + length > MAX_TITLE_LENGTH)) {
      parts.push(part)
      part = []
      size = 0
    }
    part.push(title)
    size += length
  }
  if (part.length) parts.push(part)
  return parts
}

// 같은 때에 그려지는 사진(관광지 목록 한 쪽 등)의 정보를 한 번에 묻는 함수를 만든다.
// 불러오지 못하면 null을 주고, 다음에 다시 물을 수 있게 기억에서 뺀다.
export function createCreditLoader({ request = fetch } = {}) {
  const remembered = new Map()
  let waiting = new Map()
  let timer = null

  async function ask(titles) {
    const url = new URL(COMMONS_API)
    url.search = new URLSearchParams({
      action: 'query',
      format: 'json',
      formatversion: '2',
      origin: '*',
      redirects: '1',
      prop: 'imageinfo',
      iiprop: 'extmetadata',
      iiextmetadatafilter: 'Artist|Attribution|LicenseShortName|LicenseUrl',
      titles: titles.join('|'),
    })
    const response = await request(url)
    if (!response.ok) throw new Error('위키미디어 공용 자료를 불러오지 못했습니다.')
    const data = await response.json()
    if (data.error) throw new Error('위키미디어 공용 조회에 실패했습니다.')
    const query = data.query ?? {}
    // 공용은 이름을 고치거나(normalized) 옮긴 파일로 넘긴다(redirects). 마지막 이름을 따라간다.
    const moved = new Map(
      [...(query.normalized ?? []), ...(query.redirects ?? [])].map((change) => [
        change.from,
        change.to,
      ]),
    )
    const pages = new Map((query.pages ?? []).map((page) => [page.title, page]))
    return titles.map((title) => {
      for (let step = 0; step < 3 && moved.has(title); step += 1) title = moved.get(title)
      const meta = pages.get(title)?.imageinfo?.[0]?.extmetadata
      const credit = meta && creditFromMetadata(meta)
      return credit && (credit.author || credit.license) ? credit : null
    })
  }

  function flush() {
    timer = null
    const asked = waiting
    waiting = new Map()
    for (const titles of chunks([...asked.keys()])) {
      ask(titles).then(
        (credits) => titles.forEach((title, index) => asked.get(title)(credits[index])),
        () =>
          titles.forEach((title) => {
            remembered.delete(title)
            asked.get(title)(null)
          }),
      )
    }
  }

  return function loadCredit(fileName) {
    if (!fileName) return Promise.resolve(null)
    const title = 'File:' + fileName
    if (!remembered.has(title)) {
      remembered.set(title, new Promise((resolve) => waiting.set(title, resolve)))
      timer ??= setTimeout(flush, 0)
    }
    return remembered.get(title)
  }
}

export const loadCommonsCredit = createCreditLoader()
