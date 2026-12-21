<script setup>
import { computed } from 'vue'
import { optionsOf } from './survey'

const props = defineProps({
  question: { type: Object, required: true },
  error: { type: String, default: '' },
  required: Boolean,
})
// 답하지 않았으면 undefined다. 여러 개 고르기의 상관없음은 [], 숫자의 상관없음은 null이다.
const answer = defineModel({ type: null })

const options = computed(() => (props.question.choices ? optionsOf(props.question) : []))

function toggle(value) {
  const picked = answer.value ?? []
  const next = picked.includes(value) ? picked.filter((item) => item !== value) : [...picked, value]
  answer.value = next.length ? next : undefined
}

function setNumber(event) {
  answer.value = event.target.value === '' ? undefined : Number(event.target.value)
}
</script>

<template>
  <fieldset class="question">
    <legend>{{ question.text }} <span v-if="required" class="required-mark">(필수)</span></legend>
    <div class="chips">
      <template v-if="question.type === 'one'">
        <label v-for="option in options" :key="option.value" class="chip">
          <input
            type="radio"
            :name="question.key"
            :checked="answer === option.value"
            @change="answer = option.value"
          />
          <span>{{ option.label }}</span>
        </label>
      </template>
      <template v-else-if="question.type === 'many'">
        <label v-for="option in options" :key="option.value" class="chip">
          <input
            type="checkbox"
            :checked="answer?.includes(option.value)"
            @change="toggle(option.value)"
          />
          <span>{{ option.label }}</span>
        </label>
        <label class="chip">
          <input
            type="checkbox"
            :checked="answer?.length === 0"
            @change="answer = answer?.length === 0 ? undefined : []"
          />
          <span>{{ question.none }}</span>
        </label>
      </template>
      <template v-else>
        <label class="with-unit">
          <input
            type="number"
            :min="question.min"
            :max="question.max"
            :aria-label="question.name"
            :value="answer ?? ''"
            @input="setNumber"
          />
          {{ question.unit }}
        </label>
        <label class="chip">
          <input
            type="checkbox"
            :checked="answer === null"
            @change="answer = answer === null ? undefined : null"
          />
          <span>{{ question.none }}</span>
        </label>
      </template>
    </div>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
  </fieldset>
</template>
