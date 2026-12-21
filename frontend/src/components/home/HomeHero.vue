<script setup>
import { ref, onBeforeUnmount } from 'vue'
import BerryCat from './BerryCat.vue'
import TravelScene from './TravelScene.vue'
const tip = ref(-1)
const reaction = ref('')
const hero = ref(null)
const emit = defineEmits(['start-adventure'])
let last = ''
let remaining = ['hearts', 'wave', 'curious', 'nap']
let timer
function pet() {
  tip.value = (tip.value + 1) % tips.length
  if (!remaining.length) remaining = ['hearts', 'wave', 'curious', 'nap']
  const choices = remaining.filter((action) => action !== last)
  last = !last ? 'hearts' : choices[Math.floor(Math.random() * choices.length)]
  remaining = remaining.filter((action) => action !== last)
  reaction.value = last
  clearTimeout(timer)
  timer = setTimeout(() => (reaction.value = ''), last === 'nap' ? 3000 : 1800)
}
onBeforeUnmount(() => clearTimeout(timer))
const tips = [
  '안녕, 난 베리야! 여행 날짜와 취향을 알려 줘.',
  '가고 싶은 도시가 있다면 여행을 시작할 때 직접 골라 봐.',
  '어디로 갈지 고민된다면 아래 공개 코스를 둘러봐!',
]
function startAdventure() {
  emit('start-adventure', hero.value)
}
</script>
<template>
  <header ref="hero" class="hero" @keydown.esc="tip = -1">
    <TravelScene class="scene" />
    <div class="copy">
      <div class="label"><span>✦</span> YOUR NEXT ADVENTURE</div>
      <h1>일상을 벗어나,<br />나만의 모험을 시작해<span>.</span></h1>
      <p>베리와 함께 취향에 맞는 여행지를 발견하고,<br />세상에 하나뿐인 여행을 만들어 보세요.</p>
      <div class="actions">
        <button type="button" @click="startAdventure">새로운 모험 시작하기　→</button>
        <RouterLink to="/trips">내 여행 이어하기</RouterLink>
      </div>
    </div>
    <button class="guide" aria-label="베리와 놀고 다음 여행 팁 보기" @click="pet">
      <span aria-live="polite">{{ tip < 0 ? '베리의 팁  +' : tips[tip] }}</span
      ><BerryCat
        :key="reaction"
        :class="reaction"
        :curious="reaction === 'curious'"
        :sleepy="reaction === 'nap'"
      />
      <i v-if="reaction === 'hearts'" class="love" aria-hidden="true"
        ><b v-for="n in 3" :key="n">♥</b></i
      >
      <i v-if="reaction === 'nap'" class="zzz" aria-hidden="true">z Z</i>
    </button>
  </header>
