<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import { hasMapKey, loadMaps, onMapAuthFailure } from '@/views/places/placeMapSdk'
import {
  ENOUGH_REVIEWS,
  GOOD_RATING,
  findPlace,
  googleRouteOptions,
  nearbyRestaurants,
  placeSummary,
} from './googleInfo'
import { MODE_NAMES, chooseMode, formatFare, formatMinutes } from './routeChoice'
import { dayStays, isMove, staysOf } from './stays'

// 하루 동선을 지도에 그린다. 국내는 네이버 지도, 해외는 구글 지도를 쓴다.
const props = defineProps({
  trip: { type: Object, required: true },
  schedules: { type: Array, required: true },
  selectedDate: { type: String, required: true },
})
const selectedDate = computed(() => props.selectedDate)

const COLORS = { lodging: '#0f172a', place: '#1d4ed8', meal: '#ea580c' }
const LINE = '#2563eb'
const LINE_SELECTED = '#dc2626'

const provider = props.trip.country_code === 'KR' ? 'naver' : 'google'
const container = ref(null)
const status = ref(hasMapKey(provider) ? 'loading' : 'unavailable')
const selected = ref(null) // { type: 'segment' | 'stop', key }
const route = ref({})
const place = ref({})
const restaurants = ref({})
const tripUrl = computed(() => `/trips/${props.trip.id}/`)
let maps
let map
let overlays = []
let active = true
let removeAuthListener
let routeRequest = 0
let placeRequest = 0
const googlePlaces = new Map() // 이 화면을 보는 동안만 기억한다.
// 같은 구간을 다시 누르면 앞 결과를 쓴다. ODsay는 하루 30번만 부를 수 있고, 약관상 결과를
// 서버에 저장하면 안 되어서 이 화면을 보는 동안만 기억한다.
const routeAnswers = new Map()

// 숙소를 옮기는 여행은 날마다 그날 아침에 나서는 숙소와 밤에 묵는 숙소가 다르다.
const stays = computed(() => staysOf(props.trip))
const today = computed(() => dayStays(stays.value, selectedDate.value || props.trip.start_date))
const moving = computed(() => today.value.morning !== today.value.night)
function lodgingStop(stay, key) {
  const location = stay?.lodging_location
  if (!location) return null
  const id = stay.id ? `stay-${stay.id}` : 'lodging'
  const name = stay.lodging_name || '숙소'
  const address = stay.lodging_address
  return { key, id, label: '숙', name, address, kind: 'lodging', ...location }
}
const lodging = computed(() => lodgingStop(today.value.morning, 'lodging'))
const nightLodging = computed(() =>
  moving.value ? lodgingStop(today.value.night, 'lodging-night') : lodging.value,
)
// 숙소 이동 일정은 번호를 붙이지 않고 두 숙소를 잇는 선으로 보여 준다.
const move = computed(() =>
  moving.value
    ? (props.schedules.find((item) => item.date === selectedDate.value && isMove(item)) ?? null)
    : null,
)
const stops = computed(() =>
  props.schedules
    .filter((item) => item.date === selectedDate.value && !isMove(item))
    .sort((a, b) => a.start_time.localeCompare(b.start_time) || a.id - b.id)
    .map((item, index) => ({
      key: String(item.id),
      id: item.id,
      label: String(index + 1),
      name: item.title,
      kind:
        item.category === '맛집' || (!item.attraction && item.title.includes('식사'))
          ? 'meal'
          : 'place',
      lat: item.latitude,
      lng: item.longitude,
      item,
    })),
)
const located = computed(() => stops.value.filter((stop) => stop.lat !== null))
const path = computed(() => {
  const start = lodging.value
  const end = nightLodging.value
  const places = located.value
  if (!places.length) return moving.value ? [start, end].filter(Boolean) : []
  const head = moving.value ? [start, end] : [start]
  return [...head, ...places, end].filter(Boolean)
})
const segments = computed(() =>
  path.value.slice(1).map((to, index) => ({ key: `line-${index}`, from: path.value[index], to })),
)
const selectedSegment = computed(() =>
  selected.value?.type === 'segment'
    ? segments.value.find((segment) => segment.key === selected.value.key)
    : null,
)
const selectedStop = computed(() => {
  if (selected.value?.type !== 'stop') return null
  if (selected.value.key === 'lodging') return lodging.value
  if (selected.value.key === 'lodging-night') return nightLodging.value
  return stops.value.find((stop) => stop.key === selected.value.key) ?? null
})
const best = computed(() =>
  route.value.options?.find((option) => option.mode === route.value.choice?.mode),
)
// ODsay 결과를 보여 줄 때는 약관에 따라 출처를 밝힌다.
const usesOdsay = computed(() =>
  Boolean(route.value.options?.some((option) => option.source === 'ODsay')),
)

