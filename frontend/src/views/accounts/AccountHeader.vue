<script setup>
import BerryCat from '@/components/home/BerryCat.vue'
defineProps({ title: { type: String, required: true }, caption: { type: String, required: true } })
</script>

<template>
  <header>
    <div>
      <small>{{ caption }}</small>
      <h1>{{ title }}</h1>
    </div>
    <div class="stamp" aria-hidden="true"><BerryCat curious /></div>
  </header>
</template>

<style scoped>
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  border-bottom: 2px dashed var(--edge);
  padding-bottom: 20px;
  margin-bottom: 24px;
}
small {
  font: 700 13px var(--site-font);
  color: var(--pine);
  letter-spacing: 0.13em;
}
.page .account-form header h1 {
  margin: 4px 0 0;
}
.stamp {
  display: grid;
  place-items: center;
  background: #fff1cc;
  border: 2px dotted #bf9746;
  outline: 4px solid #fff1cc;
  border-radius: 12px;
  transform: rotate(6deg);
  width: 72px;
  height: 80px;
  flex-shrink: 0;
}
.stamp svg {
  width: 60px;
}
</style>
