<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import { useWardrobe } from '@/stores/wardrobe'
import BerryCat from '@/components/home/BerryCat.vue'
import BerryWalk from './BerryWalk.vue'
import AttractionPicker from './AttractionPicker.vue'
import PackingQuest from './PackingQuest.vue'
import ScheduleDayList from './ScheduleDayList.vue'
import ScheduleMap from './ScheduleMap.vue'
import ScheduleAvailability from './ScheduleAvailability.vue'
import TripNameEditor from './TripNameEditor.vue'
import { needsLodging } from './steps'
import { citiesOf, staysOf, stayText } from './stays'
import { renamedNotice } from './tripName'
import './trips.css'

const route = useRoute()
const router = useRouter()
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
const planner = ref(null)
function reveal(panel) {
  panel?.focus({ preventScroll: true })
  panel?.scrollIntoView({ block: 'start' })
}
// 제목에서 여행 이름 바꾸기. 끝나면 이름 바꾸기 단추로 돌아온다.
const renaming = ref(false)
const renameButton = ref(null)
function startRename() {
  renaming.value = true
  notice.value = ''
}
async function stopRename(title = '') {
  renaming.value = false
  if (title && trip.value) {
    trip.value.title = title
    notice.value = renamedNotice(title)
  }
  await nextTick()
  renameButton.value?.focus()
}
// 일정 추가와 날짜별 일정은 여행 준비물처럼 화면 위에 뜨는 창으로 연다. 한 번에 하나만 연다.
const wardrobe = useWardrobe()
const editorSheet = ref(null)
const timelineSheet = ref(null)
const sheet = ref('') // 열려 있는 창: 'editor', 'timeline' 또는 ''
const returnTo = ref('') // 날짜별 일정 창에서 수정을 시작했으면 'timeline'
const panelOf = (name) => (name === 'editor' ? editorSheet.value : timelineSheet.value)
function openSheet(name) {
  const other = panelOf(name === 'editor' ? 'timeline' : 'editor')
  if (other?.open) other.close()
  const panel = panelOf(name)
  if (!panel) return
  if (!panel.open) panel.showModal()
  sheet.value = name
  // 업적 알림이 창 뒤에 가려지지 않게 창 안에 띄운다.
  wardrobe.dialog = panel
}
// 바로가기 단추로 열 때는 앞에서 남은 안내를 지운다.
function showSheet(name) {
  notice.value = ''
  deleteError.value = ''
  if (name === 'editor') returnTo.value = ''
  openSheet(name)
}
// 수정을 마치거나 그만두면, 날짜별 일정 창에서 왔을 때만 그 창으로 돌아간다.
function goBack() {
  const back = returnTo.value
  returnTo.value = ''
  if (back) openSheet(back)
}
function sheetClosed(name) {
  // 다른 창으로 바꿀 때가 아니라 창을 닫을 때는, 창에서 본 안내를 화면에 다시 띄우지 않는다.
  if (sheet.value === name) {
    sheet.value = ''
    notice.value = ''
  }
  if (wardrobe.dialog === panelOf(name)) wardrobe.dialog = null
  // 고치던 일정은 창을 닫으면 취소한다.
  if (name === 'editor' && sheet.value !== 'timeline') returnTo.value = ''
  if (name === 'editor' && editingId.value) resetForm(form.value.date)
}
function closeSheets() {
  for (const name of ['editor', 'timeline']) {
    const panel = panelOf(name)
    if (panel?.open) panel.close()
    if (panel && wardrobe.dialog === panel) wardrobe.dialog = null
  }
  sheet.value = ''
}
onBeforeUnmount(closeSheets)
const reload = ref(0)
const editingId = ref(null)
const picked = ref([])
const form = ref({})
const mustVisit = ref([])
const aiError = ref('')
// AI가 짠 뒤에 회원이 고친 것이 있는지. 있으면 AI 버튼을 "고친 내용으로 다시 짜기"로 바꾼다.
const changed = ref(false)
// 회원이 일정에서 지운 관광지. AI가 다시 짤 때 넣지 않는다. [{ id, name }]
const excludedPlaces = ref([])
const REASONS = ['비가 옴', '너무 덥거나 추움', '피곤함', '일정이 늦어짐', '기타']
const redoFrom = ref('')
const redoReason = ref(REASONS[0])
const redoPreview = ref(null)
const redoError = ref('')
const tripUrl = computed(() => '/trips/' + encodeURIComponent(route.params.id) + '/')
const scheduleUrl = computed(() => tripUrl.value + 'schedules/')
// AI 버튼은 하나다. 고친 것이 있으면 안내를 보이고 버튼 이름을 바꾼다.
const replan = computed(() => changed.value && schedules.value.length > 0 && !planning.value)
const planLabel = computed(() => {
  if (!schedules.value.length) return ''
  return changed.value ? '고친 내용으로 다시 짜기' : 'AI로 다시 짜기'
})
// 숙소 구간. 숙소를 옮기며 여러 도시에 묵으면 관광지를 찾을 도시를 고를 수 있다.
const missingLodging = computed(() => staysOf(trip.value).some((stay) => !stay.lodging))
// 숙소를 따로 정했거나 당일 여행이면 숙소 추천 화면으로 보내지 않는다.
const canPickLodging = computed(() =>
  needsLodging(trip.value.start_date, trip.value.end_date, trip.value.preferences),
)
const ownLodging = computed(() => trip.value.preferences.lodging_anchor?.name ?? '')
const editRoute = computed(() => ({ name: 'trip-new', query: { trip: route.params.id } }))
const cities = computed(() => citiesOf(trip.value))

