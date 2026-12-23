# F37 숙소 Top 5 표시·선택

| 항목 | 내용 |
|---|---|
| 요구사항 | F37 숙소 Top 5 표시·선택 (우선순위 높음), NF07 출처 표시 |
| 먼저 할 프롬프트 | F36, F17(`loadRecommendations`, `ScoreCoverage`), F18(`ask_reasons`, `fill_prompt`). 구간은 F38, 구글 정보는 F40 |
| API | 43 숙소 추천, 44 숙소 추천 결과 조회, 20 여행 수정(숙소 고르기), 48 구간 숙소 고르기 |
| 화면 | `/trips/:id/lodging` (`TripLodgingView.vue`), `LodgingMedia.vue`, `GoogleLodgingPhoto.vue`, `wikimediaLodging.js` |

아래 "프롬프트" 아래의 글을 모두 AI 코딩 도구에 보냅니다.

## 프롬프트

여행지를 고른 뒤 그 도시의 숙소 5곳과 AI 추천 이유를 보여 주고 회원이 직접 고르게 한다. 건너뛸 수 있다. 고른 숙소는 일정의 거점이 되고 본인에게만 보인다. 예약 기능은 없다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

### 1. 모델 `LodgingRecommendation`

| 필드 | 타입 |
|---|---|
| trip | FK Trip, CASCADE, related_name `lodging_recommendations` |
| stay | FK TripStay, CASCADE, null (구간마다 따로 추천, F38) |
| lodging | FK Lodging, CASCADE, `+` |
| rank, score | PositiveSmallInteger |
| score_detail | JSONField |
| ai_reason | TextField |

`ordering=['rank']`. 제약 둘: `UniqueConstraint(['trip','lodging'], condition=Q(stay__isnull=True), name='unique_lodging_recommendation')`, `UniqueConstraint(['stay','lodging'], condition=Q(stay__isnull=False), name='unique_stay_lodging_recommendation')`.

### 2. API (`LodgingRecommendationView`, F17의 `RecommendationView`를 이어받음)

- **43 `POST /api/v1/trips/{id}/lodging-recommendations/[?stay=구간번호]`**: 여행지가 없으면 400 `{"detail": "여행지를 먼저 골라 주세요."}`. 구간이 있으면 `stay_trip(trip, stay)`(그 구간의 도시·숙소·날짜로 바꾼 저장하지 않는 복사본, F38)으로 계산. `rank_lodgings` → `lodging_reasons.make_reasons`(저장 전에) → 그 구간 결과만 지우고 `bulk_create`. 결과가 있으면 201, 없으면 200.
- **44 `GET`**: 저장한 결과. 없는 `stay` 번호는 404.
- 응답 줄 `LodgingRecommendationSerializer`(context에 `trip`과 `distances`): `rank, lodging, name, kind, address, grade, price, rooms, total_price, facilities, distances, image_url, latitude, longitude, source, source_id, score, score_detail, ai_reason`. `distances`는 매번 `Distances.measure`로 잰다.
- 고르기: 구간이 없으면 API 20 `PATCH {lodging}`(그 여행지의 숙소여야 함, 구간이 있는 여행은 `숙소를 옮기는 여행은 구간마다 숙소를 골라 주세요.`), 구간이 있으면 API 48(F38). `null`이면 숙소 없이.

### 3. AI 이유 (`trips/lodging_reasons.py`)

- 이름표: `SCORE_NAMES = {location 위치, kind 종류·등급, facilities 시설, price 가격}`, `PLACE_NAMES = {city_center 도심, attractions_nearby 관광지, transit_nearby 역·정류장, restaurants_nearby 식당, shops_nearby 편의점·마트, medical_access 병원·약국}`, `FACILITY_NAMES`(무료 Wi-Fi, 조식, 수영장, 헬스장, 주차장, 세탁 시설, 냉난방 시설, 엘리베이터, 주방 및 취사 시설, 짐 보관 서비스).
- `PROMPT`(그대로):

