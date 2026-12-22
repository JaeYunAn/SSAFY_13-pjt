<script setup>
defineProps({ name: { type: String, required: true } })
</script>

<template>
  <svg class="purpose-icon" viewBox="0 0 16 16" shape-rendering="crispEdges" aria-hidden="true">
    <g v-if="name === '휴식'">
      <path fill="#39435a" d="M1 4h2v3h3V5h3v2h5v2h1v5h-2v-2H3v2H1z" />
      <path fill="#f6e9cb" d="M3 8h4v2H3z" />
      <path fill="#83aec9" d="M8 8h5v1h1v3H8z" />
      <path fill="#b9dbe7" d="M8 8h5v1H8z" />
    </g>
    <g v-else-if="name === '맛집'">
      <path fill="#39435a" d="M5 2h6v1h2v2h1v6h-1v2h-2v1H5v-1H3v-2H2V5h1V3h2z" />
      <path fill="#fff1c9" d="M5 3h6v2h2v6h-2v2H5v-2H3V5h2z" />
      <path fill="#a85d39" d="M6 5h4v1h2v4h-2v1H6v-1H4V6h2z" />
      <path fill="#e9a45b" d="M6 6h4v3H6z" />
      <path fill="#63945d" d="M5 10h2v1H5zm5-5h2v1h-2z" />
    </g>
    <g v-else-if="name === '자연'">
      <path fill="#39435a" d="M7 1h2v2h3v3h2v3h-2v3H9v3H7v-3H4V9H2V6h2V3h3z" />
      <path fill="#54885f" d="M7 3h2v2h3v3h1v1h-3v2H6V9H3V8h2V5h2z" />
      <path fill="#9fc578" d="M7 4h2v2H7zm-2 3h2v2H5z" />
      <path fill="#a87952" d="M7 11h2v3H7z" />
    </g>
    <g v-else-if="name === '문화'">
      <path fill="#39435a" d="M7 1h2v1h3v2h2v3h-1v5h2v3H1v-3h2V7H2V4h2V2h3z" />
      <path fill="#d7b783" d="M7 3h2v1h3v2H4V4h3zM2 13h12v1H2z" />
      <path fill="#fff0ca" d="M4 7h2v5H4zm3 0h2v5H7zm3 0h2v5h-2z" />
    </g>
    <g v-else-if="name === '쇼핑'">
      <path fill="#39435a" d="M6 2h4v1h1v3h3v8h-1v1H3v-1H2V6h3V3h1zm1 2v2h2V4z" />
      <path fill="#c78e99" d="M4 7h8v6H4z" />
      <path fill="#efbec2" d="M4 7h8v2H4z" />
      <path fill="#fff3df" d="M5 9h2v3H5zm4 0h2v3H9z" />
    </g>
    <g v-else-if="name === '활동'">
      <path fill="#39435a" d="M3 2h5v2h2v3h2v2h2v2h1v3H1v-3h1V4h1z" />
      <path fill="#ba9256" d="M4 3h3v3h2v2h2v2h2v1H3V5h1z" />
      <path fill="#f4d68a" d="M5 5h2v1H5zm1 2h2v1H6z" />
      <path fill="#fff1d0" d="M2 12h12v1H2z" />
    </g>
    <g v-else>
      <path fill="#39435a" d="M7 1h2v4h2v2h4v2h-4v2H9v4H7v-4H5V9H1V7h4V5h2z" />
      <path fill="#efbd4e" d="M7 4h2v3h3v2H9v3H7V9H4V7h3z" />
      <path fill="#fff2be" d="M7 7h2v2H7z" />
    </g>
  </svg>
</template>

<style scoped>
.purpose-icon {
  display: block;
  flex: none;
  width: 26px;
  height: 26px;
}
</style>
