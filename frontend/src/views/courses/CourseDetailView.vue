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
const {
  data: course,
  loading,
  error,
} = useResource(
  () => route.params.id,
  async (id) => {
    message.value = ''
    return (await client.get('/courses/' + id + '/')).data
  },
)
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
    <RouterLink to="/courses">← 여행 코스</RouterLink>
    <p v-if="loading">불러오는 중입니다.</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <template v-else-if="course">
      <h1>{{ course.title }}</h1>
      <p class="muted">
        {{ course.nickname || '여행자' }} ·
        {{ course.stays.length ? stayText(course.stays) : course.destination_name || '여행 코스' }}
        · {{ course.start_date }} ~ {{ course.end_date }}
      </p>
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
    </template>
  </section>
</template>

<style scoped>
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
