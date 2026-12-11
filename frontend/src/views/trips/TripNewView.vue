<script setup>
import { computed, nextTick, reactive, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import AttractionPicker from './AttractionPicker.vue'
import SurveyQuestion from './SurveyQuestion.vue'
import { needsLodging, nextStep } from './steps'
import { ANY, CARDS, LODGING_STATUS, NEEDS, PURPOSES, TRANSPORTS, many, one } from './survey'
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
const hasDestination = ref(false)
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
  hasDestination.value = Boolean(saved.destination)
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
  fill({})
  errors.value = {}
  notice.value = ''
}

async function load() {
  if (route.name !== 'trip-new') return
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
  if (form.people === '') found.people = '인원을 적어 주세요.'
  if (hasDestination.value && !form.destination) found.destination = '여행지를 골라 주세요.'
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
  page.value.querySelector('.error')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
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
  <section ref="page" class="trip-page">
    <h1>여행 조건 입력</h1>
    <p class="sub">정해진 항목만 채우고, 모르는 항목은 건너뛰어도 됩니다.</p>

    <p v-if="loading" role="status">여행 조건을 불러오는 중입니다.</p>
    <p v-else-if="loadError" role="alert">
      {{ loadError }} <button type="button" @click="load">다시 시도</button>
    </p>
    <form v-else novalidate @submit.prevent="save">
      <p v-if="notice" class="notice" role="status">
        {{ notice }} <button type="button" @click="startOver">새로 쓰기</button>
      </p>

      <div class="basic">
        <div>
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

          <SurveyQuestion v-model="form.purpose" :question="PURPOSE" :error="errorOf('purpose')" />
          <SurveyQuestion
            :question="extraPurpose"
            :model-value="preferences.extra_purposes"
            :error="preferenceErrorOf('extra_purposes')"
            @update:model-value="setPreference('extra_purposes', $event)"
          />

          <fieldset class="question">
            <legend>언제 출발하고 돌아오나요? (필수)</legend>
            <div class="dates">
              <input v-model="form.start_date" type="date" aria-label="시작일" />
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

        <div>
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
      </div>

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

      <p v-if="errorOf('save')" class="error" role="alert">{{ errorOf('save') }}</p>
      <div class="actions">
        <button v-if="!tripId" type="button" @click="saveDraftNow">임시 저장</button>
        <button class="primary" :disabled="saving">{{ submitText }}</button>
      </div>
    </form>
  </section>
</template>
