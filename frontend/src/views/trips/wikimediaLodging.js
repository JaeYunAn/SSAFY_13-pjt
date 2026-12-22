import { distanceKm, normalizedPlaceName } from './placeIdentity.js'

const WIKIDATA_API = 'https://www.wikidata.org/w/api.php'
const COMMONS_API = 'https://commons.wikimedia.org/w/api.php'
const LODGING_TYPES = new Set([
  'Q27686', // 호텔
  'Q5056668', // 숙박업소
  'Q654772', // 호스텔
  'Q2460422', // 게스트하우스
  'Q256020', // 여관
  'Q617839', // 아파트 호텔
  'Q875157', // 리조트
])

async function query(endpoint, params, signal, request) {
  const url = new URL(endpoint)
  url.search = new URLSearchParams({ format: 'json', origin: '*', ...params })
  const response = await request(url, { signal })
  if (!response.ok) throw new Error('위키미디어 자료를 불러오지 못했습니다.')
  const data = await response.json()
  if (data.error) throw new Error('위키미디어 조회에 실패했습니다.')
  return data
}

function values(entity, property) {
  const claims = (entity.claims?.[property] ?? []).filter((item) => item.rank !== 'deprecated')
  return claims.map((item) => item.mainsnak?.datavalue?.value).filter((value) => value != null)
}

function searchLanguage(name) {
  if (/[가-힣]/u.test(name)) return 'ko'
  if (/[\p{Script=Hiragana}\p{Script=Katakana}]/u.test(name)) return 'ja'
  if (/\p{Script=Han}/u.test(name)) return 'zh'
  return 'en'
}

function matchedEntity(lodging, candidates, entities) {
  const name = normalizedPlaceName(lodging.name)
  const location = { lat: lodging.latitude, lng: lodging.longitude }
  const matches = []
  for (const candidate of candidates) {
    const entity = entities[candidate.id]
    if (!entity) continue
    const isLodging =
      values(entity, 'P31').some((type) => LODGING_TYPES.has(type.id)) ||
      /\b(hotel|hostel|motel|guest ?house|resort|inn|lodging|bed and breakfast)\b/i.test(
        candidate.description ?? '',
      )
    if (!isLodging) continue

    const labels = [
      candidate.label,
      candidate.match?.text,
      ...Object.values(entity.labels ?? {}).map((item) => item.value),
      ...Object.values(entity.aliases ?? {})
        .flat()
        .map((item) => item.value),
    ]
      .map(normalizedPlaceName)
      .filter(Boolean)
    const exact = labels.includes(name)
    const similar = labels.some(
      (label) =>
        Math.min(name.length, label.length) >= 5 && (name.includes(label) || label.includes(name)),
    )
    if (!exact && !similar) continue

    const distances = values(entity, 'P625')
      .filter((coord) => Number.isFinite(coord.latitude) && Number.isFinite(coord.longitude))
      .map((coord) => distanceKm(location, { lat: coord.latitude, lng: coord.longitude }))
    const distance = Math.min(...distances)
    if (distance <= (exact ? 0.3 : 0.1)) matches.push({ entity, exact, distance })
  }
  matches.sort((a, b) => Number(b.exact) - Number(a.exact) || a.distance - b.distance)
  return matches[0]?.entity ?? null
}

function text(value) {
  if (!value) return ''
  if (typeof DOMParser === 'undefined')
    return String(value)
      .replace(/<[^>]+>/g, '')
      .trim()
  return new DOMParser().parseFromString(String(value), 'text/html').body.textContent.trim()
}

function secureUrl(value, host) {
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
    // 알려진 HTTPS 주소만 표시한다.
  }
  return ''
}

function commonsPhoto(page) {
  const info = page.imageinfo?.[0]
  if (!info || !['image/jpeg', 'image/png', 'image/webp'].includes(info.mime)) return null
  const imageUrl =
    secureUrl(info.thumburl, 'upload.wikimedia.org') ||
    secureUrl(info.thumburl, 'thumb.wikimedia.org') ||
    secureUrl(info.url, 'upload.wikimedia.org')
  const sourceUrl = secureUrl(info.descriptionurl, 'commons.wikimedia.org')
  const meta = info.extmetadata ?? {}
  const license = text(meta.LicenseShortName?.value)
  const author = text(meta.Attribution?.value) || text(meta.Artist?.value)
  const licenseUrl = secureUrl(String(meta.LicenseUrl?.value ?? '').replace(/^http:/, 'https:'))
  // 저작자 표시가 가능한 재사용 허가 사진만 사용한다.
  const attributionLicense = /^CC BY(?:-SA)?\s[1-4]\.\d(?:\s|$)/i.test(license)
  const publicDomain = /^(CC0(?:\s|$)|Public domain$)/i.test(license)
  if (
    !imageUrl ||
    !sourceUrl ||
    (!attributionLicense && !publicDomain) ||
    (attributionLicense && (!author || !licenseUrl))
  )
    return null
  return {
    imageUrl,
    sourceUrl,
    author,
    license,
    licenseUrl,
    title: page.title.replace(/^File:/, ''),
  }
}

const imageParams = {
  action: 'query',
  formatversion: '2',
  prop: 'imageinfo',
  iiprop: 'url|extmetadata|mime',
  iiurlwidth: '800',
  iiextmetadatafilter: 'Artist|Attribution|LicenseShortName|LicenseUrl',
}

// 구글에 사진이 없을 때만, 이름·종류·위치가 맞는 위키데이터 숙소의 실제 사진을 찾는다.
export async function findWikimediaLodgingPhoto(lodging, { signal, request = fetch } = {}) {
  if (!lodging.name || !Number.isFinite(lodging.latitude) || !Number.isFinite(lodging.longitude))
    return null
  const language = searchLanguage(lodging.name)
  const search = await query(
    WIKIDATA_API,
    {
      action: 'wbsearchentities',
      search: lodging.name,
      language,
      uselang: 'en',
      limit: '5',
    },
    signal,
    request,
  )
  const candidates = (search.search ?? []).filter((item) => /^Q\d+$/.test(item.id))
  if (!candidates.length) return null
  const data = await query(
    WIKIDATA_API,
    {
      action: 'wbgetentities',
      ids: candidates.map((item) => item.id).join('|'),
      props: 'claims|labels|aliases',
      languages: language === 'en' ? 'en' : `${language}|en`,
    },
    signal,
    request,
  )
  const entity = matchedEntity(lodging, candidates, data.entities ?? {})
  if (!entity) return null

  const files = values(entity, 'P18')
    .filter((value) => typeof value === 'string')
    .slice(0, 2)
  if (files.length) {
    const images = await query(
      COMMONS_API,
      {
        ...imageParams,
        titles: files.map((file) => `File:${file}`).join('|'),
      },
      signal,
      request,
    )
    const photo = (images.query?.pages ?? []).map(commonsPhoto).find(Boolean)
    if (photo) return photo
  }

  // 대표 사진이 없다면 공용에서 해당 숙소를 직접 묘사한다고 등록한 사진만 찾는다.
  if (!/^Q\d+$/.test(entity.id)) return null
  const depictions = await query(
    COMMONS_API,
    {
      ...imageParams,
      generator: 'search',
      gsrnamespace: '6',
      gsrlimit: '3',
      gsrsearch: `haswbstatement:P180=${entity.id}`,
    },
    signal,
    request,
  )
  return (depictions.query?.pages ?? []).map(commonsPhoto).find(Boolean) ?? null
}
