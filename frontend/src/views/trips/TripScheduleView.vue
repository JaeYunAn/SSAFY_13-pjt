<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import BerryCat from '@/components/home/BerryCat.vue'
import AttractionPicker from './AttractionPicker.vue'
import PackingQuest from './PackingQuest.vue'
import ScheduleMap from './ScheduleMap.vue'
import ScheduleAvailability from './ScheduleAvailability.vue'
import { needsLodging } from './steps'
import { staysOf, stayText } from './stays'
import './trips.css'

const route = useRoute()
const trip = ref(null)
const schedules = ref([])
const selectedDate = ref('')
const loading = ref(true)
const error = ref('')
const notice = ref('')
const formError = ref('')
const deleteError = ref('')
const busy = ref(false)
const planning = ref(null)
const editor = ref(null)
const timeline = ref(null)
const planner = ref(null)
function reveal(panel) {
  panel?.focus({ preventScroll: true })
  panel?.scrollIntoView({ block: 'start' })
}
const reload = ref(0)
const editingId = ref(null)
const picked = ref([])
const form = ref({})
const mustVisit = ref([])
const keepFixed = ref(true)
const aiError = ref('')
const REASONS = ['비가 옴', '너무 덥거나 추움', '피곤함', '일정이 늦어짐', '기타']
const redoFrom = ref('')
const redoReason = ref(REASONS[0])
const redoPreview = ref(null)
const redoError = ref('')
const tripUrl = computed(() => '/trips/' + encodeURIComponent(route.params.id) + '/')
const scheduleUrl = computed(() => tripUrl.value + 'schedules/')
// 숙소 구간. 숙소를 옮기며 여러 도시에 묵으면 관광지를 찾을 도시를 고를 수 있다.
const missingLodging = computed(() => staysOf(trip.value).some((stay) => !stay.lodging))
// 숙소를 따로 정했거나 당일 여행이면 숙소 추천 화면으로 보내지 않는다.
const canPickLodging = computed(() =>
  needsLodging(trip.value.start_date, trip.value.end_date, trip.value.preferences),
)
const ownLodging = computed(() => trip.value.preferences.lodging_anchor?.name ?? '')
const editRoute = computed(() => ({ name: 'trip-new', query: { trip: route.params.id } }))
const cities = computed(() => {
  const found = new Map(
    staysOf(trip.value).map((stay) => [stay.destination, stay.destination_name]),
  )
  return [...found].map(([id, name]) => ({ id, name }))
})

const scheduleDates = computed(() => [...new Set(schedules.value.map((item) => item.date))].sort())
const selectedSchedules = computed(() =>
  schedules.value
    .filter((item) => item.date === selectedDate.value)
    .sort((a, b) => a.start_time.localeCompare(b.start_time) || a.id - b.id),
)
watch(
  scheduleDates,
  (dates) => {
    if (!dates.includes(selectedDate.value)) selectedDate.value = dates[0] ?? ''
  },
  { immediate: true },
)
const added = computed(() => redoPreview.value?.schedules.filter((item) => item.id === null) ?? [])
const plannedCost = computed(() => schedules.value.reduce((total, item) => total + item.cost, 0))
const selectedCost = computed(() =>
  selectedSchedules.value.reduce((total, item) => total + item.cost, 0),
)
const formatCost = (cost) => new Intl.NumberFormat('ko-KR').format(cost) + '원'

// 여행 중이면 지금 시각을, 아니면 첫날 아침을 기준 시각으로 넣어 둔다.
function resetRedo() {
  const now = new Date()
  const pad = (number) => String(number).padStart(2, '0')
  const today = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
  const during = trip.value && trip.value.start_date <= today && today <= trip.value.end_date
  redoFrom.value = during
    ? `${today}T${pad(now.getHours())}:${pad(now.getMinutes())}`
    : `${trip.value?.start_date ?? today}T09:00`
  redoPreview.value = null
  redoError.value = ''
}

