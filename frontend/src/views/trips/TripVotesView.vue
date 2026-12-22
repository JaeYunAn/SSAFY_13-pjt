<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import AttractionPicker from './AttractionPicker.vue'
import VoteForm from './VoteForm.vue'
import { citiesOf } from './stays'
import { RESULT_TEXT, chosenBy, isUnanimous } from './votes'
import './trips.css'

// 여행을 만든 회원의 화면: 후보 고르기, 초대 링크 보내기, 모인 의견 반영하기
const route = useRoute()
const router = useRouter()
const trip = ref(null)
const board = ref(null)
const picked = ref([])
const ties = ref([])
const loading = ref(true)
const busy = ref(false)
const loadError = ref('')
const error = ref('')
const notice = ref('')
const applied = ref(null) // 반영한 후보 수
const linkInput = ref(null)

const tripUrl = computed(() => `/trips/${encodeURIComponent(route.params.id)}/`)
const votesUrl = computed(() => tripUrl.value + 'votes/')
const cities = computed(() => citiesOf(trip.value))
const link = computed(
  () =>
    window.location.origin +
    router.resolve({ name: 'vote-board', params: { token: board.value.token } }).href,
)
const onlyHere = ['localhost', '127.0.0.1'].includes(window.location.hostname)
const chosen = computed(() => chosenBy(board.value.candidates, ties.value))

function show(data) {
  board.value = data
  // 그사이 의견이 바뀌어 동점이 아니게 된 곳은 고른 것에서 뺀다.
  const tied = data.candidates.filter((row) => row.result === 'tie').map((row) => row.attraction)
  ties.value = ties.value.filter((id) => tied.includes(id))
  applied.value = null
}

const toPlace = ({ id, name, destination, destination_name }) => ({
  id,
  name,
  destination,
  destination_name,
})
const pickCandidates = () =>
  (picked.value = board.value.candidates.map((row) => toPlace({ ...row, id: row.attraction })))

async function load() {
  const id = route.params.id
  loading.value = true
  loadError.value = ''
  error.value = ''
  notice.value = ''
  board.value = null
  ties.value = []
  picked.value = []
  try {
    trip.value = (await client.get(tripUrl.value)).data
    const found = await client.get(votesUrl.value).catch((err) => {
      if (err.response?.status === 404) return null
      throw err
    })
    if (found) {
      show(found.data)
      pickCandidates()
    } else {
      // 처음에는 여행 조건에서 고른 가고 싶은 관광지를 후보로 넣어 둔다.
      const places = await Promise.all(
        trip.value.wanted_attractions.map((number) => client.get(`/attractions/${number}/`)),
      )
      picked.value = places.map(({ data }) => toPlace(data))
    }
  } catch (err) {
    loadError.value = accountError(err, '의견을 불러오지 못했습니다.')
  } finally {
    if (route.params.id === id) loading.value = false
  }
}
watch(() => route.params.id, load, { immediate: true })

async function run(action, fallback) {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    await action()
  } catch (err) {
    error.value = accountError(err, fallback)
    return err
  } finally {
    busy.value = false
  }
}

const saveCandidates = () =>
  run(async () => {
    const isNew = !board.value
    const { data } = await client.put(votesUrl.value, {
      attractions: picked.value.map((place) => place.id),
    })
    show(data)
    notice.value = isNew
      ? '의견 모으기를 시작했습니다. 아래 링크를 동행인에게 보내 주세요.'
      : '후보를 바꿨습니다. 남은 후보의 의견은 그대로 있습니다.'
  }, '후보를 저장하지 못했습니다.')

const refresh = () =>
  run(async () => show((await client.get(votesUrl.value)).data), '의견을 불러오지 못했습니다.')

async function copyLink() {
  error.value = ''
  try {
    if (navigator.clipboard) await navigator.clipboard.writeText(link.value)
    else {
      // http://192.168… 같은 공유 주소에서는 브라우저가 clipboard를 주지 않아 골라서 복사한다.
      linkInput.value.select()
      if (!document.execCommand('copy')) throw new Error('복사하지 못함')
    }
    notice.value = '초대 링크를 복사했습니다.'
  } catch {
    notice.value = ''
    error.value = '링크를 복사하지 못했습니다. 주소를 직접 골라 복사해 주세요.'
  }
}

async function apply() {
  const failed = await run(async () => {
    const { data } = await client.post(votesUrl.value + 'results/', { ties: ties.value })
    applied.value = data.chosen.length
  }, '의견을 반영하지 못했습니다.')
  if (failed?.response?.status === 409) {
    const message = error.value
    await refresh()
    error.value ||= message
  }
}

const finish = () => {
  if (!window.confirm('의견 모으기를 끝낼까요? 모인 의견이 지워지고 초대 링크가 닫힙니다.')) return
  return run(async () => {
    await client.delete(votesUrl.value)
    pickCandidates()
    board.value = null
    ties.value = []
    notice.value = '의견 모으기를 끝냈습니다. 이미 반영한 관광지는 그대로 있습니다.'
  }, '의견 모으기를 끝내지 못했습니다.')
}
</script>

