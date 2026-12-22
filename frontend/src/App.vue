<script setup>
import RewardNotice from '@/components/RewardNotice.vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()

// 상세 화면과 작성 화면에서도 소속 메뉴를 표시한다.
function inSection(path) {
  return route.path.startsWith(path + '/')
}
</script>

<template>
  <header class="site-header">
    <RouterLink class="brand" :to="{ name: 'home' }">품자 <span>PUMJA</span></RouterLink>
    <nav class="menu" aria-label="주요 메뉴">
      <RouterLink
        :aria-current="
          inSection('/places') ? 'location' : route.path === '/places' ? 'page' : undefined
        "
        :to="{ name: 'places' }"
        >관광지</RouterLink
      >
      <RouterLink
        :aria-current="
          inSection('/community') ? 'location' : route.path === '/community' ? 'page' : undefined
        "
        :to="{ name: 'community' }"
        >커뮤니티</RouterLink
      >
      <template v-if="auth.isLoggedIn">
        <RouterLink
          :aria-current="
            inSection('/trips') ? 'location' : route.path === '/trips' ? 'page' : undefined
          "
          :to="{ name: 'trips' }"
          >내 여행</RouterLink
        >
        <RouterLink :to="{ name: 'likes' }">관심 관광지</RouterLink>
        <RouterLink :to="{ name: 'profile' }">프로필</RouterLink>
      </template>
      <template v-else>
        <RouterLink :to="{ name: 'login' }">로그인</RouterLink>
        <RouterLink :to="{ name: 'signup' }">회원가입</RouterLink>
      </template>
    </nav>
  </header>

  <main class="page" :class="{ wide: route.name === 'home', 'trip-list': route.name === 'trips' }">
    <RouterView />
  </main>
  <!-- Google Maps Platform 약관에 따라 Google 지도 기능을 쓴다는 것과 적용되는 약관을 알린다. -->
  <footer class="site-footer">
    <p>
      품자의 해외 지도, 장소 정보, 숙소 사진은 Google 지도 기능을 씁니다. 이 기능에는
      <a href="https://maps.google.com/help/terms_maps/" target="_blank" rel="noopener noreferrer"
        >Google 지도 추가 약관</a
      >과
      <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer"
        >Google 개인정보처리방침</a
      >이 적용됩니다.
    </p>
  </footer>
  <RewardNotice />
</template>

<style src="./theme.css"></style>
<style scoped>
.site-header {
  display: flex;
  align-items: center;
  gap: 12px 5vw;
  flex-wrap: wrap;
  position: sticky;
  top: 0;
  z-index: 20;
  background: #fffef8;
  padding: 16px var(--gutter);
  box-shadow: 0 2px 12px #204d3810;
  color: var(--pine);
}
.brand {
  font-size: 28px;
  font-weight: 800;
  letter-spacing: -0.06em;
  white-space: nowrap;
}
.brand span {
  font: 700 13px var(--site-font);
  letter-spacing: 0.08em;
}
.site-header a {
  color: inherit;
  text-decoration: none;
}
.menu {
  display: flex;
  align-items: center;
  flex: 1 1 580px;
  flex-wrap: wrap;
  gap: 10px 2vw;
  font-weight: 700;
  font-size: 15px;
}
.menu a {
  position: relative;
  padding: 8px 0;
  white-space: nowrap;
}
.menu a:nth-child(4) {
  margin-left: auto;
}
.menu a:last-child {
  padding: 8px 18px;
  background: var(--pine);
  color: white;
  border-radius: 30px;
}
.menu a::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 3px;
  border-radius: 4px;
  background: var(--gold);
  transform: scaleX(0);
}
.menu a:last-child::after {
  left: 18px;
  right: 18px;
  bottom: 4px;
}
.menu a:is(:hover, :focus-visible, [aria-current])::after {
  transform: scaleX(1);
}
@media (prefers-reduced-motion: no-preference) {
  .menu a::after {
    transition: transform 0.18s;
  }
}
.page {
  max-width: 1080px;
  margin: 0 auto;
  padding: 32px 24px 64px;
}
.page.wide {
  max-width: none;
  padding: 0;
}
.site-footer {
  padding: 20px var(--gutter) 28px;
  border-top: 1px solid var(--edge);
  font-size: 13px;
  color: #586b63;
  text-align: center;
  word-break: keep-all;
  overflow-wrap: anywhere;
}
.site-footer p {
  margin: 0;
}
.site-footer a {
  color: var(--pine);
  font-weight: 700;
}
@media (max-width: 850px) {
  .site-header {
    position: static;
    padding: 12px 20px;
  }
  .menu {
    gap: 4px 16px;
  }
  .menu a:nth-child(4) {
    margin-left: 0;
  }
  .page:not(.wide) {
    padding: 20px 16px 48px;
  }
}
</style>