watch([() => props.schedules, selectedDate], () => {
  selected.value = null
  route.value = {}
})
watch([path, selected], draw)

const stopName = (stop) => (stop.kind === 'lodging' ? stop.name : `${stop.label}. ${stop.name}`)
const modeName = (mode) =>
  mode === 'taxi' && props.trip.transport === '렌터카' ? '자동차' : MODE_NAMES[mode]
const naverSearch = (name) => `https://map.naver.com/p/search/${encodeURIComponent(name)}`
const segmentTo = (stop) => segments.value.find((segment) => segment.to === stop)
const moveSegment = computed(() =>
  moving.value
    ? (segments.value.find(
        (segment) => segment.from.key === 'lodging' && segment.to.key === 'lodging-night',
      ) ?? null)
    : null,
)
const lastSegment = computed(() => {
  const last = segments.value.at(-1)
  return last?.to.kind === 'lodging' && last !== moveSegment.value ? last : null
})

function markerStyle(stop, chosen) {
  const size = stop.kind === 'lodging' ? 44 : 38
  return [
    `width:${size}px`,
    `height:${size}px`,
    'border-radius:50%',
    `background:${COLORS[stop.kind]}`,
    `border:${chosen ? 4 : 3}px solid ${chosen ? LINE_SELECTED : 'white'}`,
    'box-shadow:0 2px 6px rgba(0,0,0,.35)',
    'color:white',
    'font:700 17px/1 var(--site-font)',
    'display:flex',
    'align-items:center',
    'justify-content:center',
    'box-sizing:border-box',
    'cursor:pointer',
  ].join(';')
}

function clearOverlays() {
  for (const remove of overlays) remove()
  overlays = []
}

// 지도 Key가 이 주소에서 막혀도(인증 실패) 일정 화면은 그대로 움직이도록, 지도 오류는 여기서 멈춘다.
function draw() {
  if (!map) return
  try {
    clearOverlays()
    for (const segment of segments.value) addLine(segment)
    const seen = new Set()
    for (const stop of path.value) {
      if (seen.has(stop.key)) continue
      seen.add(stop.key)
      addMarker(stop)
    }
    fit()
  } catch {
    showFallback()
  }
}

function addLine(segment) {
  const chosen = selected.value?.key === segment.key
  const options = {
    map,
    strokeColor: chosen ? LINE_SELECTED : LINE,
    strokeOpacity: 0.85,
    strokeWeight: chosen ? 9 : 6,
    clickable: true,
    zIndex: chosen ? 2 : 1,
  }
  const ends = [segment.from, segment.to]
  if (provider === 'naver') {
    const line = new maps.Polyline({
      ...options,
      path: ends.map((stop) => new maps.LatLng(stop.lat, stop.lng)),
    })
    maps.Event.addListener(line, 'click', () => selectSegment(segment))
    overlays.push(() => line.setMap(null))
  } else {
    const line = new maps.Polyline({
      ...options,
      path: ends.map(({ lat, lng }) => ({ lat, lng })),
    })
    line.addListener('click', () => selectSegment(segment))
    overlays.push(() => line.setMap(null))
  }
}

