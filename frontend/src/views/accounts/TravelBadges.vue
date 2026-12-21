<script setup>
import { computed, onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useWardrobe } from '@/stores/wardrobe'
import BerryCloset from './BerryCloset.vue'
const wardrobe = useWardrobe()
const { badges, loading, failed } = storeToRefs(wardrobe)
const earned = computed(() => badges.value.filter((b) => b.earned).length)
const next = computed(
  () =>
    badges.value
      .filter((b) => !b.earned && b.value !== null)
      .sort((a, b) => b.value / b.target - a.value / a.target)[0],
)

onMounted(wardrobe.load)

// 16칸 격자로 그린 도장과 안쪽 무늬
const art = {
  flag: ['#ee875f', 'M3 1h2v1h9v7H5v6H3z', 'M5 2h3v7H5z'],
  heart: ['#e87774', 'M3 2h4v2h2V2h4v2h2v5h-2v2h-2v2H9v2H7v-2H5v-2H3V9H1V4h2z', 'M4 4h2v2H4z'],
  map: ['#78c4ab', 'M1 3h4V2h2v1h3v1h2V3h3v10h-3v1h-2v-1H6v-1H4v1H1z', 'M5 3h2v9H5zM10 4h2v9h-2z'],
  bag: ['#f2b549', 'M5 1h6v2h2v3h2v8H1V6h2V3h2z', 'M6 2h4v2H6zM4 8h8v4H4z'],
  pen: [
    '#eca361',
    'M10 1h3v2h2v3h-2v2h-2v2H9v2H7v2H2V9h2V7h2V5h2V3h2z',
    'M8 4h2v2h2v2h-2V6H8zM3 10h2v2H3z',
  ],
  star: [
    '#ffc647',
    'M7 1h2v3h2v2h4v2h-2v2h-2v2h1v3h-2v-1H6v1H4v-3h1v-2H3V8H1V6h4V4h2z',
    'M6 6h2v2H6z',
  ],
  sign: [
    '#73b9e1',
    'M7 1h2v2h4v1h2v2h-2v1H9v1h4v4H9v3H7v-3H3v-1H1V9h2V8h4V7H3V3h4z',
    'M5 4h6v1H5zM5 9h6v1H5z',
  ],
  case: ['#bc9adb', 'M5 2h6v3h3v1h1v7H1V6h1V5h3z', 'M6 3h4v2H6zM4 6h2v7H4zM10 6h2v7h-2z'],
}
</script>
<template>
  <section class="collection" aria-labelledby="badge-title">
    <div class="heading">
      <h2 id="badge-title">여행 업적</h2>
      <strong v-if="badges.length">{{ earned }} / {{ badges.length }} 달성</strong>
    </div>
    <p v-if="loading" role="status">여행 기록을 확인하고 있어요.</p>
    <p v-else-if="failed" role="alert">
      업적을 불러오지 못했어요. <button type="button" @click="wardrobe.load()">다시 시도</button>
    </p>
    <template v-else>
      <div class="rail" aria-hidden="true">
        <span v-for="b in badges.length" :key="b" :class="{ filled: b <= earned }"></span>
      </div>
      <BerryCloset />
      <ul>
        <li v-for="b in badges" :key="b.id" :class="{ earned: b.earned }">
          <RouterLink :to="b.to">
            <svg viewBox="0 0 16 16" shape-rendering="crispEdges" aria-hidden="true">
              <path :d="art[b.id][1]" :fill="art[b.id][0]" stroke="#28483c" stroke-width="1" />
              <path :d="art[b.id][2]" fill="#fff7cf" />
            </svg>
            <b>{{ b.title }}</b>
            <small>{{ b.goal }}</small>
            <span>{{
              b.earned
                ? '✓ 달성'
                : b.value === null
                  ? '기록 확인 필요'
                  : b.id === 'bag'
                    ? b.value + '%'
                    : b.value + ' / ' + b.target
            }}</span>
          </RouterLink>
        </li>
      </ul>
      <div class="mission" v-if="next">
        <strong>다음 도전</strong><RouterLink :to="next.to">{{ next.goal }} →</RouterLink>
      </div>
      <div class="mission" v-else-if="earned === badges.length">
        ★ 베리의 단짝! 모든 여행 업적을 달성했어요.
      </div>
      <p class="hint">
        현재 남아 있는 기록으로 계산해요. 준비물은 이 브라우저에서 저장한 기록만 반영돼요.
      </p>
    </template>
  </section>
</template>
<style scoped>
.collection {
  margin-bottom: 26px;
}
.heading,
.mission,
.rail {
  display: flex;
  align-items: center;
  gap: 10px;
}
.heading {
  justify-content: space-between;
  color: var(--pine);
}
h2 {
  font-size: 22px;
  margin: 0;
  letter-spacing: -0.04em;
}
.heading strong {
  font-size: 14px;
}
.rail {
  gap: 5px;
  margin: 10px 0 16px;
}
.rail span {
  height: 7px;
  border-radius: 3px;
  background: #e8ebe7;
  flex: 1;
}
.rail .filled {
  background: #508569;
}
ul {
  padding: 0;
  display: grid;
  list-style: none;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin: 0;
}
li a {
  display: flex;
  align-items: center;
  flex-direction: column;
  height: 100%;
  box-sizing: border-box;
  gap: 3px;
  padding: 14px 4px 12px;
  border: 1px dashed #c6d1cc;
  background: #f7f8f6;
  border-radius: 16px;
  text-decoration: none;
  text-align: center;
}
li svg {
  width: 38px;
  margin: 3px 0 6px;
  filter: grayscale(1);
  opacity: 0.48;
}
li small {
  color: #53675e;
  font-size: 13px;
  flex: 1;
  word-break: keep-all;
}
li span {
  border-radius: 12px;
  background: #e7ebe8;
  color: #506459;
  font-size: 12px;
  font-weight: 700;
  margin-top: 5px;
  padding: 2px 12px;
}
.earned a {
  border: 1px solid #ead9ae;
  background: linear-gradient(#fff6dd, #fffdf8);
}
.earned svg {
  filter: none;
  opacity: 1;
}
.earned span {
  background: #e0efdc;
  color: #23583d;
}
li a:hover {
  border-color: var(--pine);
}
.mission {
  margin-top: 14px;
  padding: 13px 16px;
  border-radius: 12px;
  background: var(--sage);
  font-size: 14px;
  flex-wrap: wrap;
}
.mission a {
  margin-left: auto;
}
.hint {
  font-size: 13px;
  color: #52675e;
  margin: 10px 0;
}
@media (prefers-reduced-motion: no-preference) {
  li a:is(:hover, :focus-visible) svg {
    animation: bounce 0.4s ease-out;
  }
  @keyframes bounce {
    50% {
      transform: translateY(-5px) rotate(7deg);
    }
  }
}
@media (max-width: 760px) {
  ul {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
