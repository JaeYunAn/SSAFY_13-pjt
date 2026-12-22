<script setup>
import { computed } from 'vue'
import { scoredItemCount } from './recommendationCoverage.js'

const props = defineProps({
  detail: { type: Object, required: true },
  items: { type: Array, required: true },
})
const count = computed(() => scoredItemCount(props.detail, props.items))
</script>

<template>
  <div class="score-coverage">
    <div class="coverage-label">
      <span>반영 항목</span>
      <strong>{{ count }} / {{ items.length }}개</strong>
    </div>
    <div
      class="coverage-meter"
      role="meter"
      aria-label="점수 계산에 반영된 항목 수"
      :aria-valuemin="0"
      :aria-valuemax="items.length"
      :aria-valuenow="count"
    >
      <span v-for="index in items.length" :key="index" :class="{ filled: index <= count }" />
    </div>
  </div>
</template>

<style scoped>
.score-coverage {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid #dce7de;
}
.coverage-label {
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 4px 8px;
  color: #52665e;
  line-height: 1.5;
}
.coverage-label strong {
  color: #244c3d;
}
.coverage-meter {
  display: flex;
  gap: 4px;
  margin-top: 7px;
}
.coverage-meter span {
  flex: 1;
  height: 7px;
  border-radius: 3px;
  background: #e7eee7;
}
.coverage-meter .filled {
  background: #5d9476;
}
</style>
