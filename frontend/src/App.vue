<script setup>
import { RouterLink, RouterView } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
</script>

<template>
  <header class="site-header">
    <RouterLink class="brand" :to="{ name: 'home' }">품자</RouterLink>
    <nav class="menu" aria-label="주요 메뉴">
      <RouterLink :to="{ name: 'places' }">관광지</RouterLink>
      <RouterLink :to="{ name: 'courses' }">여행 코스</RouterLink>
      <RouterLink :to="{ name: 'community' }">커뮤니티</RouterLink>
      <template v-if="auth.isLoggedIn">
        <RouterLink :to="{ name: 'trips' }">내 여행</RouterLink>
        <RouterLink :to="{ name: 'likes' }">관심 관광지</RouterLink>
        <RouterLink :to="{ name: 'profile' }">프로필</RouterLink>
      </template>
      <template v-else>
        <RouterLink :to="{ name: 'login' }">로그인</RouterLink>
        <RouterLink :to="{ name: 'signup' }">회원가입</RouterLink>
      </template>
    </nav>
  </header>

  <main class="page">
    <RouterView />
  </main>
</template>

<style>
body {
  margin: 0;
  font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif;
  color: #222;
  line-height: 1.6;
}
</style>

<style scoped>
.site-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 32px;
  padding: 16px 24px;
  border-bottom: 1px solid #ddd;
}

.brand {
  font-size: 1.5rem;
  font-weight: bold;
}

.menu {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 20px;
}

.site-header a {
  color: inherit;
  text-decoration: none;
}

.site-header a:hover,
.menu .router-link-active {
  text-decoration: underline;
}

.page {
  max-width: 1080px;
  margin: 0 auto;
  padding: 24px;
}
</style>
