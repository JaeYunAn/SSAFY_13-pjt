<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import { useResource, useAction, koreanDate } from '../community/shared'
import { schedulesByDay } from '../community/travel'
import { dayStays, stayText, withDates } from '@/views/trips/stays'
const route = useRoute(),
  router = useRouter(),
  auth = useAuthStore()
const start = ref(koreanDate())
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
        <div>
          <section v-for="(items, date) in days" :key="date">
            <h2>
              {{ date }}
              <span v-if="dayCity(date)" class="muted"> · {{ dayCity(date) }}</span>
            </h2>
            <div class="stop" v-for="(item, index) in items" :key="index">
              <span class="muted">{{ item.start_time }} – {{ item.end_time }}</span>
              <div>
                <strong>{{ item.title }}</strong>
                <div v-if="item.attraction">
                  <RouterLink :to="'/places/' + item.attraction"
                    >{{ item.attraction_name }} 보기</RouterLink
                  >
                </div>
              </div>
            </div>
          </section>
        </div>
        <aside>
          <h2>내 여행으로 복제</h2>
          <p>
            새 시작일에 맞춰 일정이 이동해요. 복제한 여행은 비공개로 저장되고 원본은 그대로
            유지돼요.
          </p>
          <form v-if="auth.isLoggedIn" class="stack" @submit.prevent="copy">
            <label>여행 시작일<input v-model="start" type="date" required /></label>
            <button class="primary" :disabled="pending">
              {{ pending ? '복제 중…' : '내 여행으로 복제' }}
            </button>
            <p role="alert" v-if="message">{{ message }}</p>
          </form>
          <RouterLink
            v-else
            class="primary"
            :to="{ name: 'login', query: { redirect: route.fullPath } }"
            >로그인하고 복제하기</RouterLink
          >
        </aside>
      </div>
    </template>
  </section>
</template>
