<script setup>
import { computed } from 'vue'
import { pageNumbers, pageSize } from './pageNumbers'

const props = defineProps({
  page: { type: Number, required: true },
  count: { type: Number, required: true },
  disabled: Boolean,
})
const emit = defineEmits(['page'])
const total = computed(() => Math.ceil(props.count / pageSize))
</script>

<template>
  <nav v-if="total > 1" class="pagination" aria-label="페이지 이동">
    <div class="controls">
      <button
        type="button"
        aria-label="첫 페이지"
        :disabled="disabled || page <= 1"
        @click="emit('page', 1)"
      >
        «
      </button>
      <button
        type="button"
        aria-label="이전 페이지"
        :disabled="disabled || page <= 1"
        @click="emit('page', page - 1)"
      >
        ‹
      </button>
      <div v-for="size in [5, 3]" :key="size" :class="size === 3 ? 'compact' : 'wide'">
        <template v-for="(number, index) in pageNumbers(page, total, size)" :key="index">
          <span v-if="number === '…'" aria-hidden="true">…</span>
          <button
            v-else
            type="button"
            :aria-label="number + '페이지'"
            :aria-current="number === page ? 'page' : undefined"
            :disabled="disabled || number === page"
            @click="emit('page', number)"
          >
            {{ number }}
          </button>
        </template>
      </div>
      <button
        type="button"
        aria-label="다음 페이지"
        :disabled="disabled || page >= total"
        @click="emit('page', page + 1)"
      >
        ›
      </button>
      <button
        type="button"
        aria-label="마지막 페이지"
        :disabled="disabled || page >= total"
        @click="emit('page', total)"
      >
        »
      </button>
    </div>
  </nav>
</template>

<style scoped>
.pagination {
  container-type: inline-size;
  width: 100%;
  margin-block: 24px;
}
.controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 6px;
}
.wide {
  display: contents;
}
.compact {
  display: none;
}
.page .pagination .controls button {
  box-sizing: border-box;
  min-width: 42px;
  min-height: 44px;
  padding: 0 6px;
  border: 1px solid var(--edge);
  border-radius: 12px;
  color: var(--pine);
  background: var(--surface);
  font: 700 15px var(--site-font);
  cursor: pointer;
}
.page .pagination .controls > button {
  font-size: 22px;
}
.page .pagination .controls button:enabled:hover {
  background: var(--sage);
  border-color: var(--pine);
}
.page .pagination .controls button:disabled {
  cursor: default;
  opacity: 0.45;
}
.page .pagination .controls button[aria-current] {
  opacity: 1;
  background: var(--pine);
  border-color: var(--pine);
  color: white;
}
@container (max-width: 640px) {
  .wide {
    display: none;
  }
  .compact {
    display: contents;
  }
  .controls {
    gap: 3px;
  }
  .page .pagination .controls button {
    min-width: clamp(30px, 13cqi, 42px);
    padding-inline: 2px;
  }
}
</style>
