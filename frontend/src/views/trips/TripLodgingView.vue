<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { loadRecommendations } from './loadRecommendations.js'
import { recommendationMessage } from './recommendationMessage.js'
import ScoreCoverage from './ScoreCoverage.vue'
import BerryCat from '@/components/home/BerryCat.vue'
import { stayEstimate } from './stayEstimate.js'
import LodgingMedia from './LodgingMedia.vue'
import { nextStep } from './steps'
import { cityLabel, nightsOf, staysOf } from './stays'
import { newKey, withStop, withoutStop } from './surveyStops.js'
import { useRowDrag } from './rowDrag.js'
import { ANY, CARDS, describeAnswers, optionsOf } from './survey'
import './trips.css'

const TOP_COUNT = 5
const SCORES = [
  { key: 'location', name: '위치', max: 45 },
  { key: 'kind', name: '종류·등급', max: 20 },
  { key: 'facilities', name: '시설', max: 20 },
  { key: 'price', name: '가격', max: 15 },
]
const PLACES = [
  { key: 'city_center', name: '도심' },
  { key: 'attractions_nearby', name: '관광지(평균)' },
  { key: 'transit_nearby', name: '역·정류장' },
  { key: 'restaurants_nearby', name: '식당' },
  { key: 'shops_nearby', name: '편의점·마트' },
  { key: 'medical_access', name: '병원·약국' },
]
const QUESTIONS = CARDS.flatMap((card) => card.questions)
const FACILITIES = optionsOf(QUESTIONS.find(({ key }) => key === 'lodging_facilities'))
// 이 화면에 답을 보여 줄 문항. 병원 거리는 숙소 위치 점수에 쓴다.
const LODGING_KEYS = [
  'lodging_area_safety',
  'medical_access',
  ...CARDS.filter((card) => card.lodging).flatMap((card) => card.questions.map(({ key }) => key)),
  'hard_requirements',
]

const route = useRoute()
const router = useRouter()
const trip = ref(null)
const lodgings = ref([])
const profile = ref(null)
const loading = ref(false)
const error = ref('')
const saving = ref(null)
const saveError = ref('')
// 숙소 구간. 구간이 없으면 여행 전체가 한 구간이다.
const activeIndex = ref(0)
const editing = ref(false)
const draft = ref([])
const cities = ref([])
const planError = ref('')
const planSaving = ref(false)
const draftList = ref(null)

const stays = computed(() => staysOf(trip.value))
const activeStay = computed(() => stays.value[activeIndex.value] ?? stays.value[0])
const nights = computed(() => nightsOf(trip.value))
const draftNights = computed(() => draft.value.reduce((sum, row) => sum + (row.nights || 0), 0))
const cityOptions = computed(() => [
  { id: trip.value.destination, label: `${trip.value.destination_name} (대표 여행지)` },
  ...cities.value.map((city) => ({
    id: city.id,
    label: `${cityLabel(city, trip.value.country_code)} · ${city.distance_km}km · 관광지 ${city.sights}곳`,
  })),
])

const cityName = (id) =>
  id === trip.value.destination
    ? trip.value.destination_name
    : (cities.value.find((city) => city.id === id)?.name ?? '고른 도시')
// 구간 줄의 손잡이를 끌어 순서를 바꾼다(rowDrag.js, 설문과 같음).
const { dragKey, moveNotice, dragStart, dragKeys } = useRowDrag(draft, draftList, (row) =>
  cityName(row.destination),
)

const editRoute = computed(() => ({ name: 'trip-new', query: { trip: route.params.id } }))
const answers = computed(() => trip.value.preferences)

// 회원이 답하지 않은 항목은 자료가 있어도 점수에 넣지 않는다.
const skipped = computed(() => ({
  kind: !answers.value.lodging_types?.length && (answers.value.lodging_grade ?? ANY) === ANY,
  facilities: !answers.value.lodging_facilities?.length,
  price: (answers.value.nightly_lodging_budget ?? null) === null,
}))
const missingConditions = computed(() =>
  SCORES.filter(({ key }) =>
    key === 'location' ? !PLACES.some((place) => answers.value[place.key]) : skipped.value[key],
  ).map(({ name }) => name),
)

