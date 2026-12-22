<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import BerryWalk from './BerryWalk.vue'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import { exampleTripName, tripNameProblem } from './tripName'
import './trips.css'

const trips = ref([])
const page = ref(1)
const requestedPage = ref(1)
const hasPrevious = ref(false)
const hasNext = ref(false)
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
    hasPrevious.value = Boolean(data.previous)
    hasNext.value = Boolean(data.next)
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
const renaming = ref(null) // { id, title, saving, error }
const focusById = async (id, select = false) => {
  await nextTick()
  const element = document.getElementById(id)
  if (select) element?.select()
  else element?.focus()
}
function startRename(trip) {
  renaming.value = { id: trip.id, title: trip.title, saving: false, error: '' }
  notice.value = ''
  focusById(`rename-${trip.id}`, true)
}
function cancelRename(trip) {
  if (renaming.value?.saving) return
  renaming.value = null
  focusById(`rename-button-${trip.id}`)
}
async function saveRename(trip) {
  const state = renaming.value
  if (!state || state.saving) return
  state.error = tripNameProblem(state.title)
  if (state.error) return
  const title = state.title.trim()
  if (title === trip.title) {
    cancelRename(trip)
    return
  }
  state.saving = true
  try {
    const { data } = await client.patch(`/trips/${trip.id}/`, { title })
    trip.title = data.title
    renaming.value = null
    notice.value = `여행 이름을 "${data.title}"(으)로 바꿨습니다.`
    focusById(`rename-button-${trip.id}`)
  } catch (err) {
    state.error = accountError(err, '여행 이름을 바꾸지 못했습니다. 다시 시도해 주세요.')
  } finally {
    state.saving = false
  }
}

async function removeTrip(trip) {
  if (deletingId.value !== null || publicSaving.value || renaming.value?.saving) return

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
</script>

<template>
  <section class="trip-page">
    <header>
      <div>
        <small>MY TRAVEL LOG</small>
        <h1>내 여행</h1>
        <RouterLink :to="{ name: 'trip-new' }">＋ 새 여행 만들기</RouterLink>
      </div>
      <BerryWalk class="landscape" />
    </header>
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
      <ul class="my-trips">
        <li v-for="trip in trips" :key="trip.id" class="box">
          <div class="dates">
            <span>{{ trip.start_date }} ~ {{ trip.end_date }}</span
            ><strong>일정 {{ trip.schedule_count }}개</strong>
          </div>
          <form
            v-if="renaming?.id === trip.id"
            class="rename"
            novalidate
            @submit.prevent="saveRename(trip)"
          >
            <label :for="`rename-${trip.id}`">여행 이름</label>
            <div class="rename-row">
              <input
                :id="`rename-${trip.id}`"
                v-model="renaming.title"
                maxlength="100"
                autocomplete="off"
                :placeholder="exampleTripName(trip)"
                :aria-describedby="`rename-help-${trip.id}`"
                :aria-invalid="Boolean(renaming.error)"
                :disabled="renaming.saving"
                @keydown.esc.prevent="cancelRename(trip)"
              />
              <button class="primary" :disabled="renaming.saving">
                {{ renaming.saving ? '저장 중…' : '저장' }}
              </button>
              <button type="button" :disabled="renaming.saving" @click="cancelRename(trip)">
                취소
              </button>
            </div>
            <small :id="`rename-help-${trip.id}`" class="sub">
              누구와, 어떤 여행인지 담아 보세요. 예: {{ exampleTripName(trip) }}
              <template v-if="trip.is_public"><br />공개한 코스에도 이 이름이 보입니다.</template>
            </small>
            <p v-if="renaming.error" role="alert">{{ renaming.error }}</p>
          </form>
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
              :aria-label="`${trip.title} 이름 바꾸기`"
              :disabled="deletingId !== null || renaming?.saving"
              @click="startRename(trip)"
            >
              ✎ 이름 바꾸기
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
              type="button"
              :disabled="deletingId !== null || publicSaving || renaming?.saving"
              :aria-label="`${trip.title} 삭제`"
              @click="removeTrip(trip)"
            >
              {{ deletingId === trip.id ? '삭제 중…' : '여행 삭제' }}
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
      <nav v-if="hasPrevious || hasNext" class="my-trip-pages" aria-label="내 여행 페이지">
        <button
          type="button"
          :disabled="!hasPrevious || deletingId !== null"
          @click="load(page - 1)"
        >
          이전
        </button>
        <span>{{ page }}쪽</span>
        <button type="button" :disabled="!hasNext || deletingId !== null" @click="load(page + 1)">
          다음
        </button>
      </nav>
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
.my-trip-pages {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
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
.page header a {
  display: inline-block;
  background: var(--pine);
  color: white;
  border-radius: 12px;
  text-decoration: none;
  padding: 10px 18px;
  font-weight: bold;
}
.page header a:hover {
  background: #33664e;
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
.dates strong {
  background: var(--sage);
  padding: 4px 10px;
  border-radius: 8px;
}
.my-trips h2 {
  margin: 18px 0 0;
  font-size: 23px;
  letter-spacing: -0.035em;
}
.my-trips h2 a {
  text-decoration: none;
}
.trip-title {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 4px 12px;
}
.trip-title .rename-open {
  padding: 4px 10px;
  border: 1px solid var(--edge);
  color: #4e675b;
  font-size: 13px;
  font-weight: 700;
}
.trip-title .rename-open:hover:not(:disabled) {
  border-color: var(--pine);
  color: var(--pine);
}
.rename {
  display: grid;
  gap: 6px;
  width: 100%;
  margin-top: 14px;
}
.rename label {
  font-weight: 700;
}
.rename-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.rename-row input {
  flex: 1 1 14rem;
  min-width: 0;
  font-size: 18px;
}
/* 공통 단추 색(theme.css)보다 앞서도록 .my-trips를 붙인다. */
.my-trips .rename .primary {
  border-color: var(--pine);
  background: var(--pine);
  color: white;
}
.my-trips .rename .primary:hover:not(:disabled) {
  background: #2f5d4a;
}
.rename .sub,
.rename p {
  margin: 0;
}
/* 휴대폰: 입력칸을 한 줄로 쓰고, 단추는 그 아래에 나란히 둔다. */
@media (max-width: 560px) {
  .rename-row input {
    flex-basis: 100%;
  }
  .rename-row button {
    flex: 1;
  }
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
.trip-actions a {
  font-weight: 700;
}
.trip-actions .delete-trip {
  padding: 8px 14px;
  border: 1px solid #c88d86;
  background: #fff5f3;
  color: #a33a35;
  font-weight: 700;
}
.trip-actions .delete-trip:hover:not(:disabled) {
  border-color: #a33a35;
  background: #a33a35;
  color: white;
}
.course-public input {
  width: 18px;
  height: 18px;
  margin: 0;
}
.my-trip-pages {
  justify-content: center;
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
