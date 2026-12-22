<script setup>
import { computed, ref, watch } from 'vue'
import client from '@/api/client'

const props = defineProps({
  // 여행지를 정했으면 그 도시의 관광지만 찾는다. 설문을 열어 둔 채로 바뀔 수 있다.
  destination: { type: Number, default: null },
  // 숙소를 옮기며 여러 도시에 묵으면 찾을 도시를 고른다. [{ id, name }]
  cities: { type: Array, default: () => [] },
  single: Boolean,
})
const picked = defineModel({ type: Array, required: true })

const city = ref(null)
const region = ref('')
const search = ref('')
const results = ref(null)
const next = ref(null)
const busy = ref(false)
const error = ref('')

const emptyText = ref('')
const cityIds = computed(() =>
  props.cities.length ? props.cities.map(({ id }) => id) : [props.destination].filter(Boolean),
)
const showRegion = computed(() => !cityIds.value.length)
const regionOptions = [
  { value: '', label: '전체' },
  { value: 'domestic', label: '국내' },
  { value: 'overseas', label: '해외' },
]
const resultMode = ref('search')
let latest = 0 // 여행지를 바꾸기 전에 보낸 요청의 답은 버린다.

function resetResults() {
  latest += 1
  results.value = null
  next.value = null
  busy.value = false
  error.value = ''
}

watch(
  [() => props.destination, () => cityIds.value.join(',')],
  ([id]) => {
    city.value = cityIds.value.includes(id) ? id : (cityIds.value[0] ?? null)
    region.value = ''
    resultMode.value = 'search'
    resetResults()
  },
  { immediate: true },
)

async function load(find) {
  const mine = ++latest
  busy.value = true
  error.value = ''
  try {
    const found = await find()
    if (mine !== latest) return
    results.value = found.places
    next.value = found.next
    emptyText.value = found.emptyText
  } catch {
    if (mine === latest) error.value = '관광지를 불러오지 못했습니다. 다시 시도해 주세요.'
  } finally {
    if (mine === latest) busy.value = false
  }
}

function findByName() {
  resultMode.value = 'search'
  const params = {
    q: search.value.trim(),
    destination: city.value ?? '',
    region: showRegion.value ? region.value : '',
  }
  const find = async (page, before) => {
    const { data } = await client.get('/attractions/', { params: { ...params, page } })
    const places = [...before, ...data.results]
    return {
      places,
      next: data.next ? () => load(() => find(page + 1, places)) : null,
      emptyText: params.destination
        ? '이 여행지에서 찾은 관광지가 없습니다.'
        : '찾은 관광지가 없습니다.',
    }
  }
  return load(() => find(1, []))
}

// 관심 목록에는 여러 도시가 섞여 있다. 끝까지 받아서 이 여행지의 관광지만 보여 준다.
function findLikes() {
  resultMode.value = 'likes'
  const selectedRegion = showRegion.value ? region.value : ''
  return load(async () => {
    const likes = []
    for (let page = 1; page;) {
      const { data } = await client.get('/accounts/me/likes/', {
        params: { page, region: selectedRegion },
      })
      likes.push(...data.results)
      page = data.next ? page + 1 : 0
    }
    const ids = cityIds.value
    return {
      places: ids.length ? likes.filter((place) => ids.includes(place.destination)) : likes,
      next: null,
      emptyText:
        ids.length && likes.length
          ? '관심 목록에 이 여행지의 관광지가 없습니다.'
          : selectedRegion
            ? '선택한 지역의 관심 관광지가 없습니다.'
            : '관심 목록이 비어 있습니다.',
    }
  })
}

function selectRegion(value) {
  if (region.value === value) return
  region.value = value
  results.value = null
  next.value = null
  return resultMode.value === 'likes' ? findLikes() : findByName()
}

const isPicked = (place) => picked.value.some((item) => item.id === place.id)

function add({ id, name, destination, destination_name }) {
  const place = { id, name, destination, destination_name }
  picked.value = props.single ? [place] : [...picked.value, place]
}

function remove(place) {
  picked.value = picked.value.filter((item) => item.id !== place.id)
}
</script>

<template>
  <div class="picker">
    <ul v-if="picked.length" class="picked" aria-label="고른 관광지">
      <li v-for="place in picked" :key="place.id">
        {{ place.name }} <span class="sub">{{ place.destination_name }}</span>
        <button type="button" :aria-label="place.name + ' 빼기'" @click="remove(place)">×</button>
      </li>
    </ul>
    <div v-if="showRegion" class="picker-regions" role="group" aria-label="관광지 지역">
      <button
        v-for="option in regionOptions"
        :key="option.value"
        type="button"
        :aria-pressed="region === option.value"
        @click="selectRegion(option.value)"
      >
        {{ option.label }}
      </button>
    </div>
    <div class="picker-search">
      <select
        v-if="cities.length > 1"
        v-model.number="city"
        aria-label="찾을 도시"
        @change="resetResults"
      >
        <option v-for="option in cities" :key="option.id" :value="option.id">
          {{ option.name }}
        </option>
      </select>
      <input
        v-model="search"
        type="search"
        placeholder="관광지 이름"
        aria-label="관광지 이름"
        @keydown.enter.prevent="findByName"
      />
      <button type="button" :disabled="busy" @click="findByName">검색</button>
      <button v-if="!single" type="button" :disabled="busy" @click="findLikes">
        관심 목록 보기
      </button>
    </div>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-else-if="busy" role="status">불러오는 중입니다.</p>
    <p v-else-if="results && !results.length">{{ emptyText }}</p>
    <ul v-if="results?.length" class="picker-results">
      <li v-for="place in results" :key="place.id">
        <span>
          {{ place.name }}
          <span class="sub">{{ place.destination_name }} · {{ place.category }}</span>
        </span>
        <button type="button" :disabled="isPicked(place)" @click="add(place)">
          {{ isPicked(place) ? '추가함' : '추가' }}
        </button>
      </li>
      <li v-if="next"><button type="button" :disabled="busy" @click="next">더 보기</button></li>
    </ul>
  </div>
</template>

<style scoped>
.picker-regions {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 12px;
}
.picker-regions button {
  min-height: 42px;
  padding: 8px 10px;
  border: 1px solid var(--trip-line, #bacec2);
  border-radius: 8px;
  background: white;
  color: #244c3d;
}
.picker-regions button[aria-pressed='true'] {
  border-color: #244c3d;
  background: #e0eee4;
  font-weight: 700;
}
</style>
