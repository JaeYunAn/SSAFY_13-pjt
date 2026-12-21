<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import client from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import { accountError } from '@/views/accounts/accountForm'
const props = defineProps({ place: { type: Object, required: true } })
const auth = useAuthStore()
const route = useRoute()
const open = ref(false),
  busy = ref(false),
  error = ref(''),
  trips = ref([]),
  selected = ref(null),
  saved = ref(null)
const trip = computed(() => trips.value.find((t) => t.id === selected.value))
const day = ref(''),
  start = ref(''),
  end = ref('')
function reset() {
  day.value = trip.value?.start_date || ''
  start.value = ''
  end.value = ''
  error.value = ''
}
async function toggle() {
  open.value = !open.value
  if (!open.value) return
  saved.value = null
  busy.value = true
  trips.value = []
  error.value = ''
  try {
    const matches = []
    for (let page = 1; ; page++) {
      const { data } = await client.get('/trips/', { params: { page } })
      // 숙소를 옮기는 여행은 묵는 도시를 모두 본다.
      matches.push(
        ...data.results.filter(
          (t) =>
            t.destination === props.place.destination ||
            t.cities.includes(props.place.destination_name),
        ),
      )
      if (!data.next) break
    }
    trips.value = matches
    selected.value = matches[0]?.id
    reset()
  } catch (e) {
    error.value = accountError(e, '여행 목록을 불러오지 못했습니다.')
  } finally {
    busy.value = false
  }
}
async function save() {
  if (busy.value || !trip.value) return
  if (start.value >= end.value) {
    error.value = '종료 시각은 시작 시각보다 늦어야 합니다.'
    return
  }
  busy.value = true
  error.value = ''
  try {
    await client.post('/trips/' + trip.value.id + '/schedules/', {
      attraction: props.place.id,
      date: day.value,
      start_time: start.value,
      end_time: end.value,
    })
    saved.value = trip.value
    open.value = false
  } catch (e) {
    error.value = accountError(e, '일정을 추가하지 못했습니다.')
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <div class="add-trip">
    <RouterLink v-if="!auth.isLoggedIn" :to="{ name: 'login', query: { redirect: route.fullPath } }"
      >로그인하고 내 일정에 추가</RouterLink
    >
    <template v-else>
      <button type="button" :disabled="busy" :aria-expanded="open" @click="toggle">
        {{ open ? '닫기' : '내 일정에 추가' }}
      </button>
      <p v-if="saved" role="status">
        {{ saved.title }}에 추가했어요.
        <RouterLink :to="{ name: 'trip-schedule', params: { id: saved.id } }">일정 보기</RouterLink>
      </p>
      <template v-if="open">
        <p v-if="error" role="alert">{{ error }}</p>
        <form v-if="trip" @submit.prevent="save">
          <fieldset :disabled="busy">
            <legend>{{ place.name }}</legend>
            <label
              >내 여행<select v-model="selected" @change="reset">
                <option v-for="t in trips" :key="t.id" :value="t.id">
                  {{ t.title }} · {{ t.start_date }}
                </option>
              </select></label
            >
            <label
              >방문 날짜<input
                type="date"
                v-model="day"
                :min="trip.start_date"
                :max="trip.end_date"
                required
            /></label>
            <label>시작<input type="time" v-model="start" required /></label>
            <label>종료<input type="time" v-model="end" required /></label>
            <button class="primary">일정 저장</button>
          </fieldset>
        </form>
        <p v-else-if="busy" role="status">내 여행을 찾고 있어요.</p>
        <p v-else-if="!error">
          {{ place.destination_name }}을 여행지로 선택한 여행이 없어요.
          <RouterLink to="/trips/new">여행 만들기</RouterLink>
        </p>
      </template>
    </template>
  </div>
</template>
<style scoped>
.add-trip {
  margin-block: 0.8rem;
}
fieldset,
label {
  display: grid;
  gap: 0.4rem;
  min-width: 0;
  grid-template-columns: minmax(0, 1fr);
}
fieldset {
  margin: 0.75rem 0;
  border: 1px solid var(--place-border);
  border-radius: 0.6rem;
  padding: 0.8rem;
}
input,
select {
  min-width: 0;
  width: 100%;
}
[role='alert'] {
  color: #9c2525;
}
</style>
