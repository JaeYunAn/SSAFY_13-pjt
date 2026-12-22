<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({ place: { type: Object, required: true } })
const emit = defineEmits(['image-error'])
const failed = ref(false)
watch(
  () => props.place.image_url,
  () => {
    failed.value = false
  },
)

function failPhoto() {
  failed.value = true
  emit('image-error')
}

const photoSource = computed(() => {
  if (!props.place.image_url) return null
  let url
  try {
    url = new URL(props.place.image_url)
  } catch {
    return null
  }
  const file = url.pathname.match(/^\/wiki\/Special:FilePath\/(.+)$/i)?.[1]
  if (url.hostname === 'commons.wikimedia.org' && file) {
    return { name: 'Wikimedia Commons', url: 'https://commons.wikimedia.org/wiki/File:' + file }
  }
  if (url.hostname === 'upload.wikimedia.org' && url.pathname.startsWith('/wikipedia/commons/')) {
    const parts = url.pathname.split('/')
    const filename = parts.at(parts.includes('thumb') ? -2 : -1)
    return { name: 'Wikimedia Commons', url: 'https://commons.wikimedia.org/wiki/File:' + filename }
  }
  // Wikidata 관광지라도 사진이 없어 TourAPI 사진으로 채운 곳이 있어 사진 주소로도 본다.
  if (
    url.hostname.endsWith('.visitkorea.or.kr') ||
    props.place.source?.trim().toLowerCase() === 'tourapi'
  ) {
    return { name: '한국관광공사' }
  }
  return null
})

const wikidata = computed(() => props.place.source?.toLowerCase() === 'wikidata')
</script>

<template>
  <figure class="place-photo">
    <img
      v-if="place.image_url && !failed"
      class="place-image"
      :src="place.image_url"
      :alt="place.name"
      loading="lazy"
      @error="failPhoto"
    />
    <div v-else class="place-photo-empty"><slot name="empty">사진 확인 필요</slot></div>
    <figcaption>
      <div>
        데이터 출처
        <a
          v-if="wikidata && /^Q\d+$/.test(place.source_id)"
          :href="'https://www.wikidata.org/wiki/' + place.source_id"
          >Wikidata</a
        ><span v-else>{{ place.source?.trim() || '확인 필요' }}</span>
      </div>
      <div>
        사진 출처
        <a v-if="photoSource?.url" :href="photoSource.url">{{ photoSource.name }}</a>
        <span v-else>{{ photoSource?.name || '확인 필요' }}</span>
      </div>
    </figcaption>
  </figure>
</template>