```text
당신은 여행 상담가입니다. 아래 회원이 고른 숙소 조건과 숙소 정보만 근거로, 숙소마다 추천하는 이유를 쉬운 한국어 존댓말 2문장으로 쓰세요.

지킬 것
- 주어지지 않은 내용은 쓰지 마세요. 치안, 청결, 방음, 전망, 서비스, 평판은 자료가 없으므로 쓰지 마세요.
- 숙소 이름은 주지 않습니다. 이름을 짐작해 쓰지 말고 "이 숙소"라고 쓰세요.
- "확인 필요"인 것과 회원이 고르지 않은 것은 쓰지 마세요. 화면에 따로 보여 줍니다.
- 조건에 맞는 점을 먼저 쓰고, 맞지 않는 점이 있으면 짧게 덧붙이세요.
- 거리는 모두 직선거리입니다. 걷는 시간으로 바꾸지 말고 "직선거리"라고 쓰세요.
- 요금은 "참고 요금"이라고 쓰세요. 예약할 수 있다고 쓰지 마세요.
- 점수의 숫자는 쓰지 마세요.
- 결과는 아래 모양의 JSON으로만 쓰세요. 번호는 숙소의 번호입니다.
{"reasons": {"번호": "추천하는 이유 2문장"}}

[숙소 조건]
%s

[숙소 정보와 항목별 점수]
%s
```

- 숙소 조건(회원 정보와 다른 설문은 넣지 않음): `인원`, `가까우면 좋은 곳`(`{관광지: 고려하면 좋음}` 등), `숙소 종류`, `숙소 수준`, `원하는 시설`, `전체 일행의 1박 예산`.
- 숙소 정보(**이름과 주소는 넣지 않고 번호로만**): `번호`, `종류`, `등급`(`4성` 또는 확인 필요), `직선거리`(장소마다 `850m`/`1.2km`, `3km 안에서 찾지 못함`, `확인 필요`), `고른 시설`(있음/없음/확인 필요), `전체 일행의 1박 참고 요금`, `항목별 점수`.
- 5곳을 한 번에 묻는다(숙소 추천 1번당 AI 1번). 실패하면 `logger.warning('AI 숙소 추천 이유 대신 기본 문구를 씁니다: %s', error)`.
- 기본 문구: 잰 곳 중 가장 가까운 곳이 있으면 `이 숙소에서 {장소}까지 직선거리로 약 {거리}입니다.`, 없으면 `고른 위치 조건까지의 거리는 확인이 필요합니다.` + 둘째 문장: 답했는데 자료가 없는 항목이 있으면 `{항목들} 점수는 자료가 없어 확인이 필요합니다.`, 고른 시설 중 확인된 것이 있으면 `고른 시설 가운데 있다고 확인된 것은 {시설들}입니다.`, 아니면 `고른 숙소 조건을 모두 점수에 반영했습니다.`. 거리 글 `distance_text(m)` = 1,000m 미만은 `850m`, 이상은 `1.2km`.

### 4. 화면 `/trips/:id/lodging` (이름 `trip-lodging`)