function resetForm(date = trip.value?.start_date ?? '') {
  form.value = { date, start_time: '', end_time: '', title: '', cost: 0, is_fixed: false }
  editingId.value = null
  picked.value = []
  formError.value = ''
}

watch(
  [tripUrl, reload],
  async ([url], _, onCleanup) => {
    const controller = new AbortController()
    onCleanup(() => controller.abort())
    const config = { signal: controller.signal }
    loading.value = true
    trip.value = null
    schedules.value = []
    selectedDate.value = ''
    error.value = ''
    deleteError.value = ''
    notice.value = ''
    aiError.value = ''
    mustVisit.value = []
    redoPreview.value = null
    redoError.value = ''
    resetForm()
    try {
      const [tripResponse, scheduleResponse] = await Promise.all([
        client.get(url, config),
        client.get(url + 'schedules/', config),
      ])
      if (controller.signal.aborted) return
      trip.value = tripResponse.data
      schedules.value = scheduleResponse.data
      resetForm()
      resetRedo()
    } catch (err) {
      if (!controller.signal.aborted) error.value = accountError(err, '일정을 불러오지 못했습니다.')
    } finally {
      if (!controller.signal.aborted) loading.value = false
    }
  },
  { immediate: true },
)

function edit(item) {
  reveal(editor.value)
  editingId.value = item.id
  form.value = {
    date: item.date,
    start_time: item.start_time,
    end_time: item.end_time,
    title: item.title,
    cost: item.cost,
    is_fixed: item.is_fixed,
  }
  picked.value = item.attraction
    ? [
        {
          id: item.attraction,
          name: item.attraction_name,
          destination: trip.value.destination,
          // 숙소를 옮기는 여행은 어느 도시의 관광지인지 여기서는 모른다.
          destination_name: trip.value.stays.length ? '' : trip.value.destination_name,
        },
      ]
    : []
  formError.value = ''
  deleteError.value = ''
  notice.value = ''
}

async function save() {
  const currentTrip = trip.value
  const currentId = editingId.value
  const url = scheduleUrl.value
  const { title, ...fields } = form.value
  const body = {
    ...fields,
    cost: fields.cost === '' ? 0 : fields.cost,
    attraction: picked.value[0]?.id ?? null,
  }
  if (title.trim()) body.title = title.trim()

  busy.value = true
  formError.value = ''
  deleteError.value = ''
  notice.value = ''
  try {
    const { data } = currentId
      ? await client.patch(url + currentId + '/', body)
      : await client.post(url, body)
    if (trip.value !== currentTrip) return
    schedules.value = currentId
      ? schedules.value.map((item) => (item.id === currentId ? data : item))
      : [...schedules.value, data]
    selectedDate.value = data.date
    resetForm(data.date)
    notice.value = currentId ? '일정을 수정했습니다.' : '일정을 추가했습니다.'
  } catch (err) {
    if (trip.value === currentTrip)
      formError.value = accountError(err, '일정을 저장하지 못했습니다.')
  } finally {
    busy.value = false
  }
}

function datesChanged(updated) {
  if (trip.value?.id !== updated.id) return
  trip.value = updated
  if (
    !editingId.value &&
    (form.value.date < updated.start_date || form.value.date > updated.end_date)
  ) {
    form.value.date = updated.start_date
  }
  resetRedo()
  aiError.value = ''
  notice.value = '여행 기간을 변경했습니다.'
}

