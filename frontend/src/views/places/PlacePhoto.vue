<script setup>
import { computed, ref, watch } from 'vue'
import {
  commonsFileName,
  commonsFilePage,
  loadCommonsCredit,
  shortAuthor,
} from './commonsCredit.js'

const props = defineProps({ place: { type: Object, required: true } })
const emit = defineEmits(['image-error'])
const failed = ref(false)
const commonsFile = computed(() => commonsFileName(props.place.image_url))
// 공용 사진의 작가와 라이선스. 확인하는 동안은 undefined, 확인하지 못하면 null이다.
const credit = ref(undefined)
watch(
  () => props.place.image_url,
  () => {
    failed.value = false
  },
)
watch(
  commonsFile,
  async (file) => {
    credit.value = undefined
    if (!file) return
    const found = await loadCommonsCredit(file)
    if (file === commonsFile.value) credit.value = found
  },
  { immediate: true },
)

function failPhoto() {
  failed.value = true
  emit('image-error')
}

const photoSource = computed(() => {
  if (!props.place.image_url) return null
  if (commonsFile.value) {
    return { name: 'Wikimedia Commons', url: commonsFilePage(commonsFile.value), commons: true }
  }
  let url
  try {
    url = new URL(props.place.image_url)
  } catch {
    return null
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
        <template v-if="photoSource?.commons && credit !== undefined">
          <!-- 출처, 작가, 라이선스를 점으로 나눈다. 복사하거나 화면 낭독기로 읽어도 나뉘도록 글자로 넣는다. -->
          <template v-if="credit">
            <span v-if="credit.author" :title="credit.author">{{
              ' · ' + shortAuthor(credit.author)
            }}</span>
            <span v-if="credit.license"
              >{{ ' · '
              }}<a v-if="credit.licenseUrl" :href="credit.licenseUrl">{{ credit.license }}</a
              ><template v-else>{{ credit.license }}</template></span
            >
          </template>
          <span v-else>{{ ' · 작가·라이선스 확인 필요' }}</span>
        </template>
      </div>
    </figcaption>
  </figure>
</template>