- 상수 `SCORES = [{location,'위치',45},{kind,'종류·등급',20},{facilities,'시설',20},{price,'가격',15}]`, `PLACES = [도심, 관광지(평균), 역·정류장, 식당, 편의점·마트, 병원·약국]`.
- 불러오기: API 19 → `nextStep(trip)`(F14)이 이 화면이 아니면 `router.replace`(여행지가 없거나 숙소가 필요 없는 여행). 숙소를 아직 고르지 않은 첫 구간부터 보인다. `loadRecommendations(client, url, 2800, undefined, { showIntro: true, painted, config: { params: { stay } } })` — 저장한 결과가 있어도 최소 2.8초 기다리는 화면을 보인다(`painted`는 맨 위로 스크롤하고 두 번 그린 뒤의 시각).
- 오류: `내 여행이 아닙니다.`, `여행을 찾을 수 없습니다.`, `숙소를 추천하지 못했습니다.` + `다시 시도`.
- 기다리는 화면: 밤 풍경 SVG(`viewBox="0 0 380 138"`, 노란 달 `#ffdf91`, 별, 언덕 `#456a77`·`#214348`·`#658879`) + `<BerryCat sleepy class="sleeping">` + `Zzz` + `베리가 {별명}님을 위해 편안하게 머물 수 있는 숙소를 찾고 있어요!`.
- 머리: `✦　YOUR NEXT STAY`, `h1 {도시}에서 머물 숙소 <em>Top {n}</em>`, 요약(그 구간의 `체크인 – 체크아웃`, `n명`, `조건 수정`), 옆에 `선택한 숙소를 일정의 거점으로 써요.<br>예약은 별도로 진행해 주세요.` + `<BerryCat curious>`.
- 안내 상자: `추천 점수와 반영 항목을 함께 확인해 보세요.` / `반영 항목은 위치, 종류·등급, 시설, 가격 중 실제 점수를 계산한 항목의 수예요.` / `위치 조건을 반영할 수 없으면 가까운 관광지까지의 거리도 참고해요.` / 답하지 않은 항목이 있으면 `베리의 팁 · {항목들} 조건을 더 알려 주면 원하는 숙소를 찾는 데 도움이 돼요!` + `조건 더 입력하기 →`.
- 0곳 `이 여행지의 숙소 자료가 아직 없습니다. 숙소 없이 일정을 만들 수 있습니다.`, 5곳 미만 `이 여행지에서 찾은 숙소가 {n}곳입니다.`
- 카드(고른 숙소는 `.chosen` 테두리 `#34755c`):
  - `{n}위`, `<LodgingMedia :lodging :city-name>`(5번)
  - `h2 {이름} <span class="sub">{종류} · {n}성 · 고른 숙소</span>`, AI 이유
  - `.facts`: `{n}박 예상 총액` = 일행 1박 요금 × 박 수(`stayEstimate`), 없으면 `확인 필요`; `관광지 평균 직선거리`
  - `1박 참고 요금 {금액}원 ({n}명, 객실 {n}개)` 또는 `확인 필요`
  - 있는 시설 칩 목록
  - `<details>` `점수와 정보 자세히 보기`: 항목 점수(`고르지 않음`/`확인 필요`), `주소`, `있는 시설`, `없는 시설`, `직선거리`(잰 장소만, `3km 안에서 찾지 못함`)
  - 오른쪽 점수와 `ScoreCoverage`, 버튼 `숙소 선택 →` / 고른 숙소면 `다음 구간 →` 또는 `일정 작성 →` / 저장 중 `저장하는 중`
- 아래: `숙소 없이 일정 만들기`(구간이 여럿이면 `이 구간은 숙소 없이 다니기`), 구간이 여럿이면 `일정 작성으로` 링크, `조건 다시 입력`.
- 조건 상자: `점수에 넣은 조건`(`거리는 걷는 길이 아니라 직선거리로 계산했습니다.`; 위치 문항을 하나도 반영 못 했으면 맨 앞에 `관광지와 가까운 곳`) / `확인이 필요한 조건`(`아직 자료가 없어 점수에 넣지 못했습니다.`; 치안·청결·방음·가격 대비 만족도·꼭 필요한 조건처럼 자료가 없는 답, 자료가 없는 시설). 화면에 답을 보이는 문항은 숙소 카드 문항 + `lodging_area_safety`, `medical_access`, `hard_requirements`.
- 맨 아래: "점수는 자료가 있는 항목만 100점 만점으로 바꾼 값입니다. 예상 총액은 일행 전체의 1박 참고 요금에 숙박일을 곱한 값입니다. 참고 요금은 가장 싼 객실의 비수기 주중 요금이라 실제와 다를 수 있습니다. 예약하기 전에 숙소에 확인해 주세요." 그리고 `자료 출처: 한국관광공사 · © OpenStreetMap contributors`(쓴 출처만, OSM은 `https://www.openstreetmap.org/copyright` 링크).
- `choose(lodging)`: 구간이면 바뀐 경우만 API 48, 숙소를 고를 구간이 남았으면 그 구간으로 넘어간다. 아니면 바뀐 경우만 API 20. 끝나면 `trip-schedule` + `?auto=1`(AI가 바로 일정을 짬). 실패하면 서버의 `lodging[0]` 또는 `숙소를 저장하지 못했습니다. 다시 시도해 주세요.`

### 5. 숙소 사진 (`LodgingMedia.vue`)

화면에 실제로 보이는 카드만 `IntersectionObserver`로 조회하고, 화면을 떠나면 받은 사진과 홈페이지를 버린다(저장하지 않음). 좌표가 없으면 조회하지 않는다. 사진 순서:

