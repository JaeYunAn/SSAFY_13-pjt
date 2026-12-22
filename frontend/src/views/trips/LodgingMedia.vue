<script setup>
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import PlacePhoto from '@/views/places/PlacePhoto.vue'
import { hasMapKey, loadMaps } from '@/views/places/placeMapSdk'
import { findLodgingDetails } from './googleInfo'
import { findWikimediaLodgingPhoto } from './wikimediaLodging'
import GoogleLodgingPhoto from './GoogleLodgingPhoto.vue'

const props = defineProps({
  lodging: { type: Object, required: true },
  cityName: { type: String, default: '' },
})

const panel = ref(null)
const status = ref(hasMapKey('google') ? 'waiting' : 'unavailable')
const details = shallowRef(null)
const storedPhotoFailed = ref(false)
const googlePhotoIndex = ref(0)
const wikiPhoto = shallowRef(null)
const wikiStatus = ref('idle')
const wikiPhotoFailed = ref(false)
const widgetFailed = ref(false)
let observer
let wikiController
let active = false
let visible = false

function httpUrl(value) {
  try {
    const url = new URL(value)
    if (['https:', 'http:'].includes(url.protocol) && !url.username && !url.password)
      return url.href
  } catch {
    // 확인할 수 없는 주소는 링크로 표시하지 않는다.
  }
  return ''
}

