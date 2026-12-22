// 여행 조건 설문. 문항과 선택지는 docs/spec.md 3번과 4번을 따른다.

export const ANY = '상관없음'
export const PURPOSES = ['휴식', '맛집', '자연', '문화', '쇼핑', '활동']
export const TRANSPORTS = ['대중교통', '렌터카', '도보 위주', ANY]

const LEVELS = [
  { value: 0, label: ANY },
  { value: 1, label: '고려하면 좋음' },
  { value: 2, label: '중요' },
]

// name은 추천 결과에서 답을 보여 줄 때 쓰는 짧은 이름이다.
export const level = (key, name, text) => ({ key, name, text, type: 'one', choices: LEVELS })
export const one = (key, name, text, choices) => ({ key, name, text, type: 'one', choices })
export const many = (key, name, text, choices, none = ANY) => ({
  key,
  name,
  text,
  type: 'many',
  choices,
  none,
})
const number = (key, name, text, options) => ({ key, name, text, type: 'number', ...options })

// 점수에 쓰는 위생 문항 (Q08~Q10)
export const NEEDS = [
  level('need_water', '안전한 물', '안전한 식수와 수질이 얼마나 중요한가요?'),
  level('need_toilet', '화장실', '화장실 청결이 얼마나 중요한가요?'),
  level('need_internet', '인터넷', '인터넷과 통신 환경이 얼마나 중요한가요?'),
]

export const LODGING_STATUS = one('lodging_status', '숙소', '숙소를 정했나요?', [
  '정했어요',
  '아직이에요',
  ANY,
])

// Q11. 답은 저장하지 않고 다음 화면만 정한다. 정한 일정은 일정 화면에서 넣고 고정한다.
export const FIXED_SCHEDULE = one('fixed_schedule', '정한 일정', '이미 정한 일정이 있나요?', [
  '없음',
  '일부',
  '전부',
])

