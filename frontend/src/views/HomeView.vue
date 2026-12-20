<script setup>
import { onMounted, ref } from 'vue'
import HomeHero from '@/components/home/HomeHero.vue'
import client from '@/api/client'

const popular = ref(true)
function useHighlights(url, params) {
  const rows = ref([]),
    loading = ref(false),
    failed = ref(false)
  async function load() {
    loading.value = true
    failed.value = false
    try {
      let { data } = await client.get(url, { params })
      if (params?.order === 'popular') {
        popular.value = data.results.length > 0
        if (!popular.value) {
          data = (await client.get(url)).data
        }
      }
      rows.value = data.results.slice(0, 3)
    } catch {
      failed.value = true
    } finally {
      loading.value = false
    }
  }
  onMounted(load)
  return { rows, loading, failed, load }
}
const {
  rows: cities,
  loading: cityLoading,
  failed: cityError,
  load: reloadCities,
} = useHighlights('/destinations/', { order: 'popular' })
const {
  rows: courses,
  loading: courseLoading,
  failed: courseError,
  load: reloadCourses,
} = useHighlights('/courses/')
</script>
<template>
  <div class="home">
    <HomeHero />
    <div class="content">
      <section>
        <header>
          <h2>{{ popular ? '인기 여행지' : '여행지 둘러보기' }}</h2>
          <RouterLink to="/places">관광지 찾기 →</RouterLink>
        </header>
        <p v-if="cityLoading" role="status">인기 여행지를 불러오는 중입니다.</p>
        <p v-else-if="cityError" role="alert">
          여행지를 불러오지 못했어요. <button @click="reloadCities">다시 시도</button>
        </p>
        <p v-else-if="!cities.length">아직 등록된 여행지가 없어요.</p>
        <template v-else>
          <p v-if="popular" class="hint">도시별 관광지 관심 등록 수를 합산한 순서예요.</p>
          <div class="grid">
            <RouterLink
              class="card city"
              v-for="(city, index) in cities"
              :key="city.id"
              :to="{ name: 'places', query: { destination: city.id } }"
            >
              <svg
                class="postcard"
                viewBox="0 0 160 90"
                preserveAspectRatio="xMidYMid slice"
                aria-hidden="true"
                shape-rendering="crispEdges"
              >
                <circle :cx="105 - index * 24" cy="30" r="14" fill="#ffe5a4" />
                <path fill="#ffffffaa" d="M12 23h8v-4h8v-3h8v4h6v3h5v2H12z" />
                <path
                  fill="#528779"
                  d="M0 40h15v5h12v4h12v7h16v-4h10v-6h10v-6h10v6h10v5h16v-7h10v-5h10v-4h15v5h14v50H0z"
                />
                <path fill="#346556" d="M0 52h20v7h18v6h47v-4h17v-4h20v-5h18v-5h20v43H0z" /></svg
              ><img
                v-if="city.image_url"
                :src="city.image_url"
                alt=""
                loading="lazy"
                @error="$event.target.hidden = true"
              /><span v-if="popular" class="rank">0{{ index + 1 }}</span
              ><strong>{{ city.name }}</strong
              ><span>{{ city.country_code }}</span>
            </RouterLink>
          </div>
        </template>
      </section>
      <section>
        <header>
          <h2>새로 올라온 공개 코스</h2>
          <RouterLink to="/courses">전체 보기 →</RouterLink>
        </header>
        <p v-if="courseLoading" role="status">코스를 불러오는 중입니다.</p>
        <p v-else-if="courseError" role="alert">
          코스를 불러오지 못했어요. <button @click="reloadCourses">다시 시도</button>
        </p>
        <p v-else-if="!courses.length">
          아직 공개한 코스가 없어요. <RouterLink to="/trips">내 여행 보기</RouterLink>
        </p>
        <div class="grid" v-else>
          <RouterLink
            class="card course"
            v-for="course in courses"
            :key="course.id"
            :to="'/courses/' + course.id"
          >
            <span
              >{{ course.destination_name || '여행 코스' }} ·
              {{ course.nickname || '여행자' }}</span
            >
            <strong>{{ course.title }}</strong>
            <span>{{ course.start_date }} ~ {{ course.end_date }}</span>
          </RouterLink>
        </div>
      </section>
    </div>
    <footer>
      <h2>당신의 다음 모험은 어디인가요?</h2>
      <RouterLink to="/trips/new">여행 시작하기 →</RouterLink>
    </footer>
  </div>
