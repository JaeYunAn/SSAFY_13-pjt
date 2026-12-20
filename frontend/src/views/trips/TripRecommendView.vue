<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import BerryWalk from './BerryWalk.vue'
import BerryCat from '@/components/home/BerryCat.vue'
import PlacePhoto from '@/views/places/PlacePhoto.vue'
import { nextStep } from './steps'
import { ANY, CARDS, NEEDS, describeAnswers, optionsOf } from './survey'
import './trips.css'

const TOP_COUNT = 5
const SCORES = [
  { key: 'purpose', name: '여행 목적', max: 35 },
  { key: 'budget', name: '예산', max: 25 },
  { key: 'season', name: '여행 시기', max: 20 },
  { key: 'transport', name: '교통·동행', max: 15 },
  { key: 'hygiene', name: '물·화장실·인터넷', max: 5 },
]
const ALERTS = ['없음', '1단계 여행유의', '2단계 여행자제', '3단계 출국권고', '4단계 여행금지']
const regions = new Intl.DisplayNames(['ko'], { type: 'region' })

const route = useRoute()
const router = useRouter()
const trip = ref(null)
const places = ref([])
const profile = ref(null)
const status = ref('')
const error = ref('')
const choosing = ref(null)
const chooseError = ref('')
const showAll = ref(false)

const shown = computed(() => (showAll.value ? places.value : places.value.slice(0, TOP_COUNT)))
const editRoute = computed(() => ({ name: 'trip-new', query: { trip: route.params.id } }))

// 회원이 답하지 않은 항목은 자료가 있어도 점수에 넣지 않는다.
const skipped = computed(() => ({
  purpose: trip.value.purpose === ANY,
  budget: trip.value.budget === null,
  hygiene: NEEDS.every(({ key }) => !trip.value[key]),
}))

function scoreText(place, { key, max }) {
  const score = place.score_detail[key]
  if (score !== null) return `${score} / ${max}점`
  return skipped.value[key] ? '고르지 않음' : '확인 필요'
}

function monthText(months) {
  if (!months.length) return '확인 필요'
  return months.length === 12 ? '일 년 내내' : `${months.join(', ')}월`
}

const percent = (value) => (value === null ? '확인 필요' : `${value}%`)

// 점수에 쓰는 조건을 글로 바꾼다.
const basicConditions = computed(() => {
  const { purpose, budget, start_date, transport } = trip.value
  const needs = NEEDS.filter(({ key }) => trip.value[key]).map((need) => {
    const { label } = optionsOf(need).find(({ value }) => value === trip.value[need.key])
    return `${need.name} ${label}`
  })
  return {
    purpose: `여행 목적: ${purpose}`,
    budget: `예산: ${budget?.toLocaleString()}원`,
    season: `여행 시기: ${Number(start_date.slice(5, 7))}월`,
    transport: `교통: ${transport}`,
    hygiene: needs.join(', '),
  }
})
const isChecked = (key) => places.value.some((place) => place.score_detail[key] !== null)
const answered = computed(() => SCORES.map(({ key }) => key).filter((key) => !skipped.value[key]))
const checked = computed(() =>
  answered.value.filter(isChecked).map((key) => basicConditions.value[key]),
)
// 숙소 조건은 여행지를 고른 뒤 숙소 추천 화면에서 보여 준다.
const splitAnswers = computed(() => {
  const keys = CARDS.filter((card) => card.lodging).flatMap((card) => card.questions)
  const isLodging = ([key]) => keys.some((question) => question.key === key)
  const entries = Object.entries(trip.value.preferences)
  return {
    lodging: Object.fromEntries(entries.filter(isLodging)),
    others: Object.fromEntries(entries.filter((entry) => !isLodging(entry))),
  }
})
const hasLodgingAnswers = computed(() => describeAnswers(splitAnswers.value.lodging).length > 0)
const unchecked = computed(() => [
  ...answered.value.filter((key) => !isChecked(key)).map((key) => basicConditions.value[key]),
  ...describeAnswers(splitAnswers.value.others),
])

const cautions = computed(() => {
  const found = []
  if (profile.value?.smokes) found.push('흡연 규정은 나라마다 다릅니다.')
  if (profile.value?.drinks) found.push('음주 규정은 나라마다 다릅니다.')
  if (profile.value?.sensitive_agreed) {
    found.push('알레르기와 종교에 맞는 식당과 방문 예절을 확인해 주세요.')
  }
  return found
})

