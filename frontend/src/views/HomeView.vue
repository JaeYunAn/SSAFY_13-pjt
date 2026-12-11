<script setup>
import { ref, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import axios from 'axios'

const message = ref('서버 연결 확인 중...')

onMounted(async () => {
  try {
    const response = await axios.get(`${import.meta.env.VITE_API_BASE_URL}/api/health/`)
    message.value = response.data.message
  } catch (error) {
    message.value = '서버 연결 실패'
    console.error(error)
  }
})
</script>

<template>
  <section>
    <h1>품자</h1>
    <p>내 상황에 맞는 여행지를 추천받고 일정을 만들어 보세요.</p>
    <p><RouterLink :to="{ name: 'trip-new' }">여행 시작하기</RouterLink></p>
    <p>{{ message }}</p>
  </section>
</template>