const scheduleDates = computed(() => [...new Set(schedules.value.map((item) => item.date))].sort())
const routeColors = ['#28654d', '#325d94', '#924925', '#75518e', '#096870']
function routeStyle(date) {
  const index = Math.max(0, scheduleDates.value.indexOf(date))
  return { '--route-color': routeColors[index % routeColors.length] }
}
const schedulesOn = (date) =>
  schedules.value
    .filter((item) => item.date === date)
    .sort((a, b) => a.start_time.localeCompare(b.start_time) || a.id - b.id)
const selectedSchedules = computed(() => schedulesOn(selectedDate.value))
// 일정 추가 창 옆에 보여 줄, 고른 날짜의 일정과 넣으려는 시간과 겹치는 일정
const formDaySchedules = computed(() => schedulesOn(form.value.date))
const overlapIds = computed(() => {
  const { start_time: start, end_time: end } = form.value
  if (!start || !end || start >= end) return []
  return formDaySchedules.value
    .filter((item) => item.id !== editingId.value && item.start_time < end && start < item.end_time)
    .map((item) => item.id)
})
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

// 직접 넣거나 고친 일정은 AI가 다시 짜도 남도록 고정해 둔다. 회원이 풀 수 있다.
function resetForm(date = trip.value?.start_date ?? '') {
  form.value = { date, start_time: '', end_time: '', title: '', cost: 0, is_fixed: true }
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
    closeSheets()
    loading.value = true
    renaming.value = false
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
    changed.value = false
    excludedPlaces.value = []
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
      loadExcluded(trip.value)
    } catch (err) {
      if (!controller.signal.aborted) error.value = accountError(err, '일정을 불러오지 못했습니다.')
    } finally {
      if (!controller.signal.aborted) loading.value = false
    }
    if (trip.value && !controller.signal.aborted) startFromRoute()
  },
  { immediate: true },
)

// 숙소를 고르고 오면(auto) AI가 바로 일정을 짠다. 이미 짠 일정이 있으면 지우지 않고 다시 짤지 묻는다.
// 동행인 의견을 반영하고 오면(changed) 다시 짜기를 권한다.
function startFromRoute() {
  const { auto, changed: fromVotes, ...rest } = route.query
  if (!auto && !fromVotes) return
  router.replace({ query: rest })
  if (!trip.value.destination) return
  if (auto && !schedules.value.some((item) => !item.is_fixed)) {
    makeWithAi(true)
    return
  }
  changed.value = true
  notice.value = auto
    ? '이미 짠 일정이 있어 그대로 두었습니다. 숙소나 조건을 바꿨다면 다시 짜 주세요.'
    : '동행인과 정한 곳을 넣어 일정을 다시 짤 수 있습니다.'
}

