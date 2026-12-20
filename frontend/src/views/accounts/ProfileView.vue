<script setup>
import TravelBadges from './TravelBadges.vue'
import AccountHeader from './AccountHeader.vue'
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import client from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import { accountError } from './accountForm'

const router = useRouter()
const auth = useAuthStore()
const profile = ref(null)
const sensitive = reactive({ agree: false, allergies: '', religion: '' })
const busy = ref(false)
const errorMessage = ref('')
const notice = ref('')
const password = ref('')

function withdraw() {
  if (!window.confirm('계정과 여행, 게시글, 댓글을 삭제하고 탈퇴할까요? 복구할 수 없습니다.'))
    return
  return run(async () => {
    try {
      await client.delete('/accounts/me/', { data: { password: password.value } })
      auth.clearTokens()
      await router.replace({ name: 'home' })
    } finally {
      password.value = ''
    }
  }, '탈퇴 요청을 처리하지 못했습니다. 다시 시도해 주세요.')
}

async function run(action, fallback) {
  busy.value = true
  errorMessage.value = ''
  notice.value = ''
  try {
    await action()
  } catch (error) {
    errorMessage.value = accountError(error, fallback)
  } finally {
    busy.value = false
  }
}

function load() {
  return run(async () => {
    const { data } = await client.get('/accounts/me/')
    profile.value = data
  }, '프로필을 불러오지 못했습니다.')
}

function saveProfile() {
  return run(async () => {
    const { nickname, has_license, smokes, drinks } = profile.value
    const { data } = await client.patch('/accounts/me/', { nickname, has_license, smokes, drinks })
    profile.value = data
    notice.value = '프로필을 저장했습니다.'
  }, '프로필을 저장하지 못했습니다. 다시 시도해 주세요.')
}

function saveSensitive() {
  return run(async () => {
    await client.put('/accounts/me/sensitive/', sensitive)
    profile.value.sensitive_agreed = true
    notice.value = '민감정보를 저장했습니다.'
  }, '민감정보를 저장하지 못했습니다. 다시 시도해 주세요.')
}

function revokeSensitive() {
  return run(async () => {
    await client.delete('/accounts/me/sensitive/')
    Object.assign(sensitive, { agree: false, allergies: '', religion: '' })
    profile.value.sensitive_agreed = false
    notice.value = '동의를 철회하고 저장된 정보를 삭제했습니다.'
  }, '동의를 철회하지 못했습니다. 다시 시도해 주세요.')
}

function logout() {
  return run(async () => {
    await client.post('/accounts/logout/', { refresh: auth.refreshToken })
    auth.clearTokens()
    await router.replace({ name: 'home' })
  }, '로그아웃하지 못했습니다. 다시 시도해 주세요.')
}

onMounted(load)
</script>

<template>
  <div class="account-form profile">
    <AccountHeader title="프로필" caption="TRAVELER PROFILE" />
    <p v-if="errorMessage" role="alert">{{ errorMessage }}</p>
    <p v-if="notice" role="status">{{ notice }}</p>
    <template v-if="profile">
      <TravelBadges :key="profile.id" />
      <div class="settings">
        <section>
          <h2>기본 정보</h2>
          <form @submit.prevent="saveProfile">
            <label>별명 <input v-model="profile.nickname" maxlength="30" required /></label>
            <label><input v-model="profile.has_license" type="checkbox" /> 운전면허가 있어요</label>
            <label><input v-model="profile.smokes" type="checkbox" /> 흡연해요</label>
            <label><input v-model="profile.drinks" type="checkbox" /> 음주해요</label>
            <button :disabled="busy">프로필 저장</button>
          </form>
        </section>
        <section>
          <h2>민감정보 (선택)</h2>
          <p v-if="profile.sensitive_agreed">
            저장에 동의한 상태입니다. 새로 저장하면 아래 입력값으로 바뀝니다.
          </p>
          <form @submit.prevent="saveSensitive">
            <label
              ><input v-model="sensitive.agree" type="checkbox" /> 여행에 참고하기 위한
              알레르기·종교 정보 저장에 동의합니다.</label
            >
            <template v-if="sensitive.agree">
              <label>알레르기 <input v-model="sensitive.allergies" maxlength="200" /></label>
              <label>종교 <input v-model="sensitive.religion" maxlength="50" /></label>
              <button :disabled="busy">민감정보 저장</button>
            </template>
            <button
              v-if="profile.sensitive_agreed"
              type="button"
              :disabled="busy"
              @click="revokeSensitive"
            >
              동의 철회 및 삭제
            </button>
          </form>
        </section>
      </div>
      <section class="session">
        <button :disabled="busy" @click="logout">로그아웃</button>
        <details>
          <summary>회원 탈퇴</summary>
          <p>
            회원 정보, 저장한 여행, 관심 관광지, 게시글과 댓글이 삭제됩니다. 삭제 후 복구할 수
            없습니다.
          </p>
          <form @submit.prevent="withdraw">
            <label
              >현재 비밀번호
              <input v-model="password" type="password" autocomplete="current-password" required />
            </label>
            <button :disabled="busy || !password">계정 삭제 및 탈퇴</button>
          </form>
        </details>
      </section>
      <p v-if="busy" role="status">처리 중…</p>
    </template>
    <p v-else-if="busy" role="status">프로필을 불러오는 중…</p>
    <button v-else type="button" @click="load">다시 시도</button>
  </div>
</template>

<style scoped src="./accountForm.css"></style>
