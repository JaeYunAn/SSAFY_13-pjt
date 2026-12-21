<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import BerryCat from '@/components/home/BerryCat.vue'
import AddToTrip from './AddToTrip.vue'
import client from '@/api/client'
import PlacePhoto from './PlacePhoto.vue'
import './places.css'

const props = defineProps({ favorites: Boolean })
const route = useRoute()
const categories = ['휴식', '맛집', '자연', '문화', '쇼핑', '활동']
const regions = new Intl.DisplayNames(['ko'], { type: 'region' })
const destinations = ref([])
const countries = computed(() =>
  [...new Set(destinations.value.map((city) => city.country_code))]
    .map((code) => ({ code, name: regions.of(code) }))
    .sort((first, second) => first.name.localeCompare(second.name, 'ko')),
)
const country = ref('')
const destination = ref('')
const cities = computed(() =>
  destinations.value.filter((city) => !country.value || city.country_code === country.value),
)
const category = ref('')
const search = ref('')
const filters = ref({})
const page = ref(1)
const reload = ref(0)
const result = ref(null)
const loading = ref(true)
const error = ref('')
const destinationError = ref(false)
const removing = ref(null)
const actionError = ref('')

async function loadDestinations() {
  destinationError.value = false
  try {
    const collected = []
    let nextPage = 1
    while (nextPage) {
      const { data } = await client.get('/destinations/', { params: { page: nextPage } })
      collected.push(...data.results)
      nextPage = data.next ? nextPage + 1 : 0
    }
    destinations.value = collected
  } catch {
    destinationError.value = true
  }
}

if (!props.favorites) loadDestinations()

watch(
  () => route.query.destination,
  (id) => {
    if (props.favorites) return
    country.value = ''
    destination.value = typeof id === 'string' && /^\d+$/.test(id) ? id : ''
    applyFilters()
  },
  { immediate: true },
)

watch(
  [filters, page, reload],
  async (_, __, onCleanup) => {
    const controller = new AbortController()
    onCleanup(() => controller.abort())
    loading.value = true
    error.value = ''
    try {
      const endpoint = props.favorites ? '/accounts/me/likes/' : '/attractions/'
      const { data } = await client.get(endpoint, {
        params: { ...filters.value, page: page.value },
        signal: controller.signal,
      })
      result.value = data
    } catch (err) {
      if (controller.signal.aborted) return
      if (err.response?.status === 404 && page.value > 1) {
        page.value -= 1
        return
      }
      error.value = '관광지를 불러오지 못했습니다.'
    } finally {
      if (!controller.signal.aborted) loading.value = false
    }
  },
  { immediate: true },
)

function applyFilters() {
  filters.value = {
    country: country.value,
    destination: destination.value,
    category: category.value,
    q: search.value.trim(),
  }
  page.value = 1
}

function changeCountry() {
  destination.value = ''
  applyFilters()
}

async function remove(place) {
  actionError.value = ''
  removing.value = place.id
  try {
    await client.delete('/attractions/' + place.id + '/likes/')
    if (result.value.results.length === 1 && page.value > 1) page.value -= 1
    else reload.value += 1
  } catch {
    actionError.value = '관심 등록을 취소하지 못했습니다. 다시 시도해 주세요.'
  } finally {
    removing.value = null
  }
}
</script>

