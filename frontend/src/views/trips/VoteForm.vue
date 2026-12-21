<script setup>
import { ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import { myOpinions, toVotes } from './votes'

// 후보마다 찬성이나 반대를 고르는 칸. 여행을 만든 회원과 동행인이 함께 쓴다.
const props = defineProps({ board: { type: Object, required: true } })
const emit = defineEmits(['saved'])

const CHOICES = [
  { value: true, name: '찬성' },
  { value: false, name: '반대' },
  { value: null, name: '아직 모름' },
]
const opinions = ref({})
const busy = ref(false)
const error = ref('')
const notice = ref('')

// 새 의견을 불러와도 아직 저장하지 않은 내 의견은 그대로 둔다.
watch(
  () => props.board,
  (board, old) => {
    const saved = old ? myOpinions(old.candidates) : {}
    const edited = Object.entries(opinions.value).filter(([id, agree]) => agree !== saved[id])
    opinions.value = { ...myOpinions(board.candidates), ...Object.fromEntries(edited) }
  },
  { immediate: true },
)

async function save() {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    const { data } = await client.put(`/votes/${props.board.token}/`, {
      votes: toVotes(props.board.candidates, opinions.value),
    })
    emit('saved', data)
    notice.value = '의견을 저장했습니다. 다시 고르고 저장하면 바뀝니다.'
  } catch (err) {
    error.value = accountError(err, '의견을 저장하지 못했습니다. 다시 시도해 주세요.')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <form @submit.prevent="save">
    <fieldset :disabled="busy" class="votes">
      <fieldset v-for="row in board.candidates" :key="row.attraction" class="question">
        <legend>
          <RouterLink
            :to="{ name: 'place-detail', params: { id: row.attraction } }"
            target="_blank"
          >
            {{ row.name }}
          </RouterLink>
          <span class="sub place">{{ row.destination_name }} · {{ row.category }}</span>
        </legend>
        <div class="chips">
          <label v-for="choice in CHOICES" :key="choice.name" class="chip">
            <input
              v-model="opinions[row.attraction]"
              type="radio"
              :name="`vote-${row.attraction}`"
              :value="choice.value"
            />
            <span>{{ choice.name }}</span>
          </label>
          <span class="sub">찬성 {{ row.agree }} · 반대 {{ row.disagree }}</span>
        </div>
      </fieldset>
    </fieldset>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-else-if="notice" role="status">{{ notice }}</p>
    <div class="actions left">
      <button class="primary" type="submit" :disabled="busy">
        {{ busy ? '저장 중입니다…' : '내 의견 저장' }}
      </button>
    </div>
  </form>
</template>

<style scoped>
.votes {
  border: 0;
  min-width: 0;
  margin: 0;
  padding: 0;
}
.place {
  margin-left: 0.5rem;
}
</style>
