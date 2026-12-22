import test from 'node:test'
import assert from 'node:assert/strict'
import {
  REVIEW_LIMIT,
  findLodgingDetails,
  findPlaceHours,
  hoursSummary,
  googleRouteOptions,
  httpUrl,
  placeSummary,
} from './googleInfo.js'

const lodging = { name: 'Example Hotel', latitude: 35, longitude: 129, address: 'Example Road' }

function fakeMaps({ name = lodging.name, latitude = 35, longitude = 129, type = 'hotel' } = {}) {
  const place = {
    id: 'example-place-id',
    displayName: name,
    location: { lat: () => latitude, lng: () => longitude },
    types: [type],
    websiteURI: 'https://example.com/',
    photos: [],
  }
  return {
    place,
    maps: {
      importLibrary: async () => ({
        Place: {
          searchByText: async (request) => {
            assert.deepEqual(request.fields, ['id'])
            assert.equal(request.includedType, 'lodging')
            assert.equal(request.locationBias.lat, lodging.latitude)
            return {
              places: [
                {
                  fetchFields: async ({ fields }) => {
                    assert.ok(fields.includes('photos'))
                    assert.ok(fields.includes('websiteURI'))
                    return { place }
                  },
                },
              ],
            }
          },
        },
      }),
    },
  }
}

test('숙소 이름과 위치가 일치하면 사진과 홈페이지 정보를 돌려준다', async () => {
  const { maps, place } = fakeMaps()
  const found = await findLodgingDetails(maps, lodging, '부산')
  assert.equal(found, place)
  assert.equal(found.id, 'example-place-id')
})

test('이름이 같아도 먼 숙소는 사용하지 않는다', async () => {
  const { maps } = fakeMaps({ latitude: 35.02 })
  assert.equal(await findLodgingDetails(maps, lodging, '부산'), null)
})

test('같은 거리에 검색된 식당이나 이름이 다른 숙소의 정보는 사용하지 않는다', async () => {
  const restaurant = fakeMaps({ type: 'restaurant' })
  const otherHotel = fakeMaps({ name: 'Another Hotel', latitude: 35.001 })
  assert.equal(await findLodgingDetails(restaurant.maps, lodging, '부산'), null)
  assert.equal(await findLodgingDetails(otherHotel.maps, lodging, '부산'), null)
})

test('좌표가 제공되지 않으면 외부 조회를 하지 않는다', async () => {
  const maps = { importLibrary: () => assert.fail('좌표 없이 조회함') }
  assert.equal(await findLodgingDetails(maps, { name: lodging.name }, '부산'), null)
})

function review(index, extra = {}) {
  return {
    authorAttribution: {
      displayName: `작성자${index}`,
      uri: `https://www.google.com/maps/contrib/${index}`,
      photoURI: `//lh3.googleusercontent.com/a/${index}`,
    },
    rating: 5,
    relativePublishTimeDescription: '2주 전',
    text: `  좋아요 ${index}  `,
    textLanguageCode: 'ko',
    originalText: `좋아요 ${index}`,
    originalTextLanguageCode: 'ko',
    googleMapsURI: `https://www.google.com/maps/reviews/${index}`,
    flagContentURI: `https://www.google.com/local/review/rap/report?r=${index}`,
    ...extra,
  }
}

const item = { date: '2027-01-04', start_time: '10:00', end_time: '11:00' }

test('리뷰는 구글이 준 순서대로 앞의 3개만, 작성자와 원본·신고 링크를 함께 넘긴다', () => {
  const found = {
    displayName: '에펠탑',
    rating: 4.7,
    userRatingCount: 1000,
    googleMapsURI: 'https://maps.google.com/?cid=1',
    reviews: [1, 2, 3, 4, 5].map((index) => review(index)),
  }
  const summary = placeSummary(found, item)
  assert.equal(REVIEW_LIMIT, 3)
  assert.deepEqual(
    summary.reviews.map((row) => row.author),
    ['작성자1', '작성자2', '작성자3'],
  )
  assert.deepEqual(summary.reviews[0], {
    author: '작성자1',
    authorUri: 'https://www.google.com/maps/contrib/1',
    photo: 'https://lh3.googleusercontent.com/a/1',
    rating: 5,
    when: '2주 전',
    text: '좋아요 1',
    translated: false,
    original: '',
    originalLanguage: '',
    uri: 'https://www.google.com/maps/reviews/1',
    reportUri: 'https://www.google.com/local/review/rap/report?r=1',
  })
  assert.equal(summary.uri, 'https://maps.google.com/?cid=1')
  assert.deepEqual(summary.hours, [])
  assert.equal(summary.open, undefined)
})

