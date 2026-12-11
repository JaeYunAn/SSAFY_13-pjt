<script setup>
defineProps({
  title: { type: String, required: true },
})
</script>

<template>
  <section>
    <h1>{{ title }}</h1>
    <p>준비 중인 화면입니다.</p>
  </section>
</template>
