<script setup>
import AccountHeader from './AccountHeader.vue'
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import { accountError, afterLogin } from './accountForm'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const account = reactive({ username: '', password: '', password_confirm: '', nickname: '' })
const sensitive = reactive({ agree: false, allergies: '', religion: '' })
const busy = ref(false)
const created = ref(false)
const errorMessage = ref('')
const loginRoute = computed(() => ({
  name: 'login',
  query: {
    redirect: route.query.redirect,
    ...(created.value ? { signup: 'done', username: account.username } : {}),
  },
}))

async function signup() {
  busy.value = true
  errorMessage.value = ''
  try {
    if (!created.value) {
      await client.post('/accounts/signup/', account)
      created.value = true
    }
    if (sensitive.agree) {
      const { data } = await client.post('/accounts/login/', {
        username: account.username,
        password: account.password,
      })
      try {
        await client.put('/accounts/me/sensitive/', sensitive, {
          headers: { Authorization: `Bearer ${data.access}` },
          skipSession: true,
        })
      } catch (error) {
        await client
          .post(
            '/accounts/logout/',
            { refresh: data.refresh },
            {
              headers: { Authorization: `Bearer ${data.access}` },
              skipSession: true,
            },
          )
          .catch(() => {})
        throw error
      }
      auth.setTokens(data)
      await router.replace(afterLogin(route.query.redirect))
    } else {
      await router.replace(loginRoute.value)
    }
  } catch (error) {
    const message = accountError(error, '연결을 확인하고 다시 시도해 주세요.')
    errorMessage.value = created.value
      ? `가입을 마쳤습니다. 민감정보 저장을 완료하지 못했습니다. ${message}`
      : message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="account-form">
    <AccountHeader title="회원가입" caption="NEW TRAVELER" />
    <form @submit.prevent="signup">
      <fieldset v-if="!created" :disabled="busy">
        <legend>계정 정보</legend>
        <label
          >아이디
          <input v-model="account.username" autocomplete="username" maxlength="150" required
        /></label>
        <label
          >별명 <input v-model="account.nickname" autocomplete="nickname" maxlength="30" required
        /></label>
        <label
          >비밀번호
          <input
            v-model="account.password"
            type="password"
            autocomplete="new-password"
            placeholder="8자 이상"
            minlength="8"
            required
        /></label>
        <label
          >비밀번호 확인
          <input
            v-model="account.password_confirm"
            type="password"
            autocomplete="new-password"
            required
        /></label>
        <small
          >비밀번호는 8자 이상이어야 하며, 숫자로만 이루어지거나 아이디와 비슷한 비밀번호는 사용할
          수 없습니다.</small
        >
      </fieldset>
      <fieldset :disabled="busy">
        <legend>민감정보 (선택)</legend>
        <small>동의하지 않아도 모든 서비스를 이용할 수 있어요.</small>
        <label
          ><input v-model="sensitive.agree" type="checkbox" /> 여행에 참고하기 위한 알레르기·종교
          정보 저장에 동의합니다.</label
        >
        <template v-if="sensitive.agree">
          <label>알레르기 <input v-model="sensitive.allergies" maxlength="200" /></label>
          <label>종교 <input v-model="sensitive.religion" maxlength="50" /></label>
        </template>
      </fieldset>
      <p v-if="errorMessage" role="alert">{{ errorMessage }}</p>
      <button :disabled="busy">{{ busy ? '처리 중…' : created ? '다시 시도' : '가입하기' }}</button>
    </form>
    <p>
      <RouterLink :to="loginRoute">{{
        created ? '로그인으로 이동' : '이미 계정이 있나요? 로그인'
      }}</RouterLink>
    </p>
  </div>
</template>

<style scoped src="./accountForm.css"></style>
