<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import BerryCat from '@/components/home/BerryCat.vue'
// 커뮤니티 머리말과 분류 칸. 글 목록과 여행 코스 목록이 함께 쓴다.
const props = defineProps({ tab: { type: String, default: '전체' } })
const route = useRoute()
// 글 분류를 바꿀 때는 검색어를 그대로 둔다.
const q = computed(() => (route.name === 'community' && route.query.q) || '')
const tabs = computed(() => [
  ...['전체', '자유', '후기'].map((name) => ({
    name,
    to: {
      name: 'community',
      query: { ...(name !== '전체' && { category: name }), ...(q.value && { q: q.value }) },
    },
  })),
  { name: '여행 코스', to: { name: 'courses' } },
])
</script>
<template>
  <header class="journal">
    <div>
      <small>TRAVEL JOURNAL</small>
      <h1>커뮤니티</h1>
    </div>
    <div class="journal-art" aria-hidden="true">
      <svg
        viewBox="0 0 96 64"
        fill="#fffdf5"
        stroke="#315344"
        stroke-width="3"
        stroke-linejoin="round"
      >
        <path d="M6 6H80V44H42L29 56V44H6Z" />
        <path
          fill="#ec926b"
          stroke="none"
          d="M31 17h9v4h5v-4h9v10h-4v4h-4v4h-7v-4h-4v-4h-4z"
        /></svg
      ><BerryCat curious />
    </div>
    <RouterLink class="primary" to="/community/new">＋ 글쓰기</RouterLink>
  </header>
  <div class="row spread filters">
    <nav class="row tabs" aria-label="커뮤니티 분류">
      <RouterLink
        v-for="item in tabs"
        :key="item.name"
        :to="item.to"
        :aria-current="props.tab === item.name ? 'page' : undefined"
        >{{ item.name }}</RouterLink
      >
    </nav>
    <slot />
  </div>
</template>

<style scoped>
.journal {
  display: flex;
  align-items: center;
  gap: 24px;
  margin: 0 0 26px;
  padding: 18px 4%;
  border-radius: 22px;
  background: linear-gradient(105deg, #fff0d2, #f7edd9);
}
.journal small {
  font: 700 13px var(--site-font);
  letter-spacing: 0.15em;
  color: #79572e;
}
.page .journal h1 {
  margin: 2px 0;
}
.journal-art {
  display: flex;
  align-items: flex-start;
  margin-left: auto;
}
.journal-art svg:first-child {
  width: 70px;
  margin: 4px -6px 0 0;
}
.journal-art svg:last-child {
  width: 82px;
}
.tabs {
  gap: 8px;
  flex-wrap: wrap;
}
.tabs a {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  min-width: 68px;
  min-height: 42px;
  padding: 0.5rem 0.95rem;
  border: 1px solid #94a3b8;
  border-radius: 24px;
  background: white;
  color: inherit;
  font-weight: 700;
  text-decoration: none;
}
.tabs a:hover {
  border-color: var(--blue);
}
.tabs a[aria-current='page'] {
  background: var(--blue);
  border-color: var(--blue);
  color: white;
}
@media (max-width: 720px) {
  .journal-art {
    display: none;
  }
  .journal {
    justify-content: space-between;
    gap: 6px;
  }
  .tabs a {
    min-width: 0;
    padding: 8px 12px;
  }
}
</style>
