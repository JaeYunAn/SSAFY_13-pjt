<script setup>
// 하루 일정 목록. 날짜별 일정 창과 일정 추가 창에서 함께 쓴다.
// editingId: 지금 고치는 일정. overlaps: 넣으려는 시간과 겹치는 일정 번호.
defineProps({
  items: { type: Array, required: true },
  busy: { type: Boolean, default: false },
  editingId: { type: Number, default: null },
  overlaps: { type: Array, default: () => [] },
})
defineEmits(['toggle', 'edit', 'remove'])
const formatCost = (cost) => new Intl.NumberFormat('ko-KR').format(cost) + '원'
</script>

<template>
  <ul class="day-list">
    <li
      v-for="(item, index) in items"
      :data-stop="index + 1"
      :key="item.id"
      :class="{ editing: item.id === editingId, overlap: overlaps.includes(item.id) }"
    >
      <p class="sub">{{ item.start_time }}~{{ item.end_time }} · {{ formatCost(item.cost) }}</p>
      <strong>{{ item.title }}</strong>
      <span v-if="item.is_fixed" class="tag">고정</span>
      <span v-if="item.id === editingId" class="tag editing-tag">수정 중</span>
      <span v-else-if="overlaps.includes(item.id)" class="tag overlap-tag">시간 겹침</span>
      <p v-if="item.open_hours" class="hours">영업시간 · {{ item.open_hours }}</p>
      <ul v-if="item.warnings.length" class="warnings">
        <li v-for="warning in item.warnings" :key="warning">{{ warning }}</li>
      </ul>
      <div class="item-actions">
        <button type="button" :disabled="busy" @click="$emit('toggle', item)">
          {{ item.is_fixed ? '고정 해제' : '고정' }}
        </button>
        <button
          type="button"
          :disabled="busy || item.id === editingId"
          @click="$emit('edit', item)"
        >
          수정
        </button>
        <button type="button" :disabled="busy" @click="$emit('remove', item)">삭제</button>
      </div>
    </li>
  </ul>
</template>

<style scoped>
.day-list {
  list-style: none;
  margin: 12px 0;
  padding: 0 0 0 42px;
}
.day-list > li {
  position: relative;
  padding: 12px;
  border-radius: 12px;
  background: white;
  box-shadow:
    inset 0 0 0 1px var(--edge),
    0 3px 0 #244c3d0c;
  overflow-wrap: anywhere;
}
.day-list > li + li {
  margin-top: 18px;
}
.day-list > li:not(:last-child)::after {
  content: '';
  position: absolute;
  left: -27px;
  top: 44px;
  height: calc(100% - 12px);
  border-left: 3px dashed var(--route-color);
  opacity: 0.55;
}
.day-list > li:before {
  content: attr(data-stop);
  position: absolute;
  left: -39px;
  top: 15px;
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  font:
    700 14px Galmuri11,
    sans-serif;
  color: white;
  background: var(--route-color);
  box-shadow:
    3px 0 var(--route-color),
    -3px 0 var(--route-color),
    0 3px var(--route-color),
    0 -3px var(--route-color);
}
.day-list > li.overlap:before {
  --route-color: #a03e21;
}
.day-list > li.editing:before {
  --route-color: #e9bb50;
  color: #243b33;
}
.day-list p {
  margin: 0.3rem 0;
}
strong {
  font-size: 18px;
}
.tag {
  background: #ffedba;
  border-radius: 6px;
  padding: 3px 8px;
  margin-left: 8px;
  font-size: 13px;
}
.overlap-tag {
  background: #fbe3d9;
  color: #923c28;
}
.editing-tag {
  background: #244c3d;
  color: white;
}
.hours {
  white-space: pre-line;
}
.warnings {
  padding-inline-start: 1.2rem;
}
.item-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.75rem;
}
.item-actions button {
  font-size: 14px;
  min-height: 34px;
  padding: 5px 14px;
}
.item-actions button:last-child {
  background: #fbefea;
  color: #923c28;
}
</style>
