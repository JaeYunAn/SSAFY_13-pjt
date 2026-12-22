<script setup>
import { useWardrobe } from '@/stores/wardrobe'
import { computed, useId } from 'vue'
import BerryGear from './BerryGear.vue'
const eye = useId()
const gingham = useId()
const wardrobe = useWardrobe()
const gear = computed(() => props.preview ?? wardrobe.outfit)
const props = defineProps({
  preview: { type: Object, default: null },
  curious: Boolean,
  walking: Boolean,
  sleepy: Boolean,
  still: Boolean,
})
</script>
<template>
  <svg
    :class="{ curious, walking, sleepy, still }"
    viewBox="44 12 64 70"
    shape-rendering="crispEdges"
    aria-hidden="true"
  >
    <defs>
      <pattern :id="gingham" width="6" height="6" patternUnits="userSpaceOnUse">
        <rect width="6" height="6" fill="#fffce5" />
        <path fill="#f6cf53" d="M0 0h3v6H0zM3 3h3v3H3z" />
        <rect width="3" height="3" y="3" fill="#dfa437" />
      </pattern>
      <g :id="eye">
        <path fill="#172234" d="M0 0h8v2h1v6H7v2H1V8h-2V2h1z" />
        <path fill="#b1c98b" d="M0 2h8v5H6v2H2V7H0z" />
        <path fill="#101c2b" d="M2 1h4v6H2z" />
        <path fill="white" d="M2 2h2v2H2z" />
      </g>
    </defs>
    <g class="figure" stroke="#26354a" stroke-width="2" fill="#64758b">
      <path class="tail" d="M72 79H58v-2h-5v-4h-3V63h3v-2h3v6h-1v4h4v2h13z" />
      <g v-if="gear.가방 === 'case'" data-item="case">
        <path fill="none" d="M94 66V53h6v13" />
        <path fill="#a791d0" d="M91 60h13v17H91z" />
        <path stroke="#f6dc97" d="M94 63v10m6-10v10" />
        <path d="M92 78h3m5 0h3" />
      </g>
      <g
        v-else-if="!gear.가방 || gear.가방 === 'bag'"
        :class="{ green: gear.가방 === 'bag' }"
        :data-item="gear.가방"
        fill="#c36c37"
      >
        <path d="M83 58h5v-4h8v4h4v3h2v12h-3v2H83z" />
        <path fill="#eea64b" d="M88 58h12v3h2v5H88z" />
        <path fill="#ffd881" d="M94 64h3v5h-3z" />
        <path fill="#de8d42" d="M97 69h7v5h-7z" />
      </g>
      <BerryGear v-else :item="gear.가방" />
      <path class="feet" d="M69 60h19v19h-8v-4h-3v4h-8z" />
      <path fill="#96a6b7" stroke="none" d="M72 68h12v5H72z" />
      <BerryGear v-if="gear.옷" :item="gear.옷" />
      <path
        v-if="!gear.가방 || gear.가방 === 'bag'"
        :fill="gear.가방 === 'bag' ? '#498f74' : '#df8b3c'"
        d="M66 60h5v11h-5zm19 0h5v11h-5z"
      />
      <path
        v-else-if="gear.가방 === 'satchel'"
        fill="#b8865d"
        stroke="none"
        d="M67 59h4l23 13v3H90L67 62z"
      />
      <g v-if="gear.목 === 'flag'" data-item="flag">
        <path fill="#dc5343" d="M66 58h23v6H76v3h-4v5h-7v-4h4v-4h-3z" />
        <path stroke="#ffa47d" d="M70 62h13" />
      </g>
      <g v-else-if="gear.목 === 'star'" data-item="star">
        <path fill="none" d="M69 58l6 10h6l6-10" />
        <path fill="#425468" d="M72 65h4v-2h5v2h4v9H72z" />
        <path fill="#9cd3de" d="M76 67h5v5h-5z" />
        <path stroke="white" d="M77 68h2" />
      </g>
      <BerryGear v-else-if="gear.목" :item="gear.목" />
      <path
        v-else-if="!gear.옷"
        :fill="'url(#' + gingham + ')'"
        d="M69 59h18v6h-4v3h-3v2h-4v-2h-3v-3h-4z"
      />
      <g transform="translate(-4 -4) scale(1.05)">
        <g class="berry">
          <path
            d="M58 42V20h4v3h4v3h4v4h16v-4h4v-3h4v-3h4v22h2v10h-4v4h-6v3h-6v2H72v-2h-6v-3h-6v-4h-4V42z"
          />
          <g stroke="none">
            <path fill="#c19399" d="M61 26h2v3h3v3h2v2h-4v3h-3zM95 26h-2v3h-3v3h-2v2h4v3h3z" />
            <path fill="#8596aa" d="M60 42v-4h5v-3h6v-3h14v3h5v2H76v2H65v3z" />
            <path
              v-if="sleepy"
              fill="none"
              stroke="#172234"
              stroke-width="2"
              d="M62 45v2h2v1h6v-1h2v-2m12 0v2h2v1h6v-1h2v-2"
            />
            <g v-else>
              <use :href="'#' + eye" x="63" y="41" />
              <use :href="'#' + eye" x="85" y="41" />
            </g>
            <path fill="#99a8b8" d="M69 53h5v-2h8v2h5v3h-5v2h-8v-2h-5z" />
            <path class="tongue" fill="#f59b9a" d="M76 55h4v3h-1v1h-3z" />
            <path fill="#202938" d="M75 51h6v2h-2v2h-2v-2h-2z" />
            <path
              stroke="#37465a"
              stroke-width="1"
              d="M65 51l-12-2m12 5-11 2m37-5 12-2m-12 5 11 2"
            />
          </g>
          <g v-if="gear.머리 === 'map'" data-item="map">
            <path fill="#eab86f" d="M64 30h3v-7h4v-3h14v3h4v7h4v4H64z" />
            <path fill="#638a61" d="M67 26h22v4H67z" />
            <path stroke="#fff1bd" d="M72 23h8" />
          </g>
          <g v-else-if="gear.머리 === 'heart'" data-item="heart">
            <path fill="#f37d89" d="M86 30v-4h4v2h2v-2h4v5h-2v2h-2v2h-2v-2h-2v-3z" />
            <path stroke="#ffe7e6" d="M87 28h2" />
          </g>
          <g v-else-if="gear.머리 === 'crown'" data-item="crown">
            <path fill="#ffce4c" d="M68 29V19h3v3h4v-3h2v-3h2v3h2v3h4v-3h3v11H68z" />
            <path stroke="#fff1ad" d="M70 27h16" />
            <path stroke="#c85b40" d="M77 25h2" />
          </g>
          <BerryGear v-else-if="gear.머리" :item="gear.머리" />
          <g
            v-if="gear.얼굴 === 'pen' || gear.얼굴 === 'sign'"
            :data-item="gear.얼굴"
            stroke="#202a39"
            :fill="gear.얼굴 === 'sign' ? '#25354b' : 'none'"
          >
            <path
              d="M62 39h10v2h2v10h-2v2H62v-2h-2V41h2zm22 0h10v2h2v10h-2v2H84v-2h-2V41h2zM74 44h8"
            />
            <path v-if="gear.얼굴 === 'sign'" stroke="#90aecc" d="M63 46l4-4m18 4 4-4" />
          </g>
          <BerryGear v-else-if="gear.얼굴" :item="gear.얼굴" />
        </g>
      </g>
      <path
        class="right-paw"
        :fill="gear.옷 === 'santa-coat' ? '#dc4e4e' : undefined"
        d="M85 66h5v2h2v4h-7z"
      />
      <!-- 앞발이 입에서 볼로 이동할 때 팔도 함께 접힌다. -->
      <path
        class="rest"
        :fill="gear.옷 === 'santa-coat' ? '#dc4e4e' : undefined"
        d="M66 66h5v6h-7v-4h2z"
      />
      <g class="groom">
        <path class="arm" d="M66 69L71 62" stroke-width="8" stroke-linecap="round" />
        <path
          class="arm"
          d="M66 69L71 62"
          :stroke="gear.옷 === 'santa-coat' ? '#dc4e4e' : '#64758b'"
          stroke-width="5"
          stroke-linecap="round"
        />
        <g class="paw">
          <path d="M67 58h2v-2h6v2h2v5h-2v2h-6v-2h-2z" />
          <path stroke="none" fill="#a7b7c8" d="M69 58h2v2h-2zm4 0h2v2h-2z" />
        </g>
      </g>
    </g>
  </svg>
