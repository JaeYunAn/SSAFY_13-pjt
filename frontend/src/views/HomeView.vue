<script setup>
import { onMounted, ref } from 'vue'
import client from '@/api/client'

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
const tip = ref(0)
const tips = [
  '안녕, 나는 베리야! 날짜와 취향을 알려 주면 어울리는 여행지를 추천해 줄게.',
  '이미 정한 여행지가 있어? 여행을 시작할 때 직접 고를 수도 있어.',
  '어디로 떠날지 고민된다면 아래 인기 여행지와 공개 코스를 둘러봐!',
]
</script>
<template>
  <div class="home">
    <header class="intro">
      <div class="scene">
        <svg
          preserveAspectRatio="xMidYMid slice"
          viewBox="0 0 160 96"
          role="img"
          aria-label="산과 호수 앞에서 백팩을 메고 기다리는 러시안블루 아기 고양이 베리"
          shape-rendering="crispEdges"
        >
          <defs>
            <g id="pine">
              <path fill="#70503a" d="M-1 0v-9h3v9z" />
              <path fill="#24685b" d="M-7-4v-4h2v-4h2v-5h2v-4h3v4h2v5h2v4h2v4z" />
              <path fill="#54a570" d="M-6-7v-1h2v-5h2v-4h2v-3h1v8h2v3h-4v2z" />
            </g>
            <path id="cloud" fill="#fffdf2" d="M0 0v-3h4v-3h5v-4h9v3h4v4h5v3z" />
            <g id="daisy">
              <path fill="ivory" d="M0 0h2v2h2v2h-2v2h-2v-2h-2v-2h2z" />
              <path fill="#ffa934" d="M0 2h2v2h-2z" />
            </g>
          </defs>
          <path fill="#afd7df" d="M0 0h160v96H0z" />
          <use href="#cloud" x="12" y="22" />
          <use href="#cloud" x="113" y="13" />
          <use href="#cloud" x="141" y="30" />
          <path
            fill="#72bbc0"
            d="M0 49V36h8v-6h9v6h6v6h9v-5h6v-6h6v-6h12v6h6v6h6v5h28v-5h9v-5h9v-6h10v6h6v6h9v5h21v10H0z"
          />
          <path fill="#4a9c88" d="M0 40h12v4h13v4h20v-4h12v-4h17v5h44v-4h9v-5h16v-5h17v24H0z" />
          <path fill="#63c5dd" d="M0 53h160v20H0z" />
          <path stroke="#ddfff7" d="M0 54h160M31 58h12m4 0h4M20 62h14m8 3h14m51-5h21" />
          <path fill="#78b964" d="M0 57h16v6h9v5h85v-4h20v-7h30v39H0z" />
          <use
            v-for="x in [6, 18, 138, 154]"
            :key="x"
            href="#pine"
            :transform="'translate(' + x + ' ' + ((x % 5) + 65) + ') scale(1.55)'"
          />
          <path fill="#a2bf90" d="M0 72h32v-3h91v3h37v24H0z" />
          <path
            fill="#f9d88c"
            d="M55 96v-5h8v-5h9v-4h6v-6h-12v-5h-15v-2h34v3h11v8h10v6h-7v5h-5v5z"
          />
          <path fill="#76ae5b" d="M56 77h55v4H56z" />
          <use
            v-for="x in [3, 12, 28, 39, 49, 117, 127, 145, 155]"
            :key="x"
            href="#daisy"
            :x="x"
            :y="73 + ((x * 7) % 17)"
          />
          <defs>
            <pattern id="gingham" width="6" height="6" patternUnits="userSpaceOnUse">
              <rect width="6" height="6" fill="#fffce5" />
              <path fill="#f6cf53" d="M0 0h3v6H0zM3 3h3v3H3z" />
              <rect width="3" height="3" y="3" fill="#dfa437" />
            </pattern>
            <g id="eye">
              <path fill="#172234" d="M0 0h8v2h1v6H7v2H1V8h-2V2h1z" />
              <path fill="#b1c98b" d="M0 2h8v5H6v2H2V7H0z" />
              <path fill="#101c2b" d="M2 1h4v6H2z" />
              <path fill="white" d="M2 2h2v2H2z" />
            </g>
          </defs>
          <g stroke="#26354a" stroke-width="2" fill="#64758b">
            <path d="M72 79H58v-2h-5v-4h-3V63h3v-2h3v6h-1v4h4v2h13z" />
            <g fill="#c36c37">
              <path d="M83 58h5v-4h8v4h4v3h2v12h-3v2H83z" />
              <path fill="#eea64b" d="M88 58h12v3h2v5H88z" />
              <path fill="#ffd881" d="M94 64h3v5h-3z" />
              <path fill="#de8d42" d="M97 69h7v5h-7z" />
            </g>
            <path d="M69 60h19v19h-8v-4h-3v4h-8z" />
            <path fill="#96a6b7" stroke="none" d="M72 68h12v5H72z" />
            <path fill="#df8b3c" d="M66 60h5v11h-5zm19 0h5v11h-5z" />
            <path fill="url(#gingham)" d="M69 59h18v6h-4v3h-3v2h-4v-2h-3v-3h-4z" />
            <g transform="translate(-4 -4) scale(1.05)">
              <g class="berry">
                <path
                  d="M58 42V20h4v3h4v3h4v4h16v-4h4v-3h4v-3h4v22h2v10h-4v4h-6v3h-6v2H72v-2h-6v-3h-6v-4h-4V42z"
                />
                <g stroke="none">
                  <path
                    fill="#c19399"
                    d="M61 26h2v3h3v3h2v2h-4v3h-3zM95 26h-2v3h-3v3h-2v2h4v3h3z"
                  />
                  <path fill="#8596aa" d="M60 42v-4h5v-3h6v-3h14v3h5v2H76v2H65v3z" />
                  <use href="#eye" x="63" y="41" />
                  <use href="#eye" x="85" y="41" />
                  <path fill="#99a8b8" d="M69 53h5v-2h8v2h5v3h-5v2h-8v-2h-5z" />
                  <path fill="#202938" d="M75 51h6v2h-2v2h-2v-2h-2z" />
                  <path
                    stroke="#37465a"
                    stroke-width="1"
                    d="M65 51l-12-2m12 5-11 2m37-5 12-2m-12 5 11 2"
                  />
                </g>
              </g>
            </g>
            <path d="M66 66h5v6h-7v-4h2zm19 0h5v2h2v4h-7z" />
          </g>
        </svg>
        <button
          class="hintBtn"
          @click="tip = (tip + 1) % tips.length"
          aria-label="베리의 다음 여행 팁"
        >
          베리의 팁 ▶
        </button>
      </div>
      <div class="panel">
        <span class="level">★ STAGE 01 · 여행 준비</span>
        <h1>내 여행 취향 찾기</h1>
        <p aria-live="polite">{{ tips[tip] }}</p>
        <div class="actions">
          <RouterLink class="start" to="/trips/new">▶ 여행 시작하기</RouterLink>
          <RouterLink class="resume" to="/trips">내 여행 이어하기</RouterLink>
        </div>
      </div>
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
          <span
            >{{ course.destination_name || '여행 코스' }} · {{ course.nickname || '여행자' }}</span
          >
          <strong>{{ course.title }}</strong>
          <span>{{ course.start_date }} ~ {{ course.end_date }}</span>
        </RouterLink>
      </div>
    </section>
  </div>