async function load() {
  const url = `/trips/${route.params.id}/`
  error.value = ''
  chooseError.value = ''
  showAll.value = false
  status.value = '추천 결과를 불러오는 중입니다.'
  try {
    trip.value = (await client.get(url)).data
    let { data } = await client.get(`${url}recommendations/`)
    if (!data.length) {
      status.value =
        '여행지 점수를 계산하고 AI가 추천하는 이유를 쓰고 있습니다. 잠시만 기다려 주세요.'
      data = (await client.post(`${url}recommendations/`)).data
    }
    places.value = data
  } catch (failure) {
    error.value =
      { 403: '내 여행이 아닙니다.', 404: '여행을 찾을 수 없습니다.' }[failure.response?.status] ??
      '여행지를 추천하지 못했습니다.'
  } finally {
    status.value = ''
  }
}

async function loadProfile() {
  try {
    profile.value = (await client.get('/accounts/me/')).data
  } catch {
    profile.value = null
  }
}

async function choose(place) {
  choosing.value = place.destination
  chooseError.value = ''
  try {
    const { data } = await client.patch(`/trips/${trip.value.id}/`, {
      destination: place.destination,
    })
    await router.push(nextStep(data))
  } catch (failure) {
    chooseError.value =
      failure.response?.data?.wanted_attractions?.[0] ??
      '여행지를 저장하지 못했습니다. 다시 시도해 주세요.'
  } finally {
    choosing.value = null
  }
}

loadProfile()
watch(
  () => route.params.id,
  () => route.name === 'trip-recommend' && load(),
  { immediate: true },
)
</script>

<template>
  <section class="trip-page discovery">
    <header class="intro">
      <div>
        <span class="eyebrow">✦　YOUR NEXT ADVENTURE</span>
        <h1>
          나에게 맞는 여행지
          <em v-if="!status && !error && shown.length">Top {{ shown.length }}</em>
        </h1>
        <div v-if="trip && !status && !error" class="summary">
          <span
            >{{ trip.start_date.replaceAll('-', '.') }} –
            {{ trip.end_date.replaceAll('-', '.') }}</span
          >
          <span>{{ trip.people }}명</span
          ><span v-if="trip.purpose !== ANY">{{ trip.purpose }}</span>
          <RouterLink :to="editRoute">조건 수정</RouterLink>
        </div>
      </div>
      <aside v-if="!error && !status && places.length">
        <p>추천 점수와 예상 경비를<br />함께 비교해 보세요.</p>
        <BerryCat curious class="berry" />
      </aside>
    </header>

    <div v-if="status" class="waiting" role="status">
      <BerryWalk />
      <p>{{ status }}</p>
    </div>
    <p v-else-if="error" role="alert">
      {{ error }} <button type="button" @click="load">다시 시도</button>
    </p>
    <template v-else-if="!places.length">
      <p class="notice" role="status">
        조건에 맞는 여행지가 없습니다. 예산을 늘리거나 날짜와 인원을 바꿔 보세요.
      </p>
      <div class="actions">
        <button type="button" class="primary" @click="router.push(editRoute)">
          조건 다시 입력
        </button>
      </div>
    </template>
    <template v-else>
      <p v-if="places.length < TOP_COUNT" class="notice" role="status">
        조건에 맞는 여행지가 {{ places.length }}곳입니다. 예산이나 날짜를 바꾸면 더 볼 수 있습니다.
      </p>
      <p v-if="chooseError" class="error" role="alert">{{ chooseError }}</p>

      <ol class="results">
        <li
          v-for="place in shown"
          :key="place.destination"
          class="result"
          :class="{ first: place.rank === 1 }"
        >
          <span class="rank" :aria-label="place.rank + '위'">{{ place.rank }}위</span>
          <PlacePhoto
            class="result-photo"
            :place="{ name: place.name, image_url: place.image_url, source: 'Wikidata' }"
          />
          <div class="result-body">
            <h2>
              {{ place.name }} <span class="sub">{{ regions.of(place.country_code) }}</span>
            </h2>
            <p v-if="place.ai_reason" class="reason">{{ place.ai_reason }}</p>
            <div class="facts">
              <div>
                <span>예상 현지 경비</span
                ><b>{{
                  place.expected_cost === null
                    ? '확인 필요'
                    : place.expected_cost.toLocaleString('ko-KR') + '원'
                }}</b>
              </div>
              <div>
                <span>여행하기 좋은 달</span><b>{{ monthText(place.best_months) }}</b>
              </div>
            </div>
            <p v-if="place.alert_level > 0" class="warning">
              여행경보 · {{ ALERTS[place.alert_level] }}
            </p>
            <details>
              <summary>점수 자세히 보기</summary>
              <dl class="scores">
                <template v-for="item in SCORES" :key="item.key">
                  <dt>{{ item.name }}</dt>
                  <dd>{{ scoreText(place, item) }}</dd>
                </template>

                <dt>여행경보</dt>
                <dd>{{ ALERTS[place.alert_level] ?? '확인 필요' }}</dd>
                <dt>관광지 특징</dt>
                <dd>{{ place.tags.join(', ') || '확인 필요' }}</dd>
              </dl>
              <p class="sub">
                나라 전체의 지표: 안전한 물 {{ percent(place.water) }} · 위생 시설
                {{ percent(place.toilet) }} · 인터넷 이용 {{ percent(place.internet) }} (World Bank)
              </p>
            </details>
          </div>
          <div class="result-score">
            <span>추천 점수</span>
            <p>
              <b>{{ place.score }}점</b> / 100점
            </p>
            <div class="bar" aria-hidden="true">
              <div :style="{ width: place.score + '%' }"></div>
            </div>
            <button
              type="button"
              class="primary"
              :disabled="choosing !== null"
              @click="choose(place)"
            >
              {{ choosing === place.destination ? '저장하는 중' : '여행지 선택 →' }}
            </button>
          </div>
        </li>
      </ol>

      <div class="actions left">
        <button v-if="places.length > TOP_COUNT" type="button" @click="showAll = !showAll">
          {{ showAll ? '다음 순위 접기' : '다음 순위 보기' }}
        </button>
        <button type="button" @click="router.push(editRoute)">조건 다시 입력</button>
      </div>

      <section class="box conditions">
        <div>
          <h2>점수에 넣은 조건</h2>
          <ul>
            <li v-for="text in checked" :key="text">{{ text }}</li>
          </ul>
          <p v-if="hasLodgingAnswers" class="sub">
            숙소 조건은 여행지를 고른 뒤 숙소를 추천할 때 씁니다.
          </p>
        </div>
        <div v-if="unchecked.length">
          <h2>확인이 필요한 조건</h2>
          <p class="sub">아직 자료가 없어 점수에 넣지 못했습니다.</p>
          <ul>
            <li v-for="text in unchecked" :key="text">{{ text }}</li>
          </ul>
        </div>
        <div v-if="cautions.length">
          <h2>주의할 점</h2>
          <ul>
            <li v-for="text in cautions" :key="text">{{ text }}</li>
          </ul>
        </div>
      </section>
      <p class="sub">
        점수는 자료가 있는 항목만 100점 만점으로 바꾼 값입니다. 예상 현지 경비는 공무원 여비
        규정으로 계산한 참고 금액이며, 항공권과 기차표 값은 빠져 있습니다. 여행하기 좋은 달은 NASA
        POWER의 날씨 자료(2001~2025년)로 골랐습니다. 여행경보는 외교부 자료이며, 떠나기 전에 다시
        확인해 주세요.
      </p>
    </template>
  </section>