</template>
<style scoped>
.hero {
  position: relative;
  isolation: isolate;
  height: clamp(550px, 46vw, 850px);
  display: flex;
  align-items: center;
}
.scene {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  z-index: -1;
}
.copy {
  margin: 0 0 4% var(--gutter);
}
.label {
  display: flex;
  align-items: center;
  gap: 10px;
  font: 700 13px var(--site-font);
  letter-spacing: 0.15em;
  color: #356753;
}
.label span {
  font-size: 24px;
  color: #d58f18;
}
h1 {
  margin: 16px 0 22px;
  font-size: clamp(42px, 4.4vw, 82px);
  letter-spacing: -0.07em;
  line-height: 1.2;
  color: #173f33;
  font-weight: 800;
}
h1 span {
  color: #e6aa32;
}
p {
  font-size: clamp(16px, 1.3vw, 22px);
  line-height: 1.75;
  color: #405d54;
  letter-spacing: -0.035em;
}
.actions {
  display: flex;
  gap: 14px;
  margin-top: 34px;
  flex-wrap: wrap;
}
.actions :is(a, button) {
  text-decoration: none;
  border-radius: 14px;
  padding: 16px 23px;
  font-weight: 700;
  background: #244c3d;
  color: white;
  transition:
    transform 0.2s,
    background 0.2s;
  box-shadow: 0 4px 0 #12372d;
}
.actions button {
  border: 0;
  cursor: pointer;
  font: inherit;
  font-weight: 700;
}
.actions > a:nth-child(2) {
  background: #fffdf5;
  color: #244c3d;
  box-shadow: 0 3px 0 #b3c8b6;
  border: 1px solid #afc5b5;
}
.actions :is(a, button):hover {
  transform: translateY(-3px);
  background: #f4c65d;
  color: #193c32;
}
.guide {
  position: absolute;
  bottom: 15.5%;
  left: 73%;
  transform: translateX(-50%);
  width: min(18vw, 32%);
  padding: 0;
  border: none;
  background: none;
  cursor: pointer;
  color: #244c3d;
  font: inherit;
  font-weight: bold;
}
.guide svg {
  display: block;
  width: 100%;
  transition: transform 0.2s;
}
.guide:hover svg {
  transform: translateY(-6px);
}
.guide span {
  position: absolute;
  bottom: 105%;
  left: 50%;
  transform: translateX(-50%);
  width: max-content;
  max-width: 110%;
  padding: 10px 18px;
  border-radius: 16px;
  background: #fffef6;
  box-shadow: 0 4px 0 #19433733;
}
.guide span:after {
  content: '';
  position: absolute;
  top: 100%;
  left: 48%;
  border: 9px solid transparent;
  border-top-color: #fffef6;
}
@media (prefers-reduced-motion: no-preference) {
  .copy > * {
    animation: enter 0.65s backwards;
  }
  .copy h1 {
    animation-delay: 0.1s;
  }
  .copy p {
    animation-delay: 0.2s;
  }
  .actions {
    animation-delay: 0.3s;
  }
}
@keyframes enter {
  from {
    opacity: 0;
    transform: translateY(16px);
  }
}
@media (max-width: 850px) {
  .hero {
    height: 740px;
    align-items: start;
    overflow: hidden;
  }
  .scene {
    height: 400px;
    width: 170%;
    inset: auto 0 0 auto;
  }
  .copy {
    margin-top: 35px;
  }
  .guide {
    bottom: 8%;
    left: 55%;
    width: 145px;
  }
  h1 {
    font-size: clamp(28px, 7vw, 42px);
  }
  .actions :is(a, button) {
    text-decoration: none;
    padding: 10px;
    font-size: 14px;
  }
  .actions {
    gap: 8px;
    margin-top: 20px;
  }
  .hero {
    background: #fcfbef;
  }
}

.guide i {
  position: absolute;
  pointer-events: none;
  font-style: normal;
  font-size: clamp(18px, 2vw, 34px);
}
.love {
  right: 0;
  top: 20%;
  color: #d35057;
  text-shadow: 2px 2px white;
}
.love b {
  position: absolute;
  opacity: 0;
  animation: float-up 1.15s ease-out both;
}
.love b:nth-child(2) {
  left: 20px;
  animation-delay: 0.2s;
  font-size: 80%;
}
.love b:last-child {
  left: -8px;
  animation-delay: 0.44s;
  font-size: 65%;
}
.zzz {
  right: -12%;
  top: 15%;
  color: #355674;
  animation: float-up 1.5s ease-out 2;
}
@keyframes float-up {
  0% {
    opacity: 0;
    transform: translateY(20px) scale(0.5);
  }
  30%,
  65% {
    opacity: 1;
  }
  100% {
    opacity: 0;
    transform: translateY(-36px) scale(1.15);
  }
}
@media (prefers-reduced-motion: no-preference) {
  .wave :deep(.right-paw) {
    transform-origin: 85px 67px;
    animation: hello 0.4s ease-in-out 4 alternate;
  }
  .wave :deep(.groom),
  .wave :deep(.rest),
  .wave :deep(.tongue) {
    animation: none;
  }
  @keyframes hello {
    from {
      transform: rotate(-35deg);
    }
    to {
      transform: rotate(-95deg);
    }
  }
}
@media (prefers-reduced-motion: reduce) {
  .love b,
  .zzz {
    animation: none;
    opacity: 1;
  }
  .love b:not(:first-child) {
    display: none;
  }
  .guide:hover svg {
    transform: none;
  }
}
</style>
