<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useWardrobe } from '@/stores/wardrobe'
import { affectsBadges } from '@/views/accounts/rewards'
import client from '@/api/client'
import BerryCat from './home/BerryCat.vue'

const wardrobe = useWardrobe()
const reward = computed(() => wardrobe.queue[0])
const outfit = computed(() =>
  reward.value ? { ...wardrobe.outfit, [reward.value.slot]: reward.value.id } : wardrobe.outfit,
)
const message = ref('')
const applied = ref(false)
let timer
const interceptor = client.interceptors.response.use((response) => {
  if (affectsBadges(response.config)) wardrobe.refresh()
  return response
})
function dismiss() {
  clearTimeout(timer)
  wardrobe.queue.shift()
}
function resume() {
  clearTimeout(timer)
  if (reward.value) timer = setTimeout(dismiss, applied.value ? 1800 : 9000)
}
function pause() {
  clearTimeout(timer)
}
function equip() {
  applied.value = wardrobe.save(outfit.value)
  message.value = applied.value ? '베리가 착용했어요!' : '저장하지 못했어요. 다시 시도해 주세요.'
  resume()
}
watch(
  () => reward.value?.id,
  () => {
    applied.value = false
    message.value = ''
    resume()
  },
  { immediate: true },
)
onBeforeUnmount(() => {
  clearTimeout(timer)
  client.interceptors.response.eject(interceptor)
})
</script>
<template>
  <Teleport :to="wardrobe.dialog || 'body'">
    <div class="notices" role="status" aria-live="polite">
      <aside
        v-if="reward"
        :key="reward.id"
        class="reward"
        @mouseenter="pause"
        @mouseleave="resume"
        @focusin="pause"
        @focusout="resume"
      >
        <BerryCat :preview="outfit" curious />
        <div>
          <small>★ {{ reward.title }} 달성</small>
          <strong>{{ message || reward.name + ' 획득!' }}</strong>
          <small v-if="reward.extraCount && !applied" class="reward-extra"
            >옷장에 아이템 {{ reward.extraCount }}종도 함께 열렸어요.</small
          >
          <button v-if="!applied" type="button" class="wear" @click="equip">바로 착용</button>
        </div>
        <button type="button" class="close" aria-label="업적 알림 닫기" @click="dismiss">×</button>
      </aside>
    </div>
  </Teleport>
</template>
<style scoped>
.notices {
  position: fixed;
  top: 92px;
  right: 24px;
  z-index: 2000;
  pointer-events: none;
  max-width: calc(100vw - 32px);
}
dialog .notices {
  top: 12px;
  right: 12px;
}
.reward {
  pointer-events: auto;
  display: flex;
  align-items: center;
  gap: 14px;
  background: linear-gradient(120deg, #ffefc4, #fffdf5);
  border: 1px solid #e5c780;
  border-radius: 18px;
  box-shadow: 0 8px 28px #253e312b;
  padding: 16px;
  color: #254937;
}
.reward svg {
  width: 72px;
  flex: none;
}
.reward small {
  color: #825212;
  font-weight: 700;
}
.reward .reward-extra {
  display: block;
  max-width: 185px;
  font-size: 12px;
  font-weight: 400;
  line-height: 1.5;
  color: #53675e;
}
.reward strong {
  display: block;
  max-width: 185px;
  word-break: keep-all;
  font-size: 17px;
}
.notices .reward button {
  cursor: pointer;
  min-height: 30px;
  border: 0;
  font-size: 14px;
  font-weight: 700;
}
.notices .reward .wear {
  margin-top: 6px;
  padding: 5px 14px;
  background: #244c3d;
  color: white;
  border-radius: 10px;
}
.notices .reward .close {
  align-self: flex-start;
  padding: 0 6px;
  font-size: 22px;
  color: #415448;
  background: none;
}
@media (prefers-reduced-motion: no-preference) {
  .reward {
    animation: arrive 0.32s ease-out;
  }
  @keyframes arrive {
    from {
      opacity: 0;
      transform: translateY(-14px);
    }
  }
}
</style>