function addMarker(stop) {
  const chosen = selected.value?.type === 'stop' && selected.value.key === stop.key
  if (provider === 'naver') {
    const size = stop.kind === 'lodging' ? 44 : 38
    const marker = new maps.Marker({
      map,
      position: new maps.LatLng(stop.lat, stop.lng),
      title: stopName(stop),
      zIndex: 100,
      icon: {
        content: `<div style="${markerStyle(stop, chosen)}">${stop.label}</div>`,
        anchor: new maps.Point(size / 2, size / 2),
      },
    })
    maps.Event.addListener(marker, 'click', () => selectStop(stop))
    overlays.push(() => marker.setMap(null))
  } else {
    const content = document.createElement('div')
    content.style.cssText = markerStyle(stop, chosen)
    content.textContent = stop.label
    const marker = new maps.marker.AdvancedMarkerElement({
      map,
      position: { lat: stop.lat, lng: stop.lng },
      title: stopName(stop),
      content,
      gmpClickable: true,
    })
    marker.addEventListener('gmp-click', () => selectStop(stop))
    overlays.push(() => {
      marker.map = null
    })
  }
}

function fit() {
  const points = path.value
  if (!points.length) return
  const same = points.every((stop) => stop.lat === points[0].lat && stop.lng === points[0].lng)
  if (provider === 'naver') {
    const first = new maps.LatLng(points[0].lat, points[0].lng)
    if (same) {
      map.setCenter(first)
      map.setZoom(15)
      return
    }
    const bounds = new maps.LatLngBounds(first, first)
    for (const stop of points) bounds.extend(new maps.LatLng(stop.lat, stop.lng))
    map.fitBounds(bounds)
  } else {
    if (same) {
      map.setCenter({ lat: points[0].lat, lng: points[0].lng })
      map.setZoom(15)
      return
    }
    const bounds = new maps.LatLngBounds()
    for (const { lat, lng } of points) bounds.extend({ lat, lng })
    map.fitBounds(bounds, 48)
  }
}

// 같은 구간은 위치가 같은 두 곳이다. 실패하면 잊어서 다시 누를 때 새로 부른다.
function loadRoute({ from, to }) {
  const key = `${from.lat},${from.lng}>${to.lat},${to.lng}`
  if (!routeAnswers.has(key)) {
    const answer = client
      .get(tripUrl.value + 'routes/', { params: { from: from.id, to: to.id } })
      .then(({ data }) => data)
    answer.catch(() => routeAnswers.delete(key))
    routeAnswers.set(key, answer)
  }
  return routeAnswers.get(key)
}

async function selectSegment(segment) {
  selected.value = { type: 'segment', key: segment.key }
  const request = ++routeRequest
  route.value = { loading: true }
  const start = { lat: segment.from.lat, lng: segment.from.lng }
  const goal = { lat: segment.to.lat, lng: segment.to.lng }
  try {
    const data = await loadRoute(segment)
    let { options } = data
    let notice = ''
    if (provider === 'google' && maps) {
      try {
        options = await googleRouteOptions(maps, start, goal, options, props.trip.people)
      } catch {
        notice = '구글 경로를 받지 못해 거리로 추정했습니다.'
      }
    }
    if (request !== routeRequest) return
    route.value = {
      options,
      notice,
      distance: data.distance_m,
      choice: chooseMode(options, props.trip),
    }
  } catch (err) {
    if (request === routeRequest) {
      route.value = { error: accountError(err, '이동 방법을 불러오지 못했습니다.') }
    }
  }
}

async function selectStop(stop) {
  selected.value = { type: 'stop', key: stop.key }
  if (provider !== 'google' || stop.kind === 'lodging' || !maps) return
  const item = stop.item
  const request = ++placeRequest
  if (googlePlaces.has(item.id)) {
    place.value = googlePlaces.get(item.id)
    return
  }
  place.value = { loading: true }
  try {
    const name = item.attraction_name || item.title
    const found = await findPlace(maps, name, { lat: stop.lat, lng: stop.lng })
    const summary = found ? placeSummary(found, item) : { missing: true }
    googlePlaces.set(item.id, summary)
    if (request === placeRequest) place.value = summary
  } catch {
    if (request === placeRequest) place.value = { error: true }
  }
}

