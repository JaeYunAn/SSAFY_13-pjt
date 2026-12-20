<script setup>
import { ref } from 'vue'
import client from '@/api/client'

const props = defineProps({
  // 여행지를 정했으면 그 도시의 관광지만 찾는다.
  destination: { type: Number, default: null },
  // 숙소를 옮기며 여러 도시에 묵으면 찾을 도시를 고른다. [{ id, name }]
  cities: { type: Array, default: () => [] },
  single: Boolean,
})
const picked = defineModel({ type: Array, required: true })

const city = ref(props.destination)
const search = ref('')
const results = ref(null)
const next = ref(null)
const busy = ref(false)
const error = ref('')

async function load(url, params) {
  busy.value = true
  error.value = ''
  try {
    const { data } = await client.get(url, { params })
    const found = params.page > 1 ? [...results.value, ...data.results] : data.results
    results.value = found
    next.value = data.next ? () => load(url, { ...params, page: params.page + 1 }) : null
  } catch {
    error.value = '관광지를 불러오지 못했습니다. 다시 시도해 주세요.'
  } finally {
    busy.value = false
  }
}

function findByName() {
  return load('/attractions/', {
    q: search.value.trim(),
    destination: city.value ?? '',
    page: 1,
  })
}

function findLikes() {
  return load('/accounts/me/likes/', { page: 1 })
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
    <div class="picker-search">
      <select v-if="cities.length > 1" v-model.number="city" aria-label="찾을 도시">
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
    <p v-else-if="results && !results.length">찾은 관광지가 없습니다.</p>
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