</template>
<style scoped>
.waiting {
  text-align: center;
  background: white;
  padding: clamp(24px, 5vw, 70px) 5%;
  border-radius: 22px;
}
.waiting p {
  margin: 0;
  line-height: 1.8;
  font-weight: 600;
  color: #244c3d;
}
:global(body:has(.discovery)) {
  background: #f8f7f2;
}
.discovery {
  --trip-blue: #244c3d;
  --trip-line: #dae4db;
  color: #203a31;
  word-break: keep-all;
  overflow-wrap: anywhere;
  padding-bottom: 64px;
}
.intro,
.intro aside,
.summary,
.facts,
.result-body h2 {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
}
.intro {
  justify-content: space-between;
  gap: 16px;
  margin: 24px 0 32px;
}
.eyebrow {
  font: bold 13px monospace;
  color: #447660;
  letter-spacing: 0.12em;
}
.intro h1 {
  font-size: clamp(28px, 3.3vw, 46px);
  letter-spacing: -0.06em;
  margin: 6px 0 12px;
  line-height: 1.35;
}
em {
  color: #34755c;
  font-style: normal;
  white-space: nowrap;
}
.summary {
  gap: 10px;
  color: #50645b;
  font-size: 15px;
}
.summary span + span:before {
  content: '·';
  margin-right: 10px;
}
.discovery a,
.discovery :deep(figcaption a) {
  color: #285c49;
  text-underline-offset: 4px;
}
.summary a {
  margin-left: 8px;
  font-weight: bold;
}
.berry {
  width: 85px;
}
.intro aside {
  gap: 20px;
  align-self: end;
}
.intro aside p {
  padding: 13px 20px;
  background: #e5efe1;
  border-radius: 18px 18px 2px 18px;
  margin: 0;
  font-size: 14px;
  color: #335842;
}
.discovery .results {
  gap: 22px;
}
.discovery .result {
  position: relative;
  grid-template-columns: 30% minmax(0, 1fr) 156px;
  align-items: start;
  background: white;
  gap: 28px;
  border: 1px solid #e5e7df;
  border-radius: 22px;
  padding: 18px 28px 18px 18px;
  box-shadow: 0 5px 16px #183b2d05;
}
.discovery .first {
  border-color: #acc8af;
  box-shadow: 0 9px 26px #183b2d0c;
}
.discovery .rank {
  position: absolute;
  top: 32px;
  left: 32px;
  background: #173f33;
  color: white;
  font-size: 15px;
  line-height: 1.5;
  padding: 5px 13px;
  border-radius: 10px;
  z-index: 1;
}
.first .rank {
  background: #ffcf61;
  color: #273b32;
}
.discovery .result-photo :deep(img),
.discovery :deep(.place-photo-empty) {
  border-radius: 14px;
  aspect-ratio: 1.65;
  background: #e6eee9;
}
.first .result-photo :deep(img),
.first :deep(.place-photo-empty) {
  aspect-ratio: 1.38;
}
.discovery :deep(figcaption) {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 12px;
  margin: 7px 3px 0;
  font-size: 11px;
}
.result-body {
  padding: 8px 0;
}
.result-body h2 {
  gap: 12px;
  font-size: 28px;
  line-height: 1.25;
  letter-spacing: -0.04em;
}
.result-body h2 span {
  letter-spacing: 0;
  color: #5c7066;
}
.result-body .reason {
  margin: 10px 0;
  color: #3f524b;
  line-height: 1.7;
}
.facts {
  align-items: start;
  gap: 12px 28px;
  margin: 16px 0;
}
.facts span,
.facts b {
  display: block;
}
.facts span,
.result-score {
  font-size: 13px;
  color: #52665e;
}
.facts b {
  font-size: 15px;
  margin-top: 2px;
}
.result-body .warning {
  color: #a14525;
  font-weight: bold;
}
.discovery summary {
  font-size: 14px;
  font-weight: bold;
  color: #2d6450;
}
.scores {
  background: #f5f8f4;
  padding: 16px;
  border-radius: 12px;
  font-size: 14px;
}
.scores dd {
  text-align: right;
}
.result-score {
  padding-top: 16px;
}
.result-score b {
  font-size: 30px;
  color: #214e3c;
  letter-spacing: -0.045em;
}
.discovery .bar {
  height: 7px;
  background: #e7eee7;
}
.result-score button {
  width: 100%;
  padding: 12px 6px;
  margin-top: 24px;
  border-radius: 12px;
  font-weight: bold;
  font-size: 15px;
}
.discovery button:hover:enabled {
  background: #f4c65d;
  color: #244c3d;
}
.discovery .actions {
  justify-content: center;
  margin: 28px 0 48px;
}
.discovery .actions button {
  background: white;
  border: 1px solid var(--trip-line);
  padding: 12px 24px;
}
.discovery .box,
.discovery .notice {
  background: #edf2e9;
  border: 0;
  border-radius: 18px;
  padding: 24px;
}
.discovery .conditions {
  font-size: 15px;
}
.discovery .conditions h2 {
  font-size: 17px;
}
.discovery :focus-visible {
  outline: 3px solid #b46916;
  outline-offset: 4px;
}
@media (prefers-reduced-motion: no-preference) {
  .result {
    animation: appear 0.45s backwards;
  }
  .result:nth-child(2) {
    animation-delay: 0.07s;
  }
  .result:nth-child(3) {
    animation-delay: 0.14s;
  }
  .result:nth-child(4) {
    animation-delay: 0.21s;
  }
  .result:nth-child(5) {
    animation-delay: 0.28s;
  }
  .bar div {
    transform-origin: left;
    animation: fill 0.7s ease-out;
  }
  @keyframes fill {
    from {
      transform: scaleX(0);
    }
  }
  @keyframes appear {
    from {
      opacity: 0;
      transform: translateY(10px);
    }
  }
}
@media (max-width: 860px) {
  .discovery .result {
    grid-template-columns: 1fr;
    gap: 6px;
    padding: 18px;
  }
  .discovery .result > :not(.rank) {
    grid-column: 1;
  }
  .discovery .rank {
    grid-row: auto;
  }
  .result-score {
    padding: 0;
  }
}
</style>
