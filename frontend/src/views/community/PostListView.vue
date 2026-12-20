<script setup>
import './posts.css'
import { ref, watch } from 'vue'
import { categories, koreanDate, useList } from './shared'
import BerryCat from '@/components/home/BerryCat.vue'
import ListResults from './ListResults.vue'
const { data, loading, error, params, change } = useList('/posts/', ['category', 'q'])
const query = ref('')
watch(params, (p) => (query.value = p.q || ''), { immediate: true })
</script>
<template>
  <section class="board posts">
    <header class="journal">
      <div>
        <small>TRAVEL JOURNAL</small>
        <h1>커뮤니티</h1>
      </div>
      <div class="journal-art" aria-hidden="true">
        <svg
          viewBox="0 0 96 64"
          fill="#fffdf5"
          stroke="#315344"
          stroke-width="3"
          stroke-linejoin="round"
        >
          <path d="M6 6H80V44H42L29 56V44H6Z" />
          <path
            fill="#ec926b"
            stroke="none"
            d="M31 17h9v4h5v-4h9v10h-4v4h-4v4h-7v-4h-4v-4h-4z"
          /></svg
        ><BerryCat curious />
      </div>
      <RouterLink class="primary" to="/community/new">＋ 글쓰기</RouterLink>
    </header>
    <div class="row spread filters">
      <div class="row">
        <button
          v-for="c in ['전체', ...categories]"
          :key="c"
          :aria-pressed="(params.category || '전체') === c"
          @click="change({ category: c === '전체' ? '' : c })"
        >
          {{ c }}
        </button>
      </div>
      <form class="row" @submit.prevent="change({ q: query.trim() })">
        <input
          type="search"
          aria-label="제목 또는 내용"
          v-model="query"
          placeholder="제목 또는 내용"
        /><button>검색</button>
      </form>
    </div>
    <ListResults
      :data="data"
      :loading="loading"
      :error="error"
      :page="Number(params.page || 1)"
      @page="change({ page: $event })"
    >
      <template #empty
        ><template v-if="params.q || params.category"
          >조건에 맞는 글이 없어요. <RouterLink to="/community">전체 보기</RouterLink></template
        >
        <template v-else
          >아직 게시글이 없어요.
          <RouterLink to="/community/new">첫 여행 이야기 쓰기</RouterLink></template
        ></template
      >
      <RouterLink
        class="entry post-link"
        v-for="post in data.results"
        :key="post.id"
        :to="'/community/' + post.id"
      >
        <span class="tag" :data-category="post.category">{{ post.category }}</span>
        <div class="summary">
          <div class="row">
            <strong>{{ post.title }}</strong
            ><span class="stars" v-if="post.rating">★ {{ post.rating }}</span>
          </div>
          <div class="muted">
            {{ post.nickname || '여행자' }} · {{ koreanDate(post.created_at) }}
          </div>
        </div>
        <span class="stats">
          <span
            ><svg aria-hidden="true" viewBox="0 0 24 24">
              <path d="M12 21 3 12C-2 5 7 0 12 6 17 0 26 5 21 12Z" /></svg
            >좋아요 {{ post.like_count }}</span
          >
          <span
            ><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 4h18v13H10l-5 4v-4H3Z" /></svg
            >댓글 {{ post.comment_count }}</span
          >
        </span>
      </RouterLink>
    </ListResults>
  </section>
</template>
