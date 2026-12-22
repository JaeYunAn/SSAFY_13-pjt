import test from 'node:test'
import assert from 'node:assert/strict'
import { findWikimediaLodgingPhoto } from './wikimediaLodging.js'

const lodging = { name: 'Example Hotel', latitude: 35, longitude: 129 }

function claim(value) {
  return { rank: 'normal', mainsnak: { datavalue: { value } } }
}

function fakeRequest({
  latitude = 35,
  name = lodging.name,
  type = 'Q27686',
  file = true,
  license = 'CC BY-SA 4.0',
} = {}) {
  const requests = []
  const entity = {
    id: 'Q123',
    labels: { en: { value: name } },
    claims: {
      P31: [claim({ id: type })],
      P625: [claim({ latitude, longitude: 129 })],
      P18: file ? [claim('Example Hotel.jpg')] : [],
    },
  }
  const page = {
    title: 'File:Example Hotel.jpg',
    imageinfo: [
      {
        mime: 'image/jpeg',
        thumburl: 'https://thumb.wikimedia.org/wikipedia/commons/example.jpg',
        descriptionurl: 'https://commons.wikimedia.org/wiki/File:Example_Hotel.jpg',
        extmetadata: {
          Artist: { value: '<a>Example Photographer</a>' },
          LicenseShortName: { value: license },
          LicenseUrl: { value: 'https://creativecommons.org/licenses/by-sa/4.0/' },
        },
      },
    ],
  }
  const request = async (url) => {
    requests.push(url)
    const action = url.searchParams.get('action')
    let data
    if (action === 'wbsearchentities') {
      data = { search: [{ id: 'Q123', label: name }] }
    } else if (action === 'wbgetentities') {
      data = { entities: { Q123: entity } }
    } else {
      data = { query: { pages: [page] } }
    }
    return { ok: true, json: async () => data }
  }
  return { request, requests }
}

test('일치하는 숙소의 대표 사진과 저작자, 사용 조건을 반환한다', async () => {
  const { request, requests } = fakeRequest()
  const result = await findWikimediaLodgingPhoto(lodging, { request })
  assert.equal(result.author, 'Example Photographer')
  assert.equal(result.license, 'CC BY-SA 4.0')
  assert.ok(result.licenseUrl)
  assert.ok(result.sourceUrl)
  assert.ok(result.imageUrl)
  assert.equal(requests[2].searchParams.get('titles'), 'File:Example Hotel.jpg')
})

test('이름, 위치, 숙소 종류가 일치하지 않는 자료는 조회하지 않는다', async () => {
  for (const options of [{ latitude: 35.02 }, { name: 'Other Hotel' }, { type: 'Q41176' }]) {
    const { request, requests } = fakeRequest(options)
    assert.equal(await findWikimediaLodgingPhoto(lodging, { request }), null)
    assert.equal(requests.length, 2)
  }
})

test('대표 사진이 없으면 해당 숙소를 묘사하는 사진만 검색한다', async () => {
  const { request, requests } = fakeRequest({ file: false })
  assert.ok(await findWikimediaLodgingPhoto(lodging, { request }))
  assert.equal(requests[2].searchParams.get('gsrsearch'), 'haswbstatement:P180=Q123')
})

test('재사용 허가를 확인할 수 없는 사진을 반환하지 않는다', async () => {
  const { request } = fakeRequest({ license: 'Unknown' })
  assert.equal(await findWikimediaLodgingPhoto(lodging, { request }), null)
})