function scoreText(lodging, { key, max }) {
  const score = lodging.score_detail?.[key]
  if (Number.isFinite(score)) return `${score} / ${max}점`
  return skipped.value[key] ? '고르지 않음' : '확인 필요'
}

function distanceText(lodging, key) {
  const meters = lodging.distances[key]
  if (meters === null) return '3km 안에서 찾지 못함'
  return meters < 1000 ? `${meters}m` : `${(meters / 1000).toFixed(1)}km`
}

function facilityText(lodging, value) {
  const names = FACILITIES.filter((item) => lodging.facilities[item.value] === value)
  return names.map(({ label }) => label).join(', ')
}

function estimate(lodging) {
  return stayEstimate(activeStay.value.check_in, activeStay.value.check_out, lodging.total_price)
}
function priceText(lodging) {
  if (lodging.total_price === null) return '확인 필요'
  return `${lodging.total_price.toLocaleString()}원 (${trip.value.people}명, 객실 ${lodging.rooms}개)`
}

// 답을 점수에 넣은 것과 자료가 없어 확인이 필요한 것으로 나눈다.
const conditions = computed(() => {
  const isKnown = (key) => {
    if (key === 'lodging_types') return true
    if (key === 'lodging_grade') return lodgings.value.some(({ grade }) => grade !== null)
    if (key === 'nightly_lodging_budget') return lodgings.value.some(({ price }) => price !== null)
    return lodgings.value.some(({ distances }) => key in distances)
  }
  const checked = {}
  const unchecked = {}
  for (const key of LODGING_KEYS) {
    const answer = answers.value[key]
    if (answer === undefined) continue
    if (key === 'lodging_facilities') {
      const isKnownFacility = (code) => lodgings.value.some(({ facilities }) => code in facilities)
      checked[key] = answer.filter(isKnownFacility)
      unchecked[key] = answer.filter((code) => !isKnownFacility(code))
    } else if (isKnown(key)) checked[key] = answer
    else unchecked[key] = answer
  }
  const usesDefault = !PLACES.some(({ key }) => answers.value[key] && isKnown(key))
  return {
    checked: [...(usesDefault ? ['관광지와 가까운 곳'] : []), ...describeAnswers(checked)],
    unchecked: describeAnswers(unchecked),
  }
})

const sources = computed(() => new Set(lodgings.value.map(({ source }) => source)))
// 정류장, 식당, 상점, 병원까지의 거리는 OpenStreetMap 자료다.
const usesOpenStreetMap = computed(
  () =>
    sources.value.has('OpenStreetMap') ||
    lodgings.value.some(({ distances }) => 'transit_nearby' in distances),
)

async function load() {
  const url = `/trips/${route.params.id}/`
  error.value = ''
  saveError.value = ''
  editing.value = false
  loading.value = true
  const painted = new Promise((resolve) => {
    requestAnimationFrame(() => {
      window.scrollTo({ top: 0, behavior: 'instant' })
      requestAnimationFrame(() => resolve(performance.now()))
    })
  })
  try {
    trip.value = (await client.get(url)).data
    // 여행지가 없거나 숙소가 필요 없는 여행이면 알맞은 화면으로 보낸다.
    const next = nextStep(trip.value)
    if (next.name !== route.name) {
      await router.replace(next)
      return
    }
    // 숙소를 아직 고르지 않은 첫 구간부터 보여 준다.
    activeIndex.value = Math.max(
      0,
      stays.value.findIndex((stay) => !stay.lodging),
    )
    await loadLodgings(painted)
  } catch (failure) {
    error.value =
      { 403: '내 여행이 아닙니다.', 404: '여행을 찾을 수 없습니다.' }[failure.response?.status] ??
      '숙소를 추천하지 못했습니다.'
  } finally {
    if (url === `/trips/${route.params.id}/`) loading.value = false
  }
}

