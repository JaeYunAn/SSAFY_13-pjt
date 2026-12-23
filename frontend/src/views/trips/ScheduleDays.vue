<script setup>
import { routeStyle } from './travelDates.js'
defineProps({ dates: { type: Array, required: true } })
const selectedDate = defineModel({ type: String, required: true })
</script>
<template>
  <div class="day-tabs" role="group" aria-label="날짜 선택">
    <button
      v-for="(date, index) in dates"
      :style="routeStyle(index)"
      :key="date"
      type="button"
      :class="{ primary: date === selectedDate }"
      :aria-pressed="date === selectedDate"
      @click="selectedDate = date"
    >
      {{ index + 1 }}일차 · {{ date.slice(5) }}
    </button>
  </div>
</template>
<style scoped>
.day-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 12px 0;
}
.trip-page .day-tabs button {
  box-shadow: inset 0 -3px var(--route-color);
  font-size: 14px;
  min-height: 34px;
  padding: 5px 12px;
}
.trip-page .day-tabs button[aria-pressed='true'] {
  background: var(--route-color);
  color: white;
}
</style>
