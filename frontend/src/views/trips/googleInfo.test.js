import test from 'node:test'
import assert from 'node:assert/strict'
import { findLodgingDetails } from './googleInfo.js'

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