async function loadProfile() {
  try {
    profile.value = (await client.get('/accounts/me/')).data
  } catch {
    profile.value = null
  }
}

// 지금 고른 구간의 숙소 추천. 없으면 새로 만든다.
async function loadLodgings(painted = performance.now()) {
  const stay = activeStay.value
  const url = `/trips/${trip.value.id}/lodging-recommendations/`
  const config = stay.id ? { params: { stay: stay.id } } : {}
  lodgings.value = []
  const data = await loadRecommendations(client, url, 2800, undefined, {
    showIntro: true,
    painted,
    config,
  })
  if (
    url === `/trips/${route.params.id}/lodging-recommendations/` &&
    activeStay.value.id === stay.id
  )
    lodgings.value = data
}

async function selectStay(index) {
  activeIndex.value = index
  error.value = ''
  saveError.value = ''
  loading.value = true
  try {
    await loadLodgings()
  } catch {
    error.value = '숙소를 추천하지 못했습니다.'
  } finally {
    loading.value = false
  }
}

async function openEditor() {
  planError.value = ''
  const half = Math.ceil(nights.value / 2)
  const rows =
    stays.value.length > 1
      ? stays.value.map((stay) => ({ destination: stay.destination, nights: stay.nights }))
      : [
          { destination: trip.value.destination, nights: half },
          { destination: trip.value.destination, nights: nights.value - half },
        ]
  draft.value = rows.map((row) => ({ ...row, key: newKey() }))
  editing.value = true
  if (!cities.value.length) {
    try {
      // 박 수를 보내면 다른 나라 도시(유럽, 홍콩·마카오)는 여행 길이에 맞는 거리 안만 온다.
      const { data } = await client.get(`/destinations/${trip.value.destination}/`, {
        params: { nights: nights.value },
      })
      cities.value = data.country_cities ?? []
    } catch {
      planError.value =
        '다른 도시 목록을 불러오지 못했습니다. 같은 도시에서 숙소만 옮길 수 있습니다.'
    }
  }
}

// 구간을 더한다. 박 수가 맞으면 가장 오래 묵는 구간에서 1박을 떼어 준다(설문과 같음). 도시는 대표 여행지로 시작한다.
function addRow() {
  const rows = withStop(draft.value, nights.value)
  rows.at(-1).destination = trip.value.destination
  draft.value = rows
}

// 구간을 저장한다. 빈 목록이면 한 숙소에만 묵는다. 같은 자리의 같은 도시는 고른 숙소를 그대로 둔다.
async function savePlan(entries) {
  planSaving.value = true
  planError.value = ''
  const plan =
    entries ?? draft.value.map((row) => ({ destination: row.destination, nights: row.nights }))
  try {
    await client.put(`/trips/${trip.value.id}/stays/`, { stays: plan })
    await load()
  } catch (failure) {
    planError.value = failure.response?.data?.stays?.[0] ?? '숙소 구간을 저장하지 못했습니다.'
  } finally {
    planSaving.value = false
  }
}

// 고른 숙소를 저장한다. null이면 숙소 없이 넘어간다. 숙소를 고를 구간이 남았으면 그 구간으로,
// 아니면 일정 작성으로 간다.
async function choose(lodging) {
  const stay = activeStay.value
  saving.value = lodging ?? 'none'
  saveError.value = ''
  try {
    if (stay.id) {
      if (stay.lodging !== lodging) {
        const url = `/trips/${trip.value.id}/stays/${stay.id}/`
        const { data } = await client.patch(url, { lodging })
        trip.value.stays = trip.value.stays.map((row) => (row.id === data.id ? data : row))
      }
      const next = stays.value.findIndex((row, index) => index > activeIndex.value && !row.lodging)
      if (next !== -1) {
        saving.value = null
        await selectStay(next)
        return
      }
    } else if (trip.value.lodging !== lodging) {
      await client.patch(`/trips/${trip.value.id}/`, { lodging })
    }
    // 숙소를 모두 골랐으면 일정 화면에서 AI가 바로 일정을 짠다.
    await router.push({
      name: 'trip-schedule',
      params: { id: trip.value.id },
      query: { auto: '1' },
    })
  } catch (failure) {
    saveError.value =
      failure.response?.data?.lodging?.[0] ?? '숙소를 저장하지 못했습니다. 다시 시도해 주세요.'
  } finally {
    saving.value = null
  }
}

