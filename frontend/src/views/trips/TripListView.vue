<script setup>
import PageNavigation from '@/components/PageNavigation.vue'
import { usePageChange } from '@/components/usePageChange'
import { computed, nextTick, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import AdventureJourney from '@/components/home/AdventureJourney.vue'
import BerryWalk from './BerryWalk.vue'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import TripNameEditor from './TripNameEditor.vue'
import { renamedNotice } from './tripName'
import './trips.css'

const adventureOpen = ref(false)
const trips = ref([])
const page = ref(1)
const requestedPage = ref(1)
const tripCount = ref(0)
const loading = ref(true)
const error = ref('')
const deletingId = ref(null)
const deleteError = ref(null)
const notice = ref('')

async function load(number) {
  requestedPage.value = number
  loading.value = true
  error.value = ''
  try {
    const { data } = await client.get('/trips/', { params: { page: number } })
    trips.value = data.results
    tripCount.value = data.count
    page.value = number
  } catch (err) {
    error.value = accountError(err, '내 여행을 불러오지 못했습니다.')
  } finally {
    loading.value = false
  }
}

// 코스 공개 설정 (F31). 여행마다 저장 중인지와 결과 안내를 둔다.
const publicState = ref({})
const setState = (trip, state) => (publicState.value = { ...publicState.value, [trip.id]: state })
const publicSaving = computed(() => Object.values(publicState.value).some((state) => state.saving))

async function setPublic(trip, event) {
  const wanted = event.target.checked
  const agreed =
    !wanted ||
    window.confirm(
      `"${trip.title}" 일정을 코스로 공개할까요?\n` +
        '일정 제목, 날짜, 시간, 장소가 다른 이용자에게 보입니다. 숙소와 설문 답변은 보이지 않습니다.',
    )
  if (!agreed) {
    event.target.checked = trip.is_public
    return
  }
  setState(trip, { saving: true })
  try {
    const { data } = await client.patch(`/trips/${trip.id}/`, { is_public: wanted })
    trip.is_public = data.is_public
    setState(trip, {
      message: data.is_public
        ? '공개했습니다. 다른 이용자가 코스 목록에서 보고 복제할 수 있습니다.'
        : '비공개로 바꿨습니다. 코스 목록에서 사라집니다.',
    })
  } catch (err) {
    event.target.checked = trip.is_public
    setState(trip, { error: accountError(err, '공개 설정을 바꾸지 못했습니다.') })
  }
}

// 여행 이름 바꾸기. 한 번에 한 여행만 고친다.
const renamingId = ref(null)
const renameBusy = ref(false)
function startRename(trip) {
  renamingId.value = trip.id
  notice.value = ''
}
// 저장했으면 새 이름을 받는다. 끝나면 이름 바꾸기 단추로 돌아온다.
async function stopRename(trip, title = '') {
  renamingId.value = null
  if (title) {
    trip.title = title
    notice.value = renamedNotice(title)
  }
  await nextTick()
  document.getElementById(`rename-button-${trip.id}`)?.focus()
}

async function removeTrip(trip) {
  if (deletingId.value !== null || publicSaving.value || renameBusy.value) return

  const message =
    `"${trip.title}" 여행을 삭제할까요?\n` +
    `저장된 일정 ${trip.schedule_count}개가 함께 삭제되며 복구할 수 없습니다.` +
    (trip.is_public ? '\n공개 코스 목록에서도 사라집니다.' : '')
  if (!window.confirm(message)) return

  deletingId.value = trip.id
  deleteError.value = null
  notice.value = ''
  try {
    await client.delete(`/trips/${trip.id}/`)
    trips.value = trips.value.filter((item) => item.id !== trip.id)
    delete publicState.value[trip.id]
    const nextPage = !trips.value.length && page.value > 1 ? page.value - 1 : page.value
    await load(nextPage)
    notice.value = `"${trip.title}" 여행을 삭제했습니다.`
  } catch (err) {
    deleteError.value = {
      id: trip.id,
      message: accountError(err, '여행을 삭제하지 못했습니다. 다시 시도해 주세요.'),
    }
  } finally {
    deletingId.value = null
  }
}

onMounted(() => load(1))
const changePage = usePageChange(load)
</script>

<template>
  <section class="trip-page">
    <header class="travel-log">
      <div>
        <small>MY TRAVEL LOG</small>
        <h1>내 여행</h1>
        <button type="button" class="new-trip" @click="adventureOpen = true">
          <svg aria-hidden="true" viewBox="0 0 24 24" shape-rendering="crispEdges">
            <path
              fill="currentColor"
              d="M8 1h8v6h-2V3h-4v4H8zM5 6h14v2h2v12h-3v3h-3v-3H9v3H6v-3H3V8h2z"
            />
            <path fill="#80c9a5" d="M5 8h14v10H5z" />
            <path fill="#388169" d="M7 8h2v10H7zm8 0h2v10h-2z" />
            <path fill="#fff9df" d="M10 12h4v3h-4z" />
          </svg>
          ＋ 새 여행 만들기
        </button>
      </div>
      <BerryWalk transparent class="landscape" />
    </header>
    <Teleport to="body">
      <AdventureJourney v-if="adventureOpen" fade @close="adventureOpen = false" />
    </Teleport>
    <p v-if="notice" class="notice" role="status">{{ notice }}</p>
    <p v-if="loading" role="status">여행을 불러오는 중입니다.</p>
    <p v-else-if="error" role="alert">
      {{ error }} <button type="button" @click="load(requestedPage)">다시 시도</button>
    </p>
    <div v-else-if="!trips.length" class="empty">
      <h2>첫 여행을 계획해 볼까요?</h2>
      <p>새 여행을 만들거나 마음에 드는 코스를 가져와 보세요.</p>
      <RouterLink :to="{ name: 'courses' }">여행 코스 둘러보기 →</RouterLink>
    </div>
    <template v-else>
      <ul class="my-trips" ref="resultsStart" tabindex="-1">
        <li v-for="trip in trips" :key="trip.id" class="box">
          <div class="dates">
            <span>{{ trip.start_date }} ~ {{ trip.end_date }}</span
            ><span>일정 {{ trip.schedule_count }}개</span>
          </div>
          <TripNameEditor
            v-if="renamingId === trip.id"
            :trip="trip"
            @busy="renameBusy = $event"
            @saved="stopRename(trip, $event)"
            @cancel="stopRename(trip)"
          />
          <div v-else class="trip-title">
            <h2>
              <RouterLink :to="{ name: 'trip-schedule', params: { id: trip.id } }">
                {{ trip.title }}
              </RouterLink>
            </h2>
            <button
              :id="`rename-button-${trip.id}`"
              type="button"
              class="rename-open"
              title="이름 바꾸기"
              :aria-label="`${trip.title} 이름 바꾸기`"
              :disabled="deletingId !== null || renameBusy"
              @click="startRename(trip)"
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M4 16 16.5 3.5a2.83 2.83 0 0 1 4 4L8 20l-5 1zM14 6l4 4" />
              </svg>
            </button>
          </div>
          <p>
            {{
              trip.cities?.length > 1
                ? trip.cities.join(' · ')
                : trip.destination_name || '여행지 미선택'
            }}
          </p>
          <div class="trip-actions">
            <RouterLink
              v-if="trip.destination"
              :to="{ name: 'trip-schedule', params: { id: trip.id } }"
              >일정 보기 →</RouterLink
            ><RouterLink v-else :to="{ name: 'trip-recommend', params: { id: trip.id } }">
              여행지 추천 보기 →
            </RouterLink>
            <button
              class="delete-trip"
              title="여행 삭제"
              type="button"
              :disabled="deletingId !== null || publicSaving || renameBusy"
              :aria-label="`${trip.title} 삭제`"
              @click="removeTrip(trip)"
            >
              <span v-if="deletingId === trip.id">삭제 중…</span>
              <svg v-else viewBox="0 0 24 24" aria-hidden="true">
                <path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7" />
              </svg>
            </button>
          </div>
          <p v-if="deleteError?.id === trip.id" role="alert">{{ deleteError.message }}</p>
          <div class="course-public">
            <label>
              <input
                type="checkbox"
                :checked="trip.is_public"
                :disabled="
                  deletingId !== null ||
                  publicState[trip.id]?.saving ||
                  (!trip.schedule_count && !trip.is_public)
                "
                :aria-describedby="`public-help-${trip.id}`"
                @change="setPublic(trip, $event)"
              />
              코스 공개
            </label>
            <span :id="`public-help-${trip.id}`" class="sub">
              <template v-if="!trip.schedule_count">일정을 작성하면 공개할 수 있습니다.</template>
              <template v-else-if="trip.is_public">
                공개 중입니다. 다른 이용자가 볼 수 있습니다.
              </template>
              <template v-else>나만 볼 수 있습니다.</template>
            </span>
          </div>
          <p v-if="publicState[trip.id]?.message" role="status">
            {{ publicState[trip.id].message }}
          </p>
          <p v-else-if="publicState[trip.id]?.error" role="alert">
            {{ publicState[trip.id].error }}
          </p>
        </li>
      </ul>
      <PageNavigation
        :page="page"
        :count="tripCount"
        :disabled="deletingId !== null"
        @page="changePage"
      />
    </template>
  </section>
</template>

<style scoped>
.my-trips {
  padding: 0;
  list-style: none;
}
.my-trips p {
  margin-bottom: 0;
}
.course-public {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1rem;
  margin-top: auto;
  padding-top: 16px;
  border-top: 2px dashed var(--edge);
}
.course-public label {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-weight: 600;
}

header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #e7f4f4;
  overflow: hidden;
  border-radius: 22px;
  padding: 24px 4% 0;
}
header > div:first-child {
  padding-bottom: 24px;
}
header small {
  font: 700 13px var(--site-font);
  letter-spacing: 0.14em;
  color: var(--pine);
}
.page .travel-log .new-trip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #ffe18a;
  color: #234838;
  border: 1px solid #dbab47;
  border-radius: 16px;
  box-shadow:
    inset 0 2px #fff3c4,
    0 3px #c99436;
  padding: 10px 16px;
  font-weight: 800;
}
.new-trip svg {
  width: 24px;
  height: 24px;
  transform-origin: 50% 90%;
}
.page .travel-log .new-trip:is(:hover, :focus-visible) {
  background: #ffebaa;
}
.page .travel-log .new-trip:active {
  box-shadow:
    inset 0 2px #f6cb62,
    0 1px #c99436;
}
@media (prefers-reduced-motion: no-preference) {
  .new-trip,
  .new-trip svg {
    transition: transform 160ms ease;
  }
  .new-trip:hover {
    transform: translateY(-2px);
  }
  .new-trip:hover svg {
    transform: rotate(-10deg);
  }
  .new-trip:active {
    transform: translateY(2px);
  }
}
.page .trip-page header h1 {
  margin: 2px 0 12px;
}
header .landscape {
  margin: 0;
  width: 48%;
  border-radius: 0;
  align-self: end;
}
.my-trips {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 380px), 1fr));
  gap: 20px;
  margin: 24px 0;
}
.page .my-trips .box {
  display: flex;
  flex-direction: column;
  align-items: start;
  margin: 0;
  overflow-wrap: anywhere;
  border-left: 6px solid #88ad91;
}
.page .my-trips .box:nth-child(3n + 2) {
  border-left-color: #edbd61;
}
.page .my-trips .box:nth-child(3n) {
  border-left-color: #90b2ca;
}
.dates,
.course-public {
  width: 100%;
  justify-content: space-between;
}
.dates {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 14px;
  color: #4e675b;
}
.my-trips h2 {
  margin: 0;
  min-width: 0;
  font-size: 23px;
  letter-spacing: -0.035em;
}
.my-trips h2 a {
  text-decoration: none;
}
.trip-title {
  display: flex;
  align-items: center;
  max-width: 100%;
  margin-top: 12px;
  gap: 4px;
}
.page .my-trips button:is(.rename-open, .delete-trip) {
  display: inline-grid;
  place-items: center;
  flex: none;
  min-width: 44px;
  min-height: 44px;
  padding: 0;
  border: none;
  background: transparent;
  color: #586b63;
}
.my-trips :is(.rename-open, .delete-trip) svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.my-trips .rename-open:is(:hover, :focus-visible):enabled {
  color: var(--pine);
  background: var(--sage);
}
.my-trips h2 a:hover {
  text-decoration: underline;
}
.my-trips p {
  margin-top: 4px;
}
.trip-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 16px;
  width: 100%;
  margin: 14px 0 22px;
}
.page .my-trips .trip-actions a {
  padding: 8px 14px;
  border-radius: var(--control-radius);
  background: var(--pine);
  color: white;
  text-decoration: none;
  font-weight: 700;
}
.page .my-trips .trip-actions a:is(:hover, :focus-visible) {
  background: #194433;
}
.my-trips .delete-trip:is(:hover, :focus-visible):enabled {
  background: #fff0ec;
  color: #a33a35;
}
.course-public input {
  width: 18px;
  height: 18px;
  margin: 0;
}
.empty {
  text-align: center;
  padding: 54px 12px;
}
@media (max-width: 560px) {
  header {
    display: block;
  }
  header .landscape {
    width: 100%;
  }
}
</style>
