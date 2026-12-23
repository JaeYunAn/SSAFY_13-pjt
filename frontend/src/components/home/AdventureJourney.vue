<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import TripNewView from '@/views/trips/TripNewView.vue'

const props = defineProps({ source: { type: Object, default: null }, fade: Boolean })
const surveyLayer = ref(null)
const emit = defineEmits(['close'])
const phase = ref('preparing')
const cameraHost = ref(null)
const origin = ref({ top: 0, left: 0, width: window.innerWidth, height: window.innerHeight })
const cameraPoint = ref({ x: window.innerWidth * 0.73, y: window.innerHeight * 0.6 })
const cameraAnchorStyle = computed(() => ({
  '--camera-anchor-x': `${cameraPoint.value.x}px`,
  '--camera-anchor-y': `${cameraPoint.value.y}px`,
}))
const cameraStyle = computed(() => ({
  top: phase.value === 'preparing' ? `${origin.value.top}px` : '0px',
  left: phase.value === 'preparing' ? `${origin.value.left}px` : '0px',
  width: phase.value === 'preparing' ? `${origin.value.width}px` : '100vw',
  height: phase.value === 'preparing' ? `${origin.value.height}px` : '100dvh',
}))

let previousOverflow = ''
let active = false

function wait(duration) {
  return new Promise((resolve) => window.setTimeout(resolve, duration))
}

function copyHomeScene() {
  const source = props.source ?? document.querySelector('.home .hero')
  if (!source) return

  const rect = source.getBoundingClientRect()
  origin.value = { top: rect.top, left: rect.left, width: rect.width, height: rect.height }
  const clone = source.cloneNode(true)
  clone.classList.add('camera-copy')
  clone.setAttribute('aria-hidden', 'true')
  clone.inert = true
  clone.style.position = 'absolute'
  clone.style.inset = '0'
  clone.style.width = '100%'
  clone.style.height = '100%'
  clone.style.minHeight = '0'
  clone.style.maxWidth = 'none'
  clone.style.margin = '0'
  clone.querySelectorAll('[id]').forEach((element) => element.removeAttribute('id'))
  cameraHost.value?.append(clone)
}

function findBerryHead() {
  const berry = cameraHost.value?.querySelector('.guide svg')
  if (!berry) return

  const rect = berry.getBoundingClientRect()
  cameraPoint.value = {
    x: rect.left + rect.width * 0.55,
    y: rect.top + rect.height * 0.42,
  }
}

async function moveCamera() {
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const timings = reducedMotion ? [0, 0, 0, 0] : [850, 720, 620, 720]

  await nextTick()
  await new Promise((resolve) => window.requestAnimationFrame(resolve))
  if (!active) return
  phase.value = 'expanding'

  await wait(timings[0])
  if (!active) return
  findBerryHead()
  phase.value = 'zooming'

  await wait(timings[1])
  if (!active) return
  phase.value = 'lifting'

  await wait(timings[2])
  if (!active) return
  phase.value = 'survey'

  await wait(timings[3])
  if (active) phase.value = 'settled'
}

async function fadeIntoSurvey() {
  const layer = surveyLayer.value
  const photo = layer.querySelector('.journey-background-photo')
  try {
    await photo?.decode()
  } catch {
    // 이미지가 없으면 설문에서 대체 풍경을 그릴 때까지 기다린다.
    await nextTick()
  }
  if (!active) return
  phase.value = 'survey'
  await nextTick()
  if (!active) return
  if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    await layer.animate({ opacity: [0, 1] }, { duration: 300, easing: 'ease-out' }).finished
  }
  if (active) phase.value = 'settled'
}

onMounted(() => {
  previousOverflow = document.body.style.overflow
  document.body.style.overflow = 'hidden'
  active = true
  if (props.fade) {
    fadeIntoSurvey()
    return
  }
  copyHomeScene()
  moveCamera()
})

onBeforeUnmount(() => {
  active = false
  document.body.style.overflow = previousOverflow
})
</script>

