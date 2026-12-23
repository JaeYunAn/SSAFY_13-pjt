<script setup>
import PageNavigation from '@/components/PageNavigation.vue'
import { usePageChange } from '@/components/usePageChange'
defineProps({ data: Object, loading: Boolean, error: String, page: Number })
const emit = defineEmits(['page'])
const changePage = usePageChange((number) => emit('page', number))
</script>
<template>
  <p v-if="loading" role="status">불러오는 중입니다.</p>
  <p v-else-if="error" role="alert">{{ error }}</p>
  <template v-else-if="data">
    <div v-if="!data.results.length" class="empty"><slot name="empty" /></div>
    <template v-else>
      <p class="muted" ref="resultsStart" tabindex="-1">총 {{ data.count }}개</p>
      <slot />
      <PageNavigation :page="page" :count="data.count" @page="changePage" />
    </template>
  </template>
</template>