// 건너뛸 수 있는 문항 (Q14~Q41). lodging은 숙소를 정했으면 접어 두는 카드다.
export const CARDS = [
  {
    title: '치안과 의료',
    questions: [
      level('general_safety', '치안', '여행지의 전반적인 치안이 얼마나 중요한가요?'),
      level('night_safety', '야간 안전', '야간 활동과 이동의 안전이 얼마나 중요한가요?'),
      level('lodging_area_safety', '숙소 주변 치안', '숙소 주변 치안이 얼마나 중요한가요?'),
      level('medical_access', '병원·약국', '병원과 약국 접근성이 얼마나 중요한가요?'),
    ],
  },
  {
    title: '숙소 위치',
    help: '숙소에서 걸어서 15분 안에 갈 수 있는 곳을 묻습니다.',
    lodging: true,
    questions: [
      level('city_center', '숙소에서 도심까지 도보 15분', '도심·중심지가 가까운 것이 중요한가요?'),
      level(
        'attractions_nearby',
        '숙소에서 관광지까지 도보 15분',
        '주요 관광지가 가까운 것이 중요한가요?',
      ),
      level(
        'transit_nearby',
        '숙소에서 정류장까지 도보 15분',
        '지하철역·버스 정류장이 가까운 것이 중요한가요?',
      ),
      level(
        'restaurants_nearby',
        '숙소에서 식당가까지 도보 15분',
        '식당가가 가까운 것이 중요한가요?',
      ),
      level(
        'shops_nearby',
        '숙소에서 편의점·마트까지 도보 15분',
        '편의점·마트가 가까운 것이 중요한가요?',
      ),
      one('neighborhood', '숙소 주변 환경', '어떤 주변 환경을 선호하나요?', [
        '조용한 지역',
        '번화가',
        ANY,
      ]),
    ],
  },
  {
    title: '숙소 수준',
    lodging: true,
    questions: [
      many('lodging_types', '숙소 유형', '선호하는 숙소 유형은 무엇인가요?', [
        '호텔',
        '리조트',
        '게스트하우스·호스텔',
        '펜션·독채',
        '아파트형',
      ]),
      one('lodging_grade', '숙소 수준', '어느 정도의 숙소 수준을 원하나요?', [
        '실속형',
        '표준형',
        '고급형',
        ANY,
      ]),
      level(
        'lodging_cleanliness',
        '숙소 청결',
        '객실·침구·공용 공간의 위생과 청결이 얼마나 중요한가요?',
      ),
      level('room_comfort', '객실 크기', '객실 크기와 쾌적함이 얼마나 중요한가요?'),
      level('noise_control', '방음', '방음과 낮은 객실 소음이 얼마나 중요한가요?'),
      level(
        'value_for_money',
        '가격 대비 만족도',
        '가격 대비 시설과 서비스 만족도가 얼마나 중요한가요?',
      ),
      number(
        'nightly_lodging_budget',
        '1박 숙소 예산',
        '전체 일행의 1박 숙소 희망 예산은 얼마인가요?',
        { unit: '원', none: '미정', min: 0 },
      ),
    ],
  },
  {
    title: '숙소 시설',
    lodging: true,
    questions: [
      many('lodging_facilities', '숙소 시설', '숙소에서 원하는 시설은 무엇인가요?', [
        { value: 'wifi', label: '무료 Wi-Fi' },
        { value: 'breakfast', label: '조식' },
        { value: 'pool', label: '수영장' },
        { value: 'gym', label: '헬스장' },
        { value: 'parking', label: '주차장' },
        { value: 'laundry', label: '세탁 시설' },
        { value: 'climate_control', label: '냉난방 시설' },
        { value: 'elevator', label: '엘리베이터' },
        { value: 'kitchen', label: '주방 및 취사 시설' },
        { value: 'luggage_storage', label: '짐 보관 서비스' },
      ]),
    ],
  },
  {
    title: '식당 위생',
    questions: [level('restaurant_hygiene', '식당 위생', '식당 위생이 얼마나 중요한가요?')],
  },
  {
    title: '일정 선호',
    questions: [
      number('walk_limit_minutes', '한 번에 걷는 시간', '한 번에 최대 몇 분까지 걷기 괜찮나요?', {
        unit: '분',
        none: ANY,
        min: 1,
      }),
      number(
        'daily_travel_limit_minutes',
        '하루 이동 시간',
        '하루 이동 시간은 최대 몇 분이 좋나요?',
        {
          unit: '분',
          none: ANY,
          min: 1,
          max: 1440,
        },
      ),
      one('crowd_preference', '혼잡도', '관광지 혼잡도는 어떤 편이 좋나요?', [
        '혼잡한 곳 피하기',
        '한산한 시간대 선호',
        ANY,
      ]),
      many('meal_preferences', '식사', '어떤 음식이나 식사 방식을 선호하나요?', [
        '현지 음식',
        '한식',
        '채식 메뉴',
        '간단한 식사',
        '맛집 중심',
      ]),
      one('pace', '여유', '일정과 휴식은 얼마나 여유 있게 잡을까요?', [
        { value: '여유롭게', label: '여유롭게(휴식 넉넉히)' },
        '보통',
        { value: '알차게', label: '알차게(휴식 짧게)' },
        ANY,
      ]),
      many('accessibility', '접근 조건', '이동할 때 필요한 접근 조건이 있나요?', [
        '계단 피하기',
        '엘리베이터 또는 경사로 우선',
      ]),
      many(
        'hard_requirements',
        '꼭 필요한 조건',
        '꼭 충족해야 하는 조건이 있나요?',
        [
          { value: 'medical_15min', label: '숙소에서 도보 15분 이내 병원 또는 약국' },
          { value: 'lodging_elevator', label: '숙소 엘리베이터' },
        ],
        '없음',
      ),
      one('day_trip', '여러 도시 다니기', '한 도시만 다닐까요, 다른 도시도 함께 다닐까요?', [
        { value: '넣기', label: '근교 당일치기 넣기(100km 안, 관광지가 모자라면 근교로 채움)' },
        {
          value: '숙소 옮기기',
          label:
            '숙소를 옮기며 여러 도시 다니기(같은 나라, 유럽과 홍콩·마카오는 이웃 나라도. 여행이 길수록 먼 도시까지)',
        },
        { value: '넣지 않기', label: '한 도시만' },
        ANY,
      ]),
    ],
  },
]

// 선택지를 { value, label } 모양으로 맞춘다.
export function optionsOf(question) {
  return question.choices.map((choice) =>
    typeof choice === 'object' ? choice : { value: choice, label: choice },
  )
}

// 답한 선택 설문을 "치안: 중요"처럼 바꾼다. 상관없음이라고 답한 것은 뺀다.
export function describeAnswers(preferences) {
  return CARDS.flatMap((card) => card.questions).flatMap((question) => {
    const answer = preferences[question.key]
    if (answer === undefined || answer === null || answer === 0 || answer === ANY) return []
    if (question.type === 'number')
      return `${question.name}: ${answer.toLocaleString()}${question.unit}`
    const labels = optionsOf(question)
      .filter(({ value }) => (Array.isArray(answer) ? answer.includes(value) : answer === value))
      .map(({ label }) => label)
    return labels.length ? `${question.name}: ${labels.join(', ')}` : []
  })
}
