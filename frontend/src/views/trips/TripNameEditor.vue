<script setup>
// 여행 이름 바꾸기 입력칸. 내 여행과 일정 화면에서 함께 쓴다.
// 저장하면 saved(새 이름)를, 그대로 두면 cancel을 보낸다. 저장하는 동안에는 busy(true)를 보낸다.
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import { exampleTripName, tripNameProblem } from './tripName'

const props = defineProps({
  trip: { type: Object, required: true },
  // 일정 화면 제목처럼 큰 글자로 보여 줄 때
  large: { type: Boolean, default: false },
})
const emit = defineEmits(['saved', 'cancel', 'busy'])

const id = `rename-${props.trip.id}`
const example = exampleTripName(props.trip)
const title = ref(props.trip.title)
const saving = ref(false)
const error = ref('')
const input = ref(null)

// 열리면 지금 이름을 선택해 두어 바로 새로 쓸 수 있게 한다.
onMounted(() => input.value?.select())
onBeforeUnmount(() => {
  if (saving.value) emit('busy', false)
})

function cancel() {
  if (!saving.value) emit('cancel')
}

async function save() {
  if (saving.value) return
  error.value = tripNameProblem(title.value)
  if (error.value) return
  const name = title.value.trim()
  if (name === props.trip.title) {
    emit('cancel')
    return
  }
  saving.value = true
  emit('busy', true)
  let saved = ''
  try {
    const { data } = await client.patch(`/trips/${props.trip.id}/`, { title: name })
    saved = data.title
  } catch (err) {
    // 다른 창에서 여행을 지웠으면 서버가 영어로 답하므로 한국어로 바꿔 알린다.
    error.value =
      { 403: '내 여행이 아닙니다.', 404: '여행을 찾을 수 없습니다. 이미 삭제했을 수 있습니다.' }[
        err.response?.status
      ] ?? accountError(err, '여행 이름을 바꾸지 못했습니다. 다시 시도해 주세요.')
  }
  saving.value = false
  emit('busy', false)
  if (saved) {
    emit('saved', saved)
    return
  }
  // 저장하는 동안 입력칸을 막아 두었으므로, 실패하면 다시 입력칸으로 돌아온다.
  await nextTick()
  input.value?.focus()
}
</script>

<template>
  <form class="trip-name-editor" :class="{ large }" novalidate @submit.prevent="save">
    <label :for="id">여행 이름</label>
    <div class="row">
      <input
        :id="id"
        ref="input"
        v-model="title"
        maxlength="100"
        autocomplete="off"
        :placeholder="example"
        :aria-describedby="`${id}-help`"
        :aria-invalid="Boolean(error)"
        :disabled="saving"
        @keydown.esc.prevent="cancel"
      />
      <button class="primary" :disabled="saving">{{ saving ? '저장 중…' : '저장' }}</button>
      <button type="button" :disabled="saving" @click="cancel">취소</button>
    </div>
    <small :id="`${id}-help`" class="help">
      누구와, 어떤 여행인지 담아 보세요. 예: {{ example }}
      <template v-if="trip.is_public"><br />공개한 코스에도 이 이름이 보입니다.</template>
    </small>
    <p v-if="error" role="alert">{{ error }}</p>
  </form>
</template>

<style scoped>
.trip-name-editor {
  display: grid;
  gap: 6px;
  width: 100%;
  margin-top: 14px;
}
.trip-name-editor label {
  font-weight: 700;
}
.row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.row input {
  flex: 1 1 14rem;
  min-width: 0;
  font-size: 18px;
}
.large .row input {
  font-size: clamp(20px, 2.2vw, 28px);
  font-weight: 700;
}
/* 페이지마다 있는 공통 단추 색보다 앞서도록 .row를 붙인다. */
.trip-name-editor .row .primary {
  border-color: var(--pine);
  background: var(--pine);
  color: white;
}
.trip-name-editor .row .primary:hover:not(:disabled) {
  background: #2f5d4a;
  color: white;
}
.help {
  color: #475569;
  font-size: 0.9rem;
}
.trip-name-editor p {
  margin: 0;
}
/* 휴대폰: 입력칸을 한 줄로 쓰고, 단추는 그 아래에 나란히 둔다. */
@media (max-width: 560px) {
  .row input {
    flex-basis: 100%;
  }
  .row button {
    flex: 1;
  }
}
</style>