// AI가 숙소를 기준으로 동선을 짠다. 고정 일정은 그대로 두고 나머지를 바꾼다.
async function makeWithAi() {
  const replaced = schedules.value.filter((item) => !keepFixed.value || !item.is_fixed).length
  if (
    replaced &&
    !window.confirm(`지금 일정 ${replaced}개를 지우고 AI가 새로 짭니다. 계속할까요?`)
  ) {
    return
  }
  const currentTrip = trip.value
  busy.value = true
  aiError.value = ''
  formError.value = ''
  deleteError.value = ''
  notice.value = ''
  try {
    planning.value = 'ai-schedules'
    const { data } = await client.post(tripUrl.value + 'ai-schedules/', {
      must_visit: mustVisit.value.map((place) => place.id),
      keep_fixed: keepFixed.value,
    })
    if (trip.value !== currentTrip) return
    schedules.value = data
    resetForm()
    notice.value = 'AI가 일정을 짰습니다. 지도에서 선을 누르면 이동 방법을 볼 수 있습니다.'
  } catch (err) {
    if (trip.value === currentTrip) {
      aiError.value = accountError(err, 'AI가 일정을 만들지 못했습니다. 다시 시도해 주세요.')
    }
  } finally {
    planning.value = null
    busy.value = false
  }
}

// 여행 중에 계획이 바뀌면 기준 시각 뒤의 일정만 AI가 다시 짠다. 먼저 미리 보고, 동의하면 저장한다.
async function previewRedo() {
  const currentTrip = trip.value
  busy.value = true
  redoError.value = ''
  redoPreview.value = null
  notice.value = ''
  try {
    planning.value = 'reschedules'
    const { data } = await client.post(tripUrl.value + 'reschedules/', {
      from: redoFrom.value,
      reason: redoReason.value,
    })
    if (trip.value === currentTrip) redoPreview.value = data
  } catch (err) {
    if (trip.value === currentTrip) {
      redoError.value = accountError(
        err,
        '남은 일정을 다시 짜지 못했습니다. 일정을 직접 고쳐 주세요.',
      )
    }
  } finally {
    planning.value = null
    busy.value = false
  }
}

async function applyRedo() {
  const currentTrip = trip.value
  const preview = redoPreview.value
  busy.value = true
  redoError.value = ''
  try {
    const { data } = await client.post(tripUrl.value + 'reschedules/', {
      from: preview.from,
      reason: preview.reason,
      removed: preview.removed.map((item) => item.id),
      items: added.value.map(({ date, start_time, end_time, title, attraction }) => ({
        date,
        start_time,
        end_time,
        title,
        attraction,
      })),
    })
    if (trip.value !== currentTrip) return
    schedules.value = data
    resetForm()
    redoPreview.value = null
    notice.value = '남은 일정을 바꿨습니다.'
  } catch (err) {
    if (trip.value === currentTrip) {
      redoError.value = accountError(err, '바꾼 일정을 저장하지 못했습니다.')
      if (err.response?.status === 409) redoPreview.value = null
    }
  } finally {
    busy.value = false
  }
}

