<script setup>
import { computed, ref, watch } from 'vue'
import client from '@/api/client'
import { packingGroups, packingKey, packingProgress, readPacking } from './packing'

const props = defineProps({ trip: { type: Object, required: true } })
const panel = ref(null)
const data = ref(readPacking(null))
const key = ref('')
const loading = ref(false)
const warning = ref('')
const draft = ref('')
const error = ref('')
const recommendations = computed(() => packingGroups(props.trip))
const defaults = computed(() => Object.values(recommendations.value).flat())
const groups = computed(() =>
  Object.entries({
    ...recommendations.value,
    '직접 추가': data.value.custom.filter((item) => !defaults.value.includes(item)),
  })
    .map(([title, items]) => ({
      title,
      items: items.filter((item) => !data.value.hidden.includes(item)),
    }))
    .filter((group) => group.items.length),
)
const items = computed(() => groups.value.flatMap((group) => group.items))
const score = computed(() => packingProgress(items.value, data.value.checked))
const messages = [
  '가볍게 하나부터 챙겨 봐요.',
  '첫 별 획득! 좋은 출발이에요.',
  '별이 두 개! 조금만 더 챙겨요.',
  '준비 완료! 베리와 떠나요.',
]

async function open() {
  panel.value.showModal()
  if (key.value || loading.value || warning.value) return
  loading.value = true
  try {
    const { data: me } = await client.get('/accounts/me/')
    if (!me.id || !props.trip.id) throw new Error()
    const storageKey = packingKey(me.id, props.trip.id)
    data.value = readPacking(localStorage.getItem(storageKey))
    key.value = storageKey
  } catch {
    warning.value = '기록을 불러올 수 없어 이번 화면에서만 체크할 수 있어요.'
  } finally {
    loading.value = false
  }
}
watch(
  data,
  () => {
    if (!key.value) return
    try {
      localStorage.setItem(key.value, JSON.stringify(data.value))
      warning.value = ''
    } catch {
      warning.value = '브라우저에 저장하지 못했어요. 창을 나가면 변경 사항이 사라질 수 있어요.'
    }
  },
  { deep: true, flush: 'post' },
)

function add() {
  const name = draft.value.trim()
  if (!name) return
  if (items.value.includes(name)) {
    error.value = '이미 목록에 있는 준비물이에요.'
    return
  }
  data.value.hidden = data.value.hidden.filter((item) => item !== name)
  if (!defaults.value.includes(name) && !data.value.custom.includes(name))
    data.value.custom.push(name)
  draft.value = ''
  error.value = ''
}
function restore() {
  data.value.hidden = []
  error.value = ''
}
function check(name, packed) {
  if (packed) data.value.checked.push(name)
  else data.value.checked = data.value.checked.filter((item) => item !== name)
}
function remove(name) {
  if (defaults.value.includes(name)) data.value.hidden.push(name)
  data.value.custom = data.value.custom.filter((item) => item !== name)
  data.value.checked = data.value.checked.filter((item) => item !== name)
  error.value = ''
}
</script>

<template>
  <button type="button" class="pack-open" aria-haspopup="dialog" @click="open">
    여행 준비물 <span v-if="key">{{ score.percent }}%</span>
  </button>
  <dialog ref="panel" aria-labelledby="packing-title">
    <header>
      <div>
        <small>PACKING QUEST</small>
        <h2 id="packing-title">베리의 여행 가방</h2>
      </div>
      <button type="button" aria-label="준비물 닫기" autofocus @click="panel.close()">닫기</button>
    </header>
    <p v-if="loading" role="status">가방을 열고 있어요.</p>
    <template v-else>
      <div class="quest" :class="{ ready: score.stars === 3 }" role="status">
        <svg :key="score.count" viewBox="0 0 32 32" shape-rendering="crispEdges" aria-hidden="true">
          <path fill="#c5d4ba" d="M3 29h26v2H3z" />
          <path fill="#284438" d="M11 2h10v4h3v2h2v7h3v13h-3v2H6v-2H3V15h3V8h2V6h3z" />
          <path fill="#fff5d6" d="M13 4h6v2h-6z" />
          <path fill="#e5a443" d="M8 8h16v20H8zM5 17h2v9H5zm20 0h2v9h-2z" />
          <path fill="#ffda78" d="M8 8h16v6H8zM10 19h12v7H10z" />
          <path fill="#284438" d="M8 14h16v2H8zM10 20h12v1H10z" />
          <path fill="#805331" d="M10 12h3v6h-3zm9 0h3v6h-3z" />
          <path fill="#fff" d="M11 14h1v2h-1zm9 0h1v2h-1z" />
          <path fill="#315d4b" d="M14 9h4v3h-4z" />
        </svg>
        <div class="meter">
          <div class="level">
            <b>{{ score.count }} / {{ items.length }}개</b
            ><span class="stars" :aria-label="'별 ' + score.stars + '개'"
              ><i v-for="n in 3" :key="n" :class="{ earned: n <= score.stars }">★</i></span
            ><b>{{ score.percent }}%</b>
          </div>
          <div class="track"><div :style="{ width: score.percent + '%' }"></div></div>
          <strong>{{ messages[score.stars] }}</strong>
        </div>
      </div>
      <p class="note" :role="warning ? 'alert' : undefined">
        {{ warning || '이 브라우저에만 자동 저장돼요. 여권 번호 등 개인 정보는 적지 마세요.' }}
      </p>
      <form @submit.prevent="add">
        <input
          v-model="draft"
          maxlength="50"
          aria-label="새 준비물"
          placeholder="직접 추가하기 · 예) 필름 카메라"
          @input="error = ''"
        /><button class="primary" :disabled="!draft.trim()">＋ 추가</button>
      </form>
      <p v-if="error" role="alert">{{ error }}</p>
      <section v-for="group in groups" :key="group.title">
        <h3>
          {{ group.title }}
          <small
            >{{ group.items.filter((item) => data.checked.includes(item)).length }} /
            {{ group.items.length }}</small
          >
        </h3>
        <div class="grid">
          <div class="item" v-for="item in group.items" :key="item">
            <label
              ><input
                type="checkbox"
                :checked="data.checked.includes(item)"
                @change="check(item, $event.target.checked)"
              /><span>{{ item }}</span></label
            >
            <button type="button" :aria-label="item + ' 목록에서 빼기'" @click="remove(item)">
              ×
            </button>
          </div>
        </div>
      </section>
      <button v-if="data.hidden.length" type="button" class="restore" @click="restore">
        뺀 추천 준비물 복원
      </button>
    </template>
  </dialog>
