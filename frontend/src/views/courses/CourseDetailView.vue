<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BerryCat from '@/components/home/BerryCat.vue'
import client from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import { useResource, useAction, koreanDate } from '../community/shared'
import { schedulesByDay } from '../community/travel'
import { dayStays, stayText, withDates } from '@/views/trips/stays'
import { startProblem } from '@/views/trips/startDate.js'
const route = useRoute(),
  router = useRouter(),
  auth = useAuthStore()
const today = koreanDate()
const start = ref(today)
// 지난 날짜를 시작일로 고르면 바로 알린다.
const pastStart = computed(() => startProblem(start.value, '', today))
const { pending, message, run } = useAction()
// 추천과 댓글 (API 56~60). 복제와 따로 기다린다.
const login = computed(() => ({ name: 'login', query: { redirect: route.fullPath } }))
const draft = ref(''),
  editing = ref(null),
  updated = ref('')
const { pending: busy, message: feedbackError, run: act } = useAction()
const {
  data: course,
  loading,
  error,
} = useResource(
  () => route.params.id,
  async (id) => {
    message.value = ''
    feedbackError.value = ''
    draft.value = ''
    editing.value = null
    return (await client.get('/courses/' + id + '/')).data
  },
)
// 추천하면 1 오르고, 다시 누르면 취소한다.
function like() {
  if (!auth.isLoggedIn) return router.push(login.value)
  const item = course.value
  act(async () => {
    const path = '/courses/' + item.id + '/likes/'
    const { data } = item.liked ? await client.delete(path) : await client.post(path)
    Object.assign(item, data)
  })
}
function addComment() {
  const item = course.value
  act(async () => {
    const { data } = await client.post('/courses/' + item.id + '/comments/', {
      content: draft.value.trim(),
    })
    item.comments.push(data)
    item.comment_count += 1
    draft.value = ''
  })
}
function beginEdit(comment) {
  editing.value = comment.id
  updated.value = comment.content
}
function updateComment(comment) {
  act(async () => {
    const { data } = await client.patch('/course-comments/' + comment.id + '/', {
      content: updated.value.trim(),
    })
    Object.assign(comment, data)
    editing.value = null
  })
}
function removeComment(comment) {
  const item = course.value
  if (window.confirm('댓글을 삭제할까요?'))
    act(async () => {
      await client.delete('/course-comments/' + comment.id + '/')
      item.comments = item.comments.filter((c) => c.id !== comment.id)
      item.comment_count -= 1
    })
}
const days = computed(() => schedulesByDay(course.value.schedules))
// 숙소를 옮기며 여러 도시에 묵은 코스는 날마다 묵는 도시를 적는다. 숙소는 공개하지 않는다.
const stays = computed(() => withDates(course.value.stays ?? [], course.value.start_date))
function dayCity(date) {
  if (stays.value.length < 2) return ''
  const { morning, night } = dayStays(stays.value, date)
  return morning === night ? night.name : `${morning.name} → ${night.name} (숙소 이동)`
}
const trail = ref(null)
const selected = ref(null)
const position = ref(0)
const walking = ref(false)
watch(trail, (el, _, cleanup) => {
  if (!el) return
  walking.value = false
  position.value = el.querySelector('button').offsetTop
  selected.value = course.value.schedules[0]
  const observer = new ResizeObserver(() => {
    const stop = el.querySelector('[aria-pressed="true"]')
    if (stop) position.value = stop.offsetTop
  })
  observer.observe(el)
  cleanup(() => observer.disconnect())
})
function visit(item, event) {
  selected.value = item
  const next = event.currentTarget.offsetTop
  walking.value =
    next !== position.value && !window.matchMedia('(prefers-reduced-motion: reduce)').matches
  position.value = next
}
function copy() {
  run(async () => {
    const { data } = await client.post('/courses/' + course.value.id + '/copies/', {
      start_date: start.value,
    })
    await router.push({ name: 'trip-schedule', params: { id: data.id } })
  })
}
</script>
<template>
  <section class="board">
    <RouterLink :to="{ name: 'courses' }">← 여행 코스</RouterLink>
    <p v-if="loading">불러오는 중입니다.</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <template v-else-if="course">
      <h1>{{ course.title }}</h1>
      <p class="muted">
        {{ course.nickname || '여행자' }} ·
        {{ course.stays.length ? stayText(course.stays) : course.destination_name || '여행 코스' }}
        · {{ course.start_date }} ~ {{ course.end_date }}
      </p>
      <div class="row feedback">
        <button
          type="button"
          class="like"
          :aria-pressed="course.liked"
          :title="course.liked ? '다시 누르면 추천을 취소해요' : '이 코스를 추천해요'"
          :disabled="busy"
          @click="like"
        >
          👍 추천 {{ course.like_count }}
        </button>
        <a href="#course-comments">댓글 {{ course.comment_count }}</a>
      </div>
      <div class="itinerary">
        <div v-if="course.schedules.length" ref="trail" class="route-book">
          <p>일정을 선택하면 베리가 그곳으로 이동해요.</p>
          <div
            class="guide"
            :class="{ moving: walking }"
            aria-hidden="true"
            :style="{ transform: 'translateY(' + position + 'px)' }"
            @transitionend.self="walking = false"
          >
            <BerryCat :walking="walking" />
          </div>
          <section v-for="(items, date) in days" :key="date">
            <h2>
              {{ date }}
              <span v-if="dayCity(date)" class="muted"> · {{ dayCity(date) }}</span>
            </h2>
            <div class="waypoint" v-for="(item, index) in items" :key="index">
              <button type="button" :aria-pressed="selected === item" @click="visit(item, $event)">
                <span>{{ item.start_time }} – {{ item.end_time }}</span>
                <strong>{{ item.title }}</strong>
              </button>
              <RouterLink v-if="item.attraction" :to="'/places/' + item.attraction"
                >{{ item.attraction_name }} 보기 ↗</RouterLink
              >
            </div>
          </section>
        </div>
        <p v-else>아직 등록된 일정이 없어요.</p>
        <aside>
          <h2>내 여행으로 가져오기</h2>
          <p>
            새 시작일에 맞춰 일정이 이동해요. 복제한 여행은 비공개로 저장되고 원본은 그대로
            유지돼요.
          </p>
          <form v-if="auth.isLoggedIn" class="stack" @submit.prevent="copy">
            <label>여행 시작일<input v-model="start" type="date" required :min="today" /></label>
            <p v-if="pastStart" role="alert">{{ pastStart }}</p>
            <button class="primary" :disabled="pending || Boolean(pastStart)">
              {{ pending ? '복제 중…' : '내 여행으로 가져오기' }}
            </button>
            <p role="alert" v-if="message">{{ message }}</p>
          </form>
          <RouterLink
            v-else
            class="primary"
            :to="{ name: 'login', query: { redirect: route.fullPath } }"
            >로그인하고 가져오기</RouterLink
          >
        </aside>
      </div>
      <section v-if="course.posts.length" class="intro-posts">
        <h2>이 코스를 소개한 글</h2>
        <ul>
          <li v-for="post in course.posts" :key="post.id">
            <RouterLink :to="{ name: 'post-detail', params: { id: post.id } }">{{
              post.title
            }}</RouterLink>
            <span class="muted"
              >{{ post.nickname || '여행자' }} · {{ koreanDate(post.created_at) }}</span
            >
          </li>
        </ul>
      </section>
      <p v-if="feedbackError" role="alert">{{ feedbackError }}</p>
      <section id="course-comments" class="replies">
        <h2>댓글 {{ course.comments.length }}</h2>
        <form v-if="auth.isLoggedIn" class="row" @submit.prevent="addComment">
          <textarea
            aria-label="새 댓글"
            rows="2"
            v-model="draft"
            required
            :disabled="busy"
            placeholder="이 코스에 대한 생각을 남겨 보세요."
          />
          <button class="primary" :disabled="busy || !draft.trim()">댓글 등록</button>
        </form>
        <p v-else><RouterLink :to="login">로그인</RouterLink> 후 추천과 댓글을 남길 수 있어요.</p>
        <p v-if="!course.comments.length" class="muted">아직 댓글이 없어요.</p>
        <div class="comment" v-for="c in course.comments" :key="c.id">
          <div class="row spread">
            <strong>{{ c.nickname || '여행자' }}</strong
            ><span class="muted">{{ koreanDate(c.created_at) }}</span>
          </div>
          <form v-if="editing === c.id" class="row" @submit.prevent="updateComment(c)">
            <textarea aria-label="댓글 수정" v-model="updated" required /><button
              :disabled="busy || !updated.trim()"
            >
              저장</button
            ><button type="button" @click="editing = null">취소</button>
          </form>
          <template v-else>
            <p class="prose">{{ c.content }}</p>
            <div v-if="c.is_author" class="row">
              <button :disabled="busy" @click="beginEdit(c)">수정</button
              ><button :disabled="busy" @click="removeComment(c)">삭제</button>
            </div>
          </template>
        </div>
      </section>
    </template>
  </section>
