<script setup>
import { allPages, useList, useResource } from '../community/shared'
import ListResults from '../community/ListResults.vue'
import { placeText } from '@/views/trips/stays'
const { data, loading, error, params, change } = useList('/courses/', ['destination'])
const { data: cities, error: cityError } = useResource(
  () => true,
  () => allPages('/destinations/'),
)
</script>
<template>
  <section class="board">
    <header class="row spread">
      <h1>여행 코스</h1>
      <RouterLink to="/trips">내 여행에서 코스 공개하기 →</RouterLink>
    </header>
    <div class="row spread filters">
      <span>마음에 드는 코스를 내 일정으로 가져와 보세요.</span>
      <select
        aria-label="여행지"
        :value="params.destination || ''"
        @change="change({ destination: $event.target.value })"
      >
        <option value="">모든 여행지</option>
        <option v-for="city in cities" :value="city.id" :key="city.id">{{ city.name }}</option>
      </select>
    </div>
    <p v-if="cityError" role="alert">{{ cityError }}</p>
    <ListResults
      :data="data"
      :loading="loading"
      :error="error"
      :page="Number(params.page || 1)"
      @page="change({ page: $event })"
    >
      <template #empty
        >아직 공개된 코스가 없어요.
        <RouterLink v-if="params.destination" to="/courses">모든 여행지 보기</RouterLink></template
      >
      <div class="courses">
        <RouterLink
          class="entry"
          v-for="course in data.results"
          :key="course.id"
          :to="'/courses/' + course.id"
        >
          <div class="row spread">
            <span class="tag">{{ placeText(course) }}</span
            ><span aria-hidden="true">↗</span>
          </div>
          <h2>{{ course.title }}</h2>
          <div>{{ course.start_date }} ~ {{ course.end_date }}</div>
          <div class="muted">{{ course.nickname || '여행자' }}</div>
        </RouterLink>
      </div>
    </ListResults>
  </section>
</template>