</template>
<style scoped>
:global(body:has(.home)) {
  --gutter: max(6vw, calc((100vw - 1380px) / 2));
  background: #f8f7f2;
  color: #24332e;
  font-family: Pretendard, 'Malgun Gothic', sans-serif;
}
:global(.page:has(.home)) {
  max-width: none;
  padding: 0;
}
:global(body:has(.home) .site-header) {
  position: sticky;
  top: 0;
  z-index: 5;
  background: #fffef8;
  padding: 16px var(--gutter);
  border: 0;
  box-shadow: 0 2px 12px #204d3810;
  color: #244c3d;
  column-gap: 5vw;
}
:global(body:has(.home) .brand) {
  font-size: 28px;
  font-weight: 900;
  letter-spacing: -0.06em;
}
:global(body:has(.home) .brand:after) {
  content: ' PUMJA';
  font: bold 13px monospace;
  letter-spacing: 0.08em;
}
:global(body:has(.home) .menu) {
  flex: 1 1 520px;
  align-items: center;
  gap: 10px 2vw;
  font-weight: 600;
  font-size: 15px;
}
:global(body:has(.home) .menu a:nth-child(4)) {
  margin-left: auto;
}
:global(body:has(.home) .menu a:last-child) {
  padding: 8px 18px;
  background: #244c3d;
  color: white;
  border-radius: 30px;
}
:global(body:has(.home) .menu a:hover) {
  text-decoration-color: #e9b949;
  text-underline-offset: 7px;
}
.home {
  word-break: keep-all;
  overflow-wrap: anywhere;
}
.home a {
  text-decoration: none;
  color: #244c3d;
  font-weight: bold;
}
.home :deep(:focus-visible) {
  outline: 3px solid #b35815;
  outline-offset: 4px;
}
.content {
  margin: 0 var(--gutter);
}
section {
  margin: 65px 0 90px;
}
section header,
footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 14px;
}
h2 {
  font-size: clamp(24px, 2vw, 38px);
  letter-spacing: -0.055em;
  margin: 0;
  color: #1e4237;
}
.hint {
  color: #50665c;
  margin: 4px 0;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 255px), 1fr));
  gap: 24px;
  margin-top: 24px;
}
.card {
  border-radius: 20px;
  display: flex;
  position: relative;
  overflow: hidden;
  padding: 28px;
  gap: 12px;
  transition: transform 0.25s;
  background: white;
}
.card:hover {
  transform: translateY(-5px);
}
.card strong {
  font-size: 22px;
  letter-spacing: -0.04em;
}
.home .city {
  background: #346556;
  color: white;
  align-items: end;
  min-height: 170px;
  isolation: isolate;
}
.city:nth-child(2) .postcard {
  background: #edb995;
  transform: scaleX(-1);
}
.city:nth-child(3) .postcard {
  background: #b9c6e0;
}
.postcard {
  background: #a8d6df;
}
.postcard,
.city img,
.city:before {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  z-index: -2;
  transition: transform 0.4s;
}
.city:hover img {
  transform: scale(1.06);
}
.city:before {
  content: '';
  background: linear-gradient(transparent 20%, #0a2c28dd);
  z-index: -1;
}
.city strong {
  font-size: 28px;
  line-height: 1;
}
.rank {
  position: absolute;
  top: 20px;
  background: #ffe298;
  color: #244c3d;
  padding: 4px 12px;
  border-radius: 6px;
}
.course {
  flex-direction: column;
  border: 1px solid #e2e6da;
}
.course span {
  font-size: 14px;
  color: #52665e;
}
.course span:last-child {
  margin-top: auto;
  border-top: 2px dashed #dae4dd;
  padding-top: 16px;
  font-family: monospace;
}
.course:before {
  content: '✦';
  color: #b87d14;
  font-size: 24px;
  position: absolute;
  right: 22px;
  top: 18px;
}
footer {
  background: #244c3d;
  padding: 5% var(--gutter);
}
footer h2 {
  color: white;
}
.home footer a {
  padding: 15px 24px;
  border-radius: 12px;
  background: #f4c65d;
}
</style>
