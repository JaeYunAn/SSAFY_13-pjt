<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { hasMapKey, loadMaps, onMapAuthFailure } from './placeMapSdk'

const props = defineProps({
  location: { type: Object, required: true },
  name: { type: String, required: true },
  countryCode: { type: String, default: '' },
})

const provider = props.countryCode === 'KR' ? 'naver' : 'google'
const container = ref(null)
const status = ref(hasMapKey(provider) ? 'loading' : 'unavailable')
let active = true
let removeMarker
let removeAuthListener

function showFallback() {
  removeMarker?.()
  removeMarker = undefined
  status.value = 'unavailable'
}

onMounted(async () => {
  if (status.value !== 'loading') return
  removeAuthListener = onMapAuthFailure(provider, showFallback)

  try {
    const maps = await loadMaps(provider)
    if (!active || status.value !== 'loading') return

    const { lat, lng } = props.location
    if (provider === 'naver') {
      const center = new maps.LatLng(lat, lng)
      const map = new maps.Map(container.value, { center, zoom: 15, scrollWheel: false })
      const marker = new maps.Marker({ position: center, map, title: props.name })
      removeMarker = () => {
        marker.setMap(null)
        map.destroy()
      }
    } else {
      const center = { lat, lng }
      const mapId = import.meta.env.VITE_GOOGLE_MAP_ID?.trim() || 'DEMO_MAP_ID'
      const map = new maps.Map(container.value, { center, zoom: 15, mapId, scrollwheel: false })
      const marker = new maps.marker.AdvancedMarkerElement({
        position: center,
        map,
        title: props.name,
      })
      removeMarker = () => {
        marker.map = null
      }
    }
    if (status.value === 'unavailable') showFallback()
    else status.value = 'ready'
  } catch {
    if (active) showFallback()
  }
})

onBeforeUnmount(() => {
  active = false
  removeAuthListener?.()
  removeMarker?.()
})
</script>

<template>
  <div class="place-map">
    <div
      v-if="status !== 'unavailable'"
      ref="container"
      class="place-map-canvas"
      :aria-label="`${name} 위치 지도`"
      role="region"
    />
    <p v-if="status === 'loading'" class="place-map-status" role="status">
      지도를 불러오는 중입니다.
    </p>
    <p v-else-if="status === 'unavailable'" class="place-map-status" role="status">
      지도를 표시할 수 없습니다.
    </p>
  </div>
</template>

<style scoped>
.place-map {
  margin: 0.4rem 0 0.65rem;
  white-space: normal;
}

.place-map-canvas {
  height: 17rem;
  border: 1px solid var(--place-border);
  border-radius: 0.75rem;
  background: #edf3ef;
  overflow: hidden;
}

.place-map-status {
  margin: 0.25rem 0;
  color: #47615a;
  font-size: 0.9rem;
}
</style>
