<script setup>
import AccountHeader from './AccountHeader.vue'
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import { accountError, afterLogin } from './accountForm'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const username = ref(typeof route.query.username === 'string' ? route.query.username : '')
const password = ref('')
const busy = ref(false)
const errorMessage = ref('')
const signupRoute = computed(() => ({ name: 'signup', query: { redirect: route.query.redirect } }))

async function login() {
  busy.value = true
  errorMessage.value = ''
  try {
    const { data } = await client.post('/accounts/login/', {
      username: username.value,
      password: password.value,
    })
    auth.setTokens(data)
    await router.replace(afterLogin(route.query.redirect))
  } catch (error) {
    errorMessage.value = accountError(error, '로그인에 실패했습니다. 다시 시도해 주세요.')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="account-form">
    <AccountHeader title="로그인" caption="WELCOME BACK" />
    <p v-if="route.query.signup === 'done'" role="status">가입을 마쳤습니다. 로그인해 주세요.</p>
    <form @submit.prevent="login">
      <label>아이디 <input v-model="username" autocomplete="username" required /></label>
      <label
        >비밀번호
        <input v-model="password" type="password" autocomplete="current-password" required
      /></label>
      <p v-if="errorMessage" role="alert">{{ errorMessage }}</p>
      <button :disabled="busy">{{ busy ? '로그인 중…' : '로그인' }}</button>
    </form>
    <p><RouterLink :to="signupRoute">처음이신가요? 회원가입</RouterLink></p>
  </div>
</template>

<style scoped src="./accountForm.css"></style>
