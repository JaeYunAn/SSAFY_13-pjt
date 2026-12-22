<script setup>
import { computed, ref, watch } from 'vue'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import { scheduleCapacity } from './scheduleCapacity'
import { startProblem, today } from './startDate.js'
import { needsLodging } from './steps'
import { cityNames, nightsOf, staysOf } from './stays'

// label: AI 버튼 이름. 일정이 있으면 'AI로 다시 짜기'나 '고친 내용으로 다시 짜기'를 받는다.
const props = defineProps({
  trip: { type: Object, required: true },
  busy: Boolean,
  label: { type: String, default: '' },
})
const emit = defineEmits(['generate', 'datesChanged', 'saving'])
const counts = ref(null)
const nearby = ref([])
const failed = ref(false)
const retry = ref(0)
const editing = ref(false)
const start = ref('')
const end = ref('')
const error = ref('')
const todayDate = today()
// 지난 출발일로 바꾸면 바로 알린다. 이미 떠난 여행은 출발일을 그대로 두고 종료일만 바꿀 수 있다.
const pastStart = computed(() => startProblem(start.value, props.trip.start_date, todayDate))
const nearbySights = computed(() => nearby.value.reduce((total, city) => total + city.sights, 0))
const nearbyNames = computed(() => nearby.value.map((city) => city.name).join(', '))
const capacity = computed(
  () => counts.value && scheduleCapacity(props.trip, ...counts.value, nearbySights.value),
)
const editRoute = computed(() => ({ name: 'trip-new', query: { trip: props.trip.id } }))
// 숙소를 옮기며 여러 도시에 묵으면 도시마다 센 수를 더한다.
const stays = computed(() => staysOf(props.trip))
const cities = computed(() => cityNames(stays.value).join(', '))
const cityIds = computed(() => [...new Set(stays.value.map((stay) => stay.destination))])
// 2박 이상이고 숙소를 고르는 여행이면 숙소를 옮겨 다른 도시에 묵을 수 있다.
const canMove = computed(
  () =>
    nightsOf(props.trip) >= 2 &&
    needsLodging(props.trip.start_date, props.trip.end_date, props.trip.preferences),
)

watch(
  [() => cityIds.value.join(','), retry],
  async (_, __, onCleanup) => {
    const controller = new AbortController()
    onCleanup(() => controller.abort())
    counts.value = null
    nearby.value = []
    failed.value = false
    const config = { signal: controller.signal, timeout: 8000 }
    const ids = cityIds.value
    try {
      const answers = await Promise.all(
        ids.map((destination) =>
          Promise.all([
            client.get('/destinations/' + destination + '/', config),
            ...[undefined, '맛집'].map((category) =>
              client.get('/attractions/', { ...config, params: { destination, category } }),
            ),
          ]),
        ),
      )
      if (controller.signal.aborted) return
      const found = new Map()
      for (const [city] of answers) {
        for (const other of city.data.nearby ?? []) {
          if (other.sights > 0 && !ids.includes(other.id)) found.set(other.id, other)
        }
      }
      nearby.value = [...found.values()]
      counts.value = [1, 2].map((index) =>
        answers.reduce((sum, results) => sum + results[index].data.count, 0),
      )
    } catch {
      if (!controller.signal.aborted) failed.value = true
    }
  },
  { immediate: true },
)

function openDates() {
  start.value = props.trip.start_date
  end.value = props.trip.end_date
  error.value = ''
  editing.value = true
}
async function saveDates() {
  if (props.busy) return
  emit('saving', true)
  error.value = ''
  try {
    const { data } = await client.patch('/trips/' + props.trip.id + '/', {
      start_date: start.value,
      end_date: end.value,
    })
    editing.value = false
    emit('datesChanged', data)
  } catch (e) {
    error.value = accountError(e, '여행 기간을 저장하지 못했습니다.')
  } finally {
    emit('saving', false)
  }
}
</script>

