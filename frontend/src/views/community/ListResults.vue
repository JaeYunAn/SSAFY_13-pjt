<script setup>
defineProps({ data: Object, loading: Boolean, error: String, page: Number })
defineEmits(['page'])
</script>
<template>
  <p v-if="loading" role="status">불러오는 중입니다.</p>
  <p v-else-if="error" role="alert">{{ error }}</p>
  <template v-else-if="data">
    <div v-if="!data.results.length" class="empty"><slot name="empty" /></div>
    <template v-else>
      <p class="muted">총 {{ data.count }}개</p>
      <slot />
      <nav v-if="data.previous || data.next" class="row pages" aria-label="페이지 이동">
        <button :disabled="!data.previous" @click="$emit('page', page - 1)">이전</button>
        <span>{{ page }}쪽</span>
        <button :disabled="!data.next" @click="$emit('page', page + 1)">다음</button>
      </nav>
    </template>
  </template>
</template>
