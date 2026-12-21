<script setup>
import { ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import VoteForm from './VoteForm.vue'
import './trips.css'

// 초대 링크로 들어온 동행인의 화면. 로그인하지 않았으면 로그인한 뒤 돌아온다.
const route = useRoute()
const board = ref(null)
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  board.value = null
  try {
    const { data } = await client.get(`/votes/${encodeURIComponent(route.params.token)}/`)
    board.value = data
  } catch (err) {
    error.value =
      err.response?.status === 404
        ? '의견 모으기가 끝났거나 잘못된 링크입니다. 초대한 사람에게 새 링크를 받아 주세요.'
        : accountError(err, '후보를 불러오지 못했습니다.')
  } finally {
    loading.value = false
  }
}
watch(() => route.params.token, load, { immediate: true })
</script>

<template>
  <section class="trip-page">
    <h1>함께 갈 곳 고르기</h1>
    <p v-if="loading" role="status">후보를 불러오는 중입니다.</p>
    <p v-else-if="error" role="alert">
      {{ error }} <button type="button" @click="load">다시 시도</button>
    </p>
    <template v-else>
      <p>
        <strong>{{ board.title }}</strong> · {{ board.cities.join(' · ') }} ·
        {{ board.start_date }} ~ {{ board.end_date }}
      </p>
      <p v-if="board.is_owner" class="notice">
        내가 만든 여행입니다.
        <RouterLink :to="{ name: 'trip-votes', params: { id: board.trip } }">
          모인 의견 보기
        </RouterLink>
      </p>
      <p v-else>
        {{ board.owner }}님이 함께 갈 곳을 묻고 있어요. 가고 싶으면 찬성, 아니면 반대를 골라 주세요.
      </p>
      <section class="box">
        <h2>관광지 후보 {{ board.candidates.length }}곳</h2>
        <p v-if="!board.candidates.length">아직 고른 후보가 없습니다.</p>
        <VoteForm v-else :board="board" @saved="board = $event" />
      </section>
      <p class="sub">의견을 내면 이 링크를 가진 사람에게 내 별명이 보입니다.</p>
    </template>
  </section>
</template>