// 위치가 없는 식사 일정은 바로 앞에 들른 곳(없으면 숙소) 근처에서 식당을 찾는다.
function mealAnchor(stop) {
  const before = located.value.filter((other) => other.item.start_time <= stop.item.start_time)
  return before.at(-1) ?? nightLodging.value ?? lodging.value ?? located.value[0] ?? null
}

async function findRestaurants(stop) {
  const anchor = mealAnchor(stop)
  if (!anchor || !maps) return
  const { item } = stop
  restaurants.value = { ...restaurants.value, [item.id]: { loading: true } }
  try {
    const found = await nearbyRestaurants(
      maps,
      { lat: anchor.lat, lng: anchor.lng },
      item.date,
      item.start_time,
      item.end_time,
    )
    const list = found.map((row) => ({
      id: row.id,
      name: row.displayName,
      rating: row.rating,
      count: row.userRatingCount,
      uri: row.googleMapsURI,
    }))
    restaurants.value = { ...restaurants.value, [item.id]: { list } }
  } catch {
    restaurants.value = { ...restaurants.value, [item.id]: { error: true } }
  }
}

function showFallback() {
  try {
    clearOverlays()
  } catch {
    overlays = []
  }
  map = undefined
  status.value = 'unavailable'
}

onMounted(async () => {
  if (status.value !== 'loading') return
  removeAuthListener = onMapAuthFailure(provider, showFallback)
  try {
    maps = await loadMaps(provider)
    if (!active || status.value !== 'loading') return
    const first = path.value[0] ?? lodging.value
    const center = first ? { lat: first.lat, lng: first.lng } : { lat: 37.5665, lng: 126.978 }
    if (provider === 'naver') {
      map = new maps.Map(container.value, {
        center: new maps.LatLng(center.lat, center.lng),
        zoom: 13,
      })
    } else {
      const mapId = import.meta.env.VITE_GOOGLE_MAP_ID?.trim() || 'DEMO_MAP_ID'
      map = new maps.Map(container.value, { center, zoom: 13, mapId, clickableIcons: false })
    }
    status.value = 'ready'
    draw()
  } catch {
    if (active) showFallback()
  }
})

onBeforeUnmount(() => {
  active = false
  removeAuthListener?.()
  clearOverlays()
  if (provider === 'naver') map?.destroy()
})
</script>

