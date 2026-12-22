<script setup>
import { computed, nextTick, onMounted, reactive, ref, shallowRef, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import { accountError } from '@/views/accounts/accountForm'
import BerryCat from '@/components/home/BerryCat.vue'
import TravelScene from '@/components/home/TravelScene.vue'
import AttractionPicker from './AttractionPicker.vue'
import { useRowDrag } from './rowDrag.js'
import { startProblem, today } from './startDate.js'
import SurveyQuestion from './SurveyQuestion.vue'
import { cityLabel } from './stays'
import { needsLodging, nextStep } from './steps'
import {
  ANY,
  CARDS,
  FIXED_SCHEDULE,
  LODGING_STATUS,
  NEEDS,
  PURPOSES,
  TRANSPORTS,
  many,
  one,
} from './survey'
import { required, stageErrors, surveyDetailProgress, unlockedStage } from './surveyProgress.js'
import {
  DRAFT_KEY,
  emptyDraftBook,
  readDraftBook,
  removeDraft,
  saveDraftEntry,
} from './surveyDrafts.js'
import {
  addNights,
  nightsProblem,
  nightsReady,
  restoreStops,
  startStops,
  stayPlan,
  stopProblem,
  stopsOf,
  stopsTotal,
  tripNights,
  withStop,
  withoutStop,
} from './surveyStops.js'
import './trips.css'

const props = defineProps({
  immersive: Boolean,
  cameraArrival: Boolean,
  journeyReady: Boolean,
  cameraArrivalPoint: { type: Object, default: null },
})
const emit = defineEmits(['close'])

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

// 주소가 /trips/new?trip=7이면 7번 여행의 조건을 고친다.
const tripId = computed(() => route.query.trip)

const emptyForm = () => ({
  destination: null,
  purpose: undefined,
  start_date: '',
  end_date: '',
  people: '',
  budget: '',
  transport: ANY,
  need_water: 0,
  need_toilet: 0,
  need_internet: 0,
})
const form = reactive(emptyForm())
const hasDestination = ref(null)
const wanted = ref([])
const savedTrip = ref(null) // 고치고 있는 여행
const preferences = ref({})
const anchor = reactive({ name: '', address: '' })
const fixedSchedule = ref()
const hasAllSchedules = computed(() => fixedSchedule.value === '전부')
// 숙소를 옮기며 여러 도시에 묵으면 도시 줄(surveyStops.js). 비었으면 대표 여행지 한 곳이다.
const stops = ref([])
const nearCities = ref([]) // 대표 여행지와 함께 다닐 수 있는 도시(API 9의 country_cities)
const nearKey = ref('') // 불러온 목록의 '여행지:박 수'
const nearError = ref(false)

const loading = ref(false)
const loadError = ref('')
const saving = ref(false)
const errors = ref({})
const notice = ref('')
const draftBook = shallowRef(emptyDraftBook())
const activeDraftId = ref(null)
const draftListOpen = ref(false)
const draftError = ref('')
const profile = ref(null)
const licenseEditing = ref(false)
const licenseChoice = ref(false)
const licenseSaving = ref(false)
const licenseError = ref('')
const licenseSaved = ref(false)
const licenseInput = ref(null)
const destinations = ref([])
const destinationError = ref(false)
const openCards = reactive({})
const page = ref(null)
const cameraArrivalOffsetX = ref(0)
const cameraArrivalOffsetY = ref(0)
const journeyOpeningOffsetY = ref(0)
const journeyStarted = ref(!props.immersive)
const openingWalking = ref(false)
const walking = ref(false)
const walkDirection = ref(1)

onMounted(() => {
  if (!props.immersive) return

  const guide = page.value?.querySelector('.guide')
  const bubble = page.value?.querySelector('.bubble')
  if (!guide || !bubble) return

  const rect = guide.getBoundingClientRect()
  const bubbleRect = bubble.getBoundingClientRect()
  const surveyLayer = page.value.closest('.survey-layer')
  const scale = surveyLayer?.offsetWidth
    ? surveyLayer.getBoundingClientRect().width / surveyLayer.offsetWidth
    : 1
  const guideCenterX = rect.left + rect.width / 2
  const guideCenterY = rect.top + rect.height / 2
  const bubbleCenterY = bubbleRect.top + bubbleRect.height / 2
  journeyOpeningOffsetY.value = (guideCenterY - bubbleCenterY) / scale

  if (props.cameraArrival && props.cameraArrivalPoint) {
    cameraArrivalOffsetX.value = (props.cameraArrivalPoint.x - guideCenterX) / scale
    cameraArrivalOffsetY.value = (props.cameraArrivalPoint.y - guideCenterY) / scale
  }
})
const stages = [
  [
    '여행지',
    '안녕, 난 베리야! 어디로 떠날까?',
    '아직 못 정했다면 네 취향에 맞는 도시를 추천해 줄게.',
  ],
  [
    '여행 취향',
    '이번 여행에서 제일 하고 싶은 건 뭐야?',
    '하나만 먼저 골라 줘. 더 하고 싶은 건 여러 개 골라도 돼.',
  ],
  ['날짜와 인원', '언제, 몇 명이 함께 떠나?', '당일치기라면 같은 날짜를 두 번 고르면 돼.'],
  [
    '예산과 이동',
    '어떻게 다니면 편할까?',
    '예산과 이동 방법, 꼭 필요한 환경을 알려 줘. 아직 모르면 넘어가도 돼.',
  ],
  [
    '관광지와 숙소',
    '꼭 들르고 싶은 곳이 있어?',
    '가고 싶은 관광지나 정해 둔 숙소가 있다면 알려 줘.',
  ],
  [
    '세부 취향',
    '마지막으로 더 챙겨 줄 게 있을까?',
    '궁금한 항목만 펼쳐 봐. 바로 여행 조건을 저장해도 돼.',
  ],
]
const step = ref(0)
const last = stages.length - 1
const heading = ref(null)
const reached = ref(0)
const unlocked = computed(() => unlockedStage(reached.value, findMissing(), hasDestination.value))

function scrollJourneyToTop() {
  const surveyLayer = page.value?.closest('.survey-layer')
  if (surveyLayer) surveyLayer.scrollTop = 0
}

async function startJourney() {
  if (!props.immersive || journeyStarted.value) return

  await nextTick()
  if (!page.value) return

  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  openingWalking.value = true
  walking.value = true
  walkDirection.value = 1
  await new Promise((resolve) => window.setTimeout(resolve, reducedMotion ? 0 : 520))
  if (!page.value) return

  journeyStarted.value = true
  openingWalking.value = false
  walking.value = false
  walkDirection.value = 0
  await nextTick()
  scrollJourneyToTop()
  heading.value?.focus({ preventScroll: true })
}

watch(
  () => props.journeyReady,
  (ready) => {
    if (ready) startJourney()
  },
  { immediate: true },
)

async function moveTo(index) {
  if (
    saving.value ||
    licenseSaving.value ||
    walking.value ||
    index > unlocked.value ||
    (props.immersive && Math.abs(index - step.value) > 1)
  )
    return
  if (props.immersive && index !== step.value) {
    scrollJourneyToTop()
    walkDirection.value = index > step.value ? 1 : -1
    walking.value = true
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    await new Promise((resolve) => window.setTimeout(resolve, reducedMotion ? 0 : 520))
    if (!page.value) return
    step.value = index
    walkDirection.value = 0
    errors.value = {}
    await nextTick()
    scrollJourneyToTop()
    heading.value?.focus({ preventScroll: true })
    walking.value = false
    return
  }
  step.value = index
  errors.value = {}
  await nextTick()
  heading.value?.focus({ preventScroll: true })
  if (props.immersive) scrollJourneyToTop()
  else page.value?.scrollIntoView({ block: 'start' })
  walking.value = false
}

function advance() {
  if (saving.value || licenseSaving.value) return
  if (step.value === last) return save()
  const found = stageErrors(step.value, findMissing(), hasDestination.value)
  if (Object.keys(found).length) return showErrors(found)
  reached.value = Math.max(reached.value, step.value + 1)
  saveDraft()
  // 날짜를 바꾸면 앞에서 고른 도시가 너무 멀어질 수 있다. 그러면 그 단계로 돌아가 알려 준다.
  if (unlocked.value <= step.value) {
    return showErrors(stageErrors(unlocked.value, findMissing(), hasDestination.value))
  }
  return moveTo(step.value + 1)
}

const DECIDED = one('decided', '', '여행지를 정했나요?', [
  { value: false, label: '아직 못 정했어요' },
  { value: true, label: '정했어요' },
])
const PURPOSE = one('purpose', '', '가장 원하는 여행 목적은 무엇인가요?', [...PURPOSES, ANY])
const TRANSPORT = one('transport', '', '주로 어떻게 이동하나요?', TRANSPORTS)
const extraPurpose = computed(() =>
  many(
    'extra_purposes',
    '',
    '추가로 원하는 목적이 있나요?',
    PURPOSES.filter((name) => name !== form.purpose),
  ),
)

const regions = new Intl.DisplayNames(['ko'], { type: 'region' })
const countries = computed(() => {
  const groups = Map.groupBy(destinations.value, (city) => city.country_code)
  return [...groups]
    .map(([code, cities]) => ({
      name: regions.of(code),
      cities: cities.toSorted((a, b) => a.name.localeCompare(b.name, 'ko')),
    }))
    .sort((a, b) => a.name.localeCompare(b.name, 'ko'))
})

const destination = computed(() => (hasDestination.value ? form.destination : null))
const mainCity = computed(() => destinations.value.find((city) => city.id === destination.value))
const nameOf = (id) => destinations.value.find((city) => city.id === id)?.name ?? '고른 도시'

// ---------- 여러 도시 ----------

const nights = computed(() => tripNights(form.start_date, form.end_date))
const todayDate = today() // 서울 시간의 오늘. 지난 날짜는 시작일로 고를 수 없다.
const multiCity = computed(() => Boolean(destination.value) && stops.value.length > 0)
// 다른 나라 도시(유럽, 홍콩·마카오)는 여행이 길수록 먼 곳까지 고를 수 있다. 날짜를 모르면 박 수 합계로 찾는다.
const wantNearKey = computed(
  () => `${destination.value}:${(nights.value ?? stopsTotal(stops.value)) || ''}`,
)
const nearReady = computed(() => nearKey.value === wantNearKey.value)
const stopOptions = computed(() => {
  // 다시 불러오는 동안에는 같은 대표 여행지로 불러 둔 목록을 그대로 보여 준다.
  const shown = nearKey.value.split(':')[0] === String(destination.value) ? nearCities.value : []
  return [
    { id: destination.value, label: `${mainCity.value?.name ?? '대표 여행지'} (대표 여행지)` },
    ...shown.map((city) => ({
      id: city.id,
      label: `${cityLabel(city, mainCity.value?.country_code)} · ${city.distance_km}km · 관광지 ${city.sights}곳`,
    })),
  ]
})
const isOption = (id) => stopOptions.value.some((city) => city.id === id)
const stopName = (stop) => (stop.main ? mainCity.value?.name : nameOf(stop.destination))
const stopText = computed(() =>
  stops.value.map((stop) => `${stopName(stop)} ${stop.nights || '?'}박`).join(' → '),
)
// 시작일과 도시별 박 수로 구한 종료일
const fitDate = computed(() =>
  form.start_date && nightsReady(stops.value)
    ? addNights(form.start_date, stopsTotal(stops.value))
    : '',
)

let nearLoading = ''
async function loadNear() {
  const key = wantNearKey.value
  if (!multiCity.value || nearReady.value || key === nearLoading) return
  nearLoading = key
  nearError.value = false
  const [main, total] = key.split(':')
  try {
    const { data } = await client.get(`/destinations/${main}/`, {
      params: { nights: total || undefined },
    })
    if (nearLoading !== key) return
    nearCities.value = data.country_cities ?? []
    nearKey.value = key
  } catch {
    if (nearLoading === key) nearError.value = true
  } finally {
    if (nearLoading === key) nearLoading = ''
  }
}
watch([multiCity, wantNearKey], loadNear)

function openStops() {
  stops.value = startStops(nights.value)
}

// 도시 줄의 손잡이를 끌어 순서를 바꾼다(rowDrag.js).
const stopList = ref(null)
const { dragKey, moveNotice, dragStart, dragKeys } = useRowDrag(stops, stopList, stopName)
const journeyBackgrounds = [
  '/siberia-snow-pixel.png',
  '/desert-pixel.png',
  '/ocean-pixel.png',
  '/mountains-pixel.png',
  '/city-pixel.png',
]
const journeyBackground = ref(
  journeyBackgrounds[Math.floor(Math.random() * journeyBackgrounds.length)],
)
const journeyBackgroundFailed = ref(false)

function failJourneyBackground() {
  journeyBackgroundFailed.value = true
}

// 고른 관광지가 있는 도시
const wantedCities = computed(
  () => new Map(wanted.value.map((place) => [place.destination, place.destination_name])),
)
// 여행지를 고르지 않았어도 관광지가 한 도시에 있으면 그곳으로 정해진다.
const guessedCity = computed(() =>
  !destination.value && wantedCities.value.size === 1 ? [...wantedCities.value.values()][0] : '',
)
const cityIsDecided = computed(() => Boolean(destination.value || guessedCity.value))
// 관광지를 찾을 도시. 여러 도시에 묵으면 고른 도시를 모두 넣는다.
const cities = computed(() => {
  const id = destination.value
  if (!id) return []
  if (!multiCity.value) return [{ id, name: mainCity.value?.name ?? '이 여행지' }]
  const ids = new Set(stayPlan(stops.value, id).map((stop) => stop.destination))
  return [...ids].filter(Boolean).map((city) => ({ id: city, name: nameOf(city) }))
})
// 관광지를 담은 뒤 여행지를 바꾸면 다른 도시의 관광지가 남는다. 서버는 이런 관광지를 받지 않는다.
const strayPlaces = computed(() =>
  destination.value
    ? wanted.value.filter((place) => !cities.value.some(({ id }) => id === place.destination))
    : [],
)
const isLodged = computed(() => preferences.value.lodging_status === '정했어요')
const detailProgress = computed(() =>
  surveyDetailProgress(form, preferences.value, wanted.value.length),
)
const detailLevels = {
  basic: '기본 정보',
  learning: '취향 파악 중',
  ready: '충분한 여행 정보',
}
const preferenceTip = computed(() => {
  if (step.value === 3) {
    const missing = [
      form.budget === '' || form.budget === null ? '예산' : '',
      form.transport === ANY ? '이동 방법' : '',
      NEEDS.every(({ key }) => !form[key]) ? '필요한 환경' : '',
    ].filter(Boolean)
    return missing.length
      ? `${missing.join(', ')}도 알려 주면 더 잘 어울리는 여행을 추천할 수 있어!`
      : ''
  }
  if (step.value === 4 && !wanted.value.length) {
    return '꼭 가고 싶은 곳이 있다면 알려 줘. 숙소와 일정을 준비할 때 참고할게!'
  }
  if (step.value === last) {
    return detailProgress.value.level === 'ready'
      ? '네 여행 취향을 충분히 알려 줬네! 이제 잘 어울리는 여행을 준비해 볼게.'
      : '여행 취향을 자세히 알려 줄수록 더 잘 어울리는 여행을 찾을 수 있어!'
  }
  return ''
})
const submitText = computed(() => {
  if (saving.value) return '저장하는 중'
  if (!cityIsDecided.value) return '여행지 추천받기'
  if (hasAllSchedules.value) return '일정 작성하기'
  const toLodging = needsLodging(form.start_date, form.end_date, preferences.value)
  return toLodging ? '숙소 추천받기' : '일정 작성하기'
})

function removeStrayPlaces() {
  wanted.value = wanted.value.filter((place) => !strayPlaces.value.includes(place))
}

function setPreference(key, value) {
  if (value === undefined) delete preferences.value[key]
  else preferences.value[key] = value
}

const answeredIn = (card) =>
  card.questions.filter(({ key }) => preferences.value[key] !== undefined).length

function skip(card) {
  card.questions.forEach(({ key }) => setPreference(key, undefined))
  openCards[card.title] = false
}

// 서버 오류는 글자, 글자 목록, 줄마다의 오류({ nights: [...] }) 목록으로 온다.
const textOf = (value) => {
  if (!value) return ''
  if (typeof value === 'string') return value
  return (Array.isArray(value) ? value : Object.values(value)).map(textOf).filter(Boolean).join(' ')
}
const errorOf = (key) => textOf(errors.value[key])
const preferenceErrorOf = (key) => [errors.value.preferences?.[key] ?? []].flat().join(' ')

// ---------- 불러오기 ----------

async function loadDestinations() {
  destinationError.value = false
  try {
    const collected = []
    for (let number = 1; number;) {
      const { data } = await client.get('/destinations/', { params: { page: number } })
      collected.push(...data.results)
      number = data.next ? number + 1 : 0
    }
    destinations.value = collected
  } catch {
    destinationError.value = true
  }
}

async function loadProfile() {
  try {
    profile.value = (await client.get('/accounts/me/')).data
  } catch {
    profile.value = null
  }
}

async function toggleLicenseEditor() {
  if (licenseSaving.value) return
  licenseEditing.value = !licenseEditing.value
  licenseError.value = ''
  if (licenseEditing.value) {
    licenseChoice.value = profile.value.has_license
    await nextTick()
    licenseInput.value?.focus()
  }
}

async function saveLicense() {
  if (licenseSaving.value || licenseChoice.value === profile.value.has_license) return
  licenseSaving.value = true
  licenseError.value = ''
  try {
    const { data } = await client.patch('/accounts/me/', { has_license: licenseChoice.value })
    profile.value = data
    licenseSaved.value = true
    licenseEditing.value = false
  } catch (error) {
    licenseError.value = accountError(
      error,
      '운전면허 정보를 저장하지 못했습니다. 다시 시도해 주세요.',
    )
  } finally {
    licenseSaving.value = false
  }
}

function fill(saved) {
  licenseEditing.value = false
  licenseError.value = ''
  licenseSaved.value = false
  Object.assign(form, emptyForm())
  for (const key of Object.keys(form)) if (key in saved) form[key] = saved[key]
  hasDestination.value = saved.decided ?? (saved.destination ? true : saved.purpose ? false : null)
  const { lodging_anchor, ...rest } = saved.preferences ?? {}
  preferences.value = rest
  Object.assign(anchor, { name: '', address: '' }, lodging_anchor)
  wanted.value = saved.wanted ?? []
  fixedSchedule.value = saved.fixedSchedule
  stops.value = restoreStops(saved.stops)
}

async function loadTrip() {
  const { data } = await client.get(`/trips/${tripId.value}/`)
  savedTrip.value = data
  const places = await Promise.all(
    data.wanted_attractions.map((id) => client.get(`/attractions/${id}/`)),
  )
  fill({
    ...data,
    stops: stopsOf(data),
    budget: data.budget ?? '',
    wanted: places.map(({ data: { id, name, destination, destination_name } }) => ({
      id,
      name,
      destination,
      destination_name,
    })),
  })
}

function loadDraft() {
  try {
    draftBook.value = readDraftBook(localStorage.getItem(DRAFT_KEY))
    activeDraftId.value = draftBook.value.activeId
    const draft = draftBook.value.drafts.find((entry) => entry.id === activeDraftId.value)
    restoreDraft(draft?.data ?? {})
    if (draft) notice.value = '임시 저장한 내용을 불러왔습니다.'
  } catch {
    activeDraftId.value = null
    draftBook.value = emptyDraftBook()
    restoreDraft({})
    draftError.value = '임시 저장한 내용을 불러오지 못했습니다.'
    try {
      localStorage.removeItem(DRAFT_KEY)
    } catch {
      // 브라우저 저장소를 이용할 수 없어도 설문은 계속 사용할 수 있다.
    }
  }
}

function restoreDraft(data) {
  fill(data)
  reached.value = Number.isInteger(data.reached) ? Math.max(0, Math.min(last, data.reached)) : 0
  step.value = unlocked.value
  errors.value = {}
  for (const key of Object.keys(openCards)) delete openCards[key]
  if (props.immersive) scrollJourneyToTop()
}

function makeDraft() {
  return JSON.stringify({
    ...form,
    destination: destination.value,
    decided: hasDestination.value,
    reached: reached.value,
    wanted: wanted.value,
    fixedSchedule: fixedSchedule.value,
    stops: stops.value.map(({ destination, nights, main }) => ({ destination, nights, main })),
    preferences: { ...preferences.value, lodging_anchor: anchor },
  })
}
const emptyDraft = makeDraft()

function readStoredDrafts() {
  try {
    return readDraftBook(localStorage.getItem(DRAFT_KEY))
  } catch {
    draftError.value = '임시 저장 목록을 읽지 못했습니다.'
    return null
  }
}

function storeDraftBook(book) {
  try {
    if (book.drafts.length) localStorage.setItem(DRAFT_KEY, JSON.stringify(book))
    else localStorage.removeItem(DRAFT_KEY)
    draftBook.value = book
    draftError.value = ''
    return true
  } catch {
    draftError.value = '브라우저에 임시 저장하지 못했습니다.'
    return false
  }
}

function persistCurrentDraft() {
  const book = readStoredDrafts()
  if (!book) return false
  const updated = saveDraftEntry(book, activeDraftId.value, makeDraft(), emptyDraft)
  if (!storeDraftBook(updated)) return false
  activeDraftId.value = updated.activeId
  return true
}

function saveDraft() {
  if (tripId.value || loading.value || saving.value || (!auth.isLoggedIn && !props.immersive))
    return
  persistCurrentDraft()
}

function saveDraftNow() {
  if (persistCurrentDraft()) {
    notice.value = activeDraftId.value ? '임시 저장했습니다.' : '저장할 답변을 먼저 입력해 주세요.'
  }
}

function startOver() {
  if (!persistCurrentDraft()) return
  if (!storeDraftBook({ ...draftBook.value, activeId: null })) return
  activeDraftId.value = null
  restoreDraft({})
  draftListOpen.value = false
  notice.value = '새로운 설문을 시작합니다.'
}

function toggleDraftList() {
  if (draftListOpen.value) {
    draftListOpen.value = false
    return
  }
  persistCurrentDraft()
  draftListOpen.value = true
}

function openSavedDraft(id) {
  if (!persistCurrentDraft()) return
  const book = draftBook.value
  const saved = book.drafts.find((draft) => draft.id === id)
  if (!saved || !storeDraftBook({ ...book, activeId: id })) return
  activeDraftId.value = id
  restoreDraft(saved.data)
  draftListOpen.value = false
  notice.value = '임시 저장한 내용을 불러왔습니다.'
}

function deleteSavedDraft(id) {
  const book = readStoredDrafts()
  if (!book || !book.drafts.some((draft) => draft.id === id)) return
  if (!window.confirm('이 임시 저장 내용을 삭제할까요?')) return
  if (!storeDraftBook(removeDraft(book, id))) return
  if (activeDraftId.value === id) {
    activeDraftId.value = null
    restoreDraft({})
  }
  notice.value = '임시 저장 내용을 삭제했습니다.'
}

function draftTitle(data) {
  const city = destinations.value.find((item) => item.id === data.destination)?.name
  const wantedNames = [...new Set((data.wanted ?? []).map((place) => place.destination_name))]
  return city || (wantedNames.length === 1 ? wantedNames[0] : '') || '여행지 미정'
}

function draftSummary(data) {
  const dates = [data.start_date, data.end_date].filter(Boolean).join(' ~ ')
  return (
    [data.purpose, dates, data.people ? `${data.people}명` : ''].filter(Boolean).join(' · ') ||
    '여행 조건 입력 중'
  )
}

function draftStep(data) {
  const progress = Number.isInteger(data.reached) ? data.reached + 1 : 1
  return Math.min(last + 1, Math.max(1, progress))
}

const draftTimeFormat = new Intl.DateTimeFormat('ko-KR', {
  month: 'numeric',
  day: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

function draftTime(value) {
  return Number.isFinite(value) ? draftTimeFormat.format(value) : '이전 임시 저장'
}

function goHome() {
  saveDraft()
  emit('close')
}

function handleEscape() {
  if (draftListOpen.value) draftListOpen.value = false
  else if (props.immersive) goHome()
}

async function load() {
  if (!props.immersive && route.name !== 'trip-new') return
  reached.value = 0
  step.value = 0
  errors.value = {}
  notice.value = ''
  draftError.value = ''
  draftListOpen.value = false
  loadError.value = ''
  savedTrip.value = null
  if (!tripId.value) {
    loadDraft()
    if (props.immersive && journeyStarted.value) {
      await nextTick()
      heading.value?.focus({ preventScroll: true })
    }
    return
  }
  loading.value = true
  try {
    await loadTrip()
    reached.value = last
  } catch (error) {
    loadError.value =
      { 403: '내 여행이 아닙니다.', 404: '여행을 찾을 수 없습니다.' }[error.response?.status] ??
      '여행 조건을 불러오지 못했습니다.'
  } finally {
    loading.value = false
  }
}

loadDestinations()
if (auth.isLoggedIn) loadProfile()
watch(tripId, load, { immediate: true })
watch([form, hasDestination, wanted, fixedSchedule, preferences, anchor, stops], saveDraft, {
  deep: true,
})
// 도시 줄이나 날짜를 고치면 지난 도시·박 수 오류를 지운다. "다음"을 누르면 다시 확인한다.
watch(
  [stops, () => form.start_date, () => form.end_date],
  () => {
    if (errors.value.stay_plan || errors.value.stay_nights) {
      errors.value = { ...errors.value, stay_plan: undefined, stay_nights: undefined }
    }
  },
  { deep: true },
)
// 지난 출발일을 고르면 바로 알린다. 고치는 여행의 원래 출발일은 그대로 둘 수 있다.
watch(
  () => form.start_date,
  (start) => {
    const past = startProblem(start, savedTrip.value?.start_date, todayDate)
    if (past || errors.value.start_date) {
      errors.value = { ...errors.value, start_date: past || undefined }
    }
  },
)
// 도시별 박 수를 정해 두었으면 시작일을 고를 때 종료일을 채운다.
watch(
  () => form.start_date,
  () => {
    if (multiCity.value && !form.end_date && fitDate.value) form.end_date = fitDate.value
  },
)

// 숙소를 정했으면 희망 숙소 조건은 접어 둔다.
watch(isLodged, (lodged) => {
  if (lodged)
    CARDS.filter((card) => card.lodging).forEach((card) => (openCards[card.title] = false))
})

// ---------- 저장하기 ----------

function findMissing() {
  const found = {}
  if (!form.purpose) found.purpose = '여행 목적을 골라 주세요.'
  if (!form.start_date) found.start_date = '시작일을 골라 주세요.'
  else if (startProblem(form.start_date, savedTrip.value?.start_date, todayDate)) {
    found.start_date = startProblem(form.start_date, savedTrip.value?.start_date, todayDate)
  }
  if (!form.end_date) found.end_date = '종료일을 골라 주세요.'
  else if (form.end_date < form.start_date) {
    found.end_date = '종료일은 시작일보다 빠를 수 없습니다.'
  }
  if (form.people !== '' && (!Number.isInteger(form.people) || form.people < 1))
    found.people = '인원은 1명 이상의 정수로 입력해 주세요.'
  if (form.people === '') found.people = '인원을 적어 주세요.'
  if (hasDestination.value === null) found.destination = '여행지를 정했는지 알려 주세요.'
  else if (hasDestination.value && !form.destination) found.destination = '여행지를 골라 주세요.'
  else if (!destination.value && wantedCities.value.size > 1) {
    found.destination = '고른 관광지가 여러 도시에 있습니다. 여행할 도시를 하나 골라 주세요.'
  } else if (isLodged.value && !cityIsDecided.value) {
    found.destination = '숙소를 정했다면 여행할 도시도 골라 주세요.'
  }
  if (multiCity.value) {
    const options = nearReady.value ? stopOptions.value.map(({ id }) => id) : null
    const problem = stopProblem(stops.value, options, nameOf)
    if (problem) found.stay_plan = problem
    const wrong = found.start_date || found.end_date ? '' : nightsProblem(stops.value, nights.value)
    if (wrong) found.stay_nights = wrong
  }
  return found
}

function makeRequest() {
  const { extra_purposes, ...answers } = preferences.value
  if (extra_purposes) {
    const others = extra_purposes.filter((name) => name !== form.purpose)
    if (others.length || !extra_purposes.length) answers.extra_purposes = others
  }
  if (isLodged.value && (anchor.name.trim() || anchor.address.trim())) {
    answers.lodging_anchor = { ...anchor }
  }
  const request = {
    ...form,
    destination: destination.value,
    budget: form.budget === '' ? null : form.budget,
    wanted_attractions: wanted.value.map((place) => place.id),
    preferences: answers,
  }
  // 여러 도시는 숙소 구간이 된다. 구간이 있던 여행을 한 도시로 줄이면 빈 목록으로 구간을 지운다.
  if (multiCity.value) request.stay_plan = stayPlan(stops.value, destination.value)
  else if (destination.value && savedTrip.value?.stays?.length) request.stay_plan = []
  return request
}

async function showErrors(found) {
  errors.value = found
  for (const card of CARDS) {
    if (card.questions.some(({ key }) => found.preferences?.[key])) openCards[card.title] = true
  }
  await nextTick()
  const issue = page.value.querySelector('.error')
  const panel = issue?.closest('[data-step]')
  if (panel) step.value = Number(panel.dataset.step)
  if (!issue) errors.value.save = '여행 조건을 다시 확인해 주세요.'
  await nextTick()
  page.value.querySelector('.error')?.scrollIntoView({ block: 'center' })
}

async function save() {
  notice.value = ''
  const missing = findMissing()
  if (Object.keys(missing).length) return showErrors(missing)

  saving.value = true
  errors.value = {}
  try {
    const { data } = tripId.value
      ? await client.patch(`/trips/${tripId.value}/`, makeRequest())
      : await client.post('/trips/', makeRequest())
    if (!tripId.value && activeDraftId.value) {
      const book = readStoredDrafts()
      if (book && storeDraftBook(removeDraft(book, activeDraftId.value))) activeDraftId.value = null
    }
    await router.push(nextStep(data, hasAllSchedules.value))
  } catch (error) {
    if (props.immersive && error.response?.status === 401) {
      if (!persistCurrentDraft()) return
      await router.push({ name: 'login', query: { redirect: '/trips/new' } })
      return
    }
    const found = error.response?.status === 400 ? error.response.data : null
    await showErrors(found ?? { save: '저장하지 못했습니다. 다시 시도해 주세요.' })
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section
    ref="page"
    class="trip-page conversation"
    :class="{
      immersive,
      walking,
      'opening-walk': openingWalking,
      'journey-started': journeyStarted,
      'journey-pending': immersive && !journeyStarted && !cameraArrival && !openingWalking,
      'camera-arrival': cameraArrival,
      [`journey-step-${step}`]: immersive,
    }"
    :style="{
      '--journey-step': step,
      '--journey-walk-direction': walking ? walkDirection : 0,
      '--journey-road-offset': `${-step * 52}px`,
      '--journey-opening-offset-y': `${journeyOpeningOffsetY}px`,
      '--journey-arrival-x': cameraArrival ? `${cameraArrivalOffsetX}px` : '0px',
      '--journey-arrival-y': cameraArrival ? `${cameraArrivalOffsetY}px` : '0px',
    }"
    :role="immersive ? 'dialog' : undefined"
    :aria-modal="immersive ? 'true' : undefined"
    aria-labelledby="trip-survey-heading"
    tabindex="-1"
    @keydown.esc.stop="handleEscape"
  >
    <div v-if="immersive" class="journey-backdrop" aria-hidden="true">
      <img
        v-if="!journeyBackgroundFailed"
        class="journey-background-photo"
        :src="journeyBackground"
        alt=""
        @error="failJourneyBackground"
      />
      <TravelScene v-else class="journey-fallback-scene" />
      <div class="journey-backdrop-shade"></div>
    </div>
    <div class="top">
      <div class="survey-toolbar">
        <button v-if="immersive" class="home-button" type="button" @click="goHome">← 홈으로</button>
        <strong v-else>✦　여행 조건 입력</strong>
        <div v-if="!tripId" class="draft-actions" role="group" aria-label="임시 저장 관리">
          <button
            class="draft-button"
            type="button"
            :disabled="saving || loading || walking || !journeyStarted"
            @click="saveDraftNow"
          >
            임시 저장
          </button>
          <button
            class="draft-button"
            type="button"
            :disabled="saving || loading || walking || !journeyStarted"
            @click="startOver"
          >
            새로 쓰기
          </button>
          <button
            class="draft-button"
            type="button"
            :aria-expanded="draftListOpen"
            aria-controls="survey-draft-list"
            :disabled="saving || loading || walking || !journeyStarted"
            @click="toggleDraftList"
          >
            저장 목록 ({{ draftBook.drafts.length }})
          </button>
        </div>
      </div>
      <span v-if="journeyStarted" class="step-counter"
        >STEP 0{{ step + 1 }} / 0{{ stages.length }}</span
      >
      <div
        v-if="journeyStarted && !loading && !loadError"
        class="survey-progress"
        :data-level="detailProgress.level"
      >
        <div class="progress-heading">
          <strong>{{ detailLevels[detailProgress.level] }}</strong>
          <small>구체적인 조건 {{ detailProgress.answered }} / {{ detailProgress.total }}개</small>
        </div>
        <div
          class="progress-track"
          role="meter"
          aria-label="구체적으로 답한 여행 조건 수"
          :aria-valuemin="0"
          :aria-valuemax="detailProgress.total"
          :aria-valuenow="detailProgress.answered"
          :aria-valuetext="`${detailLevels[detailProgress.level]}, ${detailProgress.answered}개 / ${detailProgress.total}개`"
        >
          <div
            :style="{ width: `${(detailProgress.answered / detailProgress.total) * 100}%` }"
          ></div>
        </div>
      </div>
    </div>
    <p
      v-if="draftError || notice"
      :class="['draft-status', { 'draft-error': draftError }]"
      :role="draftError ? 'alert' : 'status'"
    >
      {{ draftError || notice }}
    </p>
    <section
      v-if="draftListOpen && !tripId"
      id="survey-draft-list"
      class="draft-list"
      aria-label="임시 저장 목록"
    >
      <div class="draft-list-heading">
        <h2>임시 저장 목록</h2>
        <button type="button" class="draft-button" @click="draftListOpen = false">닫기</button>
      </div>
      <p v-if="!draftBook.drafts.length" class="draft-empty">저장한 설문이 없습니다.</p>
      <ul v-else>
        <li v-for="draft in draftBook.drafts" :key="draft.id">
          <div class="draft-description">
            <strong>{{ draftTitle(draft.data) }}</strong>
            <small>{{ draftSummary(draft.data) }}</small>
            <small
              >STEP {{ draftStep(draft.data) }} / {{ stages.length }} ·
              {{ draftTime(draft.updatedAt) }}</small
            >
          </div>
          <span v-if="activeDraftId === draft.id" class="current-draft">작성 중</span>
          <div class="draft-entry-actions">
            <button
              type="button"
              class="draft-button"
              :disabled="saving || loading || walking"
              @click="openSavedDraft(draft.id)"
            >
              이어 쓰기
            </button>
            <button
              type="button"
              class="draft-button draft-delete"
              :disabled="saving || loading || walking"
              :aria-label="draftTitle(draft.data) + ' 임시 저장 삭제'"
              @click="deleteSavedDraft(draft.id)"
            >
              삭제
            </button>
          </div>
        </li>
      </ul>
    </section>
    <nav v-if="!immersive" aria-label="여행 설문 단계" class="steps">
      <button
        v-for="([name], index) in stages"
        :key="name"
        type="button"
        :aria-current="step === index ? 'step' : undefined"
        :disabled="saving || licenseSaving || loading || !!loadError || index > unlocked"
        @click="moveTo(index)"
      >
        <span v-if="index < unlocked" class="done" aria-label="완료">✓ </span>{{ name }}
      </button>
    </nav>
    <div
      :class="{ 'journey-board': immersive, walking }"
      :aria-label="immersive ? `여행 설문 ${step + 1}단계` : undefined"
    >
      <div v-if="immersive" class="journey-road" aria-hidden="true"></div>
      <header class="dialog">
        <div class="bubble" aria-live="polite">
          <span v-if="immersive && journeyStarted" class="stage-label">
            STAGE 0{{ step + 1 }}
          </span>
          <h1 id="trip-survey-heading" ref="heading" tabindex="-1">
            {{ journeyStarted ? stages[step][1] : '안녕, 난 베리야! 나를 따라와!' }}
          </h1>
          <span>
            {{ journeyStarted ? stages[step][2] : '베리가 길을 따라 내려오면 여행 설문이 시작돼.' }}
          </span>
        </div>
        <BerryCat :walking="walking" class="guide" />
      </header>

      <p v-if="journeyStarted && loading" role="status">여행 조건을 불러오는 중입니다.</p>
      <p v-else-if="journeyStarted && loadError" role="alert">
        {{ loadError }} <button type="button" @click="load">다시 시도</button>
      </p>
      <form v-else-if="journeyStarted" novalidate @submit.prevent="advance">
        <div data-step="0" v-show="step === 0">
          <SurveyQuestion v-model="hasDestination" :question="DECIDED" required />
          <div v-if="hasDestination" class="field">
            <p v-if="destinationError" role="alert">
              여행지를 불러오지 못했습니다.
              <button type="button" @click="loadDestinations">다시 시도</button>
            </p>
            <select v-else v-model="form.destination" aria-label="여행지">
              <option :value="null">여행지를 골라 주세요</option>
              <optgroup v-for="country in countries" :key="country.name" :label="country.name">
                <option v-for="city in country.cities" :key="city.id" :value="city.id">
                  {{ city.name }}
                </option>
              </optgroup>
            </select>
          </div>
          <p v-if="errorOf('destination')" class="error" role="alert">
            {{ errorOf('destination') }}
          </p>
          <section
            v-if="hasDestination && form.destination && !destinationError"
            class="box stops"
            aria-labelledby="stops-heading"
          >
            <h2 id="stops-heading">어느 도시에 몇 박 묵나요?</h2>
            <template v-if="!stops.length">
              <p class="sub">
                {{ mainCity?.name }} 한 곳에만 묵나요? 숙소를 옮기며 여러 도시를 다니려면 도시를
                더해 주세요. 나중에 숙소 화면에서 바꿀 수도 있습니다.
              </p>
              <button type="button" @click="openStops">다른 도시도 함께 다니기</button>
            </template>
            <template v-else>
              <p class="sub">
                다니는 순서대로 도시와 박 수를 적어 주세요. 왼쪽 손잡이를 끌어 순서를 바꿀 수
                있습니다. 같은 나라의 도시를 고를 수 있고, 유럽 나라끼리와 홍콩·마카오는 다른 나라
                도시도 고를 수 있습니다(여행이 길수록 먼 도시까지). 대표 여행지는 위에서 고른
                {{ mainCity?.name }}입니다.
              </p>
              <ol ref="stopList" class="stop-list">
                <li
                  v-for="(stop, index) in stops"
                  :key="stop.key"
                  :data-stop="stop.key"
                  :class="{ dragging: dragKey === stop.key }"
                >
                  <button
                    type="button"
                    class="handle"
                    title="끌어서 순서 바꾸기"
                    :aria-label="`${index + 1}번째 도시 순서 바꾸기(위·아래 화살표 키)`"
                    @pointerdown="dragStart($event, stop)"
                    @keydown="dragKeys($event, index)"
                  >
                    <svg viewBox="0 0 10 16" width="10" height="16" aria-hidden="true">
                      <circle cx="2" cy="2" r="1.6" />
                      <circle cx="8" cy="2" r="1.6" />
                      <circle cx="2" cy="8" r="1.6" />
                      <circle cx="8" cy="8" r="1.6" />
                      <circle cx="2" cy="14" r="1.6" />
                      <circle cx="8" cy="14" r="1.6" />
                    </svg>
                  </button>
                  <span v-if="stop.main" class="main-city">
                    {{ mainCity?.name }} (대표 여행지)
                  </span>
                  <select
                    v-else
                    v-model.number="stop.destination"
                    :aria-label="`${index + 1}번째 도시`"
                  >
                    <option :value="null">도시를 골라 주세요</option>
                    <option v-for="city in stopOptions" :key="city.id" :value="city.id">
                      {{ city.label }}
                    </option>
                    <option
                      v-if="stop.destination && !isOption(stop.destination)"
                      :value="stop.destination"
                    >
                      {{ nameOf(stop.destination) }}{{ nearReady ? ' (함께 다닐 수 없음)' : '' }}
                    </option>
                  </select>
                  <span class="nights">
                    <input
                      v-model.number="stop.nights"
                      type="number"
                      min="1"
                      :max="nights || undefined"
                      :aria-label="`${index + 1}번째 도시 박 수`"
                    />
                    박
                  </span>
                  <button
                    v-if="!stop.main"
                    type="button"
                    class="remove"
                    title="빼기"
                    :aria-label="`${index + 1}번째 도시 빼기`"
                    @click="stops = withoutStop(stops, index)"
                  >
                    <span aria-hidden="true">×</span>
                  </button>
                </li>
              </ol>
              <p class="sr-only" aria-live="polite">{{ moveNotice }}</p>
              <p class="sub">
                합계 {{ stopsTotal(stops) }}박<template v-if="nights !== null">
                  / 여행 기간 {{ nights }}박</template
                >
              </p>
              <p v-if="nearError" role="alert">
                함께 다닐 도시를 불러오지 못했습니다.
                <button type="button" @click="loadNear">다시 시도</button>
              </p>
              <div class="stop-actions">
                <button type="button" @click="stops = withStop(stops, nights)">도시 더하기</button>
                <button type="button" @click="stops = []">한 도시에만 묵기</button>
              </div>
            </template>
          </section>
          <p v-if="errorOf('stay_plan')" class="error" role="alert">
            {{ errorOf('stay_plan') }}
          </p>
        </div>
        <div data-step="1" v-show="step === 1">
          <SurveyQuestion
            v-model="form.purpose"
            :question="PURPOSE"
            :error="errorOf('purpose')"
            required
          />
          <SurveyQuestion
            :question="extraPurpose"
            :model-value="preferences.extra_purposes"
            :error="preferenceErrorOf('extra_purposes')"
            @update:model-value="setPreference('extra_purposes', $event)"
          />
        </div>
        <div data-step="2" v-show="step === 2">
          <fieldset class="question">
            <legend>언제 출발하고 돌아오나요? <span class="required-mark">(필수)</span></legend>
            <div class="dates">
              <input v-model="form.start_date" type="date" aria-label="시작일" :min="todayDate" />
              <input
                v-model="form.end_date"
                type="date"
                aria-label="종료일"
                :min="form.start_date"
              />
            </div>
            <p v-if="errorOf('start_date')" class="error" role="alert">
              {{ errorOf('start_date') }}
            </p>
            <p v-if="errorOf('end_date')" class="error" role="alert">{{ errorOf('end_date') }}</p>
            <p v-if="multiCity" class="sub">
              고른 도시: {{ stopText }} (합계 {{ stopsTotal(stops) }}박)
              <button
                v-if="fitDate && fitDate !== form.end_date"
                type="button"
                @click="form.end_date = fitDate"
              >
                박 수에 맞춰 종료일 정하기({{ fitDate }})
              </button>
            </p>
            <p v-if="errorOf('stay_nights')" class="error" role="alert">
              {{ errorOf('stay_nights') }}
            </p>
          </fieldset>

          <label class="field">
            <b>몇 명이 여행하나요? <span class="required-mark">(필수)</span></b>
            <input
              v-model.number="form.people"
              type="number"
              min="1"
              placeholder="나를 포함한 인원"
            />
          </label>
          <p v-if="errorOf('people')" class="error" role="alert">{{ errorOf('people') }}</p>
        </div>

        <div data-step="3" v-show="step === 3">
          <label class="field">
            <b>전체 인원의 여행 예산은 얼마인가요?</b>
            <input
              v-model.number="form.budget"
              type="number"
              min="0"
              placeholder="원. 정하지 않았으면 비워 두세요"
            />
            <span class="sub">
              숙소, 식사, 현지 교통비를 더한 금액입니다. 항공권과 기차표 값은 빼고 적어 주세요.
            </span>
          </label>
          <p v-if="errorOf('budget')" class="error" role="alert">{{ errorOf('budget') }}</p>

          <SurveyQuestion
            v-model="form.transport"
            :question="TRANSPORT"
            :error="errorOf('transport')"
          />
          <div
            v-if="form.transport === '렌터카' && profile && (!profile.has_license || licenseSaved)"
            class="license-panel"
            :class="{ 'license-confirmed': profile.has_license }"
          >
            <template v-if="!profile.has_license">
              <div class="license-warning">
                <p>프로필에 운전면허가 없어서 교통 점수가 0점이 됩니다.</p>
                <button
                  type="button"
                  class="license-edit-button"
                  :aria-expanded="licenseEditing"
                  aria-controls="license-profile-editor"
                  :disabled="licenseSaving"
                  @click="toggleLicenseEditor"
                >
                  {{ licenseEditing ? '닫기' : '프로필 수정' }}
                </button>
              </div>
              <div v-if="licenseEditing" id="license-profile-editor" class="license-editor">
                <label>
                  <input
                    ref="licenseInput"
                    v-model="licenseChoice"
                    type="checkbox"
                    :disabled="licenseSaving"
                  />
                  운전면허가 있어요
                </label>
                <p class="license-help">실제 면허 보유 여부를 확인하고 저장해 주세요.</p>
                <p v-if="licenseError" class="error" role="alert">{{ licenseError }}</p>
                <div class="license-editor-actions">
                  <button type="button" :disabled="licenseSaving" @click="toggleLicenseEditor">
                    취소
                  </button>
                  <button
                    type="button"
                    class="primary"
                    :disabled="licenseSaving || licenseChoice === profile.has_license"
                    @click="saveLicense"
                  >
                    {{ licenseSaving ? '저장 중' : '프로필 저장' }}
                  </button>
                </div>
              </div>
            </template>
            <p v-else role="status">✓ 운전면허 정보를 저장했어요. 렌터카 교통 점수에 반영돼요.</p>
          </div>

          <SurveyQuestion
            v-for="question in NEEDS"
            :key="question.key"
            v-model="form[question.key]"
            :question="question"
            :error="errorOf(question.key)"
          />
        </div>
        <div data-step="4" v-show="step === 4">
          <section class="box">
            <h2>가고 싶은 관광지가 있나요?</h2>
            <AttractionPicker v-model="wanted" :destination="destination" :cities="cities" />
            <p v-if="strayPlaces.length" class="notice" role="status">
              {{ cities.map(({ name }) => name).join(', ') }}에 없는 관광지가 들어 있습니다:
              {{ strayPlaces.map(({ name }) => name).join(', ') }}. 빼야 저장할 수 있습니다.
              <button type="button" @click="removeStrayPlaces">다른 도시 관광지 빼기</button>
            </p>
            <p v-if="guessedCity" class="sub">
              고른 관광지가 모두 {{ guessedCity }}에 있어서 여행지를 {{ guessedCity }}(으)로
              정합니다.
            </p>
            <p v-if="errorOf('wanted_attractions')" class="error" role="alert">
              {{ errorOf('wanted_attractions') }}
            </p>
          </section>

          <section class="box">
            <SurveyQuestion
              :question="LODGING_STATUS"
              :model-value="preferences.lodging_status"
              :error="preferenceErrorOf('lodging_status')"
              @update:model-value="setPreference('lodging_status', $event)"
            />
            <template v-if="isLodged">
              <p class="sub">
                품자에 등록된 숙소와 이름이 같으면 일정의 거점으로 씁니다. 나만 볼 수 있고, 비워
                두어도 됩니다.
              </p>
              <div class="dates">
                <input
                  v-model="anchor.name"
                  maxlength="200"
                  placeholder="숙소 이름"
                  aria-label="숙소 이름"
                />
                <input
                  v-model="anchor.address"
                  maxlength="200"
                  placeholder="도시를 포함한 주소"
                  aria-label="숙소 주소"
                />
              </div>
              <p v-if="preferenceErrorOf('lodging_anchor')" class="error" role="alert">
                {{ preferenceErrorOf('lodging_anchor') }}
              </p>
            </template>
          </section>

          <section class="box">
            <SurveyQuestion v-model="fixedSchedule" :question="FIXED_SCHEDULE" />
            <p v-if="fixedSchedule && fixedSchedule !== '없음'" class="sub">
              일정 작성 화면의 "직접 일정 추가"로 날짜와 시간을 넣어 주세요. 직접 넣은 일정은
              고정됩니다.
              {{
                hasAllSchedules
                  ? ''
                  : 'AI가 먼저 짠 일정과 시간이 겹치면 그 일정을 지우고 넣은 뒤, "고친 내용으로 다시 짜기"를 누르세요.'
              }}
            </p>
          </section>
        </div>
        <div data-step="5" v-show="step === 5">
          <h2>더 자세한 조건 <span class="sub">답하지 않아도 됩니다</span></h2>
          <details
            v-for="card in CARDS"
            :key="card.title"
            class="box"
            :open="openCards[card.title]"
            @toggle="openCards[card.title] = $event.target.open"
          >
            <summary>
              {{ card.title }}
              <span v-if="answeredIn(card)" class="sub">{{ answeredIn(card) }}개 답함</span>
              <span v-else-if="card.lodging && isLodged" class="sub">
                숙소를 정해서 접어 두었습니다
              </span>
            </summary>
            <p v-if="card.help" class="sub">{{ card.help }}</p>
            <SurveyQuestion
              v-for="question in card.questions"
              :key="question.key"
              :question="question"
              :model-value="preferences[question.key]"
              :error="preferenceErrorOf(question.key)"
              @update:model-value="setPreference(question.key, $event)"
            />
            <button type="button" @click="skip(card)">건너뛰기</button>
          </details>

          <p v-if="profile" class="box">
            프로필에서 불러온 정보: 면허 {{ profile.has_license ? '있음' : '없음' }} · 흡연
            {{ profile.smokes ? '함' : '안 함' }} · 음주 {{ profile.drinks ? '함' : '안 함' }}
            <RouterLink :to="{ name: 'profile' }">수정</RouterLink>
          </p>
        </div>
        <p v-if="errorOf('save')" class="error" role="alert">{{ errorOf('save') }}</p>
        <div v-if="preferenceTip" class="preference-tip">
          <strong>베리의 팁</strong>
          <p>{{ preferenceTip }}</p>
          <small>모르는 항목은 비워 두고 계속 진행해도 괜찮아.</small>
        </div>
        <div class="actions">
          <button
            v-if="step"
            type="button"
            :disabled="saving || licenseSaving || walking"
            @click="moveTo(step - 1)"
          >
            ← 이전
          </button>
          <button
            v-if="step >= required.length && step < last"
            class="skip-step"
            type="button"
            :disabled="saving || licenseSaving || walking"
            @click="advance"
          >
            건너뛰기
          </button>
          <button class="primary" :disabled="saving || licenseSaving || walking">
            {{ step === last ? submitText : '다음 →' }}
          </button>
        </div>
      </form>
    </div>
    <nav v-if="immersive && journeyStarted" aria-label="여행 설문 단계" class="steps">
      <button
        v-for="([name], index) in stages"
        :key="name"
        type="button"
        :aria-current="step === index ? 'step' : undefined"
        :disabled="
          saving ||
          licenseSaving ||
          walking ||
          loading ||
          !!loadError ||
          index > Math.min(unlocked, step + 1) ||
          index < step - 1
        "
        @click="moveTo(index)"
      >
        <span v-if="index < unlocked" class="done" aria-label="완료">✓ </span>{{ name }}
      </button>
    </nav>
  </section>
</template>
<style scoped>
.stops h2 {
  margin-top: 0;
}
.stop-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}
:global(body:has(.conversation)) {
  background: #f7f7ef;
}
.conversation {
  --trip-blue: #244c3d;
  --trip-line: #c3d4c9;
  max-width: 880px;
  margin: 16px auto 80px;
  color: #203f35;
  font-family: Galmuri11, 'Noto Sans KR', sans-serif;
  scroll-margin-top: 24px;
  word-break: keep-all;
}
.top,
.dialog {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.top strong {
  font-size: 20px;
}
.top span {
  font: bold 14px monospace;
  letter-spacing: 0.09em;
}
.top {
  flex-wrap: wrap;
  gap: 8px 14px;
}
.survey-toolbar,
.draft-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  min-width: 0;
}
.step-counter {
  flex: none;
  margin-left: auto;
  white-space: nowrap;
}
.survey-progress {
  --progress-color: #d9ad41;
  flex: 1 1 235px;
  max-width: 320px;
  min-width: 0;
  box-sizing: border-box;
  padding: 7px 10px 8px;
  border: 2px solid #53675a;
  border-radius: 7px;
  background: #fffdf2;
  color: #253d32;
  text-shadow: none;
  letter-spacing: 0;
  font:
    400 12px/1.4 Galmuri11,
    sans-serif;
}
.survey-progress[data-level='learning'] {
  --progress-color: #75b5dc;
}
.survey-progress[data-level='ready'] {
  --progress-color: #78b780;
}
.progress-heading {
  display: flex;
  justify-content: space-between;
  gap: 4px 10px;
  flex-wrap: wrap;
  align-items: center;
}
.survey-progress .progress-heading strong {
  font-size: 13px;
}
.progress-heading small {
  font: inherit;
  color: #42584e;
}
.progress-track {
  position: relative;
  height: 10px;
  margin-top: 5px;
  overflow: hidden;
  border: 2px solid #334337;
  background: #dce0cf;
}
.progress-track > div {
  height: 100%;
  background: var(--progress-color);
  transition:
    width 0.24s ease,
    background 0.24s ease;
}
.progress-track::after {
  position: absolute;
  inset: 0;
  content: '';
  background: repeating-linear-gradient(
    to right,
    transparent 0 calc(10% - 2px),
    #334337 calc(10% - 2px) 10%
  );
  pointer-events: none;
}
.preference-tip {
  margin-top: 16px;
  padding: 11px 14px;
  background: #f9f2d9;
  border: 1px solid #c6ad73;
  border-radius: 12px;
  color: #303c37;
  line-height: 1.6;
  overflow-wrap: anywhere;
}
.preference-tip strong {
  display: block;
  font-size: 13px;
  color: #805a23;
}
.preference-tip p {
  margin: 4px 0;
  font-size: 14px;
}
.preference-tip small {
  display: block;
  font-size: 12px;
  color: #49564f;
}
.license-panel {
  margin: 12px 0;
  padding: 12px 14px;
  border: 1px solid #b98c4a;
  border-radius: 12px;
  background: #fff4d8;
  color: #493b27;
  font-size: 14px;
  line-height: 1.6;
  overflow-wrap: anywhere;
}
.license-warning,
.license-editor-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 12px;
}
.license-warning p {
  flex: 1 1 210px;
  margin: 0;
  min-width: 0;
}
.license-panel .license-edit-button {
  background: #fffdf5;
  color: #50391e;
  border: 1px solid #aa8148;
  border-radius: 8px;
  font-weight: 700;
}
.license-editor {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #d7bb86;
}
.license-editor label {
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 16px;
  cursor: pointer;
}
.license-editor input[type='checkbox'] {
  flex: none;
  width: 20px;
  height: 20px;
  accent-color: #244c3d;
}
.license-editor .license-help {
  margin: 6px 0 12px;
  color: #594a34;
  font-size: 13px;
}
.license-editor-actions {
  justify-content: flex-end;
}
.license-editor-actions .primary {
  background: #244c3d;
  color: white;
}
.license-confirmed {
  background: #e5f3df;
  border-color: #7ba475;
  color: #274c37;
}
.license-confirmed p {
  margin: 0;
}
.conversation.immersive .license-panel {
  box-shadow: 0 3px 0 #1d263c3b;
  border: 2px solid #1d263c;
}
.conversation.immersive .license-editor-actions .primary {
  background: #e8b933;
  color: #1d263c;
}
.conversation.immersive .survey-progress {
  border-color: #1d263c;
  border-radius: 0;
  background: #fff2d8;
  box-shadow: 2px 3px 0 #1d263c73;
  color: #1d263c;
}
.conversation.immersive .preference-tip {
  border: 2px solid #1d263c;
  border-radius: 10px;
  box-shadow: 0 3px 0 #1d263c3b;
}
@media (max-width: 700px) {
  .survey-progress {
    flex-basis: 100%;
    max-width: none;
  }
}
@media (prefers-reduced-motion: reduce) {
  .progress-track > div {
    transition: none;
  }
}
.draft-button {
  min-height: 36px;
  padding: 7px 12px;
  border: 1px solid var(--trip-line);
  border-radius: 8px;
  background: #fffef6;
  color: #203f35;
  font: inherit;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
}
.draft-button[aria-expanded='true'] {
  background: #e0eee4;
  border-color: #244c3d;
}
.draft-button:disabled {
  opacity: 0.5;
  cursor: default;
}
.draft-status {
  margin: 6px 0 2px;
  align-self: flex-start;
  padding: 4px 10px;
  border-radius: 6px;
  color: #244c3d;
  background: #edf4ec;
  font-size: 12px;
}
.draft-status.draft-error {
  color: #a33c2b;
  background: #fff4e4;
}
.draft-list {
  box-sizing: border-box;
  padding: 12px;
  margin: 10px 0 6px;
  border: 1px solid var(--trip-line);
  border-radius: 10px;
  background: #fffef6;
  color: #203f35;
}
.draft-list-heading,
.draft-list li,
.draft-entry-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}
.draft-list-heading {
  justify-content: space-between;
}
.draft-list-heading h2 {
  margin: 0;
  font-size: 16px;
}
.draft-list ul {
  list-style: none;
  padding: 0;
  margin: 6px 0 0;
  max-height: min(285px, 38dvh);
  overflow: auto;
}
.draft-list li {
  flex-wrap: wrap;
  padding: 10px 0;
  border-top: 1px solid var(--trip-line);
}
.draft-description {
  display: flex;
  flex-direction: column;
  flex: 1 1 180px;
  gap: 3px;
  min-width: 0;
  overflow-wrap: anywhere;
}
.draft-description small {
  font-size: 12px;
  color: #405d54;
}
.draft-entry-actions {
  flex-wrap: wrap;
  gap: 6px;
}
.current-draft {
  color: #345d46;
  font-size: 12px;
  font-weight: 700;
}
.draft-delete {
  color: #a33c2b;
}
.draft-empty {
  margin: 12px 0 0;
  font-size: 14px;
}
.steps {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(102px, 1fr));
  gap: 6px;
  margin: 20px 0 28px;
}
.steps button {
  background: transparent;
  border-radius: 0;
  border: 0;
  border-top: 5px solid #d7e1d6;
  font-size: 14px;
  padding: 10px 0;
  color: #536a60;
}
.steps .done {
  color: #167442;
  font-weight: 900;
}
.steps button:has(.done) {
  border-color: #7db491;
}
.steps button:disabled {
  cursor: not-allowed;
}
.steps button[aria-current],
.steps button:enabled:hover {
  color: #204535;
  border-color: #36795e;
  font-weight: bold;
}
.dialog {
  gap: 30px;
  padding: 30px 6%;
  background: linear-gradient(125deg, #b6deea, #e6f2d8);
  border-radius: 24px 24px 0 0;
}
.guide {
  width: clamp(76px, 13vw, 135px);
  flex: none;
}
.bubble {
  background: #fffef6;
  flex: 1;
  border-radius: 20px;
  position: relative;
  padding: 22px 5%;
  box-shadow: 0 4px #315c4120;
}
.bubble:before {
  content: '';
  position: absolute;
  right: 100%;
  top: 46%;
  border: 12px solid transparent;
  border-right-color: #fffef6;
}
.bubble h1 {
  font-size: clamp(18px, 2vw, 27px);
  letter-spacing: -0.05em;
  line-height: 1.35;
  margin: 0 0 7px;
  outline: none;
}
.bubble span {
  color: #476155;
  font-size: 15px;
}
form {
  padding: 20px 6% 30px;
  background: white;
  border-radius: 0 0 24px 24px;
  box-shadow: 0 12px 36px #244c3d0c;
}
.conversation :deep(.question legend) {
  margin-bottom: 14px;
  font-size: 17px;
}
.conversation :deep(.chips) {
  gap: 10px;
}
.conversation :deep(.chip span) {
  padding: 12px 18px;
  border-radius: 13px;
  transition: background 0.18s;
}
.conversation :deep(.chip:hover span) {
  background: #f4f8f3;
}
.conversation :deep(.chip input:checked + span) {
  background: #e8f4e7;
  color: #194633;
  box-shadow: inset 0 0 0 1px #244c3d;
}
.conversation :deep(.chip input:checked + span:before) {
  content: '✓ ';
  color: #226249;
}
.conversation :deep(.purpose-question .chips) {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 76px), 1fr));
  align-items: stretch;
  gap: 8px;
}
.conversation :deep(.purpose-question .chip > span) {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  position: relative;
  box-sizing: border-box;
  height: 100%;
  min-height: 66px;
  gap: 4px;
  padding: 7px 4px;
  text-align: center;
  font-size: 15px;
  line-height: 1.35;
}
.conversation :deep(.purpose-question .chip input:checked + span:before) {
  position: absolute;
  top: 4px;
  right: 5px;
  font-size: 12px;
}
[data-step='0'] :deep(.chip) {
  flex: 1;
  text-align: center;
}
[data-step='0'] :deep(.chip span) {
  padding: 24px 12px;
}
.conversation .box,
.conversation .notice {
  background: #f8faf5;
  border-color: #dce6dc;
  border-radius: 14px;
}
.conversation .actions {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
  margin: 30px 0 0;
  border-top: 1px solid #e5ebe6;
  padding-top: 22px;
}
.actions button {
  background: #edf3ed;
  border-radius: 12px;
  padding: 11px 18px;
}
.actions .primary {
  background: #244c3d;
  color: white;
  margin-left: auto;
  min-width: 130px;
}
.actions button:hover {
  background: #f4c65d;
  color: #244c3d;
}
.conversation.immersive {
  --trip-blue: #1d263c;
  --trip-line: #314461;
  --journey-top-padding: 20px;
  --journey-dialog-padding: 28px;
  --journey-step-distance: clamp(12px, 3dvh, 30px);
  font-size: 16px;
  line-height: 1.5;
  isolation: isolate;
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  position: relative;
  width: min(1080px, 100%);
  max-width: none;
  min-height: 100dvh;
  margin: 0 auto;
  padding: 20px clamp(16px, 4vw, 52px) 48px;
  color: #1d263c;
  background: transparent;
  scroll-margin-top: 0;
  overflow-anchor: none;
}
.conversation.immersive .journey-backdrop {
  position: sticky;
  flex: none;
  z-index: -1;
  top: 0;
  width: 100vw;
  height: 100dvh;
  margin-top: calc(-1 * var(--journey-top-padding));
  margin-left: calc(50% - 50vw);
  margin-bottom: calc(-100dvh + var(--journey-top-padding));
  overflow: hidden;
  background: #9fd9ed;
  pointer-events: none;
}
.conversation.immersive .journey-background-photo,
.conversation.immersive :deep(.journey-fallback-scene) {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.conversation.immersive .journey-backdrop-shade {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, #1d263c88, #1d263c25 38%, #1d263c55);
}
.conversation.immersive .top {
  order: 0;
  flex: none;
  min-height: 42px;
  color: #fff7df;
  font: 700 13px/1.2 monospace;
  letter-spacing: 0.04em;
  text-shadow: 2px 2px #1d263c;
}
.conversation.immersive .top span {
  font: inherit;
}
.conversation.immersive .home-button {
  border: 2px solid #fff1d8;
  border-radius: 0;
  padding: 9px 13px;
  color: white;
  background: #1d263c;
  font: inherit;
  text-shadow: none;
  cursor: pointer;
}
.conversation.immersive .draft-actions .draft-button,
.conversation.immersive .draft-list .draft-button {
  border: 2px solid #1d263c;
  border-radius: 0;
  background: #fff2d8;
  color: #1d263c;
  font-family: Galmuri11, 'Noto Sans KR', sans-serif;
  text-shadow: none;
  font-size: 13px;
}
.conversation.immersive .draft-button[aria-expanded='true'] {
  background: #a8d8f4;
}
.conversation.immersive .draft-status {
  border: 1px solid #1d263c;
  border-radius: 0;
  background: #fff2d8;
  color: #1d263c;
}
.conversation.immersive .draft-status.draft-error {
  color: #a33c2b;
}
.conversation.immersive .draft-list {
  order: 0;
  flex: none;
  border: 3px solid #1d263c;
  border-radius: 0;
  background: #fff2d8;
  color: #1d263c;
  text-shadow: none;
  box-shadow: 3px 4px 0 #1d263c70;
}
.conversation.immersive .draft-list .draft-delete {
  color: #a33c2b;
}
.conversation.immersive .steps {
  order: 2;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 8px;
  margin: 20px 0 22px;
}
.conversation.immersive .steps button {
  border: 0;
  border-bottom: 4px solid #ffffff75;
  padding: 9px 4px;
  color: #f7f1d6;
  font: 700 12px/1.2 monospace;
  text-shadow: 1px 1px #1d263c;
}
.conversation.immersive .steps button:has(.done) {
  border-color: #f6c94d;
}
.conversation.immersive .steps button[aria-current] {
  border: 3px solid #1d263c;
  border-bottom-width: 5px;
  color: #1d263c;
  background: #fff2d8;
  text-shadow: none;
}
.conversation.immersive .steps .done {
  color: #3e8142;
}
.conversation.immersive .journey-board {
  order: 1;
  flex: none;
  box-sizing: border-box;
  position: relative;
  isolation: isolate;
  min-height: min(590px, calc(100dvh - 105px));
  margin-top: 5px;
  overflow: clip;
  border: 8px double #1d263c;
  background-color: #1d263c2e;
  box-shadow: 8px 9px 0 #1d263ccc;
  transition:
    background-color 0.35s ease,
    background-position 0.52s steps(8, end);
}
.conversation.immersive .journey-road {
  position: absolute;
  z-index: 0;
  top: -120px;
  bottom: -120px;
  left: 50%;
  width: clamp(82px, 13vw, 130px);
  transform: translate(calc(-50% + var(--journey-arrival-x)), var(--journey-arrival-y));
  border-right: 4px solid #6c4a2e;
  border-left: 4px solid #6c4a2e;
  background-color: #c4a064;
  background-image: repeating-linear-gradient(
    0deg,
    #8c6239 0 3px,
    #d8b878 3px 22px,
    #a77b48 22px 26px,
    #e2c58b 26px 52px
  );
  background-position-y: var(--journey-road-offset);
  transition:
    background-position-y 0.52s steps(8, end),
    transform 0.7s cubic-bezier(0.2, 0.78, 0.2, 1);
}
.conversation.immersive .dialog {
  flex-direction: column;
  justify-content: flex-start;
  gap: clamp(30px, 4dvh, 42px);
  min-height: 0;
  padding: calc(var(--journey-dialog-padding) + var(--journey-step) * var(--journey-step-distance))
    16px 0;
  background: transparent;
  transition: padding-top 0.52s steps(8, end);
}
.conversation.immersive .guide {
  position: relative;
  display: block;
  z-index: 1;
  width: min(18vw, 32%);
  margin: 0;
  transform: translate(var(--journey-arrival-x), var(--journey-arrival-y));
  filter: drop-shadow(3px 4px 0 #1d263c88);
  transition: transform 0.52s steps(8, end);
}
.conversation.immersive.walking .guide {
  transform: translateY(calc(var(--journey-walk-direction) * var(--journey-step-distance)));
}
.conversation.immersive.journey-pending .guide {
  transform: translateY(calc(-1 * var(--journey-opening-offset-y)));
}
.conversation.immersive.opening-walk .guide {
  transform: none;
}
.conversation.immersive .bubble {
  z-index: 2;
  order: -1;
  position: relative;
  flex: none;
  width: min(540px, 92%);
  box-sizing: border-box;
  margin: 0 auto;
  border: 4px solid #1d263c;
  border-radius: 999px;
  padding: 14px clamp(22px, 4vw, 40px) 16px;
  text-align: center;
  background: #fff2d8;
  box-shadow: 5px 6px 0 #1d263c52;
  transition:
    transform 0.52s steps(8, end),
    opacity 0.2s ease;
}
.conversation.immersive .bubble:before {
  content: '';
  position: absolute;
  top: calc(100% - 2px);
  left: calc(50% - 17px);
  width: 34px;
  height: 22px;
  right: auto;
  border: 0;
  background: #1d263c;
  clip-path: polygon(
    0 0,
    100% 0,
    100% 40%,
    78% 40%,
    78% 70%,
    60% 70%,
    60% 100%,
    40% 100%,
    40% 70%,
    22% 70%,
    22% 40%,
    0 40%
  );
}
.conversation.immersive .bubble:after {
  content: '';
  position: absolute;
  top: calc(100% - 1px);
  left: calc(50% - 12px);
  width: 24px;
  height: 15px;
  background: #fff2d8;
  clip-path: polygon(
    0 0,
    100% 0,
    100% 35%,
    75% 35%,
    75% 65%,
    60% 65%,
    60% 100%,
    40% 100%,
    40% 65%,
    25% 65%,
    25% 35%,
    0 35%
  );
}
.conversation.immersive .stage-label {
  display: block;
  margin-bottom: 3px;
  color: #6c5637;
  font:
    700 12px/1.2 Galmuri11,
    monospace;
  letter-spacing: 0.04em;
}
.conversation.immersive .bubble h1 {
  font-size: clamp(20px, 2.2vw, 24px);
  line-height: 1.4;
}
.conversation.immersive .bubble > span:last-child {
  color: #334b5d;
  font-size: 16px;
  line-height: 1.5;
}
.conversation.immersive:not(.journey-started) .bubble,
.conversation.immersive.walking .bubble {
  opacity: 0;
}
.conversation.immersive form {
  position: relative;
  z-index: 1;
  width: min(780px, 100%);
  box-sizing: border-box;
  margin: 16px auto 0;
  padding: 0 clamp(14px, 5vw, 54px) 28px;
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
  font-size: 16px;
  line-height: 1.5;
  letter-spacing: 0.01em;
  transition: opacity 0.2s ease;
}
.conversation.immersive.walking form {
  opacity: 0;
  pointer-events: none;
}
.conversation.immersive form :deep(.question),
.conversation.immersive form :deep(.field),
.conversation.immersive .box {
  box-sizing: border-box;
  min-width: 0;
  margin: 12px 0;
  padding: 13px 16px 15px;
  border: 1px solid #bcac8c;
  border-radius: 14px;
  background: #fff4dcf5;
  box-shadow: 0 3px 0 #1d263c3b;
}
.conversation.immersive form .box :deep(.question),
.conversation.immersive form .box :deep(.field) {
  margin: 10px 0;
  padding: 0;
  border: 0;
  background: transparent;
  box-shadow: none;
}
.conversation.immersive .notice {
  border: 2px solid #8d7b61;
  border-radius: 10px;
  background: #fff2d8;
}
.conversation.immersive form :deep(.question legend),
.conversation.immersive form :deep(.field > b),
.conversation.immersive form > [data-step] > h2 {
  display: block;
  box-sizing: border-box;
  max-width: 100%;
  justify-self: start;
  margin: 0 0 10px;
  padding: 0;
  border: 0;
  background: transparent;
  color: #1d263c;
  font-size: 17px;
  font-weight: 700;
  line-height: 1.5;
  letter-spacing: 0;
  white-space: normal;
  overflow-wrap: anywhere;
}
.conversation.immersive form :deep(.question legend) {
  float: left;
  width: 100%;
}
.conversation.immersive form :deep(.question .chips),
.conversation.immersive form :deep(.question .dates) {
  clear: both;
}
.conversation.immersive form :deep(.required-mark) {
  color: #a34f0d;
  font-size: 0.85em;
  white-space: nowrap;
}
.conversation.immersive form :deep(.box h2),
.conversation.immersive form :deep(.box summary) {
  font-size: 18px;
  font-weight: 700;
  line-height: 1.5;
  letter-spacing: 0;
}
.conversation.immersive form :deep(.sub) {
  color: #37485c;
  font-size: 15px;
  line-height: 1.6;
}
.conversation.immersive form :deep(.field > .sub),
.conversation.immersive form > [data-step] > p.sub,
.conversation.immersive form :deep(p[role='alert']) {
  box-sizing: border-box;
  width: fit-content;
  max-width: 100%;
  padding: 6px 10px;
  background: #fff2d8;
  border: 2px solid #1d263c;
  overflow-wrap: anywhere;
}
.conversation.immersive form :deep(.field > .sub) {
  margin-top: 8px;
}
.conversation.immersive form :deep(p[role='alert']) {
  border-color: #a33c2b;
  color: #a33c2b;
  font-size: 15px;
  line-height: 1.5;
}
.conversation.immersive form :deep(.chip) {
  max-width: 100%;
}
.conversation.immersive :deep(.chip > span) {
  position: relative;
  box-sizing: border-box;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  padding: 9px 24px 9px 14px;
  border: 2px solid #b5a68b;
  border-radius: 11px;
  background: #fffaf0;
  box-shadow: 0 2px 0 #b5a68b70;
  color: #1d263c;
  font-size: 15px;
  line-height: 1.4;
  overflow-wrap: anywhere;
}
.conversation.immersive :deep(.chip:hover > span) {
  border-color: #68869e;
  background: #e8f2f5;
}
.conversation.immersive :deep(.chip input:checked + span) {
  border-color: #486d87;
  background: #b8e0f6;
  color: #1d263c;
  font-weight: 700;
  box-shadow: 0 2px 0 #486d8770;
}
.conversation.immersive :deep(.chip input:checked + span:before) {
  position: absolute;
  top: 5px;
  right: 5px;
  color: #254e68;
  font-size: 12px;
  font-weight: 700;
  content: '✓';
}
.conversation.immersive :deep(.purpose-question .chip > span) {
  min-height: 68px;
  padding: 7px 4px;
  line-height: 1.35;
}
.conversation.immersive :deep(.chip input:focus-visible + span) {
  outline: 3px solid #507d9a;
  outline-offset: 2px;
}
.conversation.immersive :is(input:not([type='radio'], [type='checkbox']), select, button) {
  border: 3px solid #1d263c;
  border-radius: 0;
  box-shadow: 3px 4px 0 #1d263c50;
}
.conversation.immersive
  form
  :deep(:is(input:not([type='radio'], [type='checkbox']), select, button)) {
  font-size: 16px;
  line-height: 1.5;
  letter-spacing: 0;
}
.conversation.immersive form :deep(input::placeholder) {
  color: #586678;
  opacity: 1;
}
.conversation.immersive form :deep(:is(input:not([type='radio'], [type='checkbox']), select)) {
  box-sizing: border-box;
  border: 2px solid #b5a68b;
  border-radius: 8px;
  box-shadow: none;
  background: #fffaf0;
}
.conversation.immersive form :deep(.picker-regions button) {
  border: 2px solid #b5a68b;
  border-radius: 11px;
  background: #fffaf0;
  box-shadow: 0 2px 0 #b5a68b70;
  color: #1d263c;
}
.conversation.immersive form :deep(.picker-regions button[aria-pressed='true']) {
  border-color: #486d87;
  background: #b8e0f6;
}
.conversation.immersive button {
  background: #fff2d8;
}
.conversation.immersive button[aria-current] {
  background: #bde5f4;
}
.conversation.immersive .actions {
  border-color: #1d263c;
}
.conversation.immersive .actions button {
  min-height: 46px;
}
.conversation.immersive .actions .primary {
  background: #e8b933;
  color: #1d263c;
}
.conversation.immersive.journey-step-0 [data-step='0'],
.conversation.immersive.journey-step-1 [data-step='1'],
.conversation.immersive.journey-step-2 [data-step='2'],
.conversation.immersive.journey-step-3 [data-step='3'],
.conversation.immersive.journey-step-4 [data-step='4'],
.conversation.immersive.journey-step-5 [data-step='5'] {
  animation: quest-step-enter 0.3s steps(4, end);
}
@keyframes quest-step-enter {
  from {
    opacity: 0.72;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
@media (prefers-reduced-motion: reduce) {
  .conversation.immersive [data-step],
  .conversation.immersive .journey-road,
  .conversation.immersive .dialog,
  .conversation.immersive .guide,
  .conversation.immersive .bubble,
  .conversation.immersive form {
    animation: none;
    transition: none;
  }
  .conversation.immersive.walking .guide {
    transform: none;
  }
}
@media (max-width: 700px) {
  .conversation.immersive {
    --journey-top-padding: 10px;
    padding: 10px 12px 28px;
  }
  .conversation.immersive .steps {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    margin: 14px 0;
  }
  .conversation.immersive .steps button {
    font-size: 11px;
    padding: 7px 3px;
  }
  .conversation.immersive .journey-board {
    min-height: min(620px, calc(100dvh - 80px));
  }
  .conversation.immersive .dialog {
    --journey-dialog-padding: clamp(16px, 3dvh, 22px);
    padding-inline: 10px;
  }
  .conversation.immersive .guide {
    width: clamp(112px, 20vh, 145px);
  }
  .conversation.immersive .bubble {
    width: 95%;
    padding: 12px 22px 14px;
  }
  .conversation.immersive form {
    padding: 0 10px 22px;
  }
  .conversation.immersive form :deep(.question legend),
  .conversation.immersive form :deep(.field > b),
  .conversation.immersive form > [data-step] > h2 {
    margin-bottom: 10px;
    font-size: 16px;
  }
  .conversation.immersive form :deep(.question),
  .conversation.immersive form :deep(.field),
  .conversation.immersive .box {
    padding: 11px 10px 13px;
  }
  .conversation.immersive form :deep(.box h2),
  .conversation.immersive form :deep(.box summary) {
    font-size: 16px;
  }
  .conversation.immersive :deep(.chip > span) {
    padding: 8px 22px 8px 12px;
  }
  .conversation.immersive :deep(.purpose-question .chip > span) {
    padding: 7px 4px;
  }
  .conversation.immersive .actions {
    gap: 8px;
    margin-top: 20px;
    padding-top: 16px;
  }
  .conversation.immersive .actions button {
    min-height: 44px;
    padding-inline: 12px;
  }
}
@media (max-width: 480px) {
  .conversation.immersive {
    padding-inline: 8px;
  }
  .conversation.immersive .top {
    min-height: 38px;
    font-size: 11px;
  }
  .conversation.immersive .home-button {
    padding: 7px 9px;
  }
  .survey-toolbar,
  .draft-actions {
    gap: 6px;
  }
  .conversation.immersive .draft-actions .draft-button {
    padding: 6px 8px;
    min-height: 36px;
    font-size: 12px;
  }
  .conversation.immersive .steps {
    gap: 4px;
    margin: 12px 0 16px;
  }
  .conversation.immersive .steps button {
    font-size: 10px;
    overflow-wrap: anywhere;
  }
  .conversation.immersive .bubble {
    width: 100%;
    padding-inline: 18px;
  }
  .conversation.immersive .bubble h1 {
    font-size: clamp(17px, 5vw, 21px);
  }
  .conversation.immersive .bubble > span:last-child {
    font-size: 13px;
    line-height: 1.45;
  }
  .conversation.immersive :deep([data-step='0'] .chips) {
    display: grid;
    grid-template-columns: 1fr;
  }
  .conversation.immersive :deep([data-step='0'] .chip) {
    width: 100%;
    min-width: 0;
  }
  .conversation.immersive :deep([data-step='0'] .chip span) {
    box-sizing: border-box;
    width: 100%;
  }
  .conversation.immersive .actions button {
    flex: 1 1 120px;
  }
  .conversation.immersive .actions .primary {
    margin-left: 0;
  }
}
@media (max-height: 520px) {
  .conversation.immersive {
    --journey-top-padding: 12px;
    padding: 12px 16px 22px;
  }
  .conversation.immersive .top {
    min-height: 34px;
  }
  .conversation.immersive .home-button {
    padding: 6px 10px;
  }
  .conversation.immersive .journey-board {
    min-height: min(460px, calc(100dvh - 70px));
  }
  .conversation.immersive .dialog {
    --journey-dialog-padding: 14px;
    padding-inline: 12px;
  }
  .conversation.immersive .guide {
    width: clamp(96px, 20vh, 132px);
  }
  .conversation.immersive .bubble {
    padding: 10px 18px 12px;
    border-width: 3px;
  }
  .conversation.immersive .bubble h1 {
    margin-bottom: 4px;
    font-size: clamp(16px, 3vw, 21px);
    line-height: 1.2;
  }
  .conversation.immersive .bubble > span:last-child {
    font-size: 13px;
    line-height: 1.35;
  }
  .conversation.immersive form {
    margin-top: 12px;
    padding-bottom: 16px;
  }
  .conversation.immersive .steps {
    margin-block: 10px 14px;
  }
}
</style>
