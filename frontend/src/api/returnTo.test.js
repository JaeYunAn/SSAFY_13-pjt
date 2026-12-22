import test from 'node:test'
import assert from 'node:assert/strict'
import { createMemoryHistory, createRouter } from 'vue-router'
import { returnTo } from './returnTo.js'

const page = { render: () => null }
const makeRouter = () =>
  createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'home', component: page },
      { path: '/trips', name: 'trips', component: page },
      { path: '/login', name: 'login', component: page },
    ],
  })

test('첫 화면을 그리기 전이면 주소창의 주소로 돌아온다', () => {
  const router = makeRouter()
  router.options.history.replace('/trips?page=2')
  const target = returnTo(router)
  assert.equal(target.fullPath, '/trips?page=2')
  assert.equal(target.name, 'trips')
})

test('화면이 열린 뒤에는 지금 페이지로 돌아온다', async () => {
  const router = makeRouter()
  await router.push('/trips')
  assert.equal(returnTo(router).fullPath, '/trips')
})