<template>
  <div class="schedule-map">
    <p v-if="status === 'ready'" class="sub">
      지도에서 선을 누르면 이동 방법과 소요 시간을, 장소를 누르면 영업시간과 리뷰를 볼 수 있어요.
    </p>
    <p v-if="status === 'ready' && !lodging && !nightLodging" class="sub">
      숙소를 고르면 숙소에서 출발하고 돌아오는 선도 그립니다.
    </p>

    <div class="map-layout">
      <div>
        <div
          v-if="status !== 'unavailable'"
          ref="container"
          class="map-canvas"
          role="region"
          aria-label="하루 동선 지도"
        />
        <p v-if="status === 'loading'" role="status">지도를 불러오는 중입니다.</p>
        <p v-else-if="status === 'unavailable'" role="status">
          지도를 표시할 수 없습니다. 방문 순서대로 주소와 이동 방법을 확인해 주세요.
        </p>
        <p v-if="status === 'ready'" class="map-legend sub">
          <span class="dot" :style="{ background: COLORS.lodging }" /> 숙소
          <span class="dot" :style="{ background: COLORS.place }" /> 관광지
          <span class="dot" :style="{ background: COLORS.meal }" /> 식당
        </p>
      </div>

      <div class="map-panel">
        <section v-if="selectedSegment" class="map-detail" aria-live="polite">
          <h3>{{ stopName(selectedSegment.from) }} → {{ stopName(selectedSegment.to) }}</h3>
          <p v-if="route.loading" role="status">이동 방법을 찾는 중입니다.</p>
          <p v-else-if="route.error" role="alert">{{ route.error }}</p>
          <template v-else-if="route.options">
            <p class="route-best">
              <b>추천 · {{ route.choice.label }} {{ formatMinutes(best?.minutes) }}</b
              ><br />
              {{ route.choice.reason }}
            </p>
            <p class="sub">직선거리 {{ (route.distance / 1000).toFixed(1) }}km</p>
            <p v-if="route.notice" class="sub">{{ route.notice }}</p>
            <ul class="route-options">
              <li
                v-for="option in route.options"
                :key="option.mode"
                :class="{ best: option.mode === route.choice.mode }"
              >
                <b>{{ modeName(option.mode) }}</b> {{ formatMinutes(option.minutes) }} ·
                {{ formatFare(option) }}
                <span class="sub"
                  >(<span v-if="option.source === 'Google Maps'" class="google-maps" translate="no"
                    >Google Maps</span
                  ><template v-else>{{ option.source }}</template
                  >)</span
                >
                <div v-if="option.detail" class="sub">{{ option.detail }}</div>
                <div v-if="option.note" class="sub">{{ option.note }}</div>
              </li>
            </ul>
            <p class="sub">
              요금은 일행 {{ trip.people }}명 전체 기준이고, 택시는 4명마다 1대로 계산합니다.
              "추정"은 직선거리로 어림한 값입니다.
            </p>
            <p v-if="usesOdsay" class="sub">
              <a href="https://www.odsay.com" target="_blank" rel="noopener noreferrer"
                >powered by www.ODsay.com</a
              >
            </p>
          </template>
        </section>

        <section v-else-if="selectedStop" class="map-detail" aria-live="polite">
          <h3>{{ stopName(selectedStop) }}</h3>
          <template v-if="selectedStop.kind === 'lodging'">
            <p>하루는 숙소에서 출발해 숙소로 돌아옵니다.</p>
            <p v-if="moving" class="sub">이날은 아침에 숙소를 옮깁니다.</p>
          </template>
          <template v-else>
            <p class="sub">
              {{ selectedStop.item.start_time }}~{{ selectedStop.item.end_time }}
              <template v-if="selectedStop.item.category">
                · {{ selectedStop.item.category }}</template
              >
            </p>
            <template v-if="provider === 'naver'">
              <p class="map-hours">영업시간 · {{ selectedStop.item.open_hours || '확인 필요' }}</p>
              <ul v-if="selectedStop.item.warnings.length" class="map-warnings">
                <li v-for="warning in selectedStop.item.warnings" :key="warning">
                  {{ warning }}
                </li>
              </ul>
              <p>
                리뷰 · 확인 필요
                <a :href="naverSearch(selectedStop.name)" target="_blank" rel="noopener noreferrer">
                  네이버 지도에서 보기
                </a>
              </p>
            </template>
            <template v-else>
              <p v-if="place.loading" role="status">구글 지도 정보를 불러오는 중입니다.</p>
              <p v-else-if="place.error" role="alert">구글 지도 정보를 불러오지 못했습니다.</p>
              <p v-else-if="place.missing">구글 지도에서 이 장소를 찾지 못했습니다. 확인 필요</p>
              <template v-else-if="place.name">
                <p>
                  ★ {{ place.rating ?? '확인 필요' }}
                  <span v-if="place.count" class="sub">(리뷰 {{ place.count }}개)</span>
                </p>
                <p v-if="place.rating && place.rating < GOOD_RATING" role="status">
                  평점이 {{ GOOD_RATING.toFixed(1) }}보다 낮습니다. 다른 곳도 살펴보세요.
                </p>
                <p v-if="place.open === false" role="alert">
                  일정 시간에 문을 닫는 때가 있습니다. 시간을 옮겨 주세요.
                </p>
                <p v-else-if="place.open === true">일정 시간에 영업합니다.</p>
                <details v-if="place.hours.length">
                  <summary>영업시간</summary>
                  <ul class="map-hours-list">
                    <li v-for="line in place.hours" :key="line">{{ line }}</li>
                  </ul>
                </details>
                <template v-if="place.reviews.length">
                  <!-- Google Maps 정책: 리뷰를 어떤 순서로 골랐는지 알린다. -->
                  <p class="sub">
                    리뷰는 Google Maps가 정한 관련성 순서 그대로 앞의
                    {{ place.reviews.length }}개를 보여 줍니다. 따로 거르거나 다시 정렬하지
                    않습니다.
                  </p>
                  <ul class="map-reviews">
                    <li v-for="(review, index) in place.reviews" :key="index">
                      <img
                        v-if="review.photo"
                        :src="review.photo"
                        alt=""
                        width="24"
                        height="24"
                        referrerpolicy="no-referrer"
                      />
                      <a
                        v-if="review.authorUri"
                        :href="review.authorUri"
                        target="_blank"
                        rel="noopener noreferrer"
                        >{{ review.author }}</a
                      >
                      <span v-else>{{ review.author }}</span>
                      <template v-if="review.rating !== null"> · ★ {{ review.rating }}</template>
                      <template v-if="review.when"> · {{ review.when }}</template>
                      <span v-if="review.translated" class="sub"> · 번역된 리뷰</span>
                      <p v-if="review.text" class="review-text">{{ review.text }}</p>
                      <p v-else class="sub">글 없이 별점만 남긴 리뷰입니다.</p>
                      <details v-if="review.translated" class="review-original">
                        <summary>원문 보기</summary>
                        <p :lang="review.originalLanguage">{{ review.original }}</p>
                      </details>
                      <p v-if="review.uri || review.reportUri" class="review-links sub">
                        <a
                          v-if="review.uri"
                          :href="review.uri"
                          target="_blank"
                          rel="noopener noreferrer"
                          ><span class="google-maps" translate="no">Google Maps</span>에서 이 리뷰
                          보기</a
                        >
                        <a
                          v-if="review.reportUri"
                          :href="review.reportUri"
                          target="_blank"
                          rel="noopener noreferrer"
                          >리뷰 신고</a
                        >
                      </p>
                    </li>
                  </ul>
                </template>
                <p v-else-if="place.count" class="sub">
                  리뷰 글은 <span class="google-maps" translate="no">Google Maps</span>에서 볼 수
                  있습니다.
                </p>
                <p v-else class="sub">아직 리뷰가 없습니다.</p>
                <p v-if="place.uri" class="sub">
                  <a :href="place.uri" target="_blank" rel="noopener noreferrer"
                    ><span class="google-maps" translate="no">Google Maps</span>에서 장소 보기</a
                  >
                </p>
                <!-- Google Maps 정책: 지도 밖에 보여 주는 구글 정보에는 번역하지 않은 출처를 단다. -->
                <p class="google-attribution" translate="no">Google Maps</p>
              </template>
            </template>
          </template>
        </section>

        <h3 class="route-heading">방문 순서</h3>
        <ol class="map-stops">
          <li v-if="lodging">
            <button
              type="button"
              class="link"
              :aria-pressed="selectedStop?.key === lodging.key"
              @click="selectStop(lodging)"
            >
              <span class="badge" :style="{ background: COLORS.lodging }">숙</span>
              {{ lodging.name }} 출발
            </button>
            <div v-if="status === 'unavailable'" class="sub">
              {{ lodging.address?.trim() || '숙소 주소 확인 필요' }}
            </div>
          </li>
          <template v-if="moving">
            <li v-if="moveSegment" class="map-move">
              <button
                type="button"
                class="link"
                :aria-pressed="selectedSegment?.key === moveSegment.key"
                @click="selectSegment(moveSegment)"
              >
                이동 경로 확인 ↗
              </button>
            </li>
            <li>
              <button
                v-if="nightLodging"
                type="button"
                class="link"
                :aria-pressed="selectedStop?.key === nightLodging.key"
                @click="selectStop(nightLodging)"
              >
                <span class="badge" :style="{ background: COLORS.lodging }">숙</span>
                {{ move?.start_time }} {{ move?.title ?? '숙소 이동' }} · {{ nightLodging.name }}
              </button>
              <template v-else>
                <span class="badge" :style="{ background: COLORS.lodging }">숙</span>
                {{ move?.start_time }} {{ move?.title ?? '숙소 이동' }}
                <span class="sub">(새 숙소를 고르지 않음)</span>
              </template>
              <div v-if="status === 'unavailable' && nightLodging" class="sub">
                {{ nightLodging.address?.trim() || '숙소 주소 확인 필요' }}
              </div>
            </li>
          </template>
          <template v-for="stop in stops" :key="stop.key">
            <li v-if="segmentTo(stop)" class="map-move">
              <button
                type="button"
                class="link"
                :aria-pressed="selectedSegment?.key === segmentTo(stop).key"
                @click="selectSegment(segmentTo(stop))"
              >
                이동 경로 확인 ↗
              </button>
            </li>
            <li>
              <button
                v-if="stop.lat !== null"
                type="button"
                class="link"
                :aria-pressed="selectedStop?.key === stop.key"
                @click="selectStop(stop)"
              >
                <span class="badge" :style="{ background: COLORS[stop.kind] }">{{
                  stop.label
                }}</span>
                {{ stop.item.start_time }} {{ stop.name }}
              </button>
              <template v-else>
                <span class="badge" :style="{ background: COLORS[stop.kind] }">{{
                  stop.label
                }}</span>
                {{ stop.item.start_time }} {{ stop.name }}
                <span class="sub">· {{ stop.kind === 'meal' ? '식당 미정' : '위치 미등록' }}</span>
                <template v-if="stop.kind === 'meal'">
                  <button
                    v-if="provider === 'google' && status === 'ready'"
                    type="button"
                    class="link"
                    :disabled="restaurants[stop.id]?.loading"
                    @click="findRestaurants(stop)"
                  >
                    근처 식당 찾기
                  </button>
                  <span v-else class="sub">식당은 관광지 목록의 맛집에서 골라 주세요.</span>
                  <p v-if="restaurants[stop.id]?.error" role="alert">식당을 찾지 못했습니다.</p>
                  <template v-else-if="restaurants[stop.id]?.list">
                    <p v-if="!restaurants[stop.id].list.length" class="sub">
                      식사 시간에 영업하고 평이 좋은 식당이 근처에 없습니다.
                    </p>
                    <ul v-else class="map-restaurants">
                      <li v-for="row in restaurants[stop.id].list" :key="row.id">
                        <a :href="row.uri" target="_blank" rel="noopener noreferrer">{{
                          row.name
                        }}</a>
                        · ★ {{ row.rating }} (리뷰 {{ row.count }}개)
                      </li>
                    </ul>
                    <p class="sub">
                      식사 시간에 영업하고 평점 {{ GOOD_RATING.toFixed(1) }} 이상, 리뷰
                      {{ ENOUGH_REVIEWS }}개 이상인 곳을 평점 높은 순으로 보여 줍니다.
                    </p>
                    <p class="google-attribution" translate="no">Google Maps</p>
                  </template>
                </template>
              </template>
              <div v-if="status === 'unavailable'" class="sub">
                {{ stop.item.address?.trim() || '주소 확인 필요' }}
              </div>
            </li>
          </template>
          <li v-if="lastSegment" class="map-move">
            <button
              type="button"
              class="link"
              :aria-pressed="selectedSegment?.key === lastSegment.key"
              @click="selectSegment(lastSegment)"
            >
              이동 경로 확인 ↗
            </button>
          </li>
          <li v-if="lastSegment">
            <span class="badge" :style="{ background: COLORS.lodging }">숙</span>
            숙소로 돌아가기
          </li>
        </ol>
      </div>
    </div>
  </div>
