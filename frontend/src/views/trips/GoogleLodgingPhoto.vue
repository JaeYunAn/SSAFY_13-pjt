<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { loadMaps } from '@/views/places/placeMapSdk'

const props = defineProps({ placeId: { type: String, required: true } })
const emit = defineEmits(['unavailable'])
const host = ref(null)
const loading = ref(true)
let widget
let timeout
let active = true

function unavailable() {
  if (!active) return
  active = false
  clearTimeout(timeout)
  widget?.remove()
  emit('unavailable')
}

onMounted(async () => {
  timeout = setTimeout(unavailable, 18000)
  try {
    const maps = await loadMaps('google')
    if (!active) return
    const { PlaceDetailsCompactElement } = await maps.importLibrary('places')
    if (!active) return
    if (!PlaceDetailsCompactElement) {
      unavailable()
      return
    }

    // Google이 직접 그리는 사진과 출처를 함께 표시한다.
    widget = new PlaceDetailsCompactElement()
    const request = document.createElement('gmp-place-details-place-request')
    request.place = props.placeId
    const media = document.createElement('gmp-place-media')
    media.setAttribute('lightbox-preferred', '')
    widget.append(request, media, document.createElement('gmp-place-name'))
    widget.addEventListener(
      'gmp-load',
      () => {
        if (!active) return
        clearTimeout(timeout)
        loading.value = false
      },
      { once: true },
    )
    widget.addEventListener('gmp-error', unavailable, { once: true })
    host.value.append(widget)
  } catch {
    unavailable()
  }
})

onBeforeUnmount(() => {
  active = false
  clearTimeout(timeout)
  widget?.remove()
})
</script>

<template>
  <div class="google-lodging-photo">
    <p v-if="loading" class="photo-loading" role="status">지도에서 숙소 사진 불러오는 중…</p>
    <div ref="host" class="photo-widget"></div>
  </div>
</template>

<style scoped>
.google-lodging-photo,
.photo-widget {
  min-width: 0;
  width: 100%;
}
.photo-widget :deep(gmp-place-details-compact) {
  display: block;
  box-sizing: border-box;
  width: 100%;
  border: 1px solid #d5e1d8;
  border-radius: 12px;
  font-size: 14px;
}
.photo-loading {
  margin: 0 0 8px;
  color: #40534a;
  font-size: 13px;
}
</style>