<template>
  <p v-if="!capacity && !failed" role="status">관광지 수를 확인하고 있어요.</p>
  <div v-else-if="failed" class="availability">
    <p role="alert">관광지 수를 확인하지 못했어요. 일정은 그대로 생성할 수 있어요.</p>
    <div class="actions">
      <button :disabled="busy" @click="retry++">다시 확인</button>
      <button :disabled="busy" @click="emit('generate')">확인 없이 생성</button>
    </div>
  </div>
  <section v-else-if="capacity.short || editing" class="availability">
    <div role="status">
      <strong>{{
        capacity.sights === 0
          ? '등록된 관광지가 없어요.'
          : '일부 날짜에 자유 시간이 많을 수 있어요.'
      }}</strong>
      <p>
        {{ capacity.days }}일 동안 하루 {{ capacity.daily }}곳씩 방문하려면 총
        {{ capacity.target }}곳이 필요해요. {{ cities }}에 등록된 관광지는 맛집을 제외하고
        {{ capacity.sights }}곳이에요.
      </p>
      <p v-if="capacity.limited">
        현재 AI가 한 번에 검토할 수 있는 관광지는 맛집을 제외하고 최대
        {{ capacity.available }}곳이에요.
      </p>
      <p v-if="capacity.nearby">
        여러 도시 다니기를 골라서 근교 {{ nearbyNames }}의 관광지 {{ capacity.nearby }}곳도 함께
        검토해요.
      </p>
      <p v-else-if="!capacity.dayTrip && nearby.length">
        여행 조건의 여러 도시 다니기에서 근교 당일치기를 고르면 가까운 {{ nearbyNames }}의 관광지
        {{ nearbySights }}곳도 넣을 수 있어요.
        <RouterLink :to="editRoute">조건 다시 입력</RouterLink>
      </p>
      <p v-if="canMove && stays.length < 2">
        숙소를 옮겨 다른 도시에 묵으면 그 도시의 관광지도 넣을 수 있어요.
        <RouterLink :to="{ name: 'trip-lodging', params: { id: trip.id } }">숙소 옮기기</RouterLink>
      </p>
      <p v-if="capacity.sights">
        같은 장소를 반복해서 추천하지 않아요. 영업시간과 이동 시간에 따라 방문할 곳이 더 줄어들 수
        있어요.
      </p>
    </div>
    <form v-if="editing" @submit.prevent="saveDates">
      <p>저장된 일정의 날짜는 그대로 유지돼요. 기간을 바꾸면 기존 여행지 추천 결과가 초기화돼요.</p>
      <div class="dates">
        <label class="field"
          >시작일<input
            v-model="start"
            type="date"
            required
            :min="start === trip.start_date ? undefined : todayDate"
            :disabled="busy"
        /></label>
        <label class="field"
          >종료일<input v-model="end" type="date" required :min="start" :disabled="busy"
        /></label>
      </div>
      <p v-if="pastStart" role="alert">{{ pastStart }}</p>
      <p v-if="error" role="alert">{{ error }}</p>
      <div class="actions">
        <button
          class="primary"
          :disabled="
            busy || Boolean(pastStart) || (start === trip.start_date && end === trip.end_date)
          "
        >
          기간 저장
        </button>
        <button type="button" :disabled="busy" @click="editing = false">취소</button>
      </div>
    </form>
    <div v-else class="actions">
      <template v-if="capacity.sights">
        <button type="button" :disabled="busy" @click="openDates">여행 기간 변경</button>
        <button type="button" class="primary" :disabled="busy" @click="emit('generate')">
          {{ busy ? '처리 중입니다…' : label || '이대로 일정 생성' }}
        </button>
      </template>
      <RouterLink v-else :to="{ name: 'trip-recommend', params: { id: trip.id } }"
        >다른 여행지 찾기</RouterLink
      >
    </div>
  </section>
  <div v-else class="actions">
    <button class="primary" type="button" :disabled="busy" @click="emit('generate')">
      {{ busy ? '처리 중입니다…' : label || 'AI로 일정 짜기' }}
    </button>
  </div>
</template>
<style scoped>
.availability {
  margin-top: 1rem;
  padding: 1rem;
  border: 1px solid #e7c17b;
  border-radius: 0.75rem;
  background: #fffbeb;
  color: #713f12;
}
.availability p {
  margin: 0.4rem 0;
}
.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  margin-top: 0.85rem;
}
</style>
