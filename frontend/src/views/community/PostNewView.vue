<script setup>
import './posts.css'
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { categories, allPages, useResource, useAction } from './shared'
import { selectableTrips } from './travel'

const route = useRoute(),
  router = useRouter()
const id = computed(() => route.params.id)
const back = computed(() => (id.value ? '/community/' + id.value : '/community'))
const { pending, message, run } = useAction()
const {
  data: form,
  loading,
  error,
} = useResource(id, async (id) => {
  if (!id) return { category: '자유', title: '', content: '', trip: null, rating: null }
  const { data } = await client.get('/posts/' + id + '/')
  if (!data.is_author) {
    window.alert('작성자만 수정할 수 있습니다.')
    await router.replace('/community/' + id)
    return null
  }
  return data
})
const {
  data: choices,
  error: tripError,
  loading: tripLoading,
} = useResource(
  () => form.value?.category,
  async (category) => {
    if (id.value || !category || category === '자유') return []
    const trips = await allPages('/trips/')
    return selectableTrips(trips, category)
  },
)
function resetTrip() {
  form.value.trip = null
  form.value.rating = null
}
function save() {
  const { title, content, category, rating, trip } = form.value
  if (!title.trim() || !content.trim()) {
    message.value = '제목과 내용을 입력해 주세요.'
    return
  }
  run(async () => {
    const fields = { title: title.trim(), content: content.trim() }
    if (category === '후기') fields.rating = rating
    let result
    if (id.value) result = await client.patch('/posts/' + id.value + '/', fields)
    else result = await client.post('/posts/', { ...fields, category, trip })
    await router.replace('/community/' + result.data.id)
  })
}
</script>
<template>
  <section class="board posts narrow">
    <RouterLink :to="back">← 돌아가기</RouterLink>
    <h1>{{ id ? '글 수정' : '글쓰기' }}</h1>
    <p v-if="loading">불러오는 중입니다.</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <form v-else-if="form" class="sheet stack" @submit.prevent="save">
      <label
        >분류<select v-model="form.category" :disabled="!!id" @change="resetTrip">
          <option v-for="c in categories" :key="c">{{ c }}</option>
        </select></label
      >
      <template v-if="!id && form.category !== '자유'">
        <label
          >{{ form.category === '후기' ? '다녀온 여행' : '공개 코스 (선택)' }}
          <select v-model="form.trip" :required="form.category === '후기'">
            <option :value="null">
              {{ form.category === '후기' ? '여행 선택' : '연결하지 않음' }}
            </option>
            <option v-for="trip in choices" :key="trip.id" :value="trip.id">
              {{ trip.title }} · {{ trip.start_date }}
            </option>
          </select></label
        >
        <span v-if="tripLoading">여행을 불러오는 중입니다.</span
        ><span role="alert" v-else-if="tripError">{{ tripError }}</span>
        <span v-else class="muted"
          >{{
            form.category === '후기'
              ? '여행이 끝난 다음 날부터 후기를 쓸 수 있어요.'
              : '내 여행에서 공개한 코스만 연결할 수 있어요.'
          }}
          <RouterLink to="/trips">내 여행</RouterLink></span
        >
      </template>
      <label v-if="form.category === '후기'"
        >별점<select v-model="form.rating" required>
          <option :value="null">별점 선택</option>
          <option v-for="n in [5, 4, 3, 2, 1]" :key="n" :value="n">
            {{ '★'.repeat(n) }} ({{ n }}점)
          </option>
        </select></label
      >
      <label
        ><span class="row spread"
          >제목 <small>{{ form.title.length }} / 100</small></span
        ><input v-model="form.title" required maxlength="100" placeholder="제목을 입력해 주세요"
      /></label>
      <label
        >내용<textarea
          v-model="form.content"
          required
          rows="8"
          placeholder="여행 이야기를 들려주세요."
        />
      </label>
      <p v-if="message" role="alert">{{ message }}</p>
      <div class="row">
        <button class="primary" :disabled="pending">{{ id ? '수정 완료' : '등록' }}</button
        ><RouterLink :to="back">취소</RouterLink>
      </div>
    </form>
  </section>
</template>