</template>
<style scoped>
.home {
  color: #26354a;
  padding-bottom: 3rem;
  overflow-wrap: anywhere;
  word-break: keep-all;
}
:global(body:has(.home)) {
  background: repeating-conic-gradient(#f5f4ec 0 25%, #faf9f3 0 50%) 0 0/36px 36px;
}
a {
  color: #184e46;
  text-underline-offset: 4px;
  font-weight: bold;
}
.intro,
.card,
.start,
.resume,
.hintBtn {
  border: 3px solid #26354a;
  box-shadow: 0 5px #26354a;
  border-radius: 10px;
  background: #fffdf6;
}
.intro {
  display: grid;
  grid-template-columns: 46% 54%;
  overflow: hidden;
}
.scene {
  grid-column: 2;
  grid-row: 1;
  position: relative;
  border-left: 3px solid #26354a;
  overflow: hidden;
}
svg {
  display: block;
  width: 100%;
  height: 100%;
  position: absolute;
  object-fit: cover;
  background: linear-gradient(#afd7df 50%, #a2bf90 50%);
}
.panel {
  grid-row: 1;
  padding: clamp(24px, 4vw, 46px) 7%;
  align-self: center;
}
.level {
  font: bold 15px monospace;
  color: #22645c;
  letter-spacing: 1px;
}
h1 {
  font-size: clamp(24px, 3.6vw, 46px);
  letter-spacing: -0.06em;
  margin: 12px 0 0;
  line-height: 1.3;
  text-shadow: 2px 3px #b5ddc9;
}
.panel p {
  min-height: 3.2em;
  margin: 16px 0 22px;
  max-width: 21em;
}
.actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}
.start,
.resume,
.hintBtn {
  padding: 10px 14px;
  text-decoration: none;
  color: #24383c;
  box-shadow: 0 3px #26354a;
}
.start {
  background: #f3c352;
}
.hintBtn {
  position: absolute;
  right: 12px;
  bottom: 14px;
  font-weight: bold;
  cursor: pointer;
  padding: 6px 10px;
  border-width: 2px;
}
.actions a:hover,
.hintBtn:hover,
.card:hover {
  transform: translateY(-2px);
  background: #ffe199;
}
@media (prefers-reduced-motion: no-preference) {
  .berry {
    animation: bob 2s steps(2) infinite;
  }
}
@keyframes bob {
  50% {
    transform: translateY(-2px);
  }
}
@media (max-width: 820px) {
  .intro {
    display: flex;
    flex-direction: column;
  }
  .scene {
    aspect-ratio: 160/96;
    border: 0;
    border-bottom: 3px solid #26354a;
  }
  .panel {
    width: 100%;
    box-sizing: border-box;
    text-align: center;
    padding: 22px 10px 28px;
  }
  .panel p {
    margin: 10px auto 14px;
  }
  .actions {
    justify-content: center;
    font-size: 14px;
  }
  .actions a {
    padding: 9px;
  }
  h1 {
    font-size: 30px;
  }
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
  border-width: 2px;
  box-shadow: 0 3px #26354a;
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
  background: #ffda72;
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
