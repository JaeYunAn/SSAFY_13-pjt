<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { loadRecommendations } from './loadRecommendations.js'
import BerryCat from '@/components/home/BerryCat.vue'
import { stayEstimate } from './stayEstimate.js'
import PlacePhoto from '@/views/places/PlacePhoto.vue'
import { nextStep } from './steps'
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
const status = ref('')
const error = ref('')
const saving = ref(null)
const saveError = ref('')

const editRoute = computed(() => ({ name: 'trip-new', query: { trip: route.params.id } }))
const answers = computed(() => trip.value.preferences)

// 회원이 답하지 않은 항목은 자료가 있어도 점수에 넣지 않는다.
const skipped = computed(() => ({
  kind: !answers.value.lodging_types?.length && (answers.value.lodging_grade ?? ANY) === ANY,
  facilities: !answers.value.lodging_facilities?.length,
  price: (answers.value.nightly_lodging_budget ?? null) === null,
}))

function scoreText(lodging, { key, max }) {
  const score = lodging.score_detail[key]
  if (score !== null) return `${score} / ${max}점`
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
  return stayEstimate(trip.value.start_date, trip.value.end_date, lodging.total_price)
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
  status.value = '숙소를 불러오는 중입니다.'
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
    const data = await loadRecommendations(
      client,
      `${url}lodging-recommendations/`,
      2800,
      () => {
        status.value =
          '숙소 점수를 계산하고 AI가 추천하는 이유를 쓰고 있습니다. 잠시만 기다려 주세요.'
      },
      { showIntro: true, painted },
    )
    if (url === `/trips/${route.params.id}/`) lodgings.value = data
  } catch (failure) {
    error.value =
      { 403: '내 여행이 아닙니다.', 404: '여행을 찾을 수 없습니다.' }[failure.response?.status] ??
      '숙소를 추천하지 못했습니다.'
  } finally {
    if (url === `/trips/${route.params.id}/`) status.value = ''
  }
}

// 고른 숙소를 저장하고 일정 작성으로 간다. null이면 숙소 없이 넘어간다.
async function choose(lodging) {
  saving.value = lodging ?? 'none'
  saveError.value = ''
  try {
    if (trip.value.lodging !== lodging) {
      await client.patch(`/trips/${trip.value.id}/`, { lodging })
    }
    await router.push({ name: 'trip-schedule', params: { id: trip.value.id } })
  } catch (failure) {
    saveError.value =
      failure.response?.data?.lodging?.[0] ?? '숙소를 저장하지 못했습니다. 다시 시도해 주세요.'
  } finally {
    saving.value = null
  }
}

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
          <template v-if="trip?.destination_name">{{ trip.destination_name }}에서 </template>머물
          숙소 <em v-if="!status && !error && lodgings.length">Top {{ lodgings.length }}</em>
        </h1>
        <div v-if="!status && !error && trip" class="summary">
          <span
            >{{ trip.start_date.replaceAll('-', '.') }} –
            {{ trip.end_date.replaceAll('-', '.') }}</span
          >
          <span>{{ trip.people }}명</span>
          <RouterLink :to="editRoute">조건 수정</RouterLink>
        </div>
      </div>
      <aside v-if="!status && !error">
        <p>선택한 숙소를 일정의 거점으로 써요.<br />예약은 별도로 진행해 주세요.</p>
        <BerryCat curious class="berry" />
      </aside>
    </header>
    <div v-if="status" class="waiting" role="status">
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
      <p>{{ status }}</p>
    </div>
    <p v-else-if="error" role="alert">
      {{ error }} <button type="button" @click="load">다시 시도</button>
    </p>
    <template v-else>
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
          :class="{ first: lodging.rank === 1, chosen: lodging.lodging === trip.lodging }"
        >
          <span class="rank" :aria-label="lodging.rank + '위'">{{ lodging.rank }}위</span>
          <PlacePhoto class="result-photo" :place="lodging" />
          <div class="result-body">
            <h2>
              {{ lodging.name }}
              <span class="sub">
                {{ lodging.kind }}<template v-if="lodging.grade"> · {{ lodging.grade }}성</template>
                <template v-if="lodging.lodging === trip.lodging"> · 고른 숙소</template>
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
            <button
              type="button"
              class="primary"
              :disabled="saving !== null"
              @click="choose(lodging.lodging)"
            >
              {{
                saving === lodging.lodging
                  ? '저장하는 중'
                  : lodging.lodging === trip.lodging
                    ? '일정 작성 →'
                    : '숙소 선택 →'
              }}
            </button>
          </div>
        </li>
      </ol>

      <div class="actions left">
        <button type="button" :disabled="saving !== null" @click="choose(null)">
          숙소 없이 일정 만들기
        </button>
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
  font: bold 18px monospace;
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
</style>