<template>
  <div
    class="adventure-journey"
    :class="[`phase-${phase}`, { 'fade-entry': fade }]"
    :style="cameraAnchorStyle"
    tabindex="-1"
    @keydown.esc="emit('close')"
  >
    <div v-if="!fade" class="camera-shell" :style="cameraStyle" aria-hidden="true">
      <div ref="cameraHost" class="camera-host"></div>
    </div>
    <div ref="surveyLayer" class="survey-layer">
      <TripNewView
        v-if="fade || phase === 'lifting' || phase === 'survey' || phase === 'settled'"
        immersive
        :camera-arrival="phase === 'lifting'"
        :journey-ready="phase === 'settled'"
        :camera-arrival-point="cameraPoint"
        @close="emit('close')"
      />
    </div>
  </div>
</template>

<style scoped>
.adventure-journey {
  position: fixed;
  z-index: 1000;
  inset: 0;
  overflow: hidden;
  background: transparent;
}

.camera-shell {
  position: fixed;
  z-index: 3;
  overflow: hidden;
  transform-origin: var(--camera-anchor-x) var(--camera-anchor-y);
  background: #9fd9ed;
  transition:
    top 0.85s cubic-bezier(0.2, 0.78, 0.2, 1),
    left 0.85s cubic-bezier(0.2, 0.78, 0.2, 1),
    width 0.85s cubic-bezier(0.2, 0.78, 0.2, 1),
    height 0.85s cubic-bezier(0.2, 0.78, 0.2, 1),
    transform 0.72s cubic-bezier(0.2, 0.72, 0.22, 1),
    opacity 0.62s ease;
}

.phase-preparing .camera-shell {
  transition: none;
}

.camera-host,
.camera-host :deep(.camera-copy) {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.camera-host :deep(.camera-copy) {
  pointer-events: none;
}

.phase-expanding .camera-shell {
  top: 0 !important;
  left: 0 !important;
  width: 100vw !important;
  height: 100dvh !important;
}

.phase-zooming .camera-shell {
  transform: scale(2.15);
}

.phase-lifting,
.phase-survey,
.phase-settled {
  background-color: #66b456;
  background-image: repeating-conic-gradient(#ffffff0d 0% 25%, #00000008 0% 50%);
  background-size: 62px 62px;
}

.phase-lifting .camera-shell {
  transform: scale(2.15);
  opacity: 0.8;
}

.phase-survey .camera-shell {
  transform: scale(2.15);
  opacity: 0;
}

.phase-settled .camera-shell {
  display: none;
}

.survey-layer {
  position: fixed;
  z-index: 2;
  inset: 0;
  overflow: hidden auto;
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  transform: scale(2.65);
  transform-origin: var(--camera-anchor-x) var(--camera-anchor-y);
  clip-path: circle(0 at var(--camera-anchor-x) var(--camera-anchor-y));
  transition:
    opacity 0.62s ease,
    transform 0.7s cubic-bezier(0.2, 0.78, 0.2, 1),
    clip-path 0.7s cubic-bezier(0.2, 0.78, 0.2, 1),
    visibility 0s linear 0.7s;
}

.phase-lifting .survey-layer {
  opacity: 1;
  visibility: visible;
  clip-path: circle(7vmin at var(--camera-anchor-x) var(--camera-anchor-y));
  transition-delay: 0s;
}

.phase-survey .survey-layer,
.phase-settled .survey-layer {
  opacity: 1;
  visibility: visible;
  pointer-events: auto;
  transform: scale(1);
  clip-path: circle(150vmax at var(--camera-anchor-x) var(--camera-anchor-y));
  transition-delay: 0s;
}

.adventure-journey.fade-entry,
.fade-entry .survey-layer :deep(.conversation.immersive .journey-backdrop) {
  background: transparent;
}
.fade-entry .survey-layer {
  transition: none;
  transform: none;
  clip-path: none;
}

@media (prefers-reduced-motion: reduce) {
  .camera-shell,
  .survey-layer {
    transition-duration: 0.01ms;
  }
}
</style>