</template>

<style scoped>
.map-layout {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 22rem), 1fr));
  gap: 1rem;
  align-items: start;
}
.map-canvas {
  height: 28rem;
  border: 1px solid #cbd5e1;
  border-radius: 0.75rem;
  background: #edf3ef;
  overflow: hidden;
}
.map-legend {
  display: flex;
  align-items: center;
  gap: 0.35rem;
}
.dot {
  display: inline-block;
  width: 0.8rem;
  height: 0.8rem;
  border-radius: 50%;
  margin-left: 0.4rem;
}
.map-detail {
  overflow-wrap: anywhere;
  padding: 16px;
  border: 1px solid var(--edge);
  border-top: 4px solid var(--route-color);
  border-radius: 16px;
  background: white;
}
.map-detail h3 {
  margin: 0 0 0.4rem;
  font-size: 1rem;
}
.map-detail p {
  margin: 0.3rem 0;
}
.route-best {
  padding: 0.5rem 0.6rem;
  border-radius: 0.4rem;
  background: #eff6ff;
}
.route-options,
.map-stops,
.map-reviews,
.map-restaurants,
.map-hours-list {
  margin: 0.4rem 0;
  padding: 0;
  list-style: none;
}
.route-options li {
  padding: 0.35rem 0.5rem;
  border-radius: 0.4rem;
}
.route-options li.best {
  outline: 2px solid #dc2626;
}
.map-hours {
  white-space: pre-line;
}
.map-warnings {
  padding-inline-start: 1.2rem;
}
.map-reviews li + li {
  border-top: 1px solid #e2e8f0;
  margin-top: 0.5rem;
  padding-top: 0.5rem;
}
.map-reviews img {
  border-radius: 50%;
  vertical-align: middle;
}
.map-reviews .review-text {
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.map-reviews p {
  margin: 0.25rem 0 0;
}
.review-links {
  display: flex;
  flex-wrap: wrap;
  gap: 0 0.75rem;
}
.review-original summary {
  font-size: 0.85rem;
  cursor: pointer;
}
.route-heading {
  font-size: 1rem;
  margin: 16px 0 12px;
  color: var(--route-color);
}
.map-stops > li {
  position: relative;
  overflow-wrap: anywhere;
}
.map-stops > li:not(.map-move) {
  background: white;
  border: 1px solid var(--edge);
  border-radius: 14px;
  box-shadow: 0 3px #244c3d0b;
  padding: 10px 12px;
}
.map-stops > li:not(.map-move) + li:not(.map-move) {
  margin-top: 10px;
}
.map-stops > li:has(> button[aria-pressed='true']):not(.map-move) {
  border-color: var(--route-color);
  background: color-mix(in srgb, var(--route-color) 8%, white);
}
.map-move {
  margin-left: 25px;
  padding: 4px 0 4px 14px;
  border-left: 2px dashed var(--route-color);
}
.trip-page .map-stops .link {
  min-height: 32px;
  padding: 0;
  background: none;
  border: 0;
  color: inherit;
  text-align: left;
  overflow-wrap: anywhere;
}
.map-stops > li:not(.map-move) > button:first-child {
  width: 100%;
}
.trip-page .map-stops .map-move .link,
.trip-page .map-stops .link:not(:first-child) {
  color: var(--route-color);
  font-size: 0.85rem;
  padding: 4px 8px;
}
.trip-page .map-stops .map-move .link[aria-pressed='true'] {
  background: var(--route-color);
  color: white;
}
.map-stops .link:hover {
  text-decoration: underline;
  text-underline-offset: 4px;
}
.badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-right: 6px;
  width: 1.6rem;
  height: 1.6rem;
  border-radius: 50%;
  color: white;
  font-weight: bold;
  font-size: 0.85rem;
}
</style>
