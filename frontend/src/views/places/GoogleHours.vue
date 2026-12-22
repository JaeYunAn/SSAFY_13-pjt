<script setup>
// 해외 관광지의 영업 요일·시간을 구글 지도에서 그때그때 받아 글로 보여 준다.
// 국내는 네이버 지도를 쓰므로 구글 정보를 함께 보여 주지 않는다(구글 약관). 받은 내용은 저장하지 않는다.
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { findPlaceHours } from '@/views/trips/googleInfo'
import { hasMapKey, loadMaps } from './placeMapSdk'

const props = defineProps({
  name: { type: String, required: true },
  location: { type: Object, required: true },
  // 구글에서 받지 못했을 때 보여 줄 저장된 영업시간
  fallback: { type: String, default: '' },
})

const status = ref(hasMapKey('google') ? 'loading' : 'unavailable')
const info = ref(null)
let active = true

onMounted(async () => {
  if (status.value !== 'loading') return
  try {
    const maps = await loadMaps('google')
    const found = await findPlaceHours(maps, props.name, props.location)
    if (!active) return
    info.value = found
    status.value = found ? 'ready' : 'missing'
  } catch {
    if (active) status.value = 'error'
  }
})

onBeforeUnmount(() => {
  active = false
})
</script>

<template>
  <div class="google-hours">
    <span v-if="status === 'loading'" role="status">영업시간을 확인하는 중입니다.</span>
    <template v-else-if="status === 'ready'">
      <p v-if="info.closed" class="closed-notice" role="alert">
        <span class="google-maps" translate="no">Google Maps</span>에 {{ info.closed }}으로
        나옵니다. 방문 전에 확인해 주세요.
      </p>
      <ul v-if="info.hours.length" class="hours-list">
        <li v-for="line in info.hours" :key="line">{{ line }}</li>
      </ul>
      <span v-else>{{ fallback || '확인 필요' }}</span>
      <a v-if="info.uri" :href="info.uri" target="_blank" rel="noopener noreferrer"
        ><span class="google-maps" translate="no">Google Maps</span>에서 장소 보기</a
      >
      <!-- Google Maps 정책: 지도 밖에 보여 주는 구글 정보에는 번역하지 않은 출처를 단다. -->
      <p class="google-attribution" translate="no">Google Maps</p>
    </template>
    <span v-else>{{ fallback || '확인 필요' }}</span>
  </div>
</template>

<style scoped>
.google-hours {
  white-space: normal;
}
.hours-list {
  margin: 0 0 6px;
  padding: 0;
  list-style: none;
}
.closed-notice {
  margin: 0 0 6px;
  font-weight: 700;
  color: #9a3412;
}
</style>
