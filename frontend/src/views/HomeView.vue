<script setup>
import { onMounted, ref } from 'vue'
import client from '@/api/client'
import { placeText } from '@/views/trips/stays'

function useHighlights(url, params) {
  const rows = ref([]),
    loading = ref(false),
    failed = ref(false)
  async function load() {
    loading.value = true
    failed.value = false
    try {
      const { data } = await client.get(url, { params })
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
    <header class="intro">
      <p>품자 · 맞춤 여행 설계</p>
      <h1>어디로 떠나고 싶으세요?</h1>
      <p>정해 둔 날짜와 여행 취향을 알려 주세요. 여행지부터 하루 일정까지 함께 계획해요.</p>
      <RouterLink class="start" to="/trips/new">여행 시작하기 →</RouterLink>
    </header>
    <section>
      <header>
        <h2>인기 여행지</h2>
        <RouterLink to="/places">관광지 찾기 →</RouterLink>
      </header>
      <p v-if="cityLoading" role="status">인기 여행지를 불러오는 중입니다.</p>
      <p v-else-if="cityError" role="alert">
        여행지를 불러오지 못했어요. <button @click="reloadCities">다시 시도</button>
      </p>
      <p v-else-if="!cities.length">
        아직 관심 등록된 관광지가 없어요. 마음에 드는 관광지를 저장해 보세요.
      </p>
      <template v-else>
        <p class="hint">도시별 관광지 관심 등록 수를 합산한 순서예요.</p>
        <div class="grid">
          <RouterLink
            class="card city"
            v-for="(city, index) in cities"
            :key="city.id"
            :to="{ name: 'places', query: { destination: city.id } }"
          >
            <span class="rank">0{{ index + 1 }}</span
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
          <span>{{ placeText(course) }} · {{ course.nickname || '여행자' }}</span>
          <strong>{{ course.title }}</strong>
          <span>{{ course.start_date }} ~ {{ course.end_date }}</span>
        </RouterLink>
      </div>
    </section>
  </div>
</template>
<style scoped>
.home {
  color: #192d29;
  padding-bottom: 3rem;
  overflow-wrap: anywhere;
}
a {
  color: #155e52;
  text-underline-offset: 4px;
}
.intro {
  background: linear-gradient(115deg, #e2f3ed, #f3f8ed);
  border-radius: 1.25rem;
  padding: clamp(1.25rem, 5vw, 3.5rem);
}
.intro p {
  margin: 0;
  color: #365e56;
}
.intro p:first-child {
  font-weight: 700;
}
h1 {
  line-height: 1.25;
  font-size: clamp(1.8rem, 4vw, 3rem);
  margin: 0.7rem 0;
}
.start {
  display: inline-block;
  margin-top: 1.45rem;
  padding: 0.78rem 1.2rem;
  border-radius: 0.6rem;
  background: #155e52;
  color: white;
  text-decoration: none;
  font-weight: bold;
}
section {
  margin-top: 2.4rem;
}
section header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  flex-wrap: wrap;
}
h2 {
  margin: 0;
  font-size: 1.35rem;
}
.hint,
.card span {
  font-size: 0.9rem;
  color: #4d655f;
}
.hint {
  margin: 0.35rem 0;
}
.grid {
  display: grid;
  gap: 1rem;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-top: 1rem;
}
.card {
  display: flex;
  gap: 0.6rem;
  border: 1px solid #cfdfda;
  border-radius: 0.85rem;
  padding: 1.15rem;
  text-decoration: none;
  color: inherit;
}
.card:hover,
.card:focus-visible {
  border-color: #155e52;
  background: #f4faf7;
}
.card strong {
  font-size: 1.12rem;
}
.city {
  align-items: center;
}
.city .rank {
  font-weight: bold;
  color: #155e52;
  background: #e2f3ed;
  border-radius: 50%;
  padding: 0.55rem;
}
.course {
  flex-direction: column;
}
.course span:last-child {
  margin-top: auto;
}
@media (max-width: 800px) {
  .grid {
    grid-template-columns: 1fr;
  }
}
</style>