<template>
  <section class="trip-page">
    <RouterLink :to="{ name: 'trip-schedule', params: { id: route.params.id } }">
      ← 일정 작성
    </RouterLink>
    <h1>동행인 의견 모으기</h1>
    <p v-if="loading" role="status">의견을 불러오는 중입니다.</p>
    <p v-else-if="loadError" role="alert">
      {{ loadError }} <button type="button" @click="load">다시 시도</button>
    </p>
    <template v-else>
      <p>
        <strong>{{ trip.title }}</strong> · {{ trip.start_date }} ~ {{ trip.end_date }}
      </p>
      <p v-if="!trip.destination" class="notice">
        여행지를 먼저 골라 주세요.
        <RouterLink :to="{ name: 'trip-recommend', params: { id: trip.id } }">
          여행지 선택
        </RouterLink>
      </p>
      <template v-else>
        <p v-if="error" role="alert">{{ error }}</p>
        <p v-else-if="notice" role="status">{{ notice }}</p>

        <section v-if="!board" class="box">
          <h2>의견을 물어볼 관광지</h2>
          <p class="sub">
            관광지를 고르면 초대 링크가 생깁니다. 링크를 받은 동행인이 로그인하고 관광지마다
            찬성이나 반대를 고릅니다.
          </p>
          <AttractionPicker
            v-model="picked"
            :key="trip.id"
            :destination="trip.destination"
            :cities="cities"
          />
          <div class="actions left">
            <button
              class="primary"
              type="button"
              :disabled="busy || !picked.length"
              @click="saveCandidates"
            >
              의견 모으기 시작
            </button>
          </div>
        </section>

        <template v-else>
          <section class="box">
            <h2>초대 링크</h2>
            <p class="sub">
              링크를 가진 회원에게는 여행 이름, 날짜, 도시, 후보, 참여한 사람의 별명만 보입니다.
              숙소, 예산, 설문 답변은 보이지 않습니다.
            </p>
            <div class="picker-search">
              <input
                ref="linkInput"
                class="link"
                :value="link"
                readonly
                aria-label="초대 링크"
                @focus="$event.target.select()"
              />
              <button type="button" @click="copyLink">링크 복사</button>
            </div>
            <p v-if="onlyHere" class="notice" role="note">
              localhost 주소는 <b>이 컴퓨터에서만</b> 열립니다. 다른 컴퓨터에서 열면 "잘못된 링크"가
              나옵니다. 다른 컴퓨터로 보내려면 README의 "다른 컴퓨터에서 열기"를 봐 주세요.
            </p>
            <p v-if="board.members.length">
              의견을 낸 동행인 {{ board.members.length }}명: {{ board.members.join(', ') }}
            </p>
            <p v-else>아직 의견을 낸 동행인이 없습니다. 링크를 보내 주세요.</p>
          </section>

          <section class="box">
            <h2>내 의견</h2>
            <VoteForm v-if="board.candidates.length" :board="board" @saved="show" />
            <p v-else>지금 여행지에 맞는 후보가 없습니다. 아래에서 후보를 바꿔 주세요.</p>
          </section>

          <section v-if="board.candidates.length" class="box">
            <h2>모인 의견</h2>
            <p v-if="board.members.length && isUnanimous(board.candidates)" class="sub">
              모두 의견이 같습니다. 바로 반영할 수 있어요.
            </p>
            <p v-else class="sub">
              찬성이 더 많은 곳을 넣고, 반대가 더 많은 곳은 뺍니다. 동점이거나 의견이 없는 곳은 가고
              싶은 곳만 체크해 주세요.
            </p>
            <ul class="tally">
              <li v-for="row in board.candidates" :key="row.attraction" :class="row.result">
                <strong>{{ row.name }}</strong>
                <span>찬성 {{ row.agree }} · 반대 {{ row.disagree }}</span>
                <label v-if="row.result === 'tie'">
                  <input v-model="ties" type="checkbox" :value="row.attraction" />
                  {{ row.agree ? '동점' : '의견 없음' }} · 넣기
                </label>
                <span v-else class="sub">{{ RESULT_TEXT[row.result] }}</span>
              </li>
            </ul>
            <p v-if="applied !== null" role="status">
              {{ applied }}곳을 가고 싶은 관광지에 넣었습니다.
              <RouterLink
                :to="{ name: 'trip-schedule', params: { id: trip.id }, query: { changed: '1' } }"
              >
                일정 작성
              </RouterLink>
              에서 <b>고친 내용으로 다시 짜기</b>를 누르면 이곳들을 넣어 다시 짭니다.
            </p>
            <div class="actions left">
              <button
                class="primary"
                type="button"
                :disabled="busy || !board.members.length"
                @click="apply"
              >
                {{ chosen.length }}곳 반영하기
              </button>
              <button type="button" :disabled="busy" @click="refresh">새 의견 불러오기</button>
            </div>
          </section>

          <details class="box">
            <summary>후보 바꾸기</summary>
            <p class="sub">남겨 둔 후보의 의견은 지워지지 않습니다.</p>
            <AttractionPicker
              v-model="picked"
              :key="trip.id"
              :destination="trip.destination"
              :cities="cities"
            />
            <div class="actions left">
              <button type="button" :disabled="busy || !picked.length" @click="saveCandidates">
                후보 저장
              </button>
            </div>
          </details>
          <div class="actions left">
            <button type="button" :disabled="busy" @click="finish">의견 모으기 끝내기</button>
          </div>
        </template>
      </template>
    </template>
  </section>
</template>

<style scoped>
.link {
  flex: 1 1 18rem;
  min-width: 0;
}
.tally {
  display: grid;
  gap: 0.5rem;
  margin: 0.75rem 0;
  padding: 0;
  list-style: none;
}
.tally li {
  display: grid;
  grid-template-columns: minmax(8rem, 1fr) 9rem 11rem;
  align-items: center;
  gap: 0.25rem 1rem;
  padding: 0.5rem 0.75rem;
  border: 1px solid #cbd5e1;
  border-left: 4px solid #94a3b8;
  border-radius: 0.5rem;
  background: white;
}
.tally .agree {
  border-left-color: #15803d;
}
.tally .disagree {
  border-left-color: #b91c1c;
}
@media (max-width: 640px) {
  .tally li {
    grid-template-columns: 1fr;
  }
}
</style>