</template>

<style scoped>
.feedback {
  align-items: center;
  gap: 14px;
  margin: 4px 0 18px;
}
.board .feedback .like {
  border-radius: 24px;
  color: #285243;
  border-color: #b9d3c6;
}
.board .feedback .like[aria-pressed='true'] {
  background: #e1f1e8;
  color: #1d4636;
  font-weight: 700;
}
.intro-posts ul {
  list-style: none;
  margin: 0;
  padding: 0;
}
.intro-posts li {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 4px 16px;
  padding: 12px 0;
  border-top: 1px dashed var(--line);
}
.intro-posts a {
  font-weight: 700;
}
.intro-posts h2,
.replies h2 {
  margin: 0 0 14px;
}
.intro-posts,
.replies {
  margin-top: 28px;
  padding: clamp(20px, 4vw, 34px);
  background: white;
  border: 1px solid var(--line);
  border-radius: 20px;
}
.replies form.row {
  align-items: stretch;
}
.replies textarea {
  flex: 1;
  min-width: 0;
}
.replies .comment .prose {
  margin: 6px 0 12px;
}
.route-book {
  position: relative;
  padding-left: 68px;
}
.route-book > p {
  margin: 16px 0;
  color: #51695d;
  font-size: 14px;
}
.route-book:before {
  content: '';
  position: absolute;
  left: 28px;
  top: 90px;
  bottom: 44px;
  border-left: 3px dashed #a5beac;
}
.guide {
  position: absolute;
  left: 2px;
  top: 6px;
  width: 54px;
  z-index: 1;
  pointer-events: none;
}
@media (prefers-reduced-motion: no-preference) {
  .guide.moving {
    transition: transform 0.75s ease-in-out;
  }
}
.route-book h2 {
  font-size: 17px;
  color: var(--pine);
}
.waypoint {
  display: grid;
  gap: 5px;
  margin-bottom: 14px;
}
.page .board .waypoint button {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 16px;
  text-align: left;
  padding: 18px;
  border-radius: 16px;
  min-height: 68px;
}
.waypoint button:before {
  content: '';
  position: absolute;
  left: 21px;
  width: 11px;
  height: 11px;
  background: var(--gold);
  border: 3px solid var(--paper);
  border-radius: 50%;
}
.waypoint button[aria-pressed='true']:before {
  display: none;
}
.waypoint span {
  font: 700 14px var(--site-font);
}
.waypoint a {
  justify-self: start;
  font-size: 14px;
  margin-left: 16px;
}
.board aside {
  padding: 26px;
  border-radius: 20px;
}
.board aside .primary {
  width: 100%;
  text-align: center;
}
@media (min-width: 900px) and (min-height: 650px) {
  .board aside {
    position: sticky;
    top: 112px;
  }
}
</style>
