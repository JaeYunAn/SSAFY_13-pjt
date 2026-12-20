<script setup>
import { ref, watch } from 'vue'
import { categories, koreanDate, useList } from './shared'
import ListResults from './ListResults.vue'
const { data, loading, error, params, change } = useList('/posts/', ['category', 'q'])
const query = ref('')
watch(params, (p) => (query.value = p.q || ''), { immediate: true })
</script>
<template>
  <section class="board">
    <header class="row spread">
      <h1>커뮤니티</h1>
      <RouterLink class="primary" to="/community/new">글쓰기</RouterLink>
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
        class="entry row spread"
        v-for="post in data.results"
        :key="post.id"
        :to="'/community/' + post.id"
      >
        <div>
          <div class="row">
            <span class="tag">{{ post.category }}</span
            ><strong>{{ post.title }}</strong
            ><span class="stars" v-if="post.rating">★ {{ post.rating }}</span>
          </div>
          <div class="muted">
            {{ post.nickname || '여행자' }} · {{ koreanDate(post.created_at) }}
          </div>
        </div>
        <span class="muted">좋아요 {{ post.like_count }} · 댓글 {{ post.comment_count }}</span>
      </RouterLink>
    </ListResults>
  </section>
</template>