async function loadExcluded(current) {
  const ids = current.excluded_attractions ?? []
  try {
    const found = await Promise.all(ids.map((id) => client.get(`/attractions/${id}/`)))
    if (trip.value !== current) return
    excludedPlaces.value = found.map(({ data }) => ({ id: data.id, name: data.name }))
  } catch {
    if (trip.value === current) excludedPlaces.value = ids.map((id) => ({ id, name: `${id}번` }))
  }
}

// 지운 관광지를 다시 넣을 수 있게 뺀 목록에서 꺼낸다.
async function includeAgain(place) {
  const currentTrip = trip.value
  const rest = excludedPlaces.value.filter((row) => row.id !== place.id)
  busy.value = true
  aiError.value = ''
  try {
    const { data } = await client.patch(tripUrl.value, {
      excluded_attractions: rest.map((row) => row.id),
    })
    if (trip.value !== currentTrip) return
    trip.value = data
    excludedPlaces.value = rest
    changed.value = true
    notice.value = `${place.name}을(를) 다시 짤 때 넣을 수 있게 했습니다.`
  } catch (err) {
    if (trip.value === currentTrip) aiError.value = accountError(err, '되돌리지 못했습니다.')
  } finally {
    busy.value = false
  }
}

function edit(item) {
  if (sheet.value === 'timeline') returnTo.value = 'timeline'
  editingId.value = item.id
  form.value = {
    date: item.date,
    start_time: item.start_time,
    end_time: item.end_time,
    title: item.title,
    cost: item.cost,
    // 고친 일정은 AI가 다시 짜도 남도록 고정한다. 회원이 풀 수 있다.
    is_fixed: true,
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
  openSheet('editor')
}

// 날짜별 일정 창에서 그 날짜에 일정을 더한다.
function addOn(date) {
  if (!editingId.value && date) form.value.date = date
  formError.value = ''
  showSheet('editor')
}

// 고치기를 그만둔다.
function cancelEdit() {
  resetForm(form.value.date)
  goBack()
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
    excludedPlaces.value = excludedPlaces.value.filter((place) => place.id !== data.attraction)
    changed.value = true
    notice.value = currentId ? '일정을 수정했습니다.' : '일정을 추가했습니다.'
    // 날짜별 일정 창에서 고치기 시작했으면 그 창으로 돌아간다. 새로 넣을 때는 이어서 넣을 수 있게 그대로 둔다.
    if (currentId) goBack()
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
// 고정한 일정은 언제나 그대로 둔다(keep_fixed). AI가 바꿔도 되는 일정은 회원이 일정마다 고정을 풀어 정한다.
// 회원이 지운 관광지는 넣지 않는다. auto는 숙소를 고르고 막 들어왔을 때라 묻지 않는다.
async function makeWithAi(auto = false) {
  const replaced = schedules.value.filter((item) => !item.is_fixed).length
  const skipped = excludedPlaces.value.length
  const question =
    `고정하지 않은 일정 ${replaced}개를 AI가 다시 짭니다. 고정한 일정은 그대로 두고` +
    (skipped ? `, 지운 관광지 ${skipped}곳은 넣지 않습니다.` : ' 짭니다.') +
    ' 계속할까요?'
  if (!auto && replaced && !window.confirm(question)) return
  const again = schedules.value.length > 0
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
      keep_fixed: true,
    })
    if (trip.value !== currentTrip) return
    schedules.value = data
    resetForm()
    const visited = mustVisit.value.map((place) => place.id)
    excludedPlaces.value = excludedPlaces.value.filter((place) => !visited.includes(place.id))
    changed.value = false
    notice.value = again
      ? 'AI가 고친 내용을 바탕으로 일정을 다시 짰습니다.'
      : 'AI가 일정을 짰습니다. 마음에 드는 일정은 고정하고, 빼고 싶은 일정은 지운 뒤 다시 짜 보세요.'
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

// 마음에 드는 일정을 고정하면 AI가 다시 짜도 그대로 남는다.
async function toggleFixed(item) {
  const currentTrip = trip.value
  busy.value = true
  deleteError.value = ''
  notice.value = ''
  try {
    const { data } = await client.patch(scheduleUrl.value + item.id + '/', {
      is_fixed: !item.is_fixed,
    })
    if (trip.value !== currentTrip) return
    schedules.value = schedules.value.map((row) => (row.id === item.id ? data : row))
    changed.value = true
    notice.value = data.is_fixed
      ? `${data.title}을(를) 고정했습니다. 다시 짜도 그대로 둡니다.`
      : `${data.title}의 고정을 풀었습니다. 다시 짜면 AI가 바꿀 수 있습니다.`
  } catch (err) {
    if (trip.value === currentTrip)
      deleteError.value = accountError(err, '일정을 고정하지 못했습니다.')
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
    const place = { id: item.attraction, name: item.attraction_name }
    if (place.id && !excludedPlaces.value.some((row) => row.id === place.id)) {
      excludedPlaces.value = [...excludedPlaces.value, place]
    }
    changed.value = true
    notice.value = place.id
      ? '일정을 삭제했습니다. 다시 짤 때 이곳은 넣지 않습니다.'
      : '일정을 삭제했습니다.'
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
    <div v-if="loading" role="status" class="working">
      <BerryWalk luggage />
      베리가 여행 일정을 가져오고 있어요!
    </div>
    <p v-else-if="error" role="alert">
      {{ error }} <button type="button" @click="reload += 1">다시 시도</button>
    </p>
    <template v-else-if="trip">
      <header class="journey">
        <div>
          <span class="eyebrow">✦　YOUR ITINERARY</span>
          <template v-if="renaming">
            <h1 class="sr-only">{{ trip.title }}</h1>
            <TripNameEditor :trip="trip" large @saved="stopRename($event)" @cancel="stopRename()" />
          </template>
          <div v-else class="trip-title">
            <h1>{{ trip.title || trip.destination_name || '여행 일정' }}</h1>
            <button
              ref="renameButton"
              type="button"
              class="rename-open"
              :aria-label="`${trip.title} 이름 바꾸기`"
              @click="startRename"
            >
              ✎ 이름 바꾸기
            </button>
          </div>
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
        <button type="button" aria-haspopup="dialog" @click="showSheet('editor')">
          직접 일정 추가
        </button>
        <button type="button" aria-haspopup="dialog" @click="showSheet('timeline')">
          날짜별 일정 · {{ selectedSchedules.length }}개
        </button>
        <PackingQuest :key="trip.id" :trip="trip" />
      </nav>
      <p v-if="notice && !sheet" role="status" class="page-notice">{{ notice }}</p>
      <section
        v-if="trip.destination"
        ref="planner"
        tabindex="-1"
        class="box planner"
        :class="{ edited: replan }"
      >
        <div class="plan-title">
          <BerryCat v-if="planning !== 'ai-schedules'" curious class="guide" />
          <div>
            <h2>{{ schedules.length ? 'AI로 다시 짜기' : 'AI로 일정 짜기' }}</h2>
            <p class="sub">가까운 장소끼리 묶고 영업시간과 휴무일, 식사와 이동 시간을 고려해요.</p>
          </div>
        </div>
        <div v-if="planning === 'ai-schedules'" role="status" class="working">
          <BerryWalk luggage />
          베리가 방문 순서와 시간을 정리하고 있어요.
        </div>
        <p v-else-if="replan" class="replan">
          고친 내용이 있어요. 고정한 일정은 그대로 두고, 지운 관광지는 빼고, 동행인과 정한 곳은
          넣어서 AI가 나머지를 다시 짭니다.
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
          이미 정한 일정이 있으면 <b>직접 일정 추가</b>로 넣어 주세요. 직접 넣은 일정은 고정되어
          AI가 그 시간은 비워 두고 짭니다.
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
        <div v-if="excludedPlaces.length" class="excluded">
          <p class="sub">일정에서 지운 관광지는 다시 짤 때 넣지 않습니다.</p>
          <ul>
            <li v-for="place in excludedPlaces" :key="place.id">
              {{ place.name }}
              <button type="button" :disabled="busy" @click="includeAgain(place)">다시 넣기</button>
            </li>
          </ul>
        </div>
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
        </fieldset>
        <p v-if="schedules.length" class="sub">
          고정한 일정은 그대로 둡니다. AI가 바꿔도 되는 일정은 <b>고정 풀기</b>를 눌러 주세요.
        </p>
        <ScheduleAvailability
          :trip="trip"
          :busy="busy"
          :label="planLabel"
          @saving="busy = $event"
          @dates-changed="datesChanged"
          @generate="makeWithAi()"
        />
      </section>
      <details v-if="trip.destination && schedules.length" class="box redo">
        <summary>남은 일정 다시 짜기</summary>
        <div v-if="planning === 'reschedules'" role="status" class="working">
          <BerryWalk luggage />
          베리가 고정 일정은 남겨 두고 새 동선을 찾고 있어요.
        </div>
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
      <dialog
        ref="editorSheet"
        class="sheet wide"
        aria-labelledby="editor-title"
        @close="sheetClosed('editor')"
      >
        <header class="sheet-head">
          <div>
            <small>MY PLAN</small>
            <h2 id="editor-title">{{ editingId ? '일정 수정' : '일정 추가' }}</h2>
          </div>
          <button type="button" aria-label="일정 추가 닫기" autofocus @click="editorSheet.close()">
            닫기
          </button>
        </header>
        <div class="sheet-body">
          <form class="editor" @submit.prevent="save">
            <p v-if="formError" role="alert">{{ formError }}</p>
            <p v-if="notice" role="status">{{ notice }}</p>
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
              <label><input v-model="form.is_fixed" type="checkbox" /> 고정</label>
              <p class="sub">고정한 일정은 AI가 다시 짜도 그대로 둡니다.</p>
            </fieldset>
            <div class="schedule-actions">
              <button class="primary" type="submit" :disabled="busy">
                {{ editingId ? '수정 저장' : '일정 추가' }}
              </button>
              <button v-if="editingId" type="button" :disabled="busy" @click="cancelEdit">
                수정 취소
              </button>
            </div>
          </form>
          <section class="schedule-day day-peek" aria-labelledby="peek-title">
            <h3 id="peek-title">
              {{ form.date }} <span>{{ formDaySchedules.length }}개 일정</span>
            </h3>
            <p class="sub">날짜를 바꾸면 그날 일정이 여기에 보입니다. 시간이 겹치면 표시합니다.</p>
            <p v-if="deleteError" role="alert">{{ deleteError }}</p>
            <p v-if="!formDaySchedules.length" class="sub">이 날짜에는 아직 일정이 없습니다.</p>
            <ScheduleDayList
              v-else
              :items="formDaySchedules"
              :style="routeStyle(form.date)"
              :busy="busy"
              :editing-id="editingId"
              :overlaps="overlapIds"
              @toggle="toggleFixed"
              @edit="edit"
              @remove="remove"
            />
          </section>
        </div>
      </dialog>
      <dialog
        ref="timelineSheet"
        class="sheet"
        aria-labelledby="timeline-title"
        @close="sheetClosed('timeline')"
      >
        <header class="sheet-head">
          <div>
            <small>DAY BY DAY</small>
            <h2 id="timeline-title">날짜별 일정</h2>
          </div>
          <button
            type="button"
            aria-label="날짜별 일정 닫기"
            autofocus
            @click="timelineSheet.close()"
          >
            닫기
          </button>
        </header>
        <div class="timeline">
          <p v-if="deleteError" role="alert">{{ deleteError }}</p>
          <p v-if="notice" role="status">{{ notice }}</p>
          <p v-if="planning === 'ai-schedules'" role="status">AI가 일정을 짜고 있어요.</p>
          <p v-else-if="!schedules.length">아직 저장한 일정이 없습니다.</p>
          <div v-if="scheduleDates.length > 1" class="day-tabs" role="group" aria-label="날짜 선택">
            <button
              v-for="(date, index) in scheduleDates"
              :style="routeStyle(date)"
              :key="date"
              type="button"
              :class="{ primary: date === selectedDate }"
              :aria-pressed="date === selectedDate"
              @click="selectedDate = date"
            >
              {{ index + 1 }}일차 · {{ date.slice(5) }}
            </button>
          </div>
          <p v-if="selectedDate">선택한 날짜의 일정 비용 {{ formatCost(selectedCost) }}</p>
          <p v-if="trip.budget !== null && plannedCost > trip.budget" role="status">
            전체 일정 비용이 여행 예산 {{ formatCost(trip.budget) }}을 초과합니다.
          </p>
          <section v-if="selectedDate" class="schedule-day">
            <h3>
              {{ selectedDate }} <span>{{ selectedSchedules.length }}개 일정</span>
              <button type="button" :disabled="busy" @click="addOn(selectedDate)">
                ＋ 이 날짜에 추가
              </button>
            </h3>
            <ScheduleDayList
              :items="selectedSchedules"
              :style="routeStyle(selectedDate)"
              :busy="busy"
              :editing-id="editingId"
              @toggle="toggleFixed"
              @edit="edit"
              @remove="remove"
            />
          </section>
          <p v-if="!schedules.length">
            <button type="button" :disabled="busy" @click="addOn(trip.start_date)">
              ＋ 일정 추가
            </button>
          </p>
        </div>
      </dialog>
    </template>
  </section>
</template>

<style scoped>
/* 일정 추가와 날짜별 일정 창. 여행 준비물 창과 같은 모양이다. */
.sheet {
  box-sizing: border-box;
  width: min(640px, 94vw);
  max-height: 86vh;
  overflow: auto;
  overscroll-behavior: contain;
  border: none;
  border-radius: 24px;
  color: var(--ink);
  padding: 0 28px 28px;
  background: var(--paper);
  box-shadow: 0 20px 80px #122c2940;
}
.sheet::backdrop {
  background: #132f2b77;
  backdrop-filter: blur(3px);
}
.sheet-head {
  position: sticky;
  top: 0;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 16px 0 12px;
  background: var(--paper);
}
.sheet-head small {
  font: 700 12px var(--site-font);
  color: #526d5a;
  letter-spacing: 0.15em;
}
.sheet-head h2 {
  font-size: 26px;
  letter-spacing: -0.05em;
  margin: 2px 0;
}
.sheet.wide {
  width: min(980px, 94vw);
}
.sheet-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 24px;
  align-items: start;
}
.day-peek {
  background: white;
  border-radius: 16px;
  padding: 16px;
}
.day-peek h3 {
  margin-top: 0;
}
@media (max-width: 760px) {
  .sheet-body {
    grid-template-columns: minmax(0, 1fr);
  }
}
.day-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 12px 0;
}
.day-tabs button {
  border-bottom: 4px solid var(--route-color);
  font-size: 14px;
  min-height: 34px;
  padding: 5px 12px;
}
.day-tabs button[aria-pressed='true'] {
  background: var(--route-color);
  color: white;
}
.page-notice {
  margin: -12px 0 20px;
  padding: 12px 14px;
  background: white;
  border-radius: 12px;
  border-left: 4px solid #e9bb50;
}
@media (max-width: 640px) {
  .sheet {
    padding-inline: 14px;
  }
}
@media (max-height: 540px) {
  .sheet-head {
    position: static;
  }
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
/* 이름 바꾸기 입력칸이 넓게 펴지도록 제목 쪽이 남는 폭을 쓴다. */
.journey > div:first-child {
  flex: 1 1 20rem;
  min-width: 0;
}
.trip-title {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 4px 14px;
}
.itinerary .trip-title .rename-open {
  padding: 4px 12px;
  border: 1px solid #c9d8cd;
  font-size: 14px;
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
  text-align: center;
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
.schedule-day h3 button {
  margin-left: auto;
  font-size: 14px;
  min-height: 34px;
  padding: 5px 12px;
}
.itinerary .planner.edited {
  border: 2px solid #e7c17b;
}
.replan {
  padding: 14px;
  background: #fffbeb;
  border-radius: 12px;
  border-left: 4px solid #e9bb50;
}
.excluded ul {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 0.4rem 0;
  padding: 0;
  list-style: none;
}
.excluded li {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}
.itinerary :focus-visible {
  outline: 3px solid #b87d14;
  outline-offset: 3px;
}
</style>
