<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import client from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import PlaceMap from './PlaceMap.vue'
import AddToTrip from './AddToTrip.vue'
import GoogleHours from './GoogleHours.vue'
import PlacePhoto from './PlacePhoto.vue'
import './places.css'

const route = useRoute()
const auth = useAuthStore()
const place = ref(null)
const loading = ref(true)
const error = ref('')
const actionError = ref('')
const saving = ref(false)
const reload = ref(0)
const endpoint = computed(() => '/attractions/' + encodeURIComponent(route.params.id) + '/')
const location = computed(() => {
  const { latitude, longitude } = place.value ?? {}
  if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) return null
  if (Math.abs(latitude) > 90 || Math.abs(longitude) > 180) return null
  return { lat: latitude, lng: longitude }
})
const mapUrl = computed(() => {
  if (!location.value) return ''
  const { lat, lng } = location.value
  // 국내는 위의 지도처럼 네이버 지도로 연다. 이름으로 찾으면 이름이 같은 다른 곳(예: 봉화산)이
  // 열릴 수 있어서, 관광지 좌표를 가운데에 두고 연다.
  if (place.value.country_code === 'KR')
    return `https://map.naver.com/p?c=${lng},${lat},15,0,0,0,dh`
  return 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(`${lat},${lng}`)
})

watch(
  [endpoint, reload],
  async ([url], _, onCleanup) => {
    const controller = new AbortController()
    onCleanup(() => controller.abort())
    place.value = null
    loading.value = true
    error.value = ''
    actionError.value = ''
    try {
      const { data } = await client.get(url, { signal: controller.signal })
      place.value = data
    } catch (err) {
      if (controller.signal.aborted) return
      error.value =
        err.response?.status === 404
          ? '관광지를 찾을 수 없습니다.'
          : '관광지를 불러오지 못했습니다.'
    } finally {
      if (!controller.signal.aborted) loading.value = false
    }
  },
  { immediate: true },
)

async function toggleLike() {
  const current = place.value
  const url = endpoint.value + 'likes/'
  saving.value = true
  actionError.value = ''
  try {
    if (current.liked) await client.delete(url)
    else await client.post(url)
    if (place.value === current) current.liked = !current.liked
  } catch {
    if (place.value === current)
      actionError.value = '관심 상태를 변경하지 못했습니다. 다시 시도해 주세요.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="places-screen">
    <RouterLink class="back-link" :to="{ name: 'places' }">← 관광지 목록</RouterLink>
    <p v-if="loading" role="status">관광지를 불러오는 중입니다.</p>
    <p v-else-if="error" role="alert">
      {{ error }} <button type="button" @click="reload += 1">다시 시도</button>
    </p>
    <template v-else-if="place">
      <p class="place-meta">
        <span>{{ place.category }}</span> {{ place.destination_name }}
      </p>
      <h1>{{ place.name }}</h1>
      <div class="place-detail">
        <div>
          <PlacePhoto :place="place" />
          <div class="place-actions">
            <button
              v-if="auth.isLoggedIn"
              type="button"
              class="primary"
              :disabled="saving"
              @click="toggleLike"
            >
              {{ saving ? '처리 중' : place.liked ? '관심 취소' : '관심 등록' }}
            </button>
            <RouterLink
              v-else
              class="primary"
              :to="{ name: 'login', query: { redirect: route.fullPath } }"
              >관심 등록</RouterLink
            >
            <RouterLink v-if="auth.isLoggedIn" :to="{ name: 'likes' }">관심 관광지 목록</RouterLink>
          </div>
          <p v-if="actionError" role="alert">{{ actionError }}</p>
          <AddToTrip :key="place.id" :place="place" />
        </div>
        <div class="visit-panel">
          <h2>방문 정보</h2>
          <dl>
            <dt>주소</dt>
            <dd>{{ place.address?.trim() || '확인 필요' }}</dd>
            <dt>영업시간</dt>
            <!-- 해외는 구글 지도에서 영업 요일·시간을 받고, 국내는 TourAPI 영업시간을 쓴다. -->
            <dd v-if="place.country_code !== 'KR' && location">
              <GoogleHours
                :key="place.id"
                :name="place.name"
                :location="location"
                :fallback="place.open_hours?.trim()"
              />
            </dd>
            <dd v-else>{{ place.open_hours?.trim() || '확인 필요' }}</dd>
            <dt>위치</dt>
            <dd>
              <template v-if="location">
                <PlaceMap
                  :key="place.id"
                  :location="location"
                  :name="place.name"
                  :country-code="place.country_code"
                />
                <a :href="mapUrl" target="_blank" rel="noopener noreferrer">지도에서 보기</a>
              </template>
              <span v-else>확인 필요</span>
            </dd>
          </dl>
        </div>
      </div>
      <section class="reviews">
        <h2>이곳을 일정에 담은 여행 후기</h2>
        <p v-if="!place.reviews?.length">아직 등록된 여행 후기가 없어요.</p>
        <article v-for="review in place.reviews" :key="review.id">
          <RouterLink :to="'/community/' + review.id">{{ review.title }}</RouterLink>
          <p class="place-meta">
            {{ review.nickname || '여행자' }} · 여행 별점 {{ review.rating ?? '미입력' }}
          </p>
        </article>
      </section>
    </template>
  </section>
</template>

<style scoped>
.reviews {
  margin-top: 2rem;
  overflow-wrap: anywhere;
}
.reviews article {
  border-top: 1px solid var(--place-border);
  padding: 1rem 0;
}
</style>
