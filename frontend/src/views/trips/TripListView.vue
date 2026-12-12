<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import './trips.css'

const trips = ref([])
const page = ref(1)
const requestedPage = ref(1)
const hasPrevious = ref(false)
const hasNext = ref(false)
const loading = ref(true)
const error = ref('')

async function load(number) {
  requestedPage.value = number
  loading.value = true
  error.value = ''
  try {
    const { data } = await client.get('/trips/', { params: { page: number } })
    trips.value = data.results
    hasPrevious.value = Boolean(data.previous)
    hasNext.value = Boolean(data.next)
    page.value = number
  } catch (err) {
    error.value = accountError(err, '내 여행을 불러오지 못했습니다.')
  } finally {
    loading.value = false
  }
}

onMounted(() => load(1))
</script>

<template>
  <section class="trip-page">
    <h1>내 여행</h1>
    <RouterLink :to="{ name: 'trip-new' }">새 여행 만들기</RouterLink>
    <p v-if="loading" role="status">여행을 불러오는 중입니다.</p>
    <p v-else-if="error" role="alert">
      {{ error }} <button type="button" @click="load(requestedPage)">다시 시도</button>
    </p>
    <p v-else-if="!trips.length">만든 여행이 없습니다.</p>
    <template v-else>
      <ul class="my-trips">
        <li v-for="trip in trips" :key="trip.id" class="box">
          <h2>
            <RouterLink :to="{ name: 'trip-schedule', params: { id: trip.id } }">
              {{ trip.title }}
            </RouterLink>
          </h2>
          <p>
            {{ trip.destination_name || '여행지 미선택' }} · {{ trip.start_date }} ~
            {{ trip.end_date }}
          </p>
          <RouterLink
            v-if="!trip.destination"
            :to="{ name: 'trip-recommend', params: { id: trip.id } }"
          >
            여행지 추천 보기
          </RouterLink>
        </li>
      </ul>
      <nav v-if="hasPrevious || hasNext" class="my-trip-pages" aria-label="내 여행 페이지">
        <button type="button" :disabled="!hasPrevious" @click="load(page - 1)">이전</button>
        <span>{{ page }}쪽</span>
        <button type="button" :disabled="!hasNext" @click="load(page + 1)">다음</button>
      </nav>
    </template>
  </section>
</template>

<style scoped>
.my-trips {
  padding: 0;
  list-style: none;
}
.my-trips p {
  margin-bottom: 0;
}
.my-trip-pages {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
}
</style>