loadProfile()
watch(
  () => route.params.id,
  () => route.name === 'trip-lodging' && load(),
  { immediate: true },
)
</script>

<template>
  <section class="trip-page discovery">
    <header class="intro">
      <div>
        <span class="eyebrow">✦　YOUR NEXT STAY</span>
        <h1>
          <template v-if="trip && activeStay?.destination_name"
            >{{ activeStay.destination_name }}에서 </template
          >머물 숙소 <em v-if="!loading && !error && lodgings.length">Top {{ lodgings.length }}</em>
        </h1>
        <div v-if="!loading && !error && trip" class="summary">
          <span
            >{{ activeStay.check_in.replaceAll('-', '.') }} –
            {{ activeStay.check_out.replaceAll('-', '.') }}</span
          >
          <span>{{ trip.people }}명</span>
          <RouterLink :to="editRoute">조건 수정</RouterLink>
        </div>
      </div>
      <aside v-if="!loading && !error">
        <p>선택한 숙소를 일정의 거점으로 써요.<br />예약은 별도로 진행해 주세요.</p>
        <BerryCat curious class="berry" />
      </aside>
    </header>
    <section v-if="trip && nights >= 2 && !error" class="box stays">
      <h2>숙소 구간</h2>
      <template v-if="!editing">
        <p v-if="stays.length < 2" class="sub">
          {{ stays[0].destination_name }}에서 {{ stays[0].nights }}박 동안 한 숙소에 묵습니다.
          중간에 숙소를 옮기거나 다른 도시에 묵으려면 숙소 옮기기를 눌러 주세요.
        </p>
        <div v-else class="stay-tabs">
          <button
            v-for="(stay, index) in stays"
            :key="stay.id"
            type="button"
            :class="{ primary: index === activeIndex }"
            :aria-pressed="index === activeIndex"
            :disabled="loading || saving !== null"
            @click="selectStay(index)"
          >
            {{ index + 1 }}. {{ stay.destination_name }} {{ stay.nights }}박 ({{
              stay.check_in.slice(5)
            }}~{{ stay.check_out.slice(5) }}) · {{ stay.lodging_name ?? '숙소 미선택' }}
          </button>
        </div>
        <div class="actions left">
          <button type="button" :disabled="loading" @click="openEditor">
            {{ stays.length < 2 ? '숙소 옮기기' : '구간 바꾸기' }}
          </button>
        </div>
      </template>
      <form v-else @submit.prevent="savePlan()">
        <p class="sub">
          여행 기간 {{ nights }}박을 나눠 주세요. 같은 도시에서 숙소만 바꿀 수도 있습니다. 같은
          나라의 도시를 고를 수 있고, 유럽 나라끼리와 홍콩·마카오는 다른 나라 도시도 고를 수
          있습니다(여행이 길수록 먼 도시까지). 대표 여행지({{ trip.destination_name }})는 한 구간에
          넣어야 합니다. 숙소를 옮기는 날은 아침에 숙소를 옮기고 그 도시를 다닙니다. 왼쪽 손잡이를
          끌어 순서를 바꿀 수 있습니다.
        </p>
        <ol ref="draftList" class="stop-list">
          <li
            v-for="(row, index) in draft"
            :key="row.key"
            :data-stop="row.key"
            :class="{ dragging: dragKey === row.key }"
          >
            <button
              type="button"
              class="handle"
              title="끌어서 순서 바꾸기"
              :aria-label="`${index + 1}번째 구간 순서 바꾸기(위·아래 화살표 키)`"
              @pointerdown="dragStart($event, row)"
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
            <select v-model.number="row.destination" :aria-label="`${index + 1}번째 구간 도시`">
              <option v-for="city in cityOptions" :key="city.id" :value="city.id">
                {{ city.label }}
              </option>
            </select>
            <span class="nights">
              <input
                v-model.number="row.nights"
                type="number"
                min="1"
                :max="nights"
                :aria-label="`${index + 1}번째 구간 박 수`"
              />
              박
            </span>
            <!-- 구간은 두 개 이상이어야 한다. 한 숙소로 돌아가려면 "한 숙소에만 묵기"를 누른다. -->
            <button
              type="button"
              class="remove"
              :title="draft.length <= 2 ? '구간은 두 개 이상이어야 합니다' : '빼기'"
              :aria-label="`${index + 1}번째 구간 빼기`"
              :disabled="draft.length <= 2"
              @click="draft = withoutStop(draft, index)"
            >
              <span aria-hidden="true">×</span>
            </button>
          </li>
        </ol>
        <p class="sr-only" aria-live="polite">{{ moveNotice }}</p>
        <p :class="draftNights === nights ? 'sub' : 'error'">
          합계 {{ draftNights }}박 / {{ nights }}박
        </p>
        <p v-if="planError" class="error" role="alert">{{ planError }}</p>
        <div class="actions left">
          <button type="button" :disabled="draft.length >= nights" @click="addRow">
            구간 더하기
          </button>
          <button type="submit" class="primary" :disabled="planSaving || draftNights !== nights">
            {{ planSaving ? '저장하는 중' : '구간 저장' }}
          </button>
          <button
            v-if="stays.length > 1"
            type="button"
            :disabled="planSaving"
            @click="savePlan([])"
          >
            한 숙소에만 묵기
          </button>
          <button type="button" :disabled="planSaving" @click="editing = false">취소</button>
        </div>
      </form>
    </section>

    <div v-if="loading" class="waiting" role="status">
      <div class="night" aria-hidden="true">
        <svg viewBox="0 0 380 138" shape-rendering="crispEdges">
          <path
            fill="#ffdf91"
            d="M67 23h14v4h-8v6h-5v13h5v5h14v-5h6v8h-6v5H67v-4h-6v-5h-4V32h5v-5h5z"
          />
          <path
            stroke="#ffefbf"
            stroke-width="2"
            d="M35 69h10m-5-5v10m65-39h8m-4-4v8m201 18h10m-5-5v10m21-38h6m-3-3v6"
          />
          <path
            fill="#456a77"
            d="M0 84h28v-9h24v10h20v7h26v11h133v-6h35v-9h23V78h19v9h30V76h22V62h20v76H0z"
          />
          <path fill="#214348" d="M0 101h33v-9h22v12h32v8h91v-5h60v-7h45v-6h39v-6h58v50H0z" />
          <path fill="#658879" d="M0 125h380v13H0z" />
        </svg>
        <BerryCat sleepy class="sleeping" />
        <span>Zzz</span>
      </div>
      <p>{{ recommendationMessage(profile?.nickname, 'lodging') }}</p>
    </div>
    <p v-else-if="error" role="alert">
      {{ error }} <button type="button" @click="load">다시 시도</button>
    </p>
    <template v-else>
      <section v-if="lodgings.length" class="coverage-notice" aria-label="추천 조건 안내">
        <div>
          <strong>추천 점수와 반영 항목을 함께 확인해 보세요.</strong>
          <p>반영 항목은 위치, 종류·등급, 시설, 가격 중 실제 점수를 계산한 항목의 수예요.</p>
          <p>위치 조건을 반영할 수 없으면 가까운 관광지까지의 거리도 참고해요.</p>
          <p v-if="missingConditions.length" class="coverage-tip">
            베리의 팁 · {{ missingConditions.join(', ') }} 조건을 더 알려 주면 원하는 숙소를 찾는 데
            도움이 돼요!
          </p>
        </div>
        <RouterLink v-if="missingConditions.length" :to="editRoute">조건 더 입력하기 →</RouterLink>
      </section>
      <p v-if="!lodgings.length" class="notice" role="status">
        이 여행지의 숙소 자료가 아직 없습니다. 숙소 없이 일정을 만들 수 있습니다.
      </p>
      <p v-else-if="lodgings.length < TOP_COUNT" class="notice" role="status">
        이 여행지에서 찾은 숙소가 {{ lodgings.length }}곳입니다.
      </p>
      <p v-if="saveError" class="error" role="alert">{{ saveError }}</p>

      <ol class="results">
        <li
          v-for="lodging in lodgings"
          :key="lodging.lodging"
          class="result"
          :class="{ first: lodging.rank === 1, chosen: lodging.lodging === activeStay.lodging }"
        >
          <span class="rank" :aria-label="lodging.rank + '위'">{{ lodging.rank }}위</span>
          <LodgingMedia
            class="result-photo"
            :lodging="lodging"
            :city-name="activeStay.destination_name"
          />
          <div class="result-body">
            <h2>
              {{ lodging.name }}
              <span class="sub">
                {{ lodging.kind }}<template v-if="lodging.grade"> · {{ lodging.grade }}성</template>
                <template v-if="lodging.lodging === activeStay.lodging"> · 고른 숙소</template>
              </span>
            </h2>
            <p class="reason" v-if="lodging.ai_reason">{{ lodging.ai_reason }}</p>
            <div class="facts">
              <div>
                <span>{{ estimate(lodging).nights }}박 예상 총액</span>
                <b>{{
                  estimate(lodging).total === null
                    ? '확인 필요'
                    : estimate(lodging).total.toLocaleString('ko-KR') + '원'
                }}</b>
              </div>
              <div v-if="'attractions_nearby' in lodging.distances">
                <span>관광지 평균 직선거리</span
                ><b>{{ distanceText(lodging, 'attractions_nearby') }}</b>
              </div>
            </div>
            <p class="sub">1박 참고 요금 {{ priceText(lodging) }}</p>
            <ul class="facilities" v-if="facilityText(lodging, true)">
              <li
                v-for="feature in FACILITIES.filter(
                  (item) => lodging.facilities[item.value] === true,
                )"
                :key="feature.value"
              >
                {{ feature.label }}
              </li>
            </ul>
            <details>
              <summary>점수와 정보 자세히 보기</summary>
              <dl class="scores">
                <template v-for="item in SCORES" :key="item.key">
                  <dt>{{ item.name }} 점수</dt>
                  <dd>{{ scoreText(lodging, item) }}</dd>
                </template>
                <dt>주소</dt>
                <dd>{{ lodging.address || '확인 필요' }}</dd>
                <dt>있는 시설</dt>
                <dd>{{ facilityText(lodging, true) || '확인 필요' }}</dd>
                <template v-if="facilityText(lodging, false)">
                  <dt>없는 시설</dt>
                  <dd>{{ facilityText(lodging, false) }}</dd>
                </template>
              </dl>
              <b>직선거리</b>
              <dl class="scores">
                <template v-for="place in PLACES" :key="place.key">
                  <template v-if="place.key in lodging.distances">
                    <dt>{{ place.name }}</dt>
                    <dd>{{ distanceText(lodging, place.key) }}</dd>
                  </template>
                </template>
              </dl>
            </details>
          </div>
          <div class="result-score">
            <span>추천 점수</span>
            <p>
              <b>{{ lodging.score }}점</b> / 100점
            </p>
            <div class="bar"><div :style="{ width: lodging.score + '%' }"></div></div>
            <ScoreCoverage :detail="lodging.score_detail" :items="SCORES" />
            <button
              type="button"
              class="primary"
              :disabled="saving !== null"
              @click="choose(lodging.lodging)"
            >
              {{
                saving === lodging.lodging
                  ? '저장하는 중'
                  : lodging.lodging === activeStay.lodging
                    ? stays.some((row, index) => index > activeIndex && !row.lodging)
                      ? '다음 구간 →'
                      : '일정 작성 →'
                    : '숙소 선택 →'
              }}
            </button>
          </div>
        </li>
      </ol>

      <div class="actions left">
        <button type="button" :disabled="saving !== null" @click="choose(null)">
          {{ stays.length > 1 ? '이 구간은 숙소 없이 다니기' : '숙소 없이 일정 만들기' }}
        </button>
        <RouterLink v-if="stays.length > 1" :to="{ name: 'trip-schedule', params: { id: trip.id } }"
          >일정 작성으로</RouterLink
        >
        <button type="button" @click="router.push(editRoute)">조건 다시 입력</button>
      </div>

      <template v-if="lodgings.length">
        <section class="box conditions">
          <div>
            <h2>점수에 넣은 조건</h2>
            <p class="sub">거리는 걷는 길이 아니라 직선거리로 계산했습니다.</p>
            <ul>
              <li v-for="text in conditions.checked" :key="text">{{ text }}</li>
            </ul>
          </div>
          <div v-if="conditions.unchecked.length">
            <h2>확인이 필요한 조건</h2>
            <p class="sub">아직 자료가 없어 점수에 넣지 못했습니다.</p>
            <ul>
              <li v-for="text in conditions.unchecked" :key="text">{{ text }}</li>
            </ul>
          </div>
        </section>
        <p class="sub">
          점수는 자료가 있는 항목만 100점 만점으로 바꾼 값입니다. 예상 총액은 일행 전체의 1박 참고
          요금에 숙박일을 곱한 값입니다. 참고 요금은 가장 싼 객실의 비수기 주중 요금이라 실제와 다를
          수 있습니다. 예약하기 전에 숙소에 확인해 주세요.
        </p>
        <p class="sub">
          자료 출처:
          <template v-if="sources.has('TourAPI')">한국관광공사</template>
          <template v-if="sources.has('TourAPI') && usesOpenStreetMap"> · </template>
          <a v-if="usesOpenStreetMap" href="https://www.openstreetmap.org/copyright"
            >© OpenStreetMap contributors</a
          >
        </p>
      </template>
    </template>
  </section>