test('번역된 리뷰는 표시하고 원문을 넘기며, 글이 없는 리뷰와 이상한 주소도 다룬다', () => {
  const [translated, empty] = placeSummary(
    {
      displayName: 'Louvre',
      reviews: [
        review(1, { text: '멋져요', originalText: 'Magnifique', originalTextLanguageCode: 'fr' }),
        review(2, {
          text: undefined,
          originalText: undefined,
          rating: undefined,
          googleMapsURI: 'javascript:alert(1)',
          flagContentURI: undefined,
          authorAttribution: { displayName: '익명' },
        }),
      ],
    },
    item,
  ).reviews
  assert.equal(translated.translated, true)
  assert.equal(translated.original, 'Magnifique')
  assert.equal(translated.originalLanguage, 'fr')
  assert.equal(empty.text, '')
  assert.equal(empty.rating, null)
  assert.equal(empty.translated, false)
  assert.equal(empty.uri, '')
  assert.equal(empty.reportUri, '')
  assert.equal(empty.photo, '')
  assert.equal(empty.authorUri, '')
  assert.deepEqual(placeSummary({ displayName: '리뷰 없음' }, item).reviews, [])
})

test('http(s) 주소만 링크로 쓴다', () => {
  assert.equal(httpUrl('https://example.com/a'), 'https://example.com/a')
  assert.equal(httpUrl('javascript:alert(1)'), '')
  assert.equal(httpUrl('https://user:pw@example.com/'), '')
  assert.equal(httpUrl(undefined), '')
})

test('구글로 바꾼 이동 시간에는 출처를 번역하지 않은 Google Maps로 적는다', async () => {
  const maps = {
    importLibrary: async () => ({
      Route: {
        computeRoutes: async ({ travelMode }) => ({
          routes: travelMode === 'WALKING' ? [{ durationMillis: 600000, legs: [] }] : [],
        }),
      },
    }),
  }
  const options = [
    { mode: 'walk', minutes: 20, source: '추정' },
    { mode: 'taxi', minutes: 5, source: '추정' },
  ]
  const [walk, taxi] = await googleRouteOptions(maps, {}, {}, options, 2)
  assert.equal(walk.source, 'Google Maps')
  assert.equal(walk.minutes, 10)
  assert.equal(taxi.source, '추정')
})

const week = ['월요일: 오전 9:00~오후 5:00', '화요일: 휴무일']

test('영업 요일·시간은 요일마다 한 줄로, 임시 휴업과 폐업은 알림 글로 바꾼다', () => {
  assert.deepEqual(
    hoursSummary({
      regularOpeningHours: { weekdayDescriptions: week },
      businessStatus: 'OPERATIONAL',
      googleMapsURI: 'https://maps.google.com/?cid=9',
    }),
    { hours: week, closed: '', uri: 'https://maps.google.com/?cid=9' },
  )
  assert.equal(hoursSummary({ businessStatus: 'CLOSED_TEMPORARILY' }).closed, '임시 휴업')
  assert.equal(hoursSummary({ businessStatus: 'CLOSED_PERMANENTLY' }).closed, '폐업')
  assert.deepEqual(hoursSummary({ googleMapsURI: 'javascript:alert(1)' }), {
    hours: [],
    closed: '',
    uri: '',
  })
})

test('관광지 영업시간은 필요한 칸만 받고, 1km 밖에서 찾은 곳은 쓰지 않는다', async () => {
  const asked = []
  const maps = (latitude) => ({
    importLibrary: async () => ({
      Place: {
        searchByText: async (request) => {
          asked.push(request.fields)
          return {
            places: [
              {
                fetchFields: async ({ fields }) => {
                  asked.push(fields)
                  return {
                    place: {
                      location: { lat: () => latitude, lng: () => 2.2945 },
                      regularOpeningHours: { weekdayDescriptions: week },
                      businessStatus: 'CLOSED_TEMPORARILY',
                    },
                  }
                },
              },
            ],
          }
        },
      },
    }),
  })
  const near = await findPlaceHours(maps(48.8584), '에펠탑', { lat: 48.8584, lng: 2.2945 })
  assert.deepEqual(near, { hours: week, closed: '임시 휴업', uri: '' })
  assert.deepEqual(asked[0], ['id'])
  assert.deepEqual(asked[1], [
    'displayName',
    'location',
    'regularOpeningHours',
    'businessStatus',
    'googleMapsURI',
  ])
  assert.equal(await findPlaceHours(maps(48.9), '에펠탑', { lat: 48.8584, lng: 2.2945 }), null)
})
