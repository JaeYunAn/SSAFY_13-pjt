<script setup>
import BerryCat from '@/components/home/BerryCat.vue'

defineProps({ transparent: Boolean })
</script>
<template>
  <div class="trail" :class="{ transparent }" aria-hidden="true">
    <svg v-if="!transparent" class="hills" viewBox="0 0 440 112" shape-rendering="crispEdges">
      <circle cx="345" cy="32" r="21" fill="#ffe29a" />
      <path fill="white" d="M46 31v-5h12v-6h20v6h9v5zm222 13v-5h15v-7h16v7h10v5z" />
      <path
        fill="#c2dbcc"
        d="M0 100V78h24v-9h19v-9h22v8h20v10h20v8h52v-8h23v-9h20v-9h22v10h17v10h27v8h25v-9h16V69h20v-9h20V49h24v12h22v12h19v9h28v18z"
      />
      <path fill="#91ba92" d="M0 100V90h70v-6h47v5h24v5h65v-6h27v-5h37v6h32v4h71v-8h67v15z" />
      <path fill="#f4dcad" d="M0 100h440v12H0z" />
      <path stroke="#b79460" stroke-width="2" stroke-dasharray="6 10" d="M10 107h420" />
      <g v-for="x in [14, 416]" :key="x" :transform="'translate(' + x + ' 98)'">
        <path fill="#815739" d="M0 0v-43h4V0z" />
        <path fill="#306c54" d="M-9-9v-8h4v-9h-2v-5h4v-10h3v-6h4v6h3v10h4v5H9v9h4v8z" />
      </g>
    </svg>
    <div class="walker">
      <BerryCat walking class="traveler" />
    </div>
  </div>
</template>
<style scoped>
.trail {
  width: min(440px, 100%);
  position: relative;
  margin: 0 auto 22px;
  background: #e7f4f4;
  overflow: hidden;
  border-radius: 18px;
}
.trail.transparent {
  background: transparent;
  aspect-ratio: 440 / 112;
}
svg {
  display: block;
  width: 100%;
}
.walker {
  position: absolute;
  width: 20%;
  bottom: 7%;
  left: 40%;
}
.traveler {
  width: 100%;
  display: block;
}
@media (prefers-reduced-motion: no-preference) {
  .walker {
    left: 0;
    animation: cross 8s linear infinite alternate;
  }
  .traveler {
    animation: turn 16s steps(1) infinite;
  }
}
@keyframes cross {
  from {
    transform: translateX(32%);
  }
  to {
    transform: translateX(368%);
  }
}
@keyframes turn {
  0% {
    transform: scaleX(1);
  }
  50% {
    transform: scaleX(-1);
  }
}
</style>
