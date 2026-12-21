<script setup>
import { computed, ref } from 'vue'
import BerryCat from '@/components/home/BerryCat.vue'
import { useWardrobe } from '@/stores/wardrobe'
import { rewards, available } from './rewards'
const wardrobe = useWardrobe()
const slot = ref('머리')
const selected = ref({ ...wardrobe.outfit })
const notice = ref('')
const choices = computed(() => rewards.filter((r) => r.slot === slot.value))
const unlocked = (id) => available(wardrobe.badges, id)
const locked = computed(() =>
  rewards.find((r) => selected.value[r.slot] === r.id && !unlocked(r.id)),
)
function condition(id) {
  if (id === 'crown') return '업적 8개 모두 달성'
  return wardrobe.badges.find((b) => b.id === id)?.goal
}
function pick(id) {
  selected.value[slot.value] = id
  notice.value = ''
}
function save() {
  if (locked.value) return
  notice.value = wardrobe.save(selected.value)
    ? '착용 완료! 다른 화면의 베리에게도 적용했어요.'
    : '저장할 수 없어요. 브라우저 저장 설정을 확인해 주세요.'
}
function reset() {
  selected.value = {}
  notice.value = ''
}
</script>
<template>
  <section class="closet">
    <div class="preview">
      <BerryCat :preview="selected" curious /><span>{{ locked ? '미리보기 전용' : 'BERRY' }}</span>
    </div>
    <div class="controls">
      <h3>베리 꾸미기</h3>
      <div class="slots">
        <button
          type="button"
          v-for="s in ['머리', '얼굴', '목', '가방']"
          :key="s"
          :aria-pressed="slot === s"
          @click="slot = s"
        >
          {{ s }}
        </button>
      </div>
      <div class="choices">
        <button type="button" :aria-pressed="!selected[slot]" @click="pick(null)">기본</button>
        <button
          type="button"
          v-for="r in choices"
          :key="r.id"
          :aria-pressed="selected[slot] === r.id"
          @click="pick(r.id)"
        >
          {{ r.name
          }}<small>{{ unlocked(r.id) ? '착용 가능' : '잠김 · ' + condition(r.id) }}</small>
        </button>
      </div>
      <p role="status">
        {{
          locked
            ? locked.name + ' 해금 조건 · ' + condition(locked.id)
            : notice || '잠긴 아이템도 미리 볼 수 있어요. 착용 정보는 이 브라우저에 저장돼요.'
        }}
      </p>
      <div class="actions">
        <button type="button" @click="reset">전체 해제</button>
        <button type="button" class="apply" :disabled="!!locked" @click="save">착용하기</button>
      </div>
    </div>
  </section>
</template>
<style scoped>
.closet {
  display: grid;
  grid-template-columns: 190px minmax(0, 1fr);
  margin-bottom: 18px;
  border: 1px solid var(--edge);
  border-radius: 18px;
  overflow: hidden;
}
.preview {
  display: grid;
  justify-items: center;
  align-content: center;
  gap: 12px;
  background:
    radial-gradient(#b8cfb7 1px, transparent 1.5px) 0 0/16px 16px,
    #eaf3e5;
}
.preview svg {
  width: 144px;
  filter: drop-shadow(0 6px 0 #45612a17);
}
.preview span {
  color: var(--pine);
  font: 700 13px var(--site-font);
  letter-spacing: 0.14em;
  padding: 4px 14px;
  background: #fff9de;
  border-radius: 10px;
}
.controls {
  padding: 18px;
}
h3 {
  margin: 0 0 10px;
  font-size: 20px;
}
.slots,
.choices,
.actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.page .closet button {
  font-size: 14px;
  padding: 6px 12px;
  min-height: 34px;
}
.page .slots button {
  border: 0;
  background: #f1f4ed;
}
.page .slots button[aria-pressed='true'],
.page .actions .apply {
  background: var(--pine);
  color: white;
}
.choices {
  margin-top: 12px;
}
.page .choices button {
  min-height: 58px;
  flex: auto;
}
.page .choices button[aria-pressed='true'] {
  background: #fff4d6;
  border-color: #b88731;
  color: #634611;
}
small {
  display: block;
  font-size: 11px;
  font-weight: 400;
}
p {
  font-size: 13px;
  color: #53675e;
  margin: 12px 0;
}
.actions {
  justify-content: flex-end;
}
@media (max-width: 780px) {
  .closet {
    grid-template-columns: 1fr;
  }
  .preview {
    padding: 12px;
  }
  .preview svg {
    width: 106px;
  }
}
</style>
