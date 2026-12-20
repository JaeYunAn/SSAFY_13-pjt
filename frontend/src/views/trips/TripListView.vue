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

// 코스 공개 설정 (F31). 여행마다 저장 중인지와 결과 안내를 둔다.
const publicState = ref({})
const setState = (trip, state) => (publicState.value = { ...publicState.value, [trip.id]: state })

async function setPublic(trip, event) {
  const wanted = event.target.checked
  const agreed =
    !wanted ||
    window.confirm(
      `"${trip.title}" 일정을 코스로 공개할까요?\n` +
        '일정 제목, 날짜, 시간, 장소가 다른 이용자에게 보입니다. 숙소와 설문 답변은 보이지 않습니다.',
    )
  if (!agreed) {
    event.target.checked = trip.is_public
    return
  }
  setState(trip, { saving: true })
  try {
    const { data } = await client.patch(`/trips/${trip.id}/`, { is_public: wanted })
    trip.is_public = data.is_public
    setState(trip, {
      message: data.is_public
        ? '공개했습니다. 다른 이용자가 코스 목록에서 보고 복제할 수 있습니다.'
        : '비공개로 바꿨습니다. 코스 목록에서 사라집니다.',
    })
  } catch (err) {
    event.target.checked = trip.is_public
    setState(trip, { error: accountError(err, '공개 설정을 바꾸지 못했습니다.') })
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
            {{
              trip.cities?.length > 1
                ? trip.cities.join(' · ')
                : trip.destination_name || '여행지 미선택'
            }}
            · {{ trip.start_date }} ~ {{ trip.end_date }} · 일정 {{ trip.schedule_count }}개
          </p>
          <RouterLink
            v-if="!trip.destination"
            :to="{ name: 'trip-recommend', params: { id: trip.id } }"
          >
            여행지 추천 보기
          </RouterLink>
          <div class="course-public">
            <label>
              <input
                type="checkbox"
                :checked="trip.is_public"
                :disabled="
                  publicState[trip.id]?.saving || (!trip.schedule_count && !trip.is_public)
                "
                :aria-describedby="`public-help-${trip.id}`"
                @change="setPublic(trip, $event)"
              />
              코스 공개
            </label>
            <span :id="`public-help-${trip.id}`" class="sub">
              <template v-if="!trip.schedule_count">일정을 작성하면 공개할 수 있습니다.</template>
              <template v-else-if="trip.is_public">
                공개 중입니다. 다른 이용자가 볼 수 있습니다.
              </template>
              <template v-else>나만 볼 수 있습니다.</template>
            </span>
          </div>
          <p v-if="publicState[trip.id]?.message" role="status">
            {{ publicState[trip.id].message }}
          </p>
          <p v-else-if="publicState[trip.id]?.error" role="alert">
            {{ publicState[trip.id].error }}
          </p>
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
.course-public {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1rem;
  margin-top: 0.75rem;
}
.course-public label {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-weight: 600;
}
.my-trip-pages {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
}
</style>