const looking = computed(() => ['waiting', 'loading'].includes(status.value))
const basePhoto = computed(() => ({
  ...props.lodging,
  image_url: storedPhotoFailed.value ? '' : props.lodging.image_url,
}))
const website = computed(() => httpUrl(details.value?.websiteURI))
const matchedMapUrl = computed(() => httpUrl(details.value?.googleMapsURI))
const searchUrl = computed(() => {
  const query = [props.lodging.name, props.cityName, props.lodging.address]
    .filter(Boolean)
    .join(' ')
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query)}`
})
const photo = computed(() => details.value?.photos?.[googlePhotoIndex.value])
const googlePhotoUrl = computed(() => {
  if (basePhoto.value.image_url || googlePhotoIndex.value >= 2 || !photo.value) return ''
  try {
    return httpUrl(photo.value.getURI({ maxWidth: 800, maxHeight: 600 }))
  } catch {
    return ''
  }
})
const wikiPhotoUrl = computed(() => {
  if (basePhoto.value.image_url || googlePhotoUrl.value || wikiPhotoFailed.value) return ''
  return wikiPhoto.value?.imageUrl || ''
})
const photoLooking = computed(() => looking.value || wikiStatus.value === 'loading')
const hasPhoto = computed(() =>
  Boolean(basePhoto.value.image_url || googlePhotoUrl.value || wikiPhotoUrl.value),
)
const showGoogleWidget = computed(() =>
  Boolean(
    details.value?.id &&
    !widgetFailed.value &&
    !hasPhoto.value &&
    !looking.value &&
    ['ready', 'unavailable'].includes(wikiStatus.value),
  ),
)
const photoAuthors = computed(() => photo.value?.authorAttributions ?? [])
const photoMapUrl = computed(() => httpUrl(photo.value?.googleMapsURI))
const photoReportUrl = computed(() => httpUrl(photo.value?.flagContentURI))
const providers = computed(() => details.value?.attributions ?? [])

async function loadWiki() {
  if (
    !active ||
    !visible ||
    looking.value ||
    basePhoto.value.image_url ||
    googlePhotoUrl.value ||
    wikiStatus.value !== 'idle'
  )
    return
  wikiStatus.value = 'loading'
  wikiController = new AbortController()
  const timeout = setTimeout(() => wikiController.abort(), 12000)
  try {
    const found = await findWikimediaLodgingPhoto(props.lodging, { signal: wikiController.signal })
    if (!active) return
    wikiPhoto.value = found
    wikiStatus.value = 'ready'
  } catch {
    if (active) wikiStatus.value = 'unavailable'
  } finally {
    clearTimeout(timeout)
  }
}

function onStoredPhotoError() {
  storedPhotoFailed.value = true
  void loadWiki()
}

function onGooglePhotoError() {
  googlePhotoIndex.value += 1
  void loadWiki()
}

async function load() {
  if (!active || status.value === 'loading') return
  visible = true
  if (!hasMapKey('google')) {
    status.value = 'unavailable'
    void loadWiki()
    return
  }
  status.value = 'loading'
  try {
    const maps = await loadMaps('google')
    if (!active) return
    const found = await findLodgingDetails(maps, props.lodging, props.cityName)
    if (!active) return
    details.value = found
    googlePhotoIndex.value = 0
    status.value = 'ready'
  } catch {
    if (active) status.value = 'error'
  } finally {
    void loadWiki()
  }
}

// 실제 보이는 추천 카드만 조회한다. 사진과 홈페이지는 화면을 떠나면 폐기한다.
onMounted(() => {
  active = true
  if (!Number.isFinite(props.lodging.latitude) || !Number.isFinite(props.lodging.longitude)) {
    status.value = 'unavailable'
    return
  }
  if (!window.IntersectionObserver) {
    load()
    return
  }
  observer = new IntersectionObserver((entries) => {
    if (!entries.some((entry) => entry.isIntersecting)) return
    observer.disconnect()
    load()
  })
  observer.observe(panel.value)
})

onBeforeUnmount(() => {
  active = false
  observer?.disconnect()
  wikiController?.abort()
  details.value = null
  wikiPhoto.value = null
})
</script>

<template>
  <div ref="panel" class="lodging-media">
    <PlacePhoto
      v-if="!googlePhotoUrl && !wikiPhotoUrl && !showGoogleWidget"
      :place="basePhoto"
      @image-error="onStoredPhotoError"
    >
      <template #empty>{{ photoLooking ? '숙소 사진 확인 중…' : '숙소 사진 확인 필요' }}</template>
    </PlacePhoto>

    <figure v-if="wikiPhotoUrl" class="place-photo">
      <img
        class="place-image"
        :src="wikiPhotoUrl"
        :alt="lodging.name"
        loading="lazy"
        @error="wikiPhotoFailed = true"
      />
      <figcaption class="photo-credit wiki-credit">
        <a :href="wikiPhoto.sourceUrl" target="_blank" rel="noopener noreferrer">{{
          wikiPhoto.title
        }}</a>
        <span v-if="wikiPhoto.author">사진 · {{ wikiPhoto.author }}</span>
        <a
          v-if="wikiPhoto.licenseUrl"
          :href="wikiPhoto.licenseUrl"
          target="_blank"
          rel="noopener noreferrer"
          >{{ wikiPhoto.license }}</a
        >
        <span v-else>{{ wikiPhoto.license }}</span>
        <span>Wikimedia Commons</span>
      </figcaption>
    </figure>

    <GoogleLodgingPhoto
      v-if="showGoogleWidget"
      :key="details.id"
      :place-id="details.id"
      @unavailable="widgetFailed = true"
    />

    <div v-if="googlePhotoUrl || website || matchedMapUrl" class="google-info">
      <figure v-if="googlePhotoUrl" class="place-photo">
        <img
          class="place-image"
          :src="googlePhotoUrl"
          :alt="lodging.name"
          loading="lazy"
          @error="onGooglePhotoError"
        />
        <figcaption class="photo-credit">
          <span v-for="(author, index) in photoAuthors" :key="index">
            사진 ·
            <a
              v-if="httpUrl(author.uri)"
              :href="httpUrl(author.uri)"
              target="_blank"
              rel="noopener noreferrer"
            >
              {{ author.displayName }}
            </a>
            <span v-else>{{ author.displayName }}</span>
          </span>
          <a v-if="photoMapUrl" :href="photoMapUrl" target="_blank" rel="noopener noreferrer"
            >원본 사진</a
          >
          <a v-if="photoReportUrl" :href="photoReportUrl" target="_blank" rel="noopener noreferrer"
            >사진 신고</a
          >
        </figcaption>
      </figure>

      <a
        v-if="website"
        class="website-link"
        :href="website"
        target="_blank"
        rel="noopener noreferrer"
      >
        숙소 홈페이지 ↗
      </a>
      <a
        v-if="matchedMapUrl"
        class="map-link"
        :href="matchedMapUrl"
        target="_blank"
        rel="noopener noreferrer"
      >
        {{ hasPhoto ? 'Google Maps에서 보기 ↗' : '지도에서 숙소 사진 보기 ↗' }}
      </a>
      <p class="google-attribution" translate="no">Google Maps</p>
      <div v-for="(provider, index) in providers" :key="index" class="provider-credit">
        <a
          v-if="httpUrl(provider.providerURI)"
          :href="httpUrl(provider.providerURI)"
          target="_blank"
          rel="noopener noreferrer"
          >{{ provider.provider }}</a
        >
        <span v-else>{{ provider.provider }}</span>
      </div>
    </div>

    <div v-if="!website" class="website-fallback">
      <span v-if="looking" role="status">홈페이지 확인 중…</span>
      <span v-else>홈페이지 확인 필요</span>
      <a v-if="!matchedMapUrl" :href="searchUrl" target="_blank" rel="noopener noreferrer"
        >숙소 사진·정보 검색 ↗</a
      >
      <button v-if="status === 'error'" type="button" @click="load">정보 다시 확인</button>
    </div>
  </div>
</template>

<style scoped>
.lodging-media {
  min-width: 0;
}
.lodging-media :deep(.place-photo) {
  margin: 0;
}
.google-info {
  margin-top: 8px;
  padding: 8px;
  border: 1px solid #d5e1d8;
  border-radius: 12px;
  background: white;
}
.google-info:first-child {
  margin-top: 0;
}
.photo-credit {
  line-height: 1.5;
  margin-bottom: 8px;
  overflow-wrap: anywhere;
}
.wiki-credit {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 8px;
}
.website-link {
  display: flex;
  min-height: 40px;
  box-sizing: border-box;
  align-items: center;
  justify-content: center;
  padding: 8px 10px;
  border: 1px solid #88ad91;
  border-radius: 9px;
  background: #edf4ec;
  font-size: 14px;
  font-weight: 700;
  text-decoration: none;
}
.website-link:hover {
  background: #dcecdf;
}
.map-link {
  display: block;
  margin-top: 8px;
  font-size: 12px;
}
.google-attribution {
  margin: 6px 0 0;
  color: #5e5e5e;
  font-size: 12px;
  font-weight: 400;
  letter-spacing: normal;
  white-space: nowrap;
}
.provider-credit {
  font-size: 12px;
  overflow-wrap: anywhere;
}
.website-fallback {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 10px;
  margin-top: 8px;
  font-size: 13px;
}
</style>
