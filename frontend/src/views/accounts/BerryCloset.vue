<script setup>
import { computed, ref } from 'vue'
import BerryCat from '@/components/home/BerryCat.vue'
import { useWardrobe } from '@/stores/wardrobe'
import { rewards, available, rewardCondition, rewardSlots } from './rewards'
const wardrobe = useWardrobe()
const slot = ref('머리')
const selected = ref({ ...wardrobe.outfit })
const notice = ref('')
const unlocked = (id) => available(wardrobe.badges, id)
const choices = computed(() =>
  rewards
    .filter((r) => r.slot === slot.value)
    .sort((a, b) => Number(unlocked(b.id)) - Number(unlocked(a.id))),
)
const unlockedCount = computed(() => rewards.filter((r) => unlocked(r.id)).length)
const lockedItems = computed(() =>
  rewards.filter((r) => selected.value[r.slot] === r.id && !unlocked(r.id)),
)
const locked = computed(
  () => lockedItems.value.find((r) => r.slot === slot.value) ?? lockedItems.value[0],
)
const condition = (id) => rewardCondition(wardrobe.badges, id)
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
function removeLocked() {
  for (const item of lockedItems.value) delete selected.value[item.slot]
  notice.value = ''
}
</script>
<template>
  <section class="closet">
    <div class="preview">
      <BerryCat :preview="selected" curious /><span>{{
        locked ? `미리보기 · ${lockedItems.length}종 잠김` : 'BERRY'
      }}</span>
    </div>
    <div class="controls">
      <div class="closet-heading">
        <h3>베리 꾸미기</h3>
        <span>아이템 {{ unlockedCount }} / {{ rewards.length }}종 보유</span>
      </div>
      <div class="slots">
        <button
          type="button"
          v-for="s in rewardSlots"
          :key="s"
          :aria-pressed="slot === s"
          @click="slot = s"
        >
          {{ s }}
        </button>
      </div>
      <div class="choices">
        <button type="button" :aria-pressed="!selected[slot]" @click="pick(null)">
          <BerryCat :preview="{}" still class="item-preview" />
          <strong>기본</strong>
          <small>장식 해제</small>
        </button>
        <button
          type="button"
          v-for="r in choices"
          :key="r.id"
          :aria-pressed="selected[slot] === r.id"
          :class="{ 'locked-item': !unlocked(r.id) }"
          @click="pick(r.id)"
        >
          <BerryCat :preview="{ [slot]: r.id }" still class="item-preview" />
          <strong>{{ r.name }}</strong>
          <small>{{
            r.unlock === null
              ? '기본 제공'
              : unlocked(r.id)
                ? '착용 가능'
                : '잠김 · ' + condition(r.id)
          }}</small>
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
        <button v-if="locked" type="button" @click="removeLocked">잠긴 아이템 해제</button>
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
  letter-spacing: 0.05em;
  text-align: center;
  padding: 4px 14px;
  background: #fff9de;
  border-radius: 10px;
}
.controls {
  padding: 18px;
}
h3 {
  margin: 0;
  font-size: 20px;
}
.closet-heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 6px 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}
.closet-heading span {
  color: #53675e;
  font-size: 12px;
  font-weight: 700;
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
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 108px), 1fr));
  margin-top: 12px;
  gap: 8px;
}
.page .choices button {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-start;
  gap: 5px;
  min-width: 0;
  min-height: 126px;
  padding: 9px 6px;
  background: #f9fbf7;
  text-align: center;
  word-break: keep-all;
  overflow-wrap: anywhere;
}
.item-preview {
  display: block;
  width: 62px;
  height: 68px;
  filter: drop-shadow(0 2px 0 #45612a20);
}
.choices strong {
  font-size: 13px;
  line-height: 1.35;
}
.choices .locked-item small {
  color: #745526;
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
  line-height: 1.4;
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
    width: 136px;
  }
}
</style>