1. 저장한 사진(`image_url`, `PlacePhoto` 사용. 빈칸 글 `숙소 사진 확인 중…` / `숙소 사진 확인 필요`).
2. 없으면 구글 장소 상세(F40의 `findLodgingDetails(maps, lodging, cityName)`)의 사진 최대 2장(`getURI({ maxWidth: 800, maxHeight: 600 })`). 아래에 `사진 · {작가}`(링크), `원본 사진`, `사진 신고`.
3. 없으면 `findWikimediaLodgingPhoto`(12초 제한). 아래에 파일 이름 링크, `사진 · {작가}`, 라이선스(링크), `Wikimedia Commons`.
4. 그래도 없고 구글 장소 번호가 있으면 `<GoogleLodgingPhoto :place-id>`: `maps.importLibrary('places')`의 `PlaceDetailsCompactElement` 안에 `gmp-place-details-place-request`(place = 번호), `gmp-place-media`(`lightbox-preferred`), `gmp-place-name`. 18초 안에 `gmp-load`가 없거나 `gmp-error`면 포기. 불러오는 동안 `지도에서 숙소 사진 불러오는 중…`.
- 구글 정보가 있으면 `숙소 홈페이지 ↗`, `Google Maps에서 보기 ↗`(사진이 없으면 `지도에서 숙소 사진 보기 ↗`), 번역하지 않는 `Google Maps` 출처, 제공자 출처. 홈페이지가 없으면 `홈페이지 확인 중…`/`홈페이지 확인 필요`와 `숙소 사진·정보 검색 ↗`(구글 지도 검색 `이름 도시 주소`), 오류면 `정보 다시 확인`. 구글 Key가 없으면 구글 단계를 건너뛴다. 모든 바깥 링크는 `httpUrl`로 http(s)만, `target="_blank" rel="noopener noreferrer"`.

`wikimediaLodging.js` `findWikimediaLodgingPhoto(lodging, { signal, request = fetch })`:

- 이름 글자로 검색 언어를 고른다(한글 ko, 가나 ja, 한자 zh, 그 밖 en). `wbsearchentities`(5개) → `wbgetentities`(`claims|labels|aliases`).
- 숙소인지: P31이 호텔 Q27686, 숙박업소 Q5056668, 호스텔 Q654772, 게스트하우스 Q2460422, 여관 Q256020, 아파트 호텔 Q617839, 리조트 Q875157 중 하나이거나 설명에 hotel·hostel·motel·guest house·resort·inn·lodging·bed and breakfast.
- 이름: `normalizedPlaceName`(NFKC, 소문자, 글자·숫자만)이 같으면 300m 안, 5자 이상이고 한쪽이 다른 쪽을 포함하면 100m 안(P625 좌표). 같은 이름 → 가까운 순.
- 사진: P18 파일 2개까지, 없으면 공용에서 `haswbstatement:P180={Q}`(그 숙소를 묘사한다고 등록한 사진) 3개. `image/jpeg|png|webp`만, `CC BY`·`CC BY-SA` 1~4판(작가와 라이선스 주소가 있어야 함)이나 `CC0`·`Public domain`만. 주소는 `upload.wikimedia.org`·`thumb.wikimedia.org`의 https만.
- 돌려주는 값 `{imageUrl, sourceUrl, author, license, licenseUrl, title}`.

### 6. 테스트

- 백엔드(`trips/test_lodgings.py`): `test_recommend_and_read_again`, `test_recommending_again_replaces_the_result`, `test_before_choosing_destination`(400), `test_city_without_lodgings`(200 []), `test_other_persons_trip`(403), `test_choose_and_cancel`, `test_lodging_in_another_city`(거절), `test_list_does_not_show_lodging`(목록에 숙소 없음), `test_choosing_lodging_keeps_the_result`, `test_own_lodging_with_a_known_name_is_the_base`, `test_changes_that_remove_lodging`, `test_ai_reason`, `test_strange_ai_answers`, `test_basic_reason`, `test_what_is_sent_to_ai`(숙소 이름·주소와 회원 정보가 AI에 가지 않음).
- `trips/test_stays.py`의 `test_recommends_lodgings_of_each_stay`: 구간마다 그 도시 숙소만, 결과가 섞이지 않음.
- 프론트: `wikimediaLodging.test.js`(숙소가 아닌 항목 제외, 이름·거리 조건, 라이선스 거르기, P180 찾기), `stayEstimate.test.js`.

### 7. 끝났는지 확인

- 숙소가 필요한 여행에서 여행지를 고르면 베리가 자는 화면이 잠깐 보인 뒤 숙소 5곳이 나오고, 고르면 일정 화면에서 AI 일정이 바로 시작된다.