async function remove(item) {
  if (!window.confirm(item.title + ' 일정을 삭제할까요?')) return
  const currentTrip = trip.value
  busy.value = true
  deleteError.value = ''
  notice.value = ''
  try {
    await client.delete(scheduleUrl.value + item.id + '/')
    if (trip.value !== currentTrip) return
    schedules.value = schedules.value.filter((row) => row.id !== item.id)
    if (editingId.value === item.id) resetForm(item.date)
    notice.value = '일정을 삭제했습니다.'
  } catch (err) {
    if (trip.value === currentTrip)
      deleteError.value = accountError(err, '일정을 삭제하지 못했습니다.')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="trip-page itinerary">
    <RouterLink :to="{ name: 'trips' }">← 내 여행</RouterLink>
    <h1 v-if="loading || error">일정 작성</h1>
    <p v-if="loading" role="status">여행과 일정을 불러오는 중입니다.</p>
    <p v-else-if="error" role="alert">
      {{ error }} <button type="button" @click="reload += 1">다시 시도</button>
    </p>
    <template v-else-if="trip">
      <header class="journey">
        <div>
          <span class="eyebrow">✦　YOUR ITINERARY</span>
          <h1>{{ trip.title || trip.destination_name || '여행 일정' }}</h1>
          <p>
            {{ trip.start_date }} – {{ trip.end_date }}　·　{{ trip.people }}명　
            <RouterLink :to="editRoute">조건 수정</RouterLink>
          </p>
          <p>
            <template v-if="trip.stays.length">{{ stayText(trip.stays) }}</template>
            <template v-else>
              {{ trip.destination_name || '여행지 미선택' }}
              <template v-if="trip.lodging_name"> · {{ trip.lodging_name }}</template>
            </template>
            <RouterLink
              v-if="!trip.destination"
              :to="{ name: 'trip-recommend', params: { id: trip.id } }"
              >여행지 선택</RouterLink
            >
          </p>
          <p v-if="ownLodging && missingLodging">정한 숙소 · {{ ownLodging }}</p>
        </div>
        <div class="expense">
          <span>입력한 일정 비용</span><strong>{{ formatCost(plannedCost) }}</strong
          ><span v-if="trip.budget !== null">예산 {{ formatCost(trip.budget) }}</span>
        </div>
      </header>
      <nav aria-label="일정 바로가기" class="shortcuts">
        <button v-if="trip.destination" type="button" @click="reveal(planner)">
          AI 일정 만들기
        </button>
        <button type="button" @click="reveal(editor)">
          {{ editingId ? '수정 중인 일정' : '직접 일정 추가' }}
        </button>
        <button type="button" @click="reveal(timeline)">
          날짜별 일정 · {{ selectedSchedules.length }}개
        </button>
        <PackingQuest :key="trip.id" :trip="trip" />
      </nav>
      <section v-if="trip.destination" ref="planner" tabindex="-1" class="box planner">
        <div class="plan-title">
          <BerryCat curious class="guide" />
          <div>
            <h2>AI로 일정 짜기</h2>
            <p class="sub">가까운 장소끼리 묶고 영업시간과 휴무일, 식사와 이동 시간을 고려해요.</p>
          </div>
        </div>
        <p v-if="planning === 'ai-schedules'" role="status" class="working">
          베리가 방문 순서와 시간을 정리하고 있어요.
        </p>
        <p v-if="missingLodging && canPickLodging" class="sub">
          <template v-if="trip.stays.length">숙소를 고르지 않은 구간이 있습니다. </template>
          숙소를 고르면 숙소를 기준으로 동선을 짭니다.
          <RouterLink :to="{ name: 'trip-lodging', params: { id: trip.id } }"
            >숙소 고르기</RouterLink
          >
        </p>
        <p v-else-if="missingLodging && ownLodging" class="sub">
          정한 숙소의 위치를 찾지 못해 도시 중심을 기준으로 동선을 짭니다.
        </p>
        <p v-if="!schedules.some((item) => item.is_fixed)" class="sub">
          이미 정한 일정이 있으면 먼저 <b>직접 일정 추가</b>로 넣고 <b>확정 일정으로 고정</b>을 켜
          주세요. AI가 그 시간은 비워 두고 짭니다.
        </p>
        <p class="sub">
          <template v-if="trip.wanted_attractions.length">
            가고 싶은 관광지로 저장한 {{ trip.wanted_attractions.length }}곳은 따로 고르지 않아도
            먼저 넣습니다.
          </template>
          <RouterLink :to="{ name: 'trip-votes', params: { id: trip.id } }"
            >동행인 의견 모으기</RouterLink
          >
        </p>
        <p v-if="aiError" role="alert">{{ aiError }}</p>
        <fieldset :disabled="busy" class="schedule-fields">
          <details>
            <summary>꼭 갈 관광지 (선택)</summary>
            <AttractionPicker
              v-model="mustVisit"
              :key="trip.id"
              :destination="trip.destination"
              :cities="cities"
            />
          </details>
          <label><input v-model="keepFixed" type="checkbox" /> 고정한 일정은 그대로 두기</label>
        </fieldset>
        <ScheduleAvailability
          :trip="trip"
          :busy="busy"
          @saving="busy = $event"
          @dates-changed="datesChanged"
          @generate="makeWithAi"
        />
      </section>
      <details v-if="trip.destination && schedules.length" class="box redo">
        <summary>남은 일정 다시 짜기</summary>
        <p v-if="planning === 'reschedules'" role="status" class="working">
          고정 일정은 남겨 두고 새 동선을 찾고 있어요.
        </p>
        <p class="sub">
          비가 오거나 일정이 늦어졌을 때 쓰세요. 기준 시각 전에 시작한 일정과 고정한 일정은 그대로
          두고, 그 뒤의 일정만 AI가 다시 짭니다. 바꾸기 전에 먼저 보여 드립니다.
        </p>
        <p v-if="redoError" role="alert">{{ redoError }}</p>
        <fieldset :disabled="busy" class="schedule-fields">
          <div class="dates">
            <label class="field">
              <b>기준 시각</b>
              <input
                v-model="redoFrom"
                type="datetime-local"
                :min="trip.start_date + 'T00:00'"
                :max="trip.end_date + 'T23:59'"
                required
              />
            </label>
            <label class="field">
              <b>바뀐 이유</b>
              <select v-model="redoReason">
                <option v-for="reason in REASONS" :key="reason">{{ reason }}</option>
              </select>
            </label>
          </div>
        </fieldset>
        <div class="schedule-actions">
          <button type="button" :disabled="busy || !redoFrom" @click="previewRedo">
            {{ busy ? '처리 중입니다…' : '다시 짠 일정 보기' }}
          </button>
        </div>
        <div v-if="redoPreview" class="redo-preview">
          <h3>{{ redoPreview.from.replace('T', ' ') }}부터 · {{ redoPreview.reason }}</h3>
          <h4>새로 넣을 일정 {{ added.length }}개</h4>
          <p v-if="!added.length" class="sub">새로 넣을 일정이 없습니다. 남은 일정만 빠집니다.</p>
          <ul v-else class="schedule-list">
            <li v-for="item in added" :key="item.date + item.start_time">
              <p class="sub">{{ item.date }} {{ item.start_time }}~{{ item.end_time }}</p>
              <strong>{{ item.title }}</strong>
              <ul v-if="item.warnings.length" class="schedule-warnings">
                <li v-for="warning in item.warnings" :key="warning">{{ warning }}</li>
              </ul>
            </li>
          </ul>
          <h4>빠지는 일정 {{ redoPreview.removed.length }}개</h4>
          <ul class="schedule-list">
            <li v-for="item in redoPreview.removed" :key="item.id">
              <p class="sub">{{ item.date }} {{ item.start_time }}~{{ item.end_time }}</p>
              <del>{{ item.title }}</del>
            </li>
          </ul>
          <div class="schedule-actions">
            <button class="primary" type="button" :disabled="busy" @click="applyRedo">
              이대로 바꾸기
            </button>
            <button type="button" :disabled="busy" @click="redoPreview = null">그대로 두기</button>
          </div>
        </div>
      </details>
      <ScheduleMap
        v-if="trip.destination && schedules.length"
        v-model:selected-date="selectedDate"
        :trip="trip"
        :schedules="schedules"
        :dates="scheduleDates"
      />
      <div class="schedule-layout">
        <form class="box editor" ref="editor" tabindex="-1" @submit.prevent="save">
          <h2>{{ editingId ? '일정 수정' : '일정 추가' }}</h2>
          <p v-if="formError" role="alert">{{ formError }}</p>
          <fieldset :disabled="busy" class="schedule-fields">
            <label class="field">
              <b>날짜</b>
              <input
                v-model="form.date"
                type="date"
                :min="trip.start_date"
                :max="trip.end_date"
                required
              />
            </label>
            <div class="dates">
              <label class="field"
                ><b>시작 시각</b><input v-model="form.start_time" type="time" required
              /></label>
              <label class="field"
                ><b>종료 시각</b><input v-model="form.end_time" type="time" required
              /></label>
            </div>
            <details v-if="trip.destination" :open="picked.length > 0">
              <summary>관광지 선택 (선택)</summary>
              <AttractionPicker
                v-model="picked"
                :key="trip.id"
                :destination="trip.destination"
                :cities="cities"
                single
              />
            </details>
            <label class="field">
              <b>일정 이름</b>
              <input
                v-model="form.title"
                maxlength="100"
                :required="!picked.length"
                :placeholder="picked[0]?.name || '예: 점심 식사'"
              />
            </label>
            <label class="field">
              <b>비용 (원)</b>
              <input v-model.number="form.cost" type="number" min="0" max="2147483647" step="1" />
            </label>
            <label><input v-model="form.is_fixed" type="checkbox" /> 확정 일정으로 고정</label>
          </fieldset>
          <div class="schedule-actions">
            <button class="primary" type="submit" :disabled="busy">
              {{ editingId ? '수정 저장' : '일정 추가' }}
            </button>
            <button v-if="editingId" type="button" :disabled="busy" @click="resetForm()">
              수정 취소
            </button>
          </div>
        </form>

        <section class="box timeline" ref="timeline" tabindex="-1">
          <h2>날짜별 일정</h2>
          <p v-if="deleteError" role="alert">{{ deleteError }}</p>
          <p v-if="notice" role="status">{{ notice }}</p>
          <p v-if="!schedules.length">아직 저장한 일정이 없습니다.</p>
          <label v-if="!trip.destination && scheduleDates.length > 1" class="field">
            <b>날짜 선택</b>
            <select v-model="selectedDate">
              <option v-for="date in scheduleDates" :key="date" :value="date">{{ date }}</option>
            </select>
          </label>
          <p v-if="selectedDate">선택한 날짜의 일정 비용 {{ formatCost(selectedCost) }}</p>
          <p v-if="trip.budget !== null && plannedCost > trip.budget" role="status">
            전체 일정 비용이 여행 예산 {{ formatCost(trip.budget) }}을 초과합니다.
          </p>
          <section v-if="selectedDate" class="schedule-day">
            <h3>
              {{ selectedDate }} <span>{{ selectedSchedules.length }}개 일정</span>
            </h3>
            <ul class="schedule-list">
              <li v-for="item in selectedSchedules" :key="item.id">
                <p class="sub">
                  {{ item.start_time }}~{{ item.end_time }} · {{ formatCost(item.cost) }}
                </p>
                <strong>{{ item.title }}</strong>
                <span v-if="item.is_fixed" class="fixed">고정</span>
                <p v-if="item.open_hours" class="schedule-hours">
                  영업시간 · {{ item.open_hours }}
                </p>
                <ul v-if="item.warnings.length" class="schedule-warnings">
                  <li v-for="warning in item.warnings" :key="warning">{{ warning }}</li>
                </ul>
                <div class="schedule-actions">
                  <button type="button" :disabled="busy" @click="edit(item)">수정</button>
                  <button type="button" :disabled="busy" @click="remove(item)">삭제</button>
                </div>
              </li>
            </ul>
          </section>
        </section>
      </div>
    </template>
  </section>
</template>

<style scoped>
.schedule-layout {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 24rem), 1fr));
  gap: 1rem;
  align-items: start;
}

