<script setup>
import './posts.css'
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import client from '@/api/client'
import { koreanDate, useAction, useResource } from './shared'
const route = useRoute(),
  router = useRouter(),
  auth = useAuthStore()
const url = computed(() => '/posts/' + route.params.id + '/')
const login = computed(() => ({ name: 'login', query: { redirect: route.fullPath } }))
const draft = ref(''),
  editing = ref(null),
  updated = ref('')
const { pending, message, run } = useAction()
const {
  data: post,
  loading,
  error,
} = useResource(url, async (path) => {
  draft.value = ''
  editing.value = null
  message.value = ''
  return (await client.get(path)).data
})
function like() {
  if (!auth.isLoggedIn) return router.push(login.value)
  const article = post.value
  run(async () => {
    const path = url.value + 'likes/'
    if (article.liked) {
      await client.delete(path)
      article.liked = false
      article.like_count = Math.max(0, article.like_count - 1)
    } else Object.assign(article, (await client.post(path)).data)
  })
}
function removePost() {
  if (window.confirm('게시글과 댓글을 모두 삭제할까요?'))
    run(async () => {
      await client.delete(url.value)
      await router.replace('/community')
    })
}
function add() {
  const article = post.value
  run(async () => {
    const { data } = await client.post(url.value + 'comments/', { content: draft.value.trim() })
    article.comments.push(data)
    draft.value = ''
  })
}
function beginEdit(comment) {
  editing.value = comment.id
  updated.value = comment.content
}
function update(comment) {
  run(async () => {
    const { data } = await client.patch('/comments/' + comment.id + '/', {
      content: updated.value.trim(),
    })
    Object.assign(comment, data)
    editing.value = null
  })
}
function remove(comment) {
  const article = post.value
  if (window.confirm('댓글을 삭제할까요?'))
    run(async () => {
      await client.delete('/comments/' + comment.id + '/')
      article.comments = article.comments.filter((c) => c.id !== comment.id)
    })
}
</script>
<template>
  <section class="board posts narrow">
    <RouterLink to="/community">← 커뮤니티</RouterLink>
    <p v-if="loading">불러오는 중입니다.</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <template v-else-if="post">
      <article class="sheet">
        <header class="row spread">
          <span class="tag" :data-category="post.category">{{ post.category }}</span>
          <div v-if="post.is_author" class="row">
            <RouterLink :to="'/community/' + post.id + '/edit'">글 수정</RouterLink
            ><button :disabled="pending" @click="removePost">글 삭제</button>
          </div>
        </header>
        <h1>{{ post.title }}</h1>
        <span class="muted"
          >{{ post.nickname || '여행자' }} · {{ koreanDate(post.created_at) }}</span
        >
        <span class="stars" v-if="post.rating"> ★ {{ post.rating }} / 5</span>
        <p class="prose">{{ post.content }}</p>
        <div class="row spread">
          <button class="heart" :aria-pressed="post.liked" :disabled="pending" @click="like">
            {{ post.liked ? '♥' : '♡' }} 좋아요 {{ post.like_count }}
          </button>
          <RouterLink
            v-if="post.category === '코스' && post.trip"
            :to="{ name: 'course-detail', params: { id: post.trip } }"
            >여행 코스 보기 →</RouterLink
          >
        </div>
      </article>
      <p v-if="message" role="alert">{{ message }}</p>
      <section class="sheet replies">
        <h2>댓글 {{ post.comments.length }}</h2>
        <form v-if="auth.isLoggedIn" class="row" @submit.prevent="add">
          <textarea
            aria-label="새 댓글"
            rows="2"
            v-model="draft"
            required
            :disabled="pending"
            placeholder="댓글을 남겨 보세요."
          />
          <button class="primary" :disabled="pending || !draft.trim()">댓글 등록</button>
        </form>
        <p v-else><RouterLink :to="login">로그인</RouterLink> 후 댓글과 좋아요를 남길 수 있어요.</p>
        <div class="comment" v-for="c in post.comments" :key="c.id">
          <div class="row spread">
            <strong>{{ c.nickname || '여행자' }}</strong
            ><span class="muted">{{ koreanDate(c.created_at) }}</span>
          </div>
          <form v-if="editing === c.id" class="row" @submit.prevent="update(c)">
            <textarea aria-label="댓글 수정" v-model="updated" required /><button
              :disabled="pending || !updated.trim()"
            >
              저장</button
            ><button type="button" @click="editing = null">취소</button>
          </form>
          <template v-else>
            <p class="prose">{{ c.content }}</p>
            <div v-if="c.is_author" class="row">
              <button :disabled="pending" @click="beginEdit(c)">수정</button
              ><button :disabled="pending" @click="remove(c)">삭제</button>
            </div>
          </template>
        </div>
      </section></template
    >
  </section>
</template>
