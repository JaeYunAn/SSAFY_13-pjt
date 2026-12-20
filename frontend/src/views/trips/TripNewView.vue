<script setup>
import { computed, nextTick, reactive, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import BerryCat from '@/components/home/BerryCat.vue'
import AttractionPicker from './AttractionPicker.vue'
import SurveyQuestion from './SurveyQuestion.vue'
import { needsLodging, nextStep } from './steps'
import { ANY, CARDS, LODGING_STATUS, NEEDS, PURPOSES, TRANSPORTS, many, one } from './survey'
import { required, stageErrors, unlockedStage } from './surveyProgress.js'
import './trips.css'

// 로그아웃하면 stores/auth.js에서 이 이름으로 저장한 내용을 지운다.
const DRAFT_KEY = 'tripDraft'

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
const preferences = ref({})
const anchor = reactive({ name: '', address: '' })

const loading = ref(false)
const loadError = ref('')
const saving = ref(false)
const errors = ref({})
const notice = ref('')
const profile = ref(null)
const destinations = ref([])
const destinationError = ref(false)
const openCards = reactive({})
const page = ref(null)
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

async function moveTo(index) {
  if (saving.value || index > unlocked.value) return
  step.value = index
  errors.value = {}
  await nextTick()
  heading.value?.focus({ preventScroll: true })
  page.value.scrollIntoView({ block: 'start' })
}

function advance() {
  if (saving.value) return
  if (step.value === last) return save()
  const found = stageErrors(step.value, findMissing(), hasDestination.value)
  if (Object.keys(found).length) return showErrors(found)
  reached.value = Math.max(reached.value, step.value + 1)
  saveDraft()
  return moveTo(step.value + 1)
}

const DECIDED = one('decided', '', '여행지를 정했나요?', [
  { value: false, label: '아직 못 정했어요' },
  { value: true, label: '정했어요' },
])
const PURPOSE = one('purpose', '', '가장 원하는 여행 목적은 무엇인가요? (필수)', [...PURPOSES, ANY])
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
// 고른 관광지가 있는 도시
const wantedCities = computed(
  () => new Map(wanted.value.map((place) => [place.destination, place.destination_name])),
)
// 여행지를 고르지 않았어도 관광지가 한 도시에 있으면 그곳으로 정해진다.
const guessedCity = computed(() =>
  !destination.value && wantedCities.value.size === 1 ? [...wantedCities.value.values()][0] : '',
)
const cityIsDecided = computed(() => Boolean(destination.value || guessedCity.value))
const isLodged = computed(() => preferences.value.lodging_status === '정했어요')
const submitText = computed(() => {
  if (saving.value) return '저장하는 중'
  if (!cityIsDecided.value) return '여행지 추천받기'
  const toLodging = needsLodging(form.start_date, form.end_date, preferences.value)
  return toLodging ? '숙소 추천받기' : '일정 작성하기'
})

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

const errorOf = (key) => [errors.value[key] ?? []].flat().join(' ')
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

function fill(saved) {
  Object.assign(form, emptyForm())
  for (const key of Object.keys(form)) if (key in saved) form[key] = saved[key]
  hasDestination.value = saved.decided ?? (saved.destination ? true : saved.purpose ? false : null)
  const { lodging_anchor, ...rest } = saved.preferences ?? {}
  preferences.value = rest
  Object.assign(anchor, { name: '', address: '' }, lodging_anchor)
  wanted.value = saved.wanted ?? []
}

async function loadTrip() {
  const { data } = await client.get(`/trips/${tripId.value}/`)
  const places = await Promise.all(
    data.wanted_attractions.map((id) => client.get(`/attractions/${id}/`)),
  )
  fill({
    ...data,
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
    const draft = JSON.parse(localStorage.getItem(DRAFT_KEY))
    fill(draft ?? {})
    reached.value = Number.isInteger(draft?.reached)
      ? Math.max(0, Math.min(last, draft.reached))
      : 0
    step.value = unlocked.value
    if (draft) notice.value = '임시 저장한 내용을 불러왔습니다.'
  } catch {
    localStorage.removeItem(DRAFT_KEY)
    fill({})
  }
}

function makeDraft() {
  return JSON.stringify({
    ...form,
    destination: destination.value,
    decided: hasDestination.value,
    reached: reached.value,
    wanted: wanted.value,
    preferences: { ...preferences.value, lodging_anchor: anchor },
  })
}
const emptyDraft = makeDraft()

function saveDraft() {
  if (tripId.value || loading.value || saving.value || !auth.isLoggedIn) return
  const draft = makeDraft()
  if (draft === emptyDraft) localStorage.removeItem(DRAFT_KEY)
  else localStorage.setItem(DRAFT_KEY, draft)
}

function saveDraftNow() {
  saveDraft()
  notice.value = '이 브라우저에 임시 저장했습니다.'
}

function startOver() {
  reached.value = 0
  step.value = 0
  fill({})
  errors.value = {}
  notice.value = ''
}

async function load() {
  if (route.name !== 'trip-new') return
  reached.value = 0
  step.value = 0
  errors.value = {}
  notice.value = ''
  loadError.value = ''
  if (!tripId.value) {
    loadDraft()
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
loadProfile()
watch(tripId, load, { immediate: true })
watch([form, hasDestination, wanted, preferences, anchor], saveDraft, { deep: true })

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
  return {
    ...form,
    destination: destination.value,
    budget: form.budget === '' ? null : form.budget,
    wanted_attractions: wanted.value.map((place) => place.id),
    preferences: answers,
  }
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
    localStorage.removeItem(DRAFT_KEY)
    await router.push(nextStep(data))
  } catch (error) {
    const found = error.response?.status === 400 ? error.response.data : null
    await showErrors(found ?? { save: '저장하지 못했습니다. 다시 시도해 주세요.' })
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section ref="page" class="trip-page conversation">
    <div class="top">
      <strong>✦　여행 조건 입력</strong><span>STEP 0{{ step + 1 }} / 0{{ stages.length }}</span>
    </div>
    <nav aria-label="여행 설문 단계" class="steps">
      <button
        v-for="([name], index) in stages"
        :key="name"
        type="button"
        :aria-current="step === index ? 'step' : undefined"
        :disabled="saving || loading || !!loadError || index > unlocked"
        @click="moveTo(index)"
      >
        <span v-if="index < unlocked" class="done" aria-label="완료">✓ </span>{{ name }}
      </button>
    </nav>
    <header class="dialog">
      <BerryCat :key="step" curious class="guide" />
      <div class="bubble" aria-live="polite">
        <h1 ref="heading" tabindex="-1">{{ stages[step][1] }}</h1>
        <span>{{ stages[step][2] }}</span>
      </div>
    </header>

    <p v-if="loading" role="status">여행 조건을 불러오는 중입니다.</p>
    <p v-else-if="loadError" role="alert">
      {{ loadError }} <button type="button" @click="load">다시 시도</button>
    </p>
    <form v-else novalidate @submit.prevent="advance">
      <p v-if="notice" class="notice" role="status">
        {{ notice }} <button type="button" @click="startOver">새로 쓰기</button>
      </p>

      <div data-step="0" v-show="step === 0">
        <SurveyQuestion v-model="hasDestination" :question="DECIDED" />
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
      </div>
      <div data-step="1" v-show="step === 1">
        <SurveyQuestion v-model="form.purpose" :question="PURPOSE" :error="errorOf('purpose')" />
        <SurveyQuestion
          :question="extraPurpose"
          :model-value="preferences.extra_purposes"
          :error="preferenceErrorOf('extra_purposes')"
          @update:model-value="setPreference('extra_purposes', $event)"
        />
      </div>
      <div data-step="2" v-show="step === 2">
        <fieldset class="question">
          <legend>언제 출발하고 돌아오나요? (필수)</legend>
          <div class="dates">
            <input v-model="form.start_date" type="date" aria-label="시작일" />
            <input v-model="form.end_date" type="date" aria-label="종료일" :min="form.start_date" />
          </div>
          <p v-if="errorOf('start_date')" class="error" role="alert">
            {{ errorOf('start_date') }}
          </p>
          <p v-if="errorOf('end_date')" class="error" role="alert">{{ errorOf('end_date') }}</p>
        </fieldset>

        <label class="field">
          <b>몇 명이 여행하나요? (필수)</b>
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
        <p v-if="form.transport === '렌터카' && profile && !profile.has_license" class="sub">
          프로필에 운전면허가 없어서 교통 점수가 0점이 됩니다.
        </p>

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
          <AttractionPicker v-model="wanted" :destination="destination" />
          <p v-if="guessedCity" class="sub">
            고른 관광지가 모두 {{ guessedCity }}에 있어서 여행지를 {{ guessedCity }}(으)로 정합니다.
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
              숙소를 적으면 일정의 거점으로 씁니다. 나만 볼 수 있고, 비워 두어도 됩니다.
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
      <div class="actions">
        <button v-if="step" type="button" :disabled="saving" @click="moveTo(step - 1)">
          ← 이전
        </button>
        <button v-if="!tripId" type="button" @click="saveDraftNow">임시 저장</button>
        <button
          v-if="step >= required.length && step < last"
          class="skip-step"
          type="button"
          :disabled="saving"
          @click="advance"
        >
          건너뛰기
        </button>
        <button class="primary" :disabled="saving">
          {{ step === last ? submitText : '다음 →' }}
        </button>
      </div>
    </form>
  </section>
</template>
<style scoped>
:global(body:has(.conversation)) {
  background: #f7f7ef;
}
.conversation {
  --trip-blue: #244c3d;
  --trip-line: #c3d4c9;
  max-width: 880px;
  margin: 16px auto 80px;
  color: #203f35;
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
</style>