</template>
<style scoped src="./recommendation.css"></style>
<style scoped>
.discovery .result.chosen {
  outline: 2px solid #34755c;
}
.facilities {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 0;
  list-style: none;
  margin: 12px 0;
}
.facilities li {
  padding: 4px 10px;
  background: #edf4ec;
  color: #345440;
  font-size: 13px;
  border-radius: 8px;
}
.result-body details {
  margin-top: 12px;
}
.night {
  position: relative;
  width: min(380px, 100%);
  background: linear-gradient(#182e47, #42637a);
  margin: 0 auto 24px;
  border-radius: 20px;
  overflow: hidden;
}
.night svg {
  display: block;
  width: 100%;
}
.night .sleeping {
  position: absolute;
  left: 37%;
  bottom: 8%;
  width: 26%;
}
.night span {
  position: absolute;
  left: 64%;
  top: 20%;
  color: #fff5cc;
  font: 700 18px var(--site-font);
  letter-spacing: 2px;
}
@media (prefers-reduced-motion: no-preference) {
  .night span {
    animation: dream 2.5s ease-in-out infinite;
  }
}
@keyframes dream {
  0%,
  100% {
    opacity: 0;
    transform: translateY(8px);
  }
  55% {
    opacity: 1;
    transform: translateY(-7px);
  }
}

.stay-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}
</style>
