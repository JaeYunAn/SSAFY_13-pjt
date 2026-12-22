import test from 'node:test'
import assert from 'node:assert/strict'
import {
  commonsFileName,
  commonsFilePage,
  createCreditLoader,
  creditFromMetadata,
  shortAuthor,
} from './commonsCredit.js'

const wait = () => new Promise((resolve) => setTimeout(resolve, 5))

function page(title, artist, license = 'CC BY-SA 4.0') {
  return {
    title,
    imageinfo: [
      {
        extmetadata: {
          Artist: { value: `<a href="//commons.wikimedia.org/wiki/User:A">${artist}</a>` },
          LicenseShortName: { value: license },
          LicenseUrl: { value: 'http://creativecommons.org/licenses/by-sa/4.0' },
        },
      },
    ],
  }
}

function fakeRequest(reply) {
  const asked = []
  const request = async (url) => {
    const titles = url.searchParams.get('titles').split('|')
    asked.push(titles)
    return reply(titles)
  }
  return { asked, request }
}

const ok = (query) => ({ ok: true, json: async () => ({ query }) })

test('사진 주소에서 공용 파일 이름을 꺼낸다', () => {
  assert.equal(
    commonsFileName(
      'https://commons.wikimedia.org/wiki/Special:FilePath/%EB%8D%95%EC%88%98%EA%B6%81_%EA%B0%80%EC%9D%84.jpg?width=800',
    ),
    '덕수궁 가을.jpg',
  )
  assert.equal(
    commonsFileName(
      'https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Busan_Tower.jpg/800px-Busan_Tower.jpg',
    ),
    'Busan Tower.jpg',
  )
  assert.equal(commonsFileName('https://tong.visitkorea.or.kr/cms/resource/1.jpg'), '')
  assert.equal(commonsFileName('https://commons.wikimedia.org/wiki/Main_Page'), '')
  assert.equal(commonsFileName('https://commons.wikimedia.org/wiki/Special:FilePath/%E0%A4%A'), '')
  assert.equal(commonsFileName(''), '')
})

test('공용 파일 페이지 주소를 만든다', () => {
  assert.equal(
    commonsFilePage('Downtown Jeonju - July 2018 (4).jpg'),
    'https://commons.wikimedia.org/wiki/File:Downtown_Jeonju_-_July_2018_(4).jpg',
  )
})

test('작가 이름에서 HTML을 빼고 라이선스 주소는 HTTPS로 쓴다', () => {
  assert.deepEqual(creditFromMetadata(page('File:A.jpg', 'Kim').imageinfo[0].extmetadata), {
    author: 'Kim',
    license: 'CC BY-SA 4.0',
    licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0',
  })
  // 작가가 원하는 출처 문구(Attribution)가 있으면 그것을 먼저 쓴다.
  assert.equal(
    creditFromMetadata({ Attribution: { value: 'Photo: Lee' }, Artist: { value: 'Lee' } }).author,
    'Photo: Lee',
  )
  assert.equal(creditFromMetadata({ LicenseUrl: { value: 'javascript:alert(1)' } }).licenseUrl, '')
})

test('긴 작가 글은 줄바꿈을 없애고 줄인다', () => {
  assert.equal(shortAuthor('Kim'), 'Kim')
  assert.equal(shortAuthor('This Photo\n\nwas taken'), 'This Photo was taken')
  const long = shortAuthor('a'.repeat(100))
  assert.equal(long.length, 60)
  assert.ok(long.endsWith('…'))
})

test('같은 때 그려지는 사진은 한 번에 묻고, 고친 이름과 옮긴 파일을 따라간다', async () => {
  const { asked, request } = fakeRequest(() =>
    ok({
      normalized: [{ from: 'File:busan tower.jpg', to: 'File:Busan tower.jpg' }],
      redirects: [{ from: 'File:Busan tower.jpg', to: 'File:Busan Tower 2020.jpg' }],
      pages: [page('File:Busan Tower 2020.jpg', 'Park'), { title: 'File:없음.jpg', missing: true }],
    }),
  )
  const load = createCreditLoader({ request })
  const [busan, missing, again] = await Promise.all([
    load('busan tower.jpg'),
    load('없음.jpg'),
    load('busan tower.jpg'),
  ])
  assert.equal(asked.length, 1)
  assert.deepEqual(asked[0], ['File:busan tower.jpg', 'File:없음.jpg'])
  assert.equal(busan.author, 'Park')
  assert.equal(again, busan)
  assert.equal(missing, null)
  // 이미 확인한 사진은 다시 묻지 않는다.
  await load('busan tower.jpg')
  await wait()
  assert.equal(asked.length, 1)
})

test('파일이 많거나 이름이 길면 나눠서 묻는다', async () => {
  const { asked, request } = fakeRequest((titles) => ok({ pages: titles.map((t) => page(t, 'A')) }))
  const load = createCreditLoader({ request })
  const names = Array.from({ length: 60 }, (_, i) => `사진${i}.jpg`)
  const credits = await Promise.all(names.map(load))
  assert.ok(asked.length >= 2)
  assert.deepEqual(
    asked.flat(),
    names.map((name) => 'File:' + name),
  )
  assert.ok(asked.every((titles) => encodeURIComponent(titles.join('|')).length < 3300))
  assert.ok(credits.every((credit) => credit.author === 'A'))
})

test('불러오지 못하면 null을 주고 다음에 다시 묻는다', async () => {
  let fail = true
  const { asked, request } = fakeRequest((titles) =>
    fail ? { ok: false, json: async () => ({}) } : ok({ pages: [page(titles[0], 'Choi')] }),
  )
  const load = createCreditLoader({ request })
  assert.equal(await load('A.jpg'), null)
  fail = false
  assert.equal((await load('A.jpg')).author, 'Choi')
  assert.equal(asked.length, 2)
  assert.equal(await load(''), null)
})