</template>
<style scoped>
.green {
  fill: #316652;
}
.green path:nth-child(2) {
  fill: #69b288;
}
.green path:last-child {
  fill: #45886c;
}
.groom,
.tongue {
  opacity: 0;
}
.curious {
  overflow: visible;
}
@media (prefers-reduced-motion: no-preference) {
  .curious .berry {
    transform-box: fill-box;
    transform-origin: 50% 85%;
    animation: curious-tilt 2.6s ease-in-out;
  }
  .curious .tail,
  .curious .rest,
  .curious .groom,
  .curious .arm,
  .curious .paw,
  .curious .tongue {
    animation: none;
  }
  @keyframes curious-tilt {
    0%,
    7%,
    100% {
      transform: rotate(0deg);
    }
    24%,
    48% {
      transform: rotate(15deg);
    }
    61%,
    77% {
      transform: rotate(10deg);
    }
  }
  svg {
    --cycle: 9s;
  }
  .berry {
    transform-origin: 78px 58px;
    animation: nod var(--cycle) ease-in-out infinite;
  }
  .tail {
    transform-origin: 70px 76px;
    animation: sway 3s ease-in-out infinite;
  }
  .rest {
    animation: hide var(--cycle) steps(1) infinite;
  }
  .groom {
    animation: show var(--cycle) steps(1) infinite;
  }
  .tongue {
    animation: lick var(--cycle) steps(1) infinite;
  }
  .paw {
    animation: wipe var(--cycle) ease-in-out infinite;
  }
  .arm {
    animation: reach var(--cycle) ease-in-out infinite;
  }
}
@keyframes hide {
  0%,
  47% {
    opacity: 1;
  }
  12% {
    opacity: 0;
  }
}
@keyframes show {
  0%,
  47% {
    opacity: 0;
  }
  12% {
    opacity: 1;
  }
}
@keyframes lick {
  0%,
  19%,
  24% {
    opacity: 0;
  }
  17%,
  22% {
    opacity: 1;
  }
}
@keyframes nod {
  0%,
  12%,
  47%,
  100% {
    transform: none;
  }
  18%,
  23% {
    transform: translate(-2px, 1px) rotate(-5deg);
  }
  20%,
  26% {
    transform: translateX(-1px);
  }
  31%,
  40% {
    transform: translateY(1px) rotate(-8deg);
  }
  35%,
  44% {
    transform: rotate(-3deg);
  }
}
@keyframes sway {
  50% {
    transform: rotate(-9deg);
  }
}
@keyframes wipe {
  0%,
  12%,
  47%,
  100% {
    transform: translate(-5px, 8px);
  }
  16%,
  25% {
    transform: translateY(2px);
  }
  30%,
  39% {
    transform: translate(-10px, -7px);
  }
  35%,
  44% {
    transform: translate(-6px, -2px);
  }
}
@keyframes reach {
  0%,
  12%,
  47%,
  100% {
    d: path('M66 69L67 68');
  }
  16%,
  25% {
    d: path('M66 69L71 62');
  }
  30%,
  39% {
    d: path('M66 69L62 54');
  }
  35%,
  44% {
    d: path('M66 69L66 58');
  }
}
@media (prefers-reduced-motion: no-preference) {
  .walking .berry,
  .walking .groom,
  .walking .tongue,
  .walking .paw,
  .walking .arm {
    animation: none;
  }
  .walking .figure {
    animation: hop 0.36s ease-in-out infinite;
  }
  .walking .feet {
    animation: walk 0.72s ease-in-out infinite;
  }
  .walking .rest,
  .walking .right-paw {
    animation: swing 0.72s ease-in-out infinite;
  }
  .walking .right-paw {
    animation-delay: -0.36s;
  }
}
@keyframes hop {
  50% {
    transform: translateY(-1.5px);
  }
}
@keyframes swing {
  50% {
    transform: translate(1px, -3px);
  }
}
@keyframes walk {
  0%,
  50%,
  100% {
    d: path('M69 60h19v19h-8v-4h-3v4h-8z');
  }
  25% {
    d: path('M69 60h19v19h-8v-4h-3v1h-8z');
  }
  75% {
    d: path('M69 60h19v16h-8v-1h-3v4h-8z');
  }
}
.sleepy {
  overflow: visible;
}
@media (prefers-reduced-motion: no-preference) {
  .sleepy .tail,
  .sleepy .rest,
  .sleepy .groom,
  .sleepy .arm,
  .sleepy .paw,
  .sleepy .tongue {
    animation: none;
  }
  .sleepy .berry {
    transform-box: fill-box;
    transform-origin: 50% 85%;
    animation: doze 2.5s ease-in-out infinite;
  }
}
@keyframes doze {
  0%,
  100% {
    transform: none;
  }
  56%,
  68% {
    transform: translateY(3px) rotate(9deg);
  }
  79% {
    transform: translateY(-1px) rotate(-2deg);
  }
}
.still :is(.figure, .berry, .tail, .feet, .right-paw, .rest, .groom, .arm, .paw, .tongue) {
  animation: none;
}
</style>