<template>
  <section class="places-screen" :class="{ favorites }">
    <header class="atlas">
      <div>
        <span class="atlas-label">{{ favorites ? 'MY COLLECTION' : 'PLACE EXPLORER' }}</span>
        <h1>{{ favorites ? '관심 관광지' : '관광지 찾기' }}</h1>
      </div>
      <div class="trail" aria-hidden="true">
        <svg viewBox="0 0 390 110" fill="none">
          <circle cx="313" cy="35" r="25" fill="#ffd475" />
          <path
            fill="#b9d5bc"
            d="M22 110V96H60V82H95V65H119V49H150V66H173V80H211V92H240V73H268V56H291V42H314V57H334V72H365V81H390V110Z"
          />
          <path
            fill="#80ad90"
            d="M94 110V99H161V88H193V73H222V61H239V48H259V62H273V73H292V88H315V97H353V110Z"
          />
          <path
            d="M0 95Q44 41 101 71T201 87Q239 86 255 66"
            stroke="#315c48"
            stroke-width="3"
            stroke-dasharray="6 6"
          />
          <path d="M255 67V21" stroke="#244c3d" stroke-width="4" />
          <path fill="#db6541" d="M257 21H288L280 31L288 41H257Z" />
        </svg>
        <BerryCat curious />
      </div>
    </header>
    <div class="collection" v-if="favorites">
      <span>저장한 장소를 내 여행 일정에 추가해 보세요.</span>
      <RouterLink :to="{ name: 'places' }">관광지 더 찾기 →</RouterLink>
    </div>
    <template v-if="!favorites">
      <form class="place-filters" @submit.prevent="applyFilters">
        <label
          >나라
          <select v-model="country" @change="changeCountry">
            <option value="">모든 나라</option>
            <option v-for="region in countries" :key="region.code" :value="region.code">
              {{ region.name }}
            </option>
          </select>
        </label>
        <label
          >도시
          <select v-model="destination" @change="applyFilters">
            <option value="">모든 도시</option>
            <option v-for="city in cities" :key="city.id" :value="city.id">{{ city.name }}</option>
          </select>
        </label>
        <label
          >분류
          <select v-model="category" @change="applyFilters">
            <option value="">모든 분류</option>
            <option v-for="name in categories" :key="name">{{ name }}</option>
          </select>
        </label>
        <label
          >관광지 이름 <input v-model="search" type="search" placeholder="관광지 이름으로 검색"
        /></label>
        <button class="primary">검색</button>
      </form>
      <p v-if="destinationError" role="alert">
        나라와 도시를 불러오지 못했습니다.
        <button type="button" @click="loadDestinations">다시 시도</button>
      </p>
    </template>
    <p v-if="actionError" role="alert">{{ actionError }}</p>
    <p v-if="loading" role="status">관광지를 불러오는 중입니다.</p>
    <p v-else-if="error" role="alert">
      {{ error }} <button type="button" @click="reload += 1">다시 시도</button>
    </p>
    <template v-else-if="result">
      <p v-if="!result.count">
        {{
          favorites
            ? '저장한 관광지가 없습니다.'
            : '검색 결과가 없습니다. 다른 검색어나 분류를 선택해 보세요.'
        }}
      </p>
      <template v-else>
        <p class="place-count" role="status">
          관광지 <strong>{{ result.count.toLocaleString('ko-KR') }}</strong
          >곳
        </p>
        <ul class="place-grid">
          <li v-for="place in result.results" :key="place.id" class="place-card">
            <span v-if="favorites" class="bookmark" aria-hidden="true">♥</span>
            <PlacePhoto :place="place" />
            <div class="place-card-body">
              <p class="place-meta">
                <span>{{ place.category }}</span> {{ place.destination_name }}
              </p>
              <h2>
                <RouterLink :to="{ name: 'place-detail', params: { id: place.id } }">{{
                  place.name
                }}</RouterLink>
              </h2>
              <p class="place-address">{{ place.address?.trim() || '확인 필요' }}</p>
              <AddToTrip v-if="favorites" :place="place" />
              <button
                v-if="favorites"
                class="remove"
                :aria-label="place.name + ' 관심 취소'"
                type="button"
                :disabled="removing !== null"
                @click="remove(place)"
              >
                {{ removing === place.id ? '취소 중' : '관심 취소' }}
              </button>
            </div>
          </li>
        </ul>
        <nav v-if="result.previous || result.next" class="place-pages" aria-label="관광지 페이지">
          <button
            type="button"
            :disabled="!result.previous || removing !== null"
            @click="page -= 1"
          >
            이전
          </button>
          <span>{{ page }}쪽</span>
          <button type="button" :disabled="!result.next || removing !== null" @click="page += 1">
            다음
          </button>
        </nav>
      </template>
    </template>
  </section>
</template>

<style scoped>
.favorites .atlas {
  background: linear-gradient(110deg, #fbeadf, #fff2cf);
}
.collection {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  justify-content: space-between;
  color: #52675e;
}
.collection a {
  font-weight: 600;
  text-underline-offset: 4px;
}
.favorites .place-grid {
  align-items: start;
}
.bookmark {
  position: absolute;
  top: 0;
  right: 18px;
  padding: 6px 10px 14px;
  color: white;
  background: #ad4940;
  clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 80%, 0 100%);
  font-size: 19px;
}
.favorites .place-address {
  border-bottom: 1px dashed var(--edge);
  padding-bottom: 16px;
}
.favorites :deep(.add-trip > button) {
  width: 100%;
  background: var(--pine);
  color: white;
}
.page .favorites button.remove {
  display: block;
  margin: auto;
  min-height: 36px;
  border: 0;
  font-size: 14px;
  padding: 4px 12px;
  color: #934340;
}
</style>
