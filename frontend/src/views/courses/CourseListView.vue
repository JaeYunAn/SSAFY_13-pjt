<script setup>
import { allPages, useList, useResource } from '../community/shared'
import CommunityTop from '../community/CommunityTop.vue'
import ListResults from '../community/ListResults.vue'
import { placeText, nightsOf } from '@/views/trips/stays'
const { data, loading, error, params, change } = useList('/courses/', ['destination'])
const { data: cities, error: cityError } = useResource(
  () => true,
  () => allPages('/destinations/'),
)
</script>
<template>
  <section class="board">
    <CommunityTop tab="여행 코스">
      <select
        aria-label="여행지"
        :value="params.destination || ''"
        @change="change({ destination: $event.target.value })"
      >
        <option value="">모든 여행지</option>
        <option v-for="city in cities" :value="city.id" :key="city.id">{{ city.name }}</option>
      </select>
    </CommunityTop>
    <div class="row spread intro">
      <p>마음에 드는 코스를 내 일정으로 가져와 보세요. 추천을 많이 받은 코스부터 보여 줘요.</p>
      <RouterLink to="/trips">내 여행에서 코스 공개하기 →</RouterLink>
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
        <RouterLink v-if="params.destination" :to="{ name: 'courses' }"
          >모든 여행지 보기</RouterLink
        ></template
      >
      <div class="courses">
        <RouterLink
          class="entry"
          v-for="course in data.results"
          :key="course.id"
          :to="{ name: 'course-detail', params: { id: course.id } }"
        >
          <div class="row spread">
            <span class="tag">{{ placeText(course) }}</span
            ><strong>{{
              nightsOf(course)
                ? nightsOf(course) + '박 ' + (nightsOf(course) + 1) + '일'
                : '당일치기'
            }}</strong>
          </div>
          <h2>{{ course.title }}</h2>
          <div>{{ course.start_date }} ~ {{ course.end_date }}</div>
          <div class="counts">
            👍 추천 {{ course.like_count }} · 댓글 {{ course.comment_count }}
          </div>
          <footer class="row spread">
            <span>{{ course.nickname || '여행자' }}</span
            ><b>코스 보기 →</b>
          </footer>
        </RouterLink>
      </div>
    </ListResults>
  </section>
</template>

<style scoped>
.intro {
  gap: 8px 20px;
  margin: 12px 0 18px;
  color: #50675f;
}
.intro p {
  margin: 0;
  word-break: keep-all;
}
.intro a {
  text-decoration: none;
  font-weight: 700;
}
.board .courses {
  gap: 22px;
  margin-top: 24px;
}
.board .courses .counts {
  color: #31574a;
  font-size: 14px;
  font-weight: 600;
}
.board .courses .entry {
  display: flex;
  flex-direction: column;
  padding: 24px;
  background: linear-gradient(135deg, #e6f1e5, white 72%);
  color: #50675f;
  font-size: 14px;
}
.board .courses .entry:nth-child(3n + 2) {
  background: linear-gradient(135deg, #fff0d0, white 72%);
}
.board .courses .entry:nth-child(3n) {
  background: linear-gradient(135deg, #dfedef, white 72%);
}
.board .courses .tag {
  background: #ffffffca;
  padding: 5px 12px;
  border-radius: 10px;
}
.entry h2 {
  word-break: keep-all;
  text-wrap: balance;
  color: var(--ink);
  font-size: 23px;
  letter-spacing: -0.04em;
  flex: 1;
  margin: 24px 0 4px;
}
.entry footer {
  border-top: 2px dashed #cbd8cf;
  margin-top: 24px;
  padding-top: 16px;
}
.entry b,
.entry strong {
  color: var(--pine);
}
.entry:hover b {
  text-decoration: underline;
}
</style>
