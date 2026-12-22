# 품자 플로우차트

AI 기반 맞춤형 여행 추천 및 일정 설계 플랫폼의 설계 문서입니다. 앱 코드를 작성하기 전에 화면과 기능의 흐름을 정리했습니다.

모델, 설문 문항, API의 요청과 응답은 [구현 명세](spec.md)에 있습니다.

## 읽는 방법

| 도형 | 뜻 | 도형 | 뜻 |
|---|---|---|---|
| 둥근 막대 | 시작·끝 | 마름모 | 판단 |
| 네모 | 처리 | 원통 | DB |
| 기울어진 네모 | 화면·입력·출력 | 양옆에 줄이 있는 네모 | 외부 API |

- **(제안)**: 아직 확정하지 않은 내용입니다.
- **(선택)**: 필수 기능을 만든 뒤 여유가 있을 때 만듭니다.
- **여행지와 관광지**: 여행지는 도시, 관광지는 그 도시 안의 장소입니다.
- **명세서 번호**: 차트의 F12xx는 12회차 번호입니다. 13회차 번호는 [구현 명세 12번](spec.md#12-13회차-명세서-대응)에서 찾습니다.

### 모든 차트에 적용하는 규칙

- 로그인 토큰이 만료되면 자동으로 다시 발급받고, 실패하면 로그인 화면으로 보냅니다.
- 우리 서버가 응답하지 않으면 오류 안내와 "다시 시도" 버튼을 보여 줍니다.

### 차트 목록

| 번호 | 차트 | 번호 | 차트 |
|---|---|---|---|
| 1 | 전체 서비스 흐름 | 7 | 지도 표시 |
| 2-1 | 회원가입·로그인 | 8-1 | 커뮤니티와 여행 후기 |
| 2-2 | 프로필과 민감정보 | 8-2 | 코스 공유·복제 |
| 3 | 여행 조건 입력 | 9-1 | 남은 일정 재설계 |
| 4-1 | 여행지 Top 5 추천 | 9-2 | 동행인 의견 조율 |
| 4-2 | 숙소 Top 5 추천 | 10 | 데이터 수집 |
| 5 | 일정 작성·수정 | | |
| 6 | 관광지 탐색·상세·관심 등록 | | |

---

## 1. 전체 서비스 흐름

```mermaid
flowchart TD
    open1(["서비스 접속"])
    home1[/"홈 화면"/]
    login1{"로그인했나요?"}
    browse1[/"관광지·공개 코스 둘러보기<br/>(차트 6, 8-2)"/]
    member1{"회원 기능을 이용할까요?"}
    auth1["회원가입·로그인 (차트 2-1)"]
    fixed1[/"이미 정한 항목 확인<br/>(차트 3)"/]
    cond1[/"기본 조건과 선택 설문 입력<br/>(차트 3)"/]
    save1[("여행 저장")]
    place1{"도시가 정해졌나요?"}
    score1["여행지 Top 5 추천<br/>(차트 4-1)"]
    pick1[/"회원이 여행지 직접 선택"/]
    stay1{"숙소를 골라야 하나요?"}
    lodge1["숙소 Top 5 추천과 선택<br/>(차트 4-2)"]
    plan1["일정 작성·수정 (차트 5)"]
    map1[/"지도에서 동선 확인<br/>(차트 7)"/]
    travel1["여행하기"]
    broken1{"여행 중 계획이 틀어졌나요?"}
    redo1["남은 일정 재설계<br/>(차트 9-1)"]
    review1[/"후기 작성·코스 공유<br/>(차트 8-1, 8-2)"/]
    close1(["이용 종료"])

    open1 --> home1 --> login1
    login1 -->|예| fixed1
    login1 -->|아니오| browse1
    browse1 --> member1
    member1 -->|예| auth1
    member1 -->|아니오| close1
    auth1 --> fixed1
    fixed1 --> cond1
    cond1 --> save1 --> place1
    place1 -->|예| stay1
    place1 -->|아니오| score1
    score1 --> pick1 --> stay1
    stay1 -->|예| lodge1
    stay1 -->|아니오| plan1
    lodge1 --> plan1
    plan1 --> map1 --> travel1 --> broken1
    broken1 -->|예| redo1
    broken1 -->|아니오| review1
    redo1 --> travel1
    review1 --> close1
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 기능 11개 전체 |
| 이용 상황 | 1~5, 7~9번 |
| 명세서 번호 | F1201, F1202, F1206, F1207 |
| Vue 페이지 | `/`, `/trips/new`, `/trips/:id/recommend`, `/trips/:id/lodging`, `/trips/:id/schedule` |
| API | `POST /api/v1/trips/`, `POST /api/v1/trips/{id}/recommendations/`, `POST /api/v1/trips/{id}/lodging-recommendations/`, `POST /api/v1/trips/{id}/ai-schedules/` |
| DB 모델 | User, Trip, Recommendation, LodgingRecommendation, ScheduleItem |

- 로그인하지 않아도 관광지와 공개 코스는 볼 수 있습니다.
- 여행지(도시)가 정해진 회원은 여행지 추천을 건너뜁니다. 숙소도 정했거나 당일 여행이면 숙소 추천도 건너뛰고 바로 일정을 작성합니다.
- 여행지와 관광지, 숙소 데이터는 관리자가 미리 수집해 둡니다 (차트 10).

---

## 2. 회원가입·로그인·프로필

### 2-1. 회원가입·로그인

```mermaid
flowchart TD
    open21(["회원가입·로그인 시작"])
    account21{"계정이 있나요?"}
    signup21[/"아이디·비밀번호·별명 입력"/]
    dup21{"이미 있는 아이디인가요?"}
    dupmsg21[/"다른 아이디 입력 안내"/]
    rule21{"비밀번호가 규칙에 맞고<br/>서로 같나요?"}
    rulemsg21[/"비밀번호 규칙 안내"/]
    save21[("회원 정보 저장")]
    form21[/"아이디·비밀번호 입력"/]
    match21{"아이디와 비밀번호가 맞나요?"}
    fail21[/"로그인 오류 안내"/]
    token21["로그인 토큰(JWT) 발급"]
    prev21{"로그인 전에 보던<br/>화면이 있나요?"}
    back21[/"보던 화면으로 이동"/]
    home21[/"홈 화면으로 이동"/]
    close21(["로그인 완료"])

    open21 --> account21
    account21 -->|예| form21
    account21 -->|아니오| signup21
    signup21 --> dup21
    dup21 -->|예| dupmsg21
    dup21 -->|아니오| rule21
    dupmsg21 --> signup21
    rule21 -->|예| save21
    rule21 -->|아니오| rulemsg21
    rulemsg21 --> signup21
    save21 --> form21
    form21 --> match21
    match21 -->|예| token21
    match21 -->|아니오| fail21
    fail21 --> form21
    token21 --> prev21
    prev21 -->|예| back21
    prev21 -->|아니오| home21
    back21 --> close21
    home21 --> close21
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 회원관리 |
| 이용 상황 | 모든 상황에서 먼저 필요 |
| 명세서 번호 | F1202, F1205, F1206, F1207, F1208, NF1202 |
| Vue 페이지 | `/signup`, `/login` |
| API | `POST /api/v1/accounts/signup/`, `POST /api/v1/accounts/login/`, `POST /api/v1/accounts/token/refresh/`, `POST /api/v1/accounts/logout/` |
| DB 모델 | User |

- 아이디가 겹치거나 비밀번호가 규칙에 맞지 않으면 이유를 알려 주고 다시 입력받습니다.
- 로그인하면 JWT를 발급하고, 보던 화면이 있으면 그 화면으로 돌려보냅니다.
- 로그아웃과 회원 탈퇴는 흐름이 단순해 그리지 않았습니다.

### 2-2. 프로필과 민감정보

```mermaid
flowchart TD
    open22(["프로필 열기"])
    token22{"로그인 토큰이 유효한가요?"}
    renew22{"토큰을 다시 발급받았나요?"}
    login22[/"로그인 화면 (차트 2-1)"/]
    form22[/"별명·면허·흡연·음주 입력"/]
    valid22{"입력이 올바른가요?"}
    error22[/"입력 오류 안내"/]
    save22[("프로필 저장")]
    agree22{"민감정보 수집에 동의하나요?"}
    sens22[/"알레르기·종교 입력"/]
    savesens22[("민감정보와 동의 시각 저장")]
    skip22["민감정보 없이 계속 이용"]
    remove22[("저장된 민감정보 삭제")]
    done22[/"저장 완료 안내"/]
    close22(["끝"])

    open22 --> token22
    token22 -->|예| form22
    token22 -->|아니오| renew22
    renew22 -->|예| form22
    renew22 -->|아니오| login22
    login22 --> close22
    form22 --> valid22
    valid22 -->|예| save22
    valid22 -->|아니오| error22
    error22 --> form22
    save22 --> agree22
    agree22 -->|동의함| sens22
    agree22 -->|동의하지 않음| skip22
    agree22 -->|동의 철회| remove22
    sens22 --> savesens22 --> done22
    skip22 --> done22
    remove22 --> done22
    done22 --> close22
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 프로필, 회원관리 |
| 이용 상황 | 모든 상황에서 사용 |
| 명세서 번호 | F1202, F1205, F1206, F1207, F1208, NF1202 |
| Vue 페이지 | `/profile` |
| API | `GET·PATCH·DELETE /api/v1/accounts/me/`, `PUT·DELETE /api/v1/accounts/me/sensitive/` |
| DB 모델 | User, SensitiveInfo |

- 알레르기와 종교는 따로 동의한 회원만 입력합니다 (제안).
- 동의하지 않아도 서비스를 모두 이용할 수 있고, 동의를 철회하면 저장된 값을 지웁니다.
- 알레르기와 종교는 여행 설문에 복사하지 않고, AI에도 보내지 않습니다.
- 프로필의 베리 꾸미기에서 머리, 얼굴, 목, 옷, 가방을 골라 미리 보고 착용합니다. 산타·루돌프 아이템 7종을 비롯한 기본 제공 아이템 12종은 업적 없이 착용할 수 있고, 업적을 달성하면 연결된 여러 아이템을 해금합니다.

---

## 3. 여행 조건 입력

```mermaid
flowchart TD
    open3(["여행 조건 입력 시작"])
    login3{"로그인했나요?"}
    auth3[/"로그인 화면 (차트 2-1)"/]
    load3[/"공통 질문지 열기<br/>(프로필과 임시 저장한 답변 불러오기)"/]
    status3{"이미 정한 것이 무엇인가요?<br/>(여러 개 고를 수 있음)"}
    place3[/"여행지(도시) 선택"/]
    many3{"여러 도시에 묵나요?"}
    stops3[/"도시를 더하고 도시별 박 수 입력<br/>(함께 다닐 수 있는 도시만)"/]
    spot3[/"가고 싶은 관광지 선택"/]
    same3{"관광지가 모두<br/>한 도시에 있나요?"}
    fill3["그 도시를 여행지로 채우기"]
    some3[/"정해진 일정만 입력하고 고정"/]
    all3[/"전체 일정 입력"/]
    lodge3[/"숙소 이름과 주소 입력"/]
    both3{"도시도 정했나요?"}
    city3[/"도시를 고르도록 안내"/]
    base3[/"기본 조건 입력<br/>(목적·날짜·인원은 필수)"/]
    card3[/"선택 설문에 답하기<br/>(카드마다 건너뛸 수 있음)"/]
    valid3{"입력이 올바른가요?"}
    error3[/"잘못된 항목 안내"/]
    save3[("여행 조건과 설문 저장<br/>(여러 도시면 숙소 구간도 저장)")]
    fix3[("정해진 일정이 있으면<br/>고정 일정으로 저장")]
    dest3{"도시가 정해졌나요?"}
    rec3["여행지 Top 5 추천<br/>(차트 4-1)"]
    full3{"일정이 모두 있나요?"}
    stay3{"숙소를 골라야 하나요?"}
    hotel3["숙소 Top 5 추천<br/>(차트 4-2)"]
    make3["빈 시간의 일정 작성<br/>(차트 5)"]
    check3["입력한 일정 확인<br/>(차트 5)"]
    close3(["조건 입력 완료"])

    open3 --> login3
    login3 -->|예| load3
    login3 -->|아니오| auth3
    auth3 --> load3
    load3 --> status3
    status3 -->|1번 없음| base3
    status3 -->|2번 여행지| place3
    status3 -->|3번 관광지| spot3
    status3 -->|4번 일정 일부| some3
    status3 -->|5번 일정 전부, 선택| all3
    status3 -->|숙소| lodge3
    place3 --> many3
    many3 -->|아니오| base3
    many3 -->|예| stops3
    stops3 --> base3
    spot3 --> same3
    same3 -->|예| fill3
    same3 -->|아니오| city3
    fill3 --> base3
    some3 --> base3
    all3 --> base3
    lodge3 --> both3
    both3 -->|예| base3
    both3 -->|아니오| city3
    city3 --> place3
    base3 --> card3 --> valid3
    valid3 -->|예| save3
    valid3 -->|아니오| error3
    error3 --> base3
    save3 --> fix3 --> dest3
    dest3 -->|예| full3
    dest3 -->|아니오| rec3
    full3 -->|예| check3
    full3 -->|아니오| stay3
    stay3 -->|예| hotel3
    stay3 -->|아니오| make3
    hotel3 --> close3
    rec3 --> close3
    make3 --> close3
    check3 --> close3
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 추천 시스템, 일정 관리 |
| 이용 상황 | 1~5번 |
| 명세서 번호 | F1202, F1205, F1206, F1207, F1208, F1209 |
| Vue 페이지 | `/trips/new` |
| API | `GET /api/v1/accounts/me/`, `GET /api/v1/accounts/me/likes/`, `GET /api/v1/destinations/`, `GET /api/v1/destinations/{id}/`(함께 다닐 도시), `GET /api/v1/attractions/`, `POST /api/v1/trips/`(`stay_plan`), `POST /api/v1/trips/{id}/schedules/` |
| DB 모델 | User, SensitiveInfo, Trip, TripStay, TripAttraction, ScheduleItem, Destination, Attraction |

- 질문지는 하나만 만듭니다. 이미 정한 것을 먼저 고르고, 남은 질문에 답합니다.
- 목적·날짜·인원은 꼭 답해야 합니다. 다른 질문은 건너뛰거나 "상관없음"을 고를 수 있습니다.
- 예산과 이동 단계에서 렌터카를 골랐는데 프로필에 면허가 없으면 교통 점수 안내 옆의 프로필 수정 버튼을 눌러 설문 안에서 면허 정보를 저장할 수 있습니다.
- 설문 상단은 구체적으로 입력한 여행 조건의 수를 픽셀 게이지로 보여 줍니다. 기본 정보, 취향 파악 중, 충분한 여행 정보의 세 단계로 표시하고 선택 단계에서는 베리가 더 자세히 답하면 좋은 이유를 알려 줍니다.
- 시작일이 이미 지났으면(오늘보다 이르면) 바로 알리고 다시 고르게 합니다. 서버도 거절합니다. 이미 떠난 여행을 고칠 때는 원래 출발일을 그대로 둘 수 있습니다.
- 선택 설문은 치안, 숙소, 위생, 일정 선호 카드로 나눕니다. 숙소를 정했으면 희망 숙소 카드는 접어 둡니다.
- 도시가 정해진 회원은 여행지 추천을 건너뛰고 숙소를 고릅니다. 숙소도 정했거나 당일 여행이면 바로 일정을 작성합니다. 숙소만 정했거나 여러 도시의 관광지를 골랐으면 도시를 먼저 고르게 합니다.
- 고른 도시와 관광지의 도시가 다르면 저장하지 않고 안내합니다.
- 여행지를 정했으면 다른 도시를 더하고 도시마다 박 수를 적을 수 있습니다(2026-12-22). 도시 수 제한은 없고(도시마다 1박 이상), 손잡이를 끌어 순서를 바꿉니다. 숙소 화면의 "숙소 옮기기"와 같은 도시 목록과 규칙입니다(차트 4-2). 날짜 단계에서 박 수 합계가 여행 기간과 같은지 확인하고, 시작일만 고르면 종료일을 채웁니다. 저장하면 숙소 구간이 되어 숙소는 구간마다 고릅니다.

**질문 항목** (문항 전체는 [구현 명세 3번](spec.md#3-설문-40문항))

| 저장 위치 | 항목 |
|---|---|
| 회원 | 면허, 흡연, 음주, 알레르기, 종교 (Q12). 설문에 복사하지 않음 |
| 여행 | 여행지, 목적, 날짜, 인원, 예산, 교통, 물·화장실·인터넷 중요도 (Q01~Q06, Q08~Q10) |
| 숙소 구간 | 여러 도시와 도시별 박 수 (Q01에서 여행지를 정했을 때) |
| 여행의 `preferences` | 추가 목적과 선택 설문: 치안, 숙소, 식당 위생, 일정 선호, 여러 도시 다니기(근교 당일치기·숙소 옮기기) (Q02, Q13~Q41) |
| 가고 싶은 관광지 | 꼭 가고 싶은 관광지 (Q07) |
| 일정 | 이미 정한 일정 (Q11) |
| 여행지 | 물·화장실·인터넷 수준, 여행경보 |

- 여행지가 미정일 때 가고 싶은 관광지를 검색하거나 관심 목록을 볼 때 전체·국내·해외를 선택할 수 있습니다. 검색 결과와 더 보기는 선택한 지역을 기준으로 조회합니다. 여행지가 정해졌다면 고른 도시의 관광지를 보여 줍니다.
- 설문 상단에서 임시 저장, 새로 쓰기, 저장 목록을 열 수 있습니다. 새로 쓰면 기존 임시 저장 내용을 목록에 보관하고, 저장 목록에서 설문을 선택해 해당 단계의 답변을 이어 씁니다.

---

## 4. 여행지와 숙소 추천

### 4-1. 여행지 Top 5 추천

```mermaid
flowchart TD
    open4(["추천 시작"])
    load4[("여행 조건과<br/>여행지 후보 불러오기")]
    exclude4["제외: 여행경보가 높은 곳,<br/>예산을 크게 넘는 곳,<br/>필수 조건에 안 맞는 것이 확인된 곳"]
    left4{"남은 후보가 있나요?"}
    none4[/"결과 없음 안내와<br/>조건 완화 제안"/]
    score4["기본 조건으로 점수 계산"]
    sort4["점수가 높은 순으로 정렬<br/>(같으면 동점 규칙 적용)"]
    five4{"보여 줄 후보가<br/>5곳 이상인가요?"}
    top4["위에서부터 5곳 고르기"]
    few4["있는 만큼 고르고<br/>조건 완화 안내"]
    ai4[["생성형 AI: 추천 이유 작성"]]
    aiok4{"AI 응답이 정상인가요?"}
    basic4["항목별 점수로<br/>기본 문구 만들기"]
    save4[("추천 결과 저장")]
    show4[/"추천 결과 화면<br/>(확인된 조건과 확인 필요한 조건 구분,<br/>함께 다니기 좋은 도시와 나눠서 가기 안)"/]
    like4{"마음에 드는 곳이 있나요?"}
    more4{"다음 순위가 남아 있나요?"}
    edit4[/"여행 조건 다시 입력<br/>(차트 3)"/]
    pick4[("선택한 여행지 저장")]
    split4{"나눠서 가기를 눌렀나요?"}
    stay4[("숙소 구간 저장<br/>(도시와 박 수)")]
    close4(["숙소 추천으로 이동<br/>(차트 4-2)"])

    open4 --> load4 --> exclude4 --> left4
    left4 -->|예| score4
    left4 -->|아니오| none4
    none4 --> edit4
    score4 --> sort4 --> five4
    five4 -->|예| top4
    five4 -->|아니오| few4
    top4 --> ai4
    few4 --> ai4
    ai4 --> aiok4
    aiok4 -->|예| save4
    aiok4 -->|아니오| basic4
    basic4 --> save4
    save4 --> show4 --> like4
    like4 -->|예| pick4
    like4 -->|아니오| more4
    more4 -->|예| five4
    more4 -->|아니오| edit4
    edit4 --> load4
    pick4 --> split4
    split4 -->|예| stay4
    split4 -->|아니오| close4
    stay4 --> close4
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 추천 시스템 |
| 이용 상황 | 1번 |
| 명세서 번호 | F1202, F1205, F1206, F1207, F1208, F1209, F1211 |
| Vue 페이지 | `/trips/:id/recommend` |
| API | `POST·GET /api/v1/trips/{id}/recommendations/`, `PATCH /api/v1/trips/{id}/`, `PUT /api/v1/trips/{id}/stays/` |
| DB 모델 | Trip, TripStay, Destination, Recommendation, User, SensitiveInfo |

- 점수는 정해진 규칙으로 계산하고, AI는 추천 이유만 씁니다. AI가 실패해도 결과는 보여 줍니다.
- 배점(제안): 여행 목적 35, 예산 25, 시기 20, 교통·동행 15, 위생 5
- 추천 카드의 반영 항목은 `score_detail`에서 실제로 계산된 점수의 개수(최대 5개)입니다. 선택하지 않은 점수 조건이 있으면 조건을 더 입력할 수 있는 링크와 베리의 안내를 표시합니다.
- 여행 목적 점수는 그 도시의 Wikidata 관광지 중 고른 목적에 맞는 분류의 비율로 계산합니다. 계산 방법과 동점 규칙은 [구현 명세 5번](spec.md#5-추천-규칙)에 있습니다.
- 점수에는 기본 조건(Q02~Q06, Q08~Q10)만 씁니다. 추가 목적과 선택 설문(Q13~Q41)은 여행지 점수에 더하지 않습니다.
- 자료가 없거나, 답하지 않았거나, 단순한 선호라는 이유로 여행지를 빼지 않습니다. 필수 조건(Q40)도 공식 자료로 맞지 않음이 확인될 때만 적용합니다.
- 자료가 없으면 점수를 지어내지 않고 "확인 필요"로 표시합니다.
- 물·화장실·인터넷은 나라 단위 지표입니다. AI가 도시나 시설의 평가처럼 설명하지 않게 합니다.
- 알레르기, 종교, 흡연, 음주는 점수에 넣지 않고 주의 문구로 보여 줍니다.
- 여행지 카드에는 설문의 여러 도시 다니기(Q41)에 따라 함께 다니기 좋은 같은 나라 도시를 보여 줍니다. 근교 당일치기는 100km 안, 숙소 옮기기는 3박까지 500km, 6박까지 1,000km 안, 7박부터 같은 나라 전체입니다. 홍콩·마카오와 유럽은 이웃 나라 도시도 같은 거리 안에서 보여 주고, 7박부터는 1,500km 안입니다(예: 파리 3박 → 런던, 홍콩 → 마카오). 비행기로 가야 하는 도시(500km보다 먼 도시, 섬)는 4박부터 권하고 2박 이상 묵게 나눕니다. 숙소 옮기기를 골랐고 2박 이상이면 박 수를 나누는 안(예: 로마 3박 → 베네치아 1박)과 도시 점수를 박 수로 평균한 점수도 보여 주고, "나눠서 가기"로 숙소 구간을 바로 만듭니다 ([구현 명세 5번](spec.md#5-추천-규칙)의 "여러 도시와 숙소 옮기기").

### 4-2. 숙소 Top 5 추천

```mermaid
flowchart TD
    open42(["숙소 추천 시작"])
    own42{"로그인한 본인의 여행이고<br/>여행지가 정해졌나요?"}
    cond42[/"이유를 안내하고<br/>알맞은 화면으로 이동"/]
    need42{"숙소를 골라야 하나요?<br/>(숙박 여행이고 숙소를 정하지 않음)"}
    stays42[/"숙소 옮기기 (선택):<br/>박 수를 도시와 숙소 구간으로 나누기"/]
    load42[("지금 구간 도시의 숙소와<br/>숙소 조건 불러오기")]
    left42{"숙소 자료가 있나요?"}
    none42[/"숙소 자료 없음 안내"/]
    score42["숙소 조건으로 점수 계산<br/>(자료가 없는 조건은 확인 필요)"]
    top42["점수가 높은 순으로<br/>5곳까지 고르기"]
    ai42[["생성형 AI: 추천 이유 작성"]]
    aiok42{"AI 응답이 정상인가요?"}
    basic42["항목별 점수로<br/>기본 문구 만들기"]
    save42[("숙소 추천 결과 저장")]
    show42[/"숙소 추천 화면<br/>(확인된 조건과 확인 필요한 조건 구분)"/]
    pick42{"숙소를 골랐나요?"}
    keep42[("고른 숙소 저장<br/>(구간이 있으면 그 구간에)")]
    next42{"숙소를 고를<br/>구간이 남았나요?"}
    plan42(["일정 화면으로 이동해<br/>AI가 바로 일정 작성 (차트 5)"])
    close42(["끝"])

    open42 --> own42
    own42 -->|예| need42
    own42 -->|아니오| cond42
    cond42 --> close42
    need42 -->|예| stays42
    stays42 --> load42
    need42 -->|아니오| plan42
    load42 --> left42
    left42 -->|예| score42
    left42 -->|아니오| none42
    none42 --> plan42
    score42 --> top42 --> ai42 --> aiok42
    aiok42 -->|예| save42
    aiok42 -->|아니오| basic42
    basic42 --> save42
    save42 --> show42 --> pick42
    pick42 -->|예| keep42
    pick42 -->|아니오, 건너뛰기| next42
    keep42 --> next42
    next42 -->|예| load42
    next42 -->|아니오| plan42
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 추천 시스템 |
| 이용 상황 | 1~4번 |
| 명세서 번호 | F1301, F1302 (13회차) |
| Vue 페이지 | `/trips/:id/lodging` |
| API | `POST·GET /api/v1/trips/{id}/lodging-recommendations/`(`?stay=`), `PATCH /api/v1/trips/{id}/`, `GET·PUT /api/v1/trips/{id}/stays/`, `PATCH /api/v1/trips/{id}/stays/{stay_id}/`, `GET /api/v1/destinations/{id}/` |
| DB 모델 | Trip, TripStay, Lodging, LodgingRecommendation, Attraction |

- 점수는 정해진 규칙으로 계산하고, AI는 추천 이유만 씁니다. 배점과 계산 방법은 [구현 명세 5번](spec.md#5-추천-규칙)에 있습니다.
- 선택 설문에서 고른 위치, 종류·등급, 시설, 가격 조건을 점수에 씁니다.
- 숙소별 반영 항목(최대 4개)과 조건을 더 입력할 수 있는 안내를 여행지 추천과 같은 형식으로 표시합니다. 기본 위치 점수는 실제 계산되었을 때 포함합니다.
- 치안·청결·방음은 자료를 찾지 못해 점수에 넣지 않고 "확인 필요"로 표시합니다.
- 화면에 보이는 추천 숙소는 이름과 좌표로 Google Maps에서 확인하여 홈페이지 링크를 표시합니다. 저장된 사진이 없거나 불러오지 못하면 Google 사진을 보여 주며 작성자와 출처를 표시합니다. Google에서도 사진을 확보하지 못하면 Wikidata에서 이름·종류·좌표가 일치하는 숙소를 찾아 Wikimedia Commons의 재사용 가능한 실제 숙소 사진을 조회합니다. 사진에 원본 링크, 저작자와 이용 조건을 표시합니다. 사진이 없고 Google 장소 ID를 확인했다면 Places UI Kit의 사진 위젯을 표시합니다. 위젯에 사진이 없거나 조회에 실패하는 경우에도 숙소 사진·정보 검색 링크를 제공합니다.
- 고른 숙소는 일정의 거점으로 씁니다. 본인 여행에서만 보여 주고, 공개 코스와 복제한 코스에는 넣지 않습니다.
- 2박 이상이면 "숙소 옮기기"로 여행 기간을 숙소 구간으로 나눌 수 있습니다. 같은 도시에서 숙소만 바꾸거나(예: 오사카 2박 + 오사카 2박), 같은 나라의 다른 도시에 묵을 수 있습니다(예: 서울 2박 + 부산 2박). 홍콩·마카오와 유럽은 박 수에 맞는 거리 안이면 이웃 나라 도시에도 묵을 수 있습니다(예: 홍콩 9박 + 마카오 3박, 파리 2박 + 런던 1박). 구간마다 그 도시의 숙소를 따로 추천하고 고릅니다. 설문에서 여러 도시와 박 수를 정했으면 그 구간으로 시작합니다(차트 3). 구간을 고치는 모양은 설문과 같습니다(손잡이를 끌어 순서 바꾸기, ×로 빼기).
- 예약과 결제는 만들지 않습니다.

---

## 5. 일정 작성·수정

```mermaid
flowchart TD
    open5(["일정 작성 시작"])
    own5{"로그인한 본인의 여행인가요?"}
    deny5[/"로그인 또는 권한 안내"/]
    dest5{"여행지가 정해졌나요?"}
    cond5[/"여행 조건 입력으로 이동<br/>(차트 3)"/]
    auto5{"숙소를 고르고 바로 왔고<br/>고정하지 않은 일정이 없나요?"}
    keep5[/"이미 짠 일정은 지우지 않고<br/>다시 짤지 안내"/]
    fix5["고정한 일정 두기"]
    time5["하루 가능 시간 계산"]
    pref5["선택 설문 반영<br/>(숙소 위치·이동·식사·휴식·접근성)"]
    group5["숙소를 기준으로 가까운 관광지끼리 묶기<br/>(지운 관광지는 빼고, 동행인과 정한 곳은 넣기)"]
    ai5[["생성형 AI: 일정 작성"]]
    aiok5{"AI 응답이 정상이고<br/>목록에 있는 관광지만 있나요?"}
    fail5[/"다시 시도하거나<br/>직접 작성하도록 안내"/]
    manual5[/"고정·삭제·직접 입력·수정<br/>(직접 넣거나 고친 일정은 고정)"/]
    vote5[/"동행인 의견 반영<br/>(차트 9-2)"/]
    hours5{"시간이 겹치지 않고<br/>영업시간과 휴무일이 맞나요?"}
    move5{"고른 이동 시간 안인가요?"}
    change5["다른 시간이나 장소로 바꾸기"]
    budget5{"예산 안인가요?"}
    over5{"예산을 넘어도 저장할까요?"}
    save5[("일정 저장<br/>(지운 관광지는 따로 기록)")]
    show5[/"일정 화면<br/>(고친 것이 있으면 '고친 내용으로 다시 짜기')"/]
    edit5{"무엇을 할까요?"}
    close5(["일정 작성 끝"])

    open5 --> own5
    own5 -->|예| dest5
    own5 -->|아니오| deny5
    deny5 --> close5
    dest5 -->|예| auto5
    dest5 -->|아니오| cond5
    cond5 --> close5
    auto5 -->|예, AI가 바로 작성| fix5
    auto5 -->|아니오| keep5
    keep5 --> show5
    fix5 --> time5 --> pref5 --> group5 --> ai5 --> aiok5
    aiok5 -->|예| hours5
    aiok5 -->|아니오| fail5
    fail5 --> show5
    manual5 --> hours5
    hours5 -->|예| move5
    hours5 -->|정보 없음, 확인 필요 표시| move5
    hours5 -->|아니오| change5
    move5 -->|예| budget5
    move5 -->|정보 없음, 확인 필요 표시| budget5
    move5 -->|아니오| change5
    change5 --> hours5
    budget5 -->|예| save5
    budget5 -->|아니오| over5
    over5 -->|예| save5
    over5 -->|아니오| manual5
    save5 --> show5 --> edit5
    edit5 -->|일정 고치기| manual5
    edit5 -->|동행인 의견 모으기| vote5
    vote5 --> show5
    edit5 -->|고친 내용으로 다시 짜기| fix5
    edit5 -->|끝| close5
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 일정 관리 |
| 이용 상황 | 1~5번 (5번은 선택) |
| 명세서 번호 | F1202, F1205, F1206, F1207, F1208, F1211 |
| Vue 페이지 | `/trips/:id/schedule`, `/trips` |
| API | `POST /api/v1/trips/{id}/ai-schedules/`, `GET·POST /api/v1/trips/{id}/schedules/`, `PATCH·DELETE /api/v1/trips/{id}/schedules/{schedule_id}/`, `GET /api/v1/trips/{id}/routes/` |
| DB 모델 | Trip, TripStay, ScheduleItem, Attraction, Lodging |

- 숙소를 골랐으면(차트 4-2) 하루 일정을 숙소에서 출발해 숙소로 돌아오는 순서로 짭니다. 거리는 직선거리로 계산합니다.
- 숙소를 고르면(숙소를 옮기면 마지막 구간까지 고르면) 일정 화면으로 가면서 AI가 바로 일정을 짭니다. 숙소를 건너뛰었거나, 숙소를 미리 정했거나, 당일 여행이라 숙소 화면을 거치지 않아도 처음 들어갈 때 똑같이 짭니다. 2026-12-22에 바꿨습니다.
- 고정하지 않은 일정이 이미 있으면 지우지 않고 보여 준 뒤, 다시 짤지 묻습니다. 일정이 이미 모두 있으면(설문 "전부") 새로 만들지 않고 확인부터 합니다.
- 회원은 AI가 짠 일정을 보고 고정, 삭제, 직접 추가·수정, 동행인 의견 반영(차트 9-2)으로 고칩니다. 직접 넣거나 고친 일정은 고정으로 저장하고, 회원이 고정을 풀 수 있습니다.
- AI 버튼은 하나입니다. 고친 것이 있으면 AI 상자에 안내가 나오고 버튼 이름이 "고친 내용으로 다시 짜기"로 바뀝니다. 고칠 때마다 자동으로 다시 짜지 않고, 회원이 누를 때만 짭니다.
- 고정한 일정은 언제나 그대로 둡니다. AI가 바꿔도 되는 일정은 회원이 일정마다 고정을 풀어 정합니다.
- 다시 짤 때 고정한 일정은 바꾸지 않고, 남은 시간에 가까운 관광지끼리 묶어 넣습니다. 고정한 일정의 장소는 다시 넣지 않습니다.
- 회원이 일정에서 지운 관광지는 여행에 기록하고(`Trip.excluded_attractions`), 다시 짤 때 넣지 않습니다. 화면의 "다시 넣기", 직접 넣기, 꼭 갈 관광지로 고르기, 동행인과 정하기 중 하나를 하면 기록에서 빠집니다.
- AI는 갈 곳의 순서와 머무는 시간만 고르고, 시각은 코드가 이동 시간을 더해 정합니다. 쉬는 날, 영업시간, 하루 이동 상한을 넘는 곳은 빼고, 고정 일정과 겹치면 뒤로 미룹니다 ([구현 명세 6번](spec.md#6-ai-기능-규칙)의 "일정 시간 정하기").
- 일정을 짤 때의 이동 시간은 직선거리로 추정합니다. 지도에서 선을 누르면 실제 경로로 시간과 요금을 확인합니다 (차트 7).
- AI에 보여 주는 후보는 기본 30곳이고, 여행이 길면 하루 관광지 수에 맞춰 60곳까지 늘립니다.
- 설문의 여러 도시 다니기(Q41)에서 근교 당일치기나 숙소 옮기기를 고르면 100km 안의 같은 나라 도시(예: 부산 → 경주, 오사카 → 교토, 홍콩 → 마카오)의 관광지도 후보에 넣고, 근교에 가는 날은 한 도시만 묶습니다. 관광지가 모자란 도시의 긴 여행에서 하루에 한두 곳만 들어가는 일을 줄입니다.
- 숙소 구간이 있으면 날마다 그날 아침의 숙소에서 출발하고 밤에 묵는 도시의 장소만 넣습니다. 숙소를 옮기는 날은 아침에 "숙소 이동: 서울 → 부산" 일정을 코드가 넣습니다. 먼 도시 사이는 기차·고속도로 속도로 이동 시간을 추정합니다.
- 일정 작성 화면은 AI를 부르기 전에 관광지 수가 모자라는지 알려 주고(구간의 도시를 모두 셈), 근교 도시가 있으면 근교 당일치기를, 2박 이상이면 숙소 옮기기를 안내합니다.
- AI에는 일정에 필요한 선호만 보냅니다. 알레르기·종교와 개인을 알 수 있는 정보는 보내지 않습니다.
- AI가 실패하면 다시 시도하거나 직접 작성하도록 안내합니다.

---

## 6. 관광지 탐색·상세·관심 등록

```mermaid
flowchart TD
    open6(["관광지 찾기 시작"])
    list6[/"관광지 목록 화면"/]
    search6[/"나라·도시·분류·검색어 입력"/]
    query6[("여행지·관광지 조회")]
    ok6{"조회에 성공했나요?"}
    error6[/"오류 안내와 다시 시도 버튼"/]
    found6{"검색 결과가 있나요?"}
    none6[/"결과 없음 안내와<br/>다른 검색어 제안"/]
    detail6[/"관광지 상세 화면"/]
    act6{"무엇을 할까요?"}
    login6{"로그인했나요?"}
    auth6[/"로그인 화면 (차트 2-1)"/]
    liked6{"이미 관심 등록했나요?"}
    add6[("관심 관광지 저장")]
    remove6[("관심 관광지 삭제")]
    likes6[/"관심 관광지 목록 화면"/]
    plan6["내 일정에 추가 (차트 5)"]
    close6(["끝"])

    open6 --> list6 --> search6 --> query6 --> ok6
    ok6 -->|예| found6
    ok6 -->|아니오| error6
    error6 --> search6
    found6 -->|예| detail6
    found6 -->|아니오| none6
    none6 --> search6
    detail6 --> act6
    act6 -->|관심 등록·취소| login6
    act6 -->|일정에 추가| plan6
    act6 -->|그만 보기| close6
    login6 -->|예| liked6
    login6 -->|아니오| auth6
    auth6 --> detail6
    liked6 -->|예| remove6
    liked6 -->|아니오| add6
    add6 --> likes6
    remove6 --> likes6
    likes6 --> close6
    plan6 --> close6
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 관광지 탐색, 관광지 상세, 관심 관광지 |
| 이용 상황 | 2번, 3번 |
| 명세서 번호 | F1202, F1205, F1206, F1207, F1208 |
| Vue 페이지 | `/places`, `/places/:id`, `/likes` |
| API | `GET /api/v1/destinations/`, `GET /api/v1/attractions/`, `GET /api/v1/attractions/{id}/`, `POST·DELETE /api/v1/attractions/{id}/likes/`, `GET /api/v1/accounts/me/likes/` |
| DB 모델 | Destination, Attraction, AttractionLike |

- 목록과 상세 화면은 로그인하지 않아도 볼 수 있습니다.
- 로그인하지 않고 관심 등록을 누르면, 로그인한 뒤 보던 관광지로 돌아옵니다.

---

## 7. 지도 표시

```mermaid
flowchart TD
    open7(["지도 열기"])
    coord7{"위치 좌표가 있나요?"}
    google7{"구글 지도를<br/>쓸 수 있는 나라인가요?"}
    which7{"어느 나라인가요?"}
    gmap7[["구글 지도 API"]]
    naver7[["네이버 지도 API"]]
    other7[["OpenFreeMap 지도 (제안)"]]
    load7{"지도를 불러왔나요?"}
    retry7{"다시 시도할까요?"}
    addr7[/"주소 목록으로 대신 표시"/]
    mark7["관광지 위치 표시"]
    plan7{"일정에서 열었나요?"}
    line7["방문 순서대로 선 연결"]
    show7[/"지도 화면"/]
    pick7{"무엇을 눌렀나요?"}
    way7[["이동 방법 조회<br/>(국내 ODsay·네이버, 해외 구글 경로)"]]
    best7[/"예산과 일행에 맞는<br/>이동 방법·시간·요금 표시"/]
    info7[["영업시간과 평점<br/>(국내 TourAPI, 해외 구글 장소)"]]
    route7{"길찾기가 필요한가요?"}
    link7[/"나라에 맞는<br/>길찾기 링크 열기"/]
    close7(["끝"])

    open7 --> coord7
    coord7 -->|예| google7
    coord7 -->|아니오| addr7
    google7 -->|예| gmap7
    google7 -->|아니오| which7
    which7 -->|한국| naver7
    which7 -->|중국 등| other7
    gmap7 --> load7
    naver7 --> load7
    other7 --> load7
    load7 -->|예| mark7
    load7 -->|아니오| retry7
    retry7 -->|예| google7
    retry7 -->|아니오| addr7
    mark7 --> plan7
    plan7 -->|예| line7
    plan7 -->|아니오| show7
    line7 --> show7
    show7 --> pick7
    pick7 -->|일정의 선| way7 --> best7 --> route7
    pick7 -->|장소| info7 --> route7
    pick7 -->|누르지 않음| route7
    route7 -->|예| link7
    route7 -->|아니오| close7
    link7 --> close7
    addr7 --> close7
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 지도 |
| 이용 상황 | 1~5번, 7번, 8번 |
| 명세서 번호 | F1202, F1203, F1206, F1207, F1208, NF1202 |
| Vue 페이지 | `/places/:id`, `/trips/:id/schedule`, `/community/courses/:id` |
| API | `GET /api/v1/attractions/{id}/`, `GET /api/v1/trips/{id}/schedules/`, `GET /api/v1/trips/{id}/routes/`, `GET /api/v1/courses/{id}/`, 외부 지도·경로·장소 API |
| DB 모델 | Attraction, Destination, ScheduleItem |

- 한국은 네이버 지도, 해외는 구글 지도를 씁니다.
- 중국은 화면에 OpenFreeMap을 쓰고 길찾기는 고덕지도 링크로 엽니다 (제안).
- 지도를 불러오지 못해도 주소 목록으로 위치를 알 수 있습니다.
- 일정 지도는 날짜마다 숙소 → 관광지·식당 → 숙소를 번호가 적힌 큰 표시와 선으로 잇습니다. 숙소를 옮기는 날은 앞 숙소 → 다음 숙소 → 관광지·식당 → 다음 숙소로 잇습니다. ODsay가 주는 기차·고속버스 경로에는 역·터미널까지 오가는 시간 60분(추정)을 더합니다. 선을 누르면 도보, 자전거, 대중교통, 택시의 시간과 요금을 보여 주고 예산과 일행에 맞는 방법을 추천합니다 ([구현 명세 5번](spec.md#5-추천-규칙)의 "이동 방법").
- ODsay는 하루 30번만 부를 수 있고 결과를 저장하면 안 됩니다. 걸어갈 구간과 700m 안 구간은 부르지 않고, 같은 선을 다시 누르면 화면이 열려 있는 동안만 앞 결과를 씁니다. ODsay 결과에는 "powered by www.ODsay.com"을 표시합니다.
- 해외 장소를 누르면 구글의 평점, 리뷰, 영업시간을 그때그때 받아 구글 지도 위에만 보여 줍니다. 위치가 없는 식사 일정에는 식사 시간에 문을 열고 평점 4.0 이상, 리뷰 50개 이상인 근처 식당을 추천합니다. 구글 정보는 저장하지 않고 AI에 보내지 않습니다.
- 국내 장소는 TourAPI의 영업시간을 보여 주고, 리뷰는 "확인 필요"와 네이버 지도 링크로 안내합니다.
- 지도를 불러오지 못해도 지도 옆 목록에서 이동 방법을 볼 수 있습니다.
- 네이버·구글 지도 Key를 제때 받지 못하면 OpenFreeMap을 쓸지 팀에서 정합니다 (제안).

---

## 8. 커뮤니티·코스 공유·복제

### 8-1. 커뮤니티와 여행 후기

```mermaid
flowchart TD
    open81(["커뮤니티 열기"])
    list81[/"게시글 목록 화면<br/>(글이 없으면 글쓰기 안내)"/]
    act81{"무엇을 할까요?"}
    read81[/"게시글 상세 화면"/]
    login81{"로그인했나요?"}
    auth81[/"로그인 화면 (차트 2-1)"/]
    kind81{"어떤 작업인가요?"}
    ended81{"여행이 끝났나요?"}
    wait81[/"여행을 다녀온 뒤<br/>작성하도록 안내"/]
    write81[/"글·후기·별점 작성·수정"/]
    valid81{"입력이 올바른가요?"}
    error81[/"입력 오류 안내"/]
    save81[("게시글 저장")]
    react81[("댓글·좋아요 저장")]
    owner81{"작성자인가요?"}
    deny81[/"권한 없음 안내"/]
    edit81{"수정과 삭제 중 무엇인가요?"}
    remove81[("게시글 삭제")]
    close81(["끝"])

    open81 --> list81 --> act81
    act81 -->|글 읽기| read81
    act81 -->|쓰기·댓글·좋아요·수정·삭제| login81
    read81 --> close81
    login81 -->|예| kind81
    login81 -->|아니오| auth81
    auth81 --> list81
    kind81 -->|자유 글 쓰기| write81
    kind81 -->|여행 후기 쓰기| ended81
    kind81 -->|댓글·좋아요| react81
    kind81 -->|수정·삭제| owner81
    ended81 -->|예| write81
    ended81 -->|아니오| wait81
    wait81 --> list81
    write81 --> valid81
    valid81 -->|예| save81
    valid81 -->|아니오| error81
    error81 --> write81
    save81 --> read81
    react81 --> read81
    owner81 -->|예| edit81
    owner81 -->|아니오| deny81
    deny81 --> read81
    edit81 -->|수정| write81
    edit81 -->|삭제| remove81
    remove81 --> list81
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 커뮤니티 |
| 이용 상황 | 9번 |
| 명세서 번호 | F1202, F1205, F1206, F1207, F1208 |
| Vue 페이지 | `/community`, `/community/:id`, `/community/new`, `/community/:id/edit` |
| API | `GET·POST /api/v1/posts/`, `GET·PATCH·DELETE /api/v1/posts/{id}/`, `POST·DELETE /api/v1/posts/{id}/likes/`, `POST /api/v1/posts/{id}/comments/`, `PATCH·DELETE /api/v1/comments/{id}/` |
| DB 모델 | Post, Comment, PostLike, Trip |

- 글 읽기는 누구나, 쓰기·댓글·좋아요는 로그인한 회원만 할 수 있습니다.
- 글과 댓글의 수정·삭제는 작성자만 할 수 있습니다. 글은 글 수정 화면(`/community/:id/edit`)에서 고칩니다.
- 같은 글에 좋아요를 여러 번 눌러도 한 번만 저장합니다.
- 시연할 수 있게 예시 글, 댓글, 공개 코스를 fixture로 준비합니다 ([구현 명세 8번](spec.md#8-데이터-수집)).
- 여행 후기는 여행 종료일이 지난 뒤에 쓸 수 있습니다.
- 게시글에 여행을 연결해도 설문 답변과 숙소 위치는 보여 주지 않습니다.

### 8-2. 코스 공유·복제

```mermaid
flowchart TD
    open82(["코스 공유·복제 시작"])
    what82{"무엇을 할까요?"}
    own82{"로그인한 본인의 여행인가요?"}
    deny82[/"로그인 또는 권한 안내"/]
    item82{"작성한 일정이 있나요?"}
    need82[/"일정을 먼저 작성하도록 안내<br/>(차트 5)"/]
    public82{"다른 사람에게 공개할까요?"}
    yes82[("공개로 저장")]
    no82[("비공개로 저장")]
    list82[/"커뮤니티의 여행 코스 칸<br/>(추천 많은 순)"/]
    found82{"공개된 코스가 있나요?"}
    none82[/"볼 수 있는 코스 없음 안내"/]
    detail82[/"코스 상세 화면"/]
    copyq82{"코스에서 무엇을 할까요?"}
    react82{"로그인했나요?"}
    like82[("추천 저장·취소<br/>(다시 누르면 취소)")]
    talk82[("댓글 저장<br/>(수정·삭제는 작성자만)")]
    login82{"로그인했나요?"}
    auth82[/"로그인 화면 (차트 2-1)"/]
    still82{"아직 공개 중인 코스인가요?"}
    copy82[("내 여행으로 복제<br/>(비공개, 설문과 숙소 위치는 제외)")]
    custom82["날짜·인원·예산에 맞게 개인화<br/>(차트 5)"]
    close82(["끝"])

    open82 --> what82
    what82 -->|내 코스 공유| own82
    what82 -->|다른 코스 보기| list82
    own82 -->|예| item82
    own82 -->|아니오| deny82
    deny82 --> close82
    item82 -->|예| public82
    item82 -->|아니오| need82
    need82 --> close82
    public82 -->|예| yes82
    public82 -->|아니오| no82
    yes82 --> close82
    no82 --> close82
    list82 --> found82
    found82 -->|예| detail82
    found82 -->|아니오| none82
    none82 --> close82
    detail82 --> copyq82
    copyq82 -->|내 여행으로 복제| login82
    copyq82 -->|추천·댓글| react82
    copyq82 -->|그만 보기| close82
    react82 -->|예, 추천| like82
    react82 -->|예, 댓글| talk82
    react82 -->|아니오| auth82
    like82 --> detail82
    talk82 --> detail82
    login82 -->|예| still82
    login82 -->|아니오| auth82
    auth82 --> detail82
    still82 -->|예| copy82
    still82 -->|아니오| none82
    copy82 --> custom82 --> close82
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 여행 코스 공유 |
| 이용 상황 | 7번 |
| 명세서 번호 | F1202, F1205, F1206, F1207, F1208 |
| Vue 페이지 | `/trips`, `/community/courses`, `/community/courses/:id`, `/trips/:id/schedule` |
| API | `PATCH /api/v1/trips/{id}/`, `GET /api/v1/courses/`, `GET /api/v1/courses/{id}/`, `POST /api/v1/courses/{id}/copies/`, `POST·DELETE /api/v1/courses/{id}/likes/`, `POST /api/v1/courses/{id}/comments/`, `PATCH·DELETE /api/v1/course-comments/{id}/` |
| DB 모델 | Trip, TripStay, ScheduleItem, CourseLike, CourseComment |

- 코스는 본인이 공개한 것만 다른 사람에게 보입니다.
- 내 여행(`/trips`)의 "코스 공개" 스위치로 켜고 끕니다. 일정이 있는 여행만 공개할 수 있고, 일정을 모두 지우면 비공개로 돌아갑니다.
- 공개하기 전에 확인 창으로 일정 제목, 날짜, 시간, 장소가 보이고 숙소와 설문 답변은 보이지 않는다고 알립니다.
- 복제한 코스는 비공개로 시작하고, 고쳐도 원래 코스는 바뀌지 않습니다.
- 설문 답변과 숙소 위치는 공개 코스에 보이지 않고, 복제할 때도 넘어가지 않습니다.
- 숙소를 옮기며 여러 도시를 다닌 코스는 목록과 상세에 도시와 박 수(예: 서울 2박 → 부산 2박)와 날마다 묵는 도시를 보여 줍니다. 여행지로 찾으면 그 도시에 묵은 코스도 나옵니다. 복제하면 도시와 박 수만 가져오고 숙소는 비웁니다.
- 여행 코스는 따로 메뉴를 두지 않고 커뮤니티 안의 "여행 코스" 칸에 있습니다. 커뮤니티 위쪽 분류 칸은 전체·자유·후기·여행 코스이고, 주소는 `/community/courses`입니다. 예전 주소 `/courses`로 들어와도 새 주소로 넘깁니다(2026-12-22).
- "코스" 분류 글은 계속 쓸 수 있고 전체에서 보입니다. 그 코스의 상세 아래에 "이 코스를 소개한 글"로 이어지고, 글에서는 "여행 코스 보기 →"로 코스에 갑니다.
- 코스 상세에서 **추천**을 누르면 추천이 1 오르고, 한 번 더 누르면 취소됩니다. 한 회원은 한 코스에 한 번만 셉니다. 본인 코스도 추천할 수 있습니다(커뮤니티 좋아요와 같음).
- 코스 목록은 추천을 많이 받은 코스부터 보여 주고, 추천 수가 같으면 최근 코스가 먼저입니다. 카드마다 추천 수와 댓글 수가 보입니다.
- 코스 상세 아래에 댓글을 달 수 있습니다. 수정과 삭제는 작성자만 합니다. 로그인하지 않으면 추천을 누를 때 로그인 화면으로 갑니다.
- 코스를 비공개로 바꾸면 추천과 댓글은 숨기고, 다시 공개하면 그대로 보입니다. 복제한 여행에는 넘어가지 않습니다(2026-12-22 추가).

---

## 9. 일정 재설계와 동행인 의견 조율

### 9-1. 남은 일정 재설계 (선택)

```mermaid
flowchart TD
    open91(["여행 중 계획이 틀어짐"])
    own91{"로그인한 본인의 여행인가요?"}
    deny91[/"로그인 또는 권한 안내"/]
    reason91[/"이유와 현재 시각 입력"/]
    split91["지난 일정은 두고<br/>남은 일정만 고르기"]
    left91{"남은 일정이 있나요?"}
    none91[/"다시 짤 일정 없음 안내"/]
    fix91["예약된 일정 고정"]
    ai91[["생성형 AI: 남은 일정 작성"]]
    aiok91{"AI 응답이 정상인가요?"}
    manual91[/"회원이 직접 일정 고치기"/]
    check91{"영업시간과 예산에 맞나요?"}
    preview91[/"바뀐 일정 미리 보기"/]
    accept91{"이대로 바꿀까요?"}
    save91[("바뀐 일정 저장")]
    keep91["원래 일정 유지"]
    close91(["끝"])

    open91 --> own91
    own91 -->|예| reason91
    own91 -->|아니오| deny91
    deny91 --> close91
    reason91 --> split91 --> left91
    left91 -->|예| fix91
    left91 -->|아니오| none91
    none91 --> close91
    fix91 --> ai91 --> aiok91
    aiok91 -->|예| check91
    aiok91 -->|아니오| manual91
    manual91 --> check91
    check91 -->|예| preview91
    check91 -->|아니오| manual91
    preview91 --> accept91
    accept91 -->|예| save91
    accept91 -->|아니오| keep91
    save91 --> close91
    keep91 --> close91
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 일정 관리 |
| 이용 상황 | 8번 |
| 명세서 번호 | F1202, F1205, F1206, F1207, F1208, F1211 |
| Vue 페이지 | `/trips/:id/schedule` |
| API | `POST /api/v1/trips/{id}/reschedules/`, `PATCH /api/v1/trips/{id}/schedules/{schedule_id}/` |
| DB 모델 | Trip, ScheduleItem, Attraction |

- 지난 일정과 예약된 일정은 그대로 두고 남은 일정만 다시 짭니다.
- 기준 시각 전에 시작한 일정은 "지난 일정", 고정한 일정은 "예약된 일정"으로 봅니다.
- 바뀐 이유는 정해 둔 다섯 가지(비가 옴, 너무 덥거나 추움, 피곤함, 일정이 늦어짐, 기타) 중에서 고릅니다. 비가 오거나 덥고 추우면 자연 분류를 뒤로 미루고 실내 위주로 고릅니다.
- 첫날은 기준 시각 전 마지막 장소에서 출발하고, 이미 다녀온 곳과 이미 먹은 식사는 다시 넣지 않습니다.
- 바뀐 일정을 먼저 보여 주고, 회원이 동의해야 저장합니다. 그사이 일정이 바뀌었으면 저장하지 않고 다시 짜도록 안내합니다.
- AI에 보내는 정보와 확인 방법은 차트 5와 같습니다.

### 9-2. 동행인 의견 조율 (선택)

```mermaid
flowchart TD
    open92(["의견 조율 시작"])
    invite92[/"동행인에게 초대 링크 보내기"/]
    join92{"동행인이 참여했나요?"}
    again92[/"다시 초대하도록 안내"/]
    vote92[/"로그인하고 관광지마다<br/>찬성·반대 고르기"/]
    save92[("의견 저장")]
    same92{"의견이 같은가요?"}
    count92["찬성이 많은 순으로 정리"]
    tie92{"동점인 곳이 있나요?"}
    owner92[/"여행을 만든 회원이 결정"/]
    apply92["가고 싶은 관광지에 넣어<br/>일정에 반영 (차트 5)"]
    close92(["끝"])

    open92 --> invite92 --> join92
    join92 -->|예| vote92
    join92 -->|아니오| again92
    again92 --> close92
    vote92 --> save92 --> same92
    same92 -->|예| apply92
    same92 -->|아니오| count92
    count92 --> tie92
    tie92 -->|예| owner92
    tie92 -->|아니오| apply92
    owner92 --> apply92
    apply92 --> close92
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 일정 관리 |
| 이용 상황 | 6번 |
| 명세서 번호 | F1202, F1205, F1206, F1207, F1208 |
| Vue 페이지 | `/trips/:id/votes`(여행을 만든 회원), `/votes/:token`(초대 링크) |
| API | `GET·PUT·DELETE /api/v1/trips/{id}/votes/`, `POST /api/v1/trips/{id}/votes/results/`, `GET·PUT /api/v1/votes/{token}/` |
| DB 모델 | Trip, TripAttraction, VoteBoard, VoteCandidate, Vote |

- 여행을 만든 회원이 관광지 후보를 고르면 초대 링크가 생깁니다. 링크를 받은 사람은 로그인해야 의견을 낼 수 있습니다.
- 찬성이 더 많은 곳은 넣고, 반대가 더 많은 곳은 뺍니다. 동점이거나 의견이 없으면 여행을 만든 회원이 결정합니다.
- 정한 곳은 "가고 싶은 관광지"에 들어갑니다. 회원이 일정에서 지웠던 곳이어도 다시 넣을 수 있게 합니다. 저장된 일정은 바로 바뀌지 않고, 일정 화면의 "고친 내용으로 다시 짜기"를 누르면 정한 곳을 넣어 다시 짭니다.
- 링크로 들어온 사람에게는 여행 이름, 날짜, 도시, 후보, 참여한 사람의 별명만 보여 줍니다. 자세한 규칙은 [구현 명세 5번](spec.md#5-추천-규칙)의 "동행인 의견 모으기"에 있습니다.

---

## 10. 데이터 수집

```mermaid
flowchart TD
    open10(["관리자가 수집 시작"])
    area10{"국내와 해외 중 어디인가요?"}
    key10{"API Key가 있나요?"}
    keymsg10[/"API Key 설정 안내"/]
    tour10[["한국관광공사 TourAPI"]]
    wiki10[["Wikidata·UNESCO·OpenStreetMap<br/>(제안)"]]
    ok10{"호출에 성공했나요?"}
    retry10{"더 시도할 수 있나요?"}
    log10[/"실패 기록 남기기"/]
    valid10{"이름과 좌표가 모두 있나요?"}
    dup10{"이미 있는 데이터인가요?"}
    skip10["건너뛰기"]
    add10["수집 목록에 추가"]
    count10{"500개 이상 모았나요?"}
    more10["지역과 분류를 늘려<br/>추가 수집"]
    fixture10["fixture 파일(JSON)로 저장"]
    load10[("여행지·관광지·숙소 저장")]
    loadok10{"저장에 성공했나요?"}
    repair10["오류를 확인하고<br/>fixture 고치기"]
    close10(["수집 끝"])

    open10 --> area10
    area10 -->|국내| key10
    area10 -->|해외| wiki10
    key10 -->|예| tour10
    key10 -->|아니오| keymsg10
    keymsg10 --> close10
    tour10 --> ok10
    wiki10 --> ok10
    ok10 -->|예| valid10
    ok10 -->|아니오| retry10
    retry10 -->|예| area10
    retry10 -->|아니오| log10
    log10 --> close10
    valid10 -->|예| dup10
    valid10 -->|아니오| skip10
    dup10 -->|예| skip10
    dup10 -->|아니오| add10
    skip10 --> count10
    add10 --> count10
    count10 -->|예| fixture10
    count10 -->|아니오| more10
    more10 --> area10
    fixture10 --> load10 --> loadok10
    loadok10 -->|예| close10
    loadok10 -->|아니오| repair10
    repair10 --> fixture10
```

| 구분 | 내용 |
|---|---|
| 관련 기능 | 데이터 수집 |
| 이용 상황 | 모든 상황의 바탕이 되는 데이터 |
| 명세서 번호 | F1202, F1204, F1205, NF1202 |
| Vue 페이지 | 없음 (관리자가 서버에서 실행) |
| API | 우리 API 없음, 외부 API만 호출 |
| DB 모델 | Destination, Attraction, Lodging |

- 이름이나 좌표가 빠진 데이터와 이미 있는 데이터는 건너뜁니다.
- 500개보다 적으면 지역과 분류를 늘려 다시 수집합니다.
- 완성한 fixture는 팀원 모두 `loaddata` 명령으로 불러와 같은 데이터를 씁니다.
- 관리자는 관리자 페이지(`/admin/`)에서 여행지, 관광지, 숙소를 찾아보고 고칠 수 있습니다. 사진이 없는 곳만 걸러 볼 수도 있습니다. 여기서 고친 값은 자기 DB에만 남으므로, 팀이 함께 써야 하는 수정은 수집 명령으로 fixture에 넣습니다.
- 물·화장실·인터넷 지표와 여행경보, 하루 경비, 여행하기 좋은 달도 모아 여행지 데이터에 넣습니다.
- 숙소도 같은 방법으로 모읍니다. 국내는 TourAPI, 해외는 OpenStreetMap을 씁니다. 숙소에서 정류장, 식당, 편의점, 병원까지의 거리도 OpenStreetMap으로 구합니다(조회 서버가 고쳐지면 모을 예정).
- 치안, 의료, 혼잡도 자료는 아직 후보입니다. 출처와 이용 조건을 확인한 뒤 모읍니다. 이동 경로는 모아 두지 않고 일정 지도에서 그때그때 ODsay·네이버·구글로 조회합니다.
- Key가 필요 없는 출처(Wikidata, World Bank, NASA POWER)를 먼저 모으고, Key가 필요한 출처(TourAPI, 여행경보)를 이어서 모읍니다.

---

## 확인표

### 기능 11개

| 기능 | 차트 | 기능 | 차트 |
|---|---|---|---|
| 회원관리 | 2-1, 2-2 | 추천 시스템 | 3, 4-1, 4-2 |
| 프로필 | 2-2 | 일정 관리 | 5, 9-1, 9-2 |
| 데이터 수집 | 10 | 지도 | 7 |
| 관광지 탐색 | 6 | 커뮤니티 | 8-1 |
| 관광지 상세 | 6 | 여행 코스 공유 | 8-2 |
| 관심 관광지 | 6 | | |

### 이용 상황 9가지

| 번호 | 상황 | 차트 | 우선순위 (제안) |
|---|---|---|---|
| 1 | 아무것도 정하지 않음 | 3, 4-1, 4-2, 5 | 필수 |
| 2 | 여행지만 정함 | 3, 4-2, 5 | 필수 |
| 3 | 가고 싶은 관광지가 있음 | 3, 4-2, 5 | 필수 |
| 4 | 일정이 일부 있음 | 3, 4-2, 5 | 필수 |
| 5 | 일정이 모두 있음 | 3, 5 | 선택 |
| 6 | 동행인과 의견이 다름 | 9-2 | 선택 |
| 7 | 다른 사람의 코스를 참고 | 8-2 | 필수 |
| 8 | 여행 중 계획이 틀어짐 | 9-1 | 선택 |
| 9 | 여행을 다녀온 뒤 | 8-1 | 필수 |

---

## 2인 작업 분담

관련 명세서 번호: F1203, F1210, NF1201

### 방식 비교

| 비교 | 기능별 분담 | 프론트·백엔드 분담 |
|---|---|---|
| 방법 | 한 사람이 맡은 기능의 화면과 API를 모두 만듦 | 한 사람은 화면만, 한 사람은 API만 만듦 |
| 좋은 점 | 상대를 기다리지 않고 기능을 끝낼 수 있음. 둘 다 Django와 Vue를 익힘 | 같은 기술에 집중할 수 있음 |
| 아쉬운 점 | 공통 파일에서 충돌이 날 수 있음 | API가 끝나야 화면을 확인할 수 있음. 모든 기능을 둘이 함께 맞춰야 함 |
| 파일 충돌 | 앱과 폴더가 나뉘어 적음 | 폴더가 나뉘어 적음 |

**추천: 기능별 분담.** 기능이 11개로 많고 사람이 두 명이라, 서로 기다리는 시간을 줄이는 것이 가장 중요합니다. 공통 파일의 충돌은 아래 방법으로 줄일 수 있습니다.

### 사람별 담당 (임시)

담당은 나중에 바꿀 예정입니다. Django 앱 4개 구성은 제안입니다.

| 구분 | 강현서 (팀장) | 안재윤 (팀원) |
|---|---|---|
| 기능 | 회원관리, 프로필, 관광지 탐색·상세, 관심 관광지, 지도, 커뮤니티, 여행 코스 공유 | 데이터 수집, 추천 시스템, 일정 관리 |
| Django 앱 | accounts, community, places의 관심 기능 | places의 모델·조회·수집, trips |
| Vue 페이지 | `/`, `/signup`, `/login`, `/profile`, `/places`, `/places/:id`, `/likes`, `/community/courses`, `/community/courses/:id`, `/community`, `/community/:id`, `/community/new`, `/community/:id/edit` | `/trips`, `/trips/new`, `/trips/:id/recommend`, `/trips/:id/lodging`, `/trips/:id/schedule`, `/trips/:id/votes`, `/votes/:token` |
| API | `accounts/`, `attractions/{id}/likes/`, `courses/`, `posts/`, `comments/` | `destinations/`, `attractions/`, `trips/`, `votes/` |
| 차트 | 2-1, 2-2, 6, 7, 8-1, 8-2 | 3, 4-1, 4-2, 5, 9-1, 9-2, 10 |
| 브랜치 | `feature/accounts`, `feature/places`, `feature/map`, `feature/community` | `feature/data`, `feature/recommend`, `feature/lodging`, `feature/schedule` |

### 함께 수정하는 파일과 충돌 줄이기

| 파일 | 충돌을 줄이는 방법 |
|---|---|
| `backend/config/settings.py` | 앱 4개와 JWT 설정을 처음에 한 번에 넣고, 이후에는 고치기 전에 알림 |
| `backend/config/urls.py` | 앱마다 `urls.py`를 따로 만들고, 여기에는 연결 주소만 적음 |
| `backend/requirements.txt`, `frontend/package.json` | 패키지를 설치하기 전에 알리고, 한 사람씩 올림 |
| `frontend/src/router/index.js` | 기능마다 라우터 파일을 나누고, 여기에서는 합치기만 함 |
| `frontend/src/App.vue` | 처음에 메뉴와 공통 틀을 함께 만든 뒤에는 되도록 고치지 않음 |
| User 모델 | 강현서만 수정. 다른 앱에서는 `settings.AUTH_USER_MODEL`로 연결 |
| trips 앱 | 안재윤이 모델을 관리. 코스 공유 코드는 별도 파일에 작성 |
| migrations | 모델을 맡은 사람만 만들고, 상대가 만든 파일은 고치지 않음 |
| `.env.example` | 키 이름을 추가하면 바로 알림. 실제 값은 적지 않음 |

### 먼저 만들 것과 합치는 순서

첫 migrate를 하기 전에 User 모델을 먼저 만들어야 합니다. 나중에 바꾸면 DB를 다시 만들어야 할 수 있습니다.

| 순서 | 할 일 | 브랜치 | 담당 |
|---|---|---|---|
| 1 | `develop`을 `master`와 같게 맞추기 | `develop` | 함께 |
| 2 | 앱 4개, User 모델, JWT 설정, 라우터 틀 만들기 | `feature/setup` (제안) | 함께 |
| 3 | 여행지·관광지 모델과 데이터 수집 | `feature/data` | 안재윤 |
| 3 | 회원가입·로그인·프로필 | `feature/accounts` | 강현서 |
| 4 | 여행 조건·추천 | `feature/recommend` | 안재윤 |
| 4 | 관광지 탐색·상세·관심 | `feature/places` | 강현서 |
| 4 | 숙소 수집·추천 | `feature/lodging` | 안재윤 |
| 5 | 일정 작성·AI 일정 | `feature/schedule` | 안재윤 |
| 5 | 지도 | `feature/map` | 강현서 |
| 6 | 커뮤니티·코스 공유 | `feature/community` | 강현서 |
| 7 | 전체 확인 후 `develop`을 `master`에 합치기 | `develop` | 함께 |

- 순서 번호가 같은 일은 동시에 진행합니다.
- 기능을 시작하기 전에 `develop`을 내려받고, 끝나면 상대가 확인한 뒤 `develop`에 합칩니다.

---

## 확인 필요 목록

정해지기 전까지 쓸 임시 기준은 [구현 명세 11번](spec.md#11-아직-정하지-않은-것)에 있습니다.

| 내용 | 관련 차트 |
|---|---|
| 해외 데이터 출처를 Wikidata·UNESCO로 확정할지 | 10 |
| 해외 관광지의 영업시간을 AI 일정 작성에 쓰는 방법 (지금은 지도에서 구글로 확인만 함) | 5, 10 |
| 네이버 지도와 구글 지도의 무료 이용량 | 7 |
| 중국 말고 구글 지도를 쓸 수 없는 나라 | 7 |
| SSAFY GMS에서 생성형 AI를 쓸 수 있는 양 | 4-1, 4-2, 5, 9-1 |
| 예산을 "크게" 넘는 기준과 추천에서 뺄 여행경보 단계 | 4-1 |
| 위생 등 자료가 없는 여행지의 점수 비교와 정렬 | 4-1 |
| 치안·의료·혼잡도 자료의 출처 | 3, 4-1, 4-2, 5, 10 |
| 구글 리뷰 글이 빈 목록으로 오는 원인 | 7 |
| 여행 조건을 임시 저장하는 곳 | 3 |
| 코스를 복제할 때 여행 조건의 처음 값 | 8-2 |