</template>

<style scoped>
.trip-page button.pack-open {
  background: #ffedbb;
  color: #634611;
}
dialog {
  box-sizing: border-box;
  width: min(700px, 94vw);
  max-height: 86vh;
  overflow: auto;
  overscroll-behavior: contain;
  border: none;
  border-radius: 24px;
  color: var(--ink);
  padding: 0 28px 28px;
  background: var(--paper);
  box-shadow: 0 20px 80px #122c2940;
}
dialog::backdrop {
  background: #132f2b77;
  backdrop-filter: blur(3px);
}
header,
.level,
form,
.item,
label,
.quest {
  display: flex;
  align-items: center;
  gap: 10px;
}
header,
.level,
.item {
  justify-content: space-between;
}
header {
  position: sticky;
  top: 0;
  background: var(--paper);
  padding: 20px 0 14px;
  z-index: 1;
}
header small {
  font: bold 12px monospace;
  color: #526d5a;
  letter-spacing: 0.15em;
}
.trip-page header h2 {
  font-size: 26px;
  letter-spacing: -0.05em;
  margin: 2px 0;
}
.quest {
  gap: 20px;
  background: #e3eee0;
  border-radius: 18px;
  padding: 16px 22px;
}
.ready {
  background: linear-gradient(115deg, #ffe6a3, #fff5d9);
}
svg {
  width: 17%;
  max-width: 88px;
}
.meter,
label {
  flex: 1;
  min-width: 0;
}
.stars {
  display: flex;
  gap: 3px;
}
i {
  font: normal 24px/1 sans-serif;
  color: #fff;
  text-shadow: 0 2px #a7b9a3;
}
.earned {
  color: #f2ae26;
  text-shadow: 0 2px #ae641d;
}
.track {
  height: 12px;
  background: white;
  border-radius: 4px;
  overflow: hidden;
  margin: 10px 0 6px;
}
.track div {
  height: 100%;
  background: repeating-linear-gradient(90deg, #35745c 0 18px, #529473 18px 20px);
}
.note {
  font-size: 13px;
  color: #506257;
}
form input {
  min-width: 0;
  flex: 1;
}
h3 {
  font-size: 16px;
  margin: 18px 0 8px;
}
h3 small {
  margin-left: 5px;
  color: #557363;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 245px), 1fr));
  gap: 8px;
}
.item {
  background: white;
  border: 1px solid var(--edge);
  border-radius: 12px;
  padding-right: 4px;
}
.item:has(:checked) {
  background: #e9f1e7;
}
label {
  cursor: pointer;
  padding: 12px;
  overflow-wrap: anywhere;
  font-size: 15px;
}
label input {
  width: 18px;
  height: 18px;
  flex: none;
  margin: 0;
}
input:checked + span {
  color: #536b5e;
  text-decoration: line-through;
}
.item button {
  background: transparent;
  color: #647a70;
  font-size: 20px;
  padding: 0 10px;
}
.restore {
  margin-top: 18px;
}
@media (prefers-reduced-motion: no-preference) {
  .track div {
    transition: width 0.32s;
  }
  svg {
    animation: hop 0.38s ease-out;
  }
  .ready svg {
    animation: hop 0.45s ease-out 2;
  }
  @keyframes hop {
    45% {
      transform: translateY(-7px) rotate(6deg);
    }
  }
}
</style>
