<script setup>
import { useId } from 'vue'
const eye = useId()
const gingham = useId()
defineProps({ curious: Boolean, walking: Boolean, sleepy: Boolean })
</script>
<template>
  <svg
    :class="{ curious, walking, sleepy }"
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
      <g fill="#c36c37">
        <path d="M83 58h5v-4h8v4h4v3h2v12h-3v2H83z" />
        <path fill="#eea64b" d="M88 58h12v3h2v5H88z" />
        <path fill="#ffd881" d="M94 64h3v5h-3z" />
        <path fill="#de8d42" d="M97 69h7v5h-7z" />
      </g>
      <path class="feet" d="M69 60h19v19h-8v-4h-3v4h-8z" />
      <path fill="#96a6b7" stroke="none" d="M72 68h12v5H72z" />
      <path fill="#df8b3c" d="M66 60h5v11h-5zm19 0h5v11h-5z" />
      <path :fill="'url(#' + gingham + ')'" d="M69 59h18v6h-4v3h-3v2h-4v-2h-3v-3h-4z" />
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
        </g>
      </g>
      <path class="right-paw" d="M85 66h5v2h2v4h-7z" />
      <!-- 앞발이 입에서 볼로 이동할 때 팔도 함께 접힌다. -->
      <path class="rest" d="M66 66h5v6h-7v-4h2z" />
      <g class="groom">
        <path class="arm" d="M66 69L71 62" stroke-width="8" stroke-linecap="round" />
        <path
          class="arm"
          d="M66 69L71 62"
          stroke="#64758b"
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
</style>