.schedule-fields {
  border: 0;
  min-width: 0;
  margin: 0;
  padding: 0;
}
.schedule-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.75rem;
}
.schedule-list {
  margin: 0;
  padding: 0;
  list-style: none;
}
.schedule-list > li + li {
  border-top: 1px solid #cbd5e1;
  margin-top: 0.75rem;
  padding-top: 0.75rem;
}
.schedule-list p {
  margin: 0.3rem 0;
}
.schedule-warnings {
  padding-inline-start: 1.2rem;
}
.schedule-hours {
  white-space: pre-line;
}
.redo-preview {
  border-top: 1px solid #cbd5e1;
  margin-top: 1rem;
}
.redo-preview h4 {
  margin: 1rem 0 0.5rem;
}
:global(body:has(.itinerary)) {
  background: #f8f7f2;
}
.itinerary {
  --trip-blue: #244c3d;
  --trip-line: #c3d4c9;
  color: #203f35;
  padding: 10px 0 60px;
  word-break: keep-all;
}
.itinerary a {
  color: #255c49;
  text-underline-offset: 4px;
}
.journey,
.plan-title,
.shortcuts,
.schedule-day h3 {
  display: flex;
  align-items: center;
  gap: 18px;
}
.journey,
.schedule-day h3 {
  justify-content: space-between;
  flex-wrap: wrap;
}
.journey {
  margin: 26px 0;
}
.eyebrow {
  font: 700 13px var(--site-font);
  letter-spacing: 0.12em;
  color: #447660;
}
.journey h1 {
  font-size: clamp(28px, 3vw, 44px);
  letter-spacing: -0.05em;
  line-height: 1.2;
  overflow-wrap: anywhere;
}
.journey p {
  margin: 4px 0;
  color: #53685e;
}
.expense {
  display: grid;
  gap: 2px;
  border-left: 3px solid #efc462;
  padding: 0 24px;
  color: #51695e;
  font-size: 14px;
}
.expense strong {
  font-size: 26px;
  color: #244c3d;
}
.shortcuts {
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 24px;
}
.itinerary :deep(button) {
  background: #e9f0e8;
  border-radius: 10px;
  color: #244c3d;
  font-weight: 700;
}
.itinerary :deep(button.primary),
.shortcuts button:first-child {
  color: white;
  background: #244c3d;
}
.itinerary :deep(button:enabled:hover) {
  background: #f4c65d;
  color: #203f35;
}
.itinerary .box {
  background: white;
  border: 1px solid #e1e8df;
  border-radius: 20px;
  padding: 24px;
  scroll-margin-top: 24px;
}
.itinerary .planner {
  background: linear-gradient(110deg, #edf6ea, #f3f9fb);
}
.guide {
  width: 80px;
  flex: none;
}
.plan-title p {
  margin: 0;
}
.plan-title h2,
.itinerary .box h2 {
  font-size: 21px;
  letter-spacing: -0.04em;
}
.planner details,
.editor details {
  margin: 14px 0;
}
.working {
  padding: 14px;
  background: white;
  border-radius: 12px;
  border-left: 4px solid #e9bb50;
}
.redo summary {
  font-size: 17px;
}
.itinerary :deep(input) {
  accent-color: #244c3d;
}
.schedule-day h3 {
  background: #eef4ec;
  border-radius: 10px;
  padding: 10px 14px;
  font-size: 16px;
}
.schedule-day h3 span {
  font-weight: 400;
  font-size: 14px;
}
.schedule-day .schedule-list {
  border-left: 2px solid #c0d6c8;
  margin-left: 10px;
  padding-left: 22px;
}
.schedule-day .schedule-list > li {
  position: relative;
  border: 0;
  margin: 0;
  padding: 0 0 24px;
  overflow-wrap: anywhere;
}
.schedule-day .schedule-list > li:before {
  content: '';
  position: absolute;
  left: -30px;
  top: 5px;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #34755c;
  border: 2px solid white;
}
.schedule-day .schedule-list strong {
  font-size: 18px;
}
.fixed {
  background: #ffedba;
  border-radius: 6px;
  padding: 3px 8px;
  margin-left: 8px;
  font-size: 13px;
}
.schedule-day .schedule-actions button {
  font-size: 14px;
  min-height: 34px;
  padding: 5px 14px;
}
.schedule-day .schedule-actions button:last-child {
  background: #fbefea;
  color: #923c28;
}
.itinerary :focus-visible {
  outline: 3px solid #b87d14;
  outline-offset: 3px;
}
</style>
