<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { loadRecommendations } from './loadRecommendations.js'
import { recommendationMessage } from './recommendationMessage.js'
import ScoreCoverage from './ScoreCoverage.vue'
import BerryWalk from './BerryWalk.vue'
import BerryCat from '@/components/home/BerryCat.vue'
import PlacePhoto from '@/views/places/PlacePhoto.vue'
import { nextStep } from './steps'
import { countryOf, stayText } from './stays'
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
const loading = ref(false)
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
const missingConditions = computed(() =>
  SCORES.filter(({ key }) => skipped.value[key]).map(({ name }) => name),
)

function scoreText(place, { key, max }) {
  const score = place.score_detail?.[key]
  if (Number.isFinite(score)) return `${score} / ${max}점`
  return skipped.value[key] ? '고르지 않음' : '확인 필요'
}

function monthText(months) {
  if (!months.length) return '확인 필요'
  return months.length === 12 ? '일 년 내내' : `${months.join(', ')}월`
}

const percent = (value) => (value === null ? '확인 필요' : `${value}%`)
// 설문 Q41에서 숙소 옮기기를 골랐으면 먼 도시도, 아니면 근교 당일치기로 갈 도시를 보여 준다.
// 비행기(섬은 배도)로 가야 하는 도시는 4박 이상인 여행에만 나온다.
const movesLodging = computed(() => trip.value.preferences.day_trip === '숙소 옮기기')
const companionText = (place) =>
  place.companions
    .map((city) => {
      const facts = [
        countryOf(city, place.country_code), // 다른 나라 도시(유럽 등)면 나라 이름
        `${city.distance_km}km`,
        city.flight && '비행기',
        `${city.score}점`,
      ]
      return `${city.name}(${facts.filter(Boolean).join(' · ')})`
    })
    .join(', ')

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
const isChecked = (key) => places.value.some((place) => Number.isFinite(place.score_detail?.[key]))
const answered = computed(() => SCORES.map(({ key }) => key).filter((key) => !skipped.value[key]))
const checked = computed(() =>
  answered.value.filter(isChecked).map((key) => basicConditions.value[key]),
)
// 숙소 조건은 여행지를 고른 뒤 숙소 추천 화면에서 보여 준다.
const splitAnswers = computed(() => {
  const keys = CARDS.filter((card) => card.lodging).flatMap((card) => card.questions)
  const isLodging = ([key]) => keys.some((question) => question.key === key)
  // 여러 도시 다니기(Q41)는 함께 다닐 도시를 고를 때 쓰므로 따로 알린다.
  const entries = Object.entries(trip.value.preferences).filter(([key]) => key !== 'day_trip')
  return {
    lodging: Object.fromEntries(entries.filter(isLodging)),
    others: Object.fromEntries(entries.filter((entry) => !isLodging(entry))),
  }
})
const hasLodgingAnswers = computed(() => describeAnswers(splitAnswers.value.lodging).length > 0)
const dayTripText = computed(() => {
  const answer = trip.value.preferences.day_trip
  return answer ? describeAnswers({ day_trip: answer })[0] : ''
})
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
  loading.value = true
  try {
    trip.value = (await client.get(url)).data
    const data = await loadRecommendations(client, `${url}recommendations/`, 2000)
    if (url === `/trips/${route.params.id}/`) places.value = data
  } catch (failure) {
    error.value =
      { 403: '내 여행이 아닙니다.', 404: '여행을 찾을 수 없습니다.' }[failure.response?.status] ??
      '여행지를 추천하지 못했습니다.'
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

// plan이 있으면 숙소를 옮기며 여러 도시를 다니도록 숙소 구간도 저장한다. 없으면 한 숙소에 묵는다.
async function choose(place, plan = []) {
  choosing.value = plan.length ? `split-${place.destination}` : place.destination
  chooseError.value = ''
  const url = `/trips/${trip.value.id}/`
  try {
    const { data } = await client.patch(url, { destination: place.destination })
    if (plan.length || data.stays.length) {
      const stays = plan.map(({ destination, nights }) => ({ destination, nights }))
      await client.put(`${url}stays/`, { stays })
    }
    await router.push(nextStep(data))
  } catch (failure) {
    const answer = failure.response?.data
    chooseError.value =
      answer?.wanted_attractions?.[0] ??
      answer?.destination?.[0] ??
      answer?.stays?.[0] ??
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
          <em v-if="!loading && !error && shown.length">Top {{ shown.length }}</em>
        </h1>
        <div v-if="trip && !loading && !error" class="summary">
          <span
            >{{ trip.start_date.replaceAll('-', '.') }} –
            {{ trip.end_date.replaceAll('-', '.') }}</span
          >
          <span>{{ trip.people }}명</span
          ><span v-if="trip.purpose !== ANY">{{ trip.purpose }}</span>
          <RouterLink :to="editRoute">조건 수정</RouterLink>
        </div>
      </div>
      <aside v-if="!error && !loading && places.length">
        <p>추천 점수와 예상 경비를<br />함께 비교해 보세요.</p>
        <BerryCat curious class="berry" />
      </aside>
    </header>

    <div v-if="loading" class="waiting" role="status">
      <BerryWalk luggage />
      <p>{{ recommendationMessage(profile?.nickname, 'destination') }}</p>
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
      <section class="coverage-notice" aria-label="추천 조건 안내">
        <div>
          <strong>추천 점수와 반영 항목을 함께 확인해 보세요.</strong>
          <p>반영 항목은 취향과 여행지 자료를 바탕으로 실제 점수를 계산한 항목의 수예요.</p>
          <p v-if="missingConditions.length" class="coverage-tip">
            베리의 팁 · {{ missingConditions.join(', ') }} 조건을 더 알려 주면 취향에 맞는 여행지를
            찾는 데 도움이 돼요!
          </p>
        </div>
        <RouterLink v-if="missingConditions.length" :to="editRoute">조건 더 입력하기 →</RouterLink>
      </section>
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

            <p v-if="place.companions?.length" class="sub">
              {{ movesLodging ? '함께 다니기 좋은 도시' : '근교 당일치기로 가기 좋은 도시' }}:
              {{ companionText(place) }}
            </p>
            <div v-if="place.stay_plan?.length" class="stay-plan">
              <p>
                나눠서 가기: <b>{{ stayText(place.stay_plan) }}</b> ·
                <b>{{ place.plan_score }}점</b>
                <span class="sub">(도시 점수를 묵는 날수로 평균)</span>
              </p>
              <button
                type="button"
                :disabled="choosing !== null"
                @click="choose(place, place.stay_plan)"
              >
                {{ choosing === `split-${place.destination}` ? '저장하는 중' : '나눠서 가기' }}
              </button>
            </div>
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
            <ScoreCoverage :detail="place.score_detail" :items="SCORES" />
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
          <p v-if="dayTripText" class="sub">
            함께 다니기 좋은 도시는 설문 답({{ dayTripText }})에 맞춰 고르고, 점수에는 넣지
            않습니다.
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
<style scoped src="./recommendation.css"></style>

<style scoped>
.stay-plan {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  margin: 0.4rem 0;
}
.stay-plan p {
  margin: 0;
}
</style>
