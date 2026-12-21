# Travel Project

사용자 상황 적응형 AI 여행 설계 플랫폼

## 프로젝트 소개

사용자의 여행 준비 단계와 확정된 조건을 분석하고,
부족한 여행 계획을 보완하며 변화하는 상황에 맞춰
여행 일정을 유연하게 설계하는 서비스입니다.

## 기술 스택

### Frontend
- Vue 3
- Vite
- Vue Router
- Pinia
- Axios
- Prettier

### Backend
- Python
- Django
- Django REST Framework
- SQLite
- django-cors-headers
- python-dotenv

## 프로젝트 구조

```text
프로젝트 폴더/
├── backend/                Django (accounts, places, trips, community)
├── frontend/               Vue
├── docs/
│   ├── spec.md             구현 명세 (모델, 설문, API)
│   ├── flowchart.md        플로우차트와 작업 분담
│   └── implementation-prompt.md  AI 도구에 줄 구현 프롬프트
├── tools/gantt.ps1         간트차트 점검·수정 도구
├── *_간트차트.xlsx          일정과 진행 상황
├── *_품자.docx             기획서
├── AGENTS.md               Codex가 따르는 작업 규칙
└── README.md
```

## 프로젝트 실행 방법

### 1. Backend (Windows Git Bash)

```bash
cd backend
python -m venv venv
source venv/Scripts/activate
python -m pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py loaddata places lodgings
python manage.py runserver
```

`loaddata places lodgings`는 여행지, 관광지, 숙소 데이터를 DB에 넣습니다. 다시 실행해도 겹치지 않습니다.

**커뮤니티 시연 데이터**가 필요하면 위 관광지 데이터를 불러온 뒤 `backend`에서 한 번 실행합니다.

```bash
python manage.py load_community
```

로그인할 수 없는 예시 회원 3명, 글 10개, 댓글 15개, 좋아요 20개, 서울·부산·도쿄의 공개 코스 3개와 일정 12개가 추가됩니다. 글과 코스 제목에 `[예시]`가 붙습니다. 방문 시각은 시연용 일정입니다.

이 명령은 `community/fixtures/community.json`을 읽고 예시 번호나 회원 아이디가 이미 있으면 저장 전에 중단합니다. 기존 DB에서 `loaddata community`를 직접 실행하면 같은 번호의 데이터가 바뀔 수 있습니다.

> 프로젝트 폴더를 통째로 복사했다면 `venv`가 옛 폴더를 가리킵니다. `python -m venv --clear venv`로 다시 만든 뒤 패키지를 설치합니다.

**관리자 페이지**: 관리자 계정을 한 번 만든 뒤 서버를 켜고 http://127.0.0.1:8000/admin/ 에 들어갑니다.

```bash
python manage.py createsuperuser   # 아이디, 이메일(비워도 됨), 비밀번호를 차례로 입력
```

- **회원 관리**에서 아이디나 별명으로 회원을 찾을 수 있습니다.
- **커뮤니티**에서 게시글과 댓글을 찾아 지울 수 있습니다. 게시글을 열면 댓글을 골라 지울 수 있고, 연결된 여행은 번호와 제목만 보입니다.
- 회원과 여행지, 관광지, 숙소를 찾아보고 고칠 수 있습니다. 관광지와 숙소는 사진이 없는 곳만 걸러 볼 수 있고, 여행지 목록의 관광지·숙소 수를 누르면 그 여행지의 것만 보입니다.
- 민감정보, 여행(설문 답변과 숙소), 일정, 관심 관광지는 개인정보라 넣지 않았습니다.
- 여기서 고친 값은 내 DB에만 남습니다. 팀원 DB에는 바뀌지 않고, `loaddata`를 다시 하면 원래 값으로 돌아갑니다.

### 2. Frontend (새 터미널)

```bash
cd frontend
npm ci
cp .env.example .env
npm run dev
```

### 3. API Key

발급받은 Key를 `backend/.env`와 `frontend/.env`에 직접 적습니다. 이름은 각 폴더의 `.env.example`에 있습니다. Key가 없어도 서비스는 실행됩니다.

| Key | 넣는 곳 | 준비할 것 |
|---|---|---|
| `ODSAY_API_KEY` | `backend/.env` | [ODsay LAB](https://lab.odsay.com)에서 서버용 Key를 받고 서버 IP를 등록. 무료는 하루 30번이라 걸어갈 구간은 부르지 않음. 없으면 대중교통 시간을 거리로 추정 |
| `NAVER_MAP_CLIENT_ID`, `NAVER_MAP_CLIENT_SECRET` | `backend/.env` | 네이버 클라우드 콘솔의 Maps Application에서 Directions 5를 켜고 Client ID와 Client Secret을 적음. 없으면 택시 시간을 거리로 추정 |
| `VITE_GOOGLE_MAP_KEY` | `frontend/.env` | Google Cloud에서 Maps JavaScript API, Places API (New), Routes API를 켬. 해외 일정의 평점·영업시간·경로에 씀 |

### 4. 여행지 데이터 다시 모으기 (필요할 때만)

`backend` 폴더에서 실행합니다. 결과는 `places/fixtures/`의 `places.json`과 `lodgings.json`에 저장됩니다.

```bash
python manage.py collect_places wikidata    # 국내외 관광지 (30분쯤)
python manage.py collect_places worldbank   # 나라별 물·화장실·인터넷 지표
python manage.py collect_places climate     # 여행하기 좋은 달 (5분쯤)
python manage.py collect_places costs       # 하루 경비
python manage.py collect_places tourapi     # 국내 관광지. Key 필요
python manage.py collect_places alerts      # 나라별 여행경보. Key 필요
python manage.py collect_places photos      # 사진 없는 관광지의 사진. 국내는 Key 필요
python manage.py collect_lodgings korea     # 국내 숙소. Key 필요
python manage.py collect_lodgings world     # 해외 숙소 (1시간쯤)
python manage.py collect_lodgings nearby    # 숙소 주변 정류장, 식당 등까지의 거리 (1시간쯤)
python manage.py loaddata places lodgings   # 모은 데이터를 DB에 넣기
```

새로 넣을 도시는 `python manage.py find_cities`(2시간쯤, Wikidata가 느리면 더 걸림, Key 필요 없음)로 찾습니다. 나라마다 한국어 관광지가 8곳 이상인 도시 후보를 `places/data/city_candidates.json`에 적고, `cities.py`에 붙여 넣을 줄도 보여 줍니다. `--countries TR JP`로 나라를 고를 수 있습니다.

`places/collectors/cities.py`에 도시를 새로 넣었다면 명령 뒤에 `--only 도시이름`을 붙여 그 도시만 모읍니다. 다른 도시의 데이터는 그대로 둡니다. 예: `python manage.py collect_places wikidata --only 셀축 파묵칼레`, `python manage.py collect_lodgings world --only 셀축 파묵칼레`.

이미 모은 데이터는 건너뛰므로 여러 번 실행해도 됩니다. TourAPI는 하루에 1,000번까지 부를 수 있는데, `tourapi`를 처음부터 다 모으면 900번쯤 씁니다. `korea`를 모으다가 한도가 끝나면 모은 데까지 저장하므로 다음 날 다시 실행합니다. `photos`는 사진이 없는 국내 관광지마다 TourAPI를 한 번씩 부릅니다(지금은 100번쯤).

데이터 출처

- [Wikidata](https://www.wikidata.org) (CC0): 국내외 여행지와 관광지. 사진은 [Wikimedia Commons](https://commons.wikimedia.org) (사진마다 이용 조건이 다름)
- [한국관광공사 TourAPI](https://www.data.go.kr/data/15101578/openapi.do) (이용허락범위 제한 없음): 국내 관광지와 영업시간, 국내 숙소. 사진은 공공누리 1유형 또는 3유형이라 출처를 표시하고, 3유형은 고치지 않음
- [위키백과](https://ko.wikipedia.org): 사진이 없는 관광지의 대표 사진. [Wikimedia Commons](https://commons.wikimedia.org)의 자유 이용 사진만 씀 (사진마다 이용 조건이 다름)
- [OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL, © OpenStreetMap contributors): 해외 숙소와 주변 시설
- [외교부 여행경보](https://www.data.go.kr/data/15076237/openapi.do) (이용허락범위 제한 없음): 나라별 여행경보
- [World Bank](https://data.worldbank.org) (CC BY 4.0): 나라별 물·화장실·인터넷 지표와 환율
- [공무원 여비 규정](https://www.law.go.kr/법령/공무원여비규정) (법령): 여행지별 하루 경비
- [ODsay LAB](https://lab.odsay.com): 국내 대중교통 경로와 요금. 약관상 저장하지 않고 그때그때 조회. 결과 옆에 "powered by www.ODsay.com" 표시
- [네이버 클라우드 Maps Directions 5](https://www.ncloud.com/product/applicationService/maps): 국내 자동차 경로와 택시 요금. 저장하지 않고 그때그때 조회
- [Google Maps Platform](https://cloud.google.com/maps-platform/terms) (Places API, Routes API): 해외 장소의 평점·리뷰·영업시간과 경로. 화면에서 그때그때 받아 구글 지도 위에만 보여 주고 저장하지 않음
- [NASA POWER](https://power.larc.nasa.gov): 여행하기 좋은 달. The data was obtained from the National Aeronautics and Space Administration (NASA) Langley Research Center's Prediction Of Worldwide Energy Resources (POWER) project funded through the NASA Earth Science Division. (POWER Project's Daily 2.10.5 version, 2026/12/11)

## 개발 서버

- Backend: http://127.0.0.1:8000
- Frontend: http://localhost:5173

## 진행 상황 점검

코드를 받은 뒤 아래 순서대로 확인합니다.

### 1. 최신 코드 받기

작업하던 변경이 있으면 먼저 커밋합니다.

```bash
git fetch origin
git switch develop
git pull
```

받은 뒤 바뀐 파일이 있으면 맞춰 줍니다.

| 바뀐 파일 | 할 일 |
|---|---|
| `backend/requirements.txt` | 가상환경을 켜고 `python -m pip install -r requirements.txt` |
| `backend/*/migrations/` | `python manage.py migrate` |
| `backend/places/fixtures/` | `python manage.py loaddata places lodgings` |
| `backend/community/fixtures/community.json` | 시연용 DB에 처음 한 번만 `python manage.py load_community` |
| `frontend/package-lock.json` | `npm ci` |
| `.env.example` | 내 `.env`에 새 항목 추가 |

> 2026-12-10에 User 모델이 바뀌었습니다. 그 전에 만든 `backend/db.sqlite3`가 있으면 지우고 `python manage.py migrate`를 다시 실행합니다.

### 2. 간트차트로 진행 상황 보기

프로젝트 맨 위 폴더에서 실행합니다. 늦은 작업, 지금 하는 작업, 다음 작업을 알려 줍니다.

```bash
powershell -ExecutionPolicy Bypass -File tools/gantt.ps1
```

Excel이 없는 컴퓨터에서는 실행되지 않습니다. 그때는 간트차트 파일을 직접 열어 봅니다.

### 3. 최근에 바뀐 내용 보기

```bash
git log --oneline -10
```

### 4. 코드가 잘 작동하는지 확인하기

가상환경을 켠 상태에서 실행합니다.

```bash
cd backend
python manage.py test
cd ../frontend
npm run build
```

### 5. 기능을 화면에서 직접 확인하기

[프로젝트 실행 방법](#프로젝트-실행-방법)대로 백엔드와 프론트엔드를 켜고 http://localhost:5173 을 엽니다. 새 기능을 만들면 이 목록에 항목을 더합니다.

- AI와 길찾기는 `.env`의 Key를 씁니다. Key가 없어도 화면은 열리고, 이동 시간은 "추정"으로 나옵니다.
- ODsay는 하루 30번까지 부를 수 있습니다. 지도에서 먼 구간의 선을 누를 때마다 1번씩 씁니다.

#### 홈

- [ ] 관심 등록이 있는 도시는 관광지별 관심 등록 수 합계 순으로 최대 3곳이 보인다. 도시를 누르면 해당 도시의 관광지 목록으로 이동한다.
- [ ] 공개 코스를 누르면 날짜별 일정을 볼 수 있다. 관심 등록이나 공개 코스가 없으면 안내가 보인다.

#### 회원가입·로그인·프로필

- [ ] 테스트 계정으로만 탈퇴를 확인한다. 잘못된 비밀번호로는 탈퇴할 수 없고, 현재 비밀번호를 넣고 확인하면 계정이 삭제되고 홈으로 이동한다.

- [ ] **회원가입**에서 아이디, 비밀번호, 닉네임을 넣고 가입하면 바로 로그인되어 홈으로 간다.
- [ ] 로그인하지 않고 **내 여행**을 누르면 로그인 화면으로 간다.
- [ ] **프로필**에서 닉네임을 바꾸고 **프로필 저장**을 누르면 저장된다.
- [ ] **민감정보 (선택)**에 동의하고 알레르기·종교를 적어 저장한다. 동의를 끄고 저장하면 "동의를 철회하고 저장된 정보를 삭제했습니다."가 나온다.
- [ ] **로그아웃**한 뒤 다시 로그인할 수 있다.

#### 관광지 찾기·상세·관심

- [ ] 관광지 상세에서 이곳을 포함한 여행의 후기를 열 수 있다. 예시 데이터에서는 해운대해수욕장으로 확인한다.
- [ ] 관광지 상세와 관심 목록에서 같은 도시의 내 여행을 골라 방문 날짜와 시간을 저장하고 일정 화면에서 확인한다.

- [ ] **관광지**에서 나라, 여행지, 분류로 고르고 이름으로 검색할 수 있다.
- [ ] 관광지 상세에 정보와 지도가 나온다. 국내는 네이버 지도, 해외는 구글 지도다.
- [ ] **지도에서 보기**를 누르면 새 탭에 같은 지도가 열린다. 국내는 네이버 지도에서 관광지 위치가 가운데에 온다.
- [ ] 사진 아래에 사진 출처(한국관광공사 또는 Wikimedia Commons)가 나온다. 예: 남원 천은사는 한국관광공사.
- [ ] **관심 등록**한 관광지가 **관심 관광지**에 보이고, **관심 취소**하면 사라진다.

#### 여행 만들기와 추천

- [ ] **내 여행 → 새 여행 만들기**에서 여행지를 정하지 않았다고 답하고 날짜, 목적, 인원, 예산을 넣는다.
- [ ] 선택 설문 카드는 답하거나 **건너뛰기**할 수 있다.
- [ ] **임시 저장**한 뒤 다시 들어오면 적던 내용이 남아 있다.
- [ ] **여행지 추천받기**를 누르면 Top 5가 나온다. 점수, 추천 이유, 주의할 점, 확인이 필요한 조건이 함께 보인다.
- [ ] 후보가 5곳보다 많으면 **다음 순위 보기**로 6위 아래도 볼 수 있다.
- [ ] 여행지를 **선택**하면 숙소 추천 Top 5로 넘어간다.
- [ ] 숙소를 **선택**하거나 **숙소 없이 일정 만들기**를 누르면 일정 화면으로 간다.
- [ ] 처음부터 여행지를 고르면 버튼이 **숙소 추천받기**로 바뀐다. 당일치기거나 숙소를 이미 정했으면 **일정 작성하기**로 바뀐다.

#### 일정 직접 작성

- [ ] **일정 작성**에서 날짜, 시간, 제목, 비용을 넣어 추가하고, **수정**과 **삭제**도 된다.
- [ ] 시간이 겹치는 일정을 넣으면 "다른 일정과 시간이 겹칩니다."가 나온다.
- [ ] 쉬는 날이나 영업시간 밖에 관광지를 넣으면 경고가 붙는다.
- [ ] 비용 합계가 예산을 넘으면 초과 안내가 나온다.
- [ ] **확정 일정으로 고정**을 켠 일정에 "고정"이 표시된다.

#### AI 일정

- [ ] **꼭 갈 관광지 (선택)**를 고르고 **고정한 일정은 그대로 두기**를 켠 뒤 **AI로 일정 짜기**를 누른다. 40초쯤 걸릴 수 있다(2주 여행은 1분쯤).
- [ ] 고정한 일정은 그대로 남고, 고른 관광지가 들어 있다.
- [ ] 하루에 점심과 저녁이 한 번씩 있다.
- [ ] 숙소를 골랐다면 숙소에서 출발하는 순서다.
- [ ] 여행 조건의 선택 설문 마지막에 **여러 도시 다니기** 문항이 있다(근교 당일치기 넣기 / 숙소를 옮기며 여러 도시 다니기 / 한 도시만 / 상관없음).
- [ ] 오사카 14일 여행을 **한 도시만**으로 만들면, 일정 작성 화면에 "가까운 나라, 고베, 교토의 관광지 ○곳도 넣을 수 있어요"와 **조건 다시 입력**, **숙소 옮기기**가 보인다.
- [ ] 같은 여행을 **근교 당일치기 넣기**로 바꾸고 AI로 일정을 짜면 나라·교토·고베에 가는 날이 생기고, 그날은 한 도시의 관광지만 있다.

#### 여러 도시와 숙소 옮기기

- [ ] 여행지를 정하지 않고 4박 5일 여행을 만들고 여러 도시 다니기를 **숙소를 옮기며 여러 도시 다니기**로 고른다. 추천 카드에 "함께 다니기 좋은 도시"와 "나눠서 가기: 로마 3박 → 베네치아 1박 · ○○점"처럼 나오는 카드가 있다.
- [ ] **나눠서 가기**를 누르면 숙소 화면 위쪽 **숙소 구간**에 구간이 탭으로 보인다. 첫 구간에서 숙소를 **선택**하면 다음 구간으로 넘어가고, 마지막 구간까지 고르면 일정 화면으로 간다.
- [ ] 한 도시 여행(2박 이상)의 숙소 화면에서 **숙소 옮기기**를 누르면 도시와 박 수를 고르는 칸이 두 줄 나온다. 박 수 합계가 맞지 않으면 **구간 저장**이 잠긴다. 같은 도시 두 구간으로 저장하면 같은 도시에서 숙소를 옮긴다.
- [ ] **구간 바꾸기 → 한 숙소에만 묵기**를 누르면 구간이 사라지고 대표 여행지의 숙소가 남는다.
- [ ] 숙소를 옮기는 여행의 일정 화면 위에 "서울 2박 → 부산 2박"처럼 보인다. AI로 일정을 짜면 옮기는 날 아침에 "숙소 이동: 서울 → 부산"이 있고, 날마다 그날 묵는 도시의 관광지만 있다.
- [ ] 동선 지도에서 옮기는 날을 고르면 앞 숙소 → 다음 숙소 → 관광지 순으로 이어진다. 두 숙소 사이의 **↓ 이동 방법 보기**를 누르면 국내는 "기차 서울→부산"과 "역·터미널까지 오가는 시간 60분(추정)을 더했습니다."가 나온다.
- [ ] 이 여행을 코스로 공개하면 **여행 코스** 목록에 "서울 · 부산"으로 보이고, 부산으로 찾아도 나온다. 상세에는 날마다 묵는 도시가 보이고 숙소 이름은 보이지 않는다. 복제한 여행에는 숙소가 비어 있다.
- [ ] 이스탄불 3박 4일을 **숙소를 옮기며 여러 도시 다니기**로 추천받으면 함께 다니기 좋은 도시에 셀축·파묵칼레가 나오고(500km 안), 카파도키아(약 570km)는 나오지 않는다.
- [ ] 같은 여행을 5박 6일로 바꿔 다시 추천받으면 카파도키아가 "비행기"라는 표시와 함께 나오고, 비행기로 가는 도시는 나눠서 가기에서 2박 이상이다.
- [ ] 하노이 3박 4일이면 함께 다니기 좋은 도시가 없다. 4박 5일이면 다낭(약 600km)이 "비행기"로 나오고 나눠서 가기는 하노이 2박 → 다낭 2박이다. 7박 8일이면 1,000km보다 먼 호찌민도 나온다.
- [ ] 제주 3박 4일이면 함께 다니기 좋은 도시가 없고, 4박 5일부터 육지 도시가 "비행기"로 나온다.
- [ ] 이스탄불 2박 + 카파도키아 3박으로 숙소 구간을 만들고 AI 일정을 짜면, 옮기는 날 "09:30~14:20 숙소 이동: 이스탄불 → 카파도키아"처럼 비행기 시간이 잡힌다. 지도에서 두 숙소 사이 선을 누르면 "추천 · 비행기 4시간 50분"이 나온다.

#### 동행인 의견 모으기

계정이 두 개 필요합니다. 한 계정은 시크릿 창에서 로그인합니다. `localhost` 링크는 같은 컴퓨터에서만 열립니다.

- [ ] **일정 작성**의 **동행인 의견 모으기**를 누르면 여행 조건에서 고른 가고 싶은 관광지가 후보로 들어 있다. **의견 모으기 시작**을 누르면 초대 링크가 생긴다.
- [ ] 로그인하지 않은 시크릿 창에서 링크를 열면 로그인 화면이 나오고, 로그인하면 후보 화면으로 돌아온다. 숙소와 예산은 보이지 않는다.
- [ ] 관광지마다 **찬성**이나 **반대**를 고르고 **내 의견 저장**을 누르면 찬성·반대 수가 바뀐다.
- [ ] 동행인이 의견을 내기 전에는 **반영하기**가 잠겨 있다. **새 의견 불러오기**를 누르면 동행인의 별명과 의견이 보인다.
- [ ] 동점인 곳을 체크하고 **반영하기**를 누르면 "○곳을 가고 싶은 관광지에 넣었습니다."가 나온다. 일정 작성 화면의 가고 싶은 관광지 수도 바뀐다.
- [ ] **의견 모으기 끝내기**를 누르면 링크가 닫힌다.

#### 남은 일정 다시 짜기

- [ ] 일정이 있는 여행의 **일정 작성**에 **남은 일정 다시 짜기**가 보인다. 기준 시각은 여행 중이면 지금, 아니면 첫날 09:00이다.
- [ ] 기준 시각과 **바뀐 이유**(비가 옴 등)를 고르고 **다시 짠 일정 보기**를 누르면 "새로 넣을 일정"과 줄이 그어진 "빠지는 일정"이 나온다. 이때는 아직 저장되지 않는다.
- [ ] 기준 시각 전에 시작한 일정과 고정한 일정은 바뀌지 않는다. 비가 옴을 고르면 공원이나 해변 같은 자연 장소가 잘 들어가지 않는다.
- [ ] **그대로 두기**를 누르면 미리 보기가 닫히고 일정은 그대로다. **이대로 바꾸기**를 누르면 "남은 일정을 바꿨습니다."가 나온다.
- [ ] 기준 시각 뒤에 고정하지 않은 일정이 없으면 "다시 짤 일정이 없습니다."가 나온다.

#### 동선 지도와 이동 방법

- [ ] 지도를 불러오지 못하면 선택한 날짜의 방문 순서에 따라 주소가 보인다. 주소가 없으면 확인이 필요하다고 표시한다.

- [ ] 날짜 탭을 바꿀 수 있다. 숙소는 검정, 관광지는 파랑, 식당은 주황 번호로 보이고 선으로 이어진다.
- [ ] 선이나 **↓ 이동 방법 보기**를 누르면 추천 이동 방법, 이유, 수단별 시간과 요금이 나온다.
- [ ] ODsay 결과에는 "powered by www.ODsay.com"이 보인다.
- [ ] 같은 선을 다시 누르면 바로 나온다(ODsay를 다시 부르지 않음).
- [ ] 걸어갈 만한 구간에는 "걸어서 갈 거리라 대중교통은 조회하지 않았습니다."가 나온다.
- [ ] 국내 장소를 누르면 영업시간, "리뷰 · 확인 필요", 네이버 지도 링크가 나온다.
- [ ] 도쿄 같은 해외 여행에서 장소를 누르면 구글 평점, 리뷰 수, 영업시간, "정보: Google 지도"가 나온다.
- [ ] 해외 일정에서 위치가 없는 식사 일정의 **근처 식당 추천**을 누르면 식당이 나온다.

#### 코스 공개

- [ ] **내 여행**에 여행마다 "일정 N개"와 **코스 공개** 스위치가 보인다.
- [ ] 일정이 없는 여행은 스위치가 잠기고 "일정을 작성하면 공개할 수 있습니다."가 나온다.
- [ ] 스위치를 켜면 확인 창이 뜬다. 취소하면 꺼진 채로 남는다.
- [ ] 확인하면 "공개했습니다."가 나오고, 새로고침해도 켜져 있다.
- [ ] 스위치를 끄면 "비공개로 바꿨습니다."가 나온다.
- [ ] 공개한 여행의 일정을 모두 지우면 스위치가 꺼진다.

#### 관리자 페이지

`createsuperuser`로 관리자 계정을 만든 뒤 http://127.0.0.1:8000/admin/ 에서 확인합니다.

- [ ] 일반 회원 계정으로는 들어갈 수 없다.
- [ ] **회원 관리**에서 별명으로 검색하면 해당 회원이 나온다.
- [ ] **커뮤니티**에서 테스트 게시글을 열면 연결된 여행의 번호와 제목만 보이고 설문 답변과 숙소는 보이지 않는다.
- [ ] 테스트 댓글의 삭제 칸을 체크하고 저장하면 그 댓글만 사라진다.
- [ ] 테스트 게시글을 삭제하면 글과 그 글에 남은 댓글이 함께 사라진다.
- [ ] 첫 화면에 **여행지 데이터**(관광지, 숙소, 여행지)가 있고, 민감정보와 여행은 없다.
- [ ] **여행지**에서 부산을 검색하고 관광지 수를 누르면 부산의 관광지만 보인다.
- [ ] **관광지**의 오른쪽 필터에서 사진 **없음**을 누르면 사진 없는 곳만 보인다.
- [ ] 관광지 하나를 열면 사진 미리 보기와 **지도에서 보기**가 있고, 출처 번호는 고칠 수 없다.
- [ ] 영업시간을 고치고 저장하면 관광지 상세 화면에도 바뀌어 보인다.

#### 커뮤니티와 여행 코스

- [ ] 로그인하지 않아도 **커뮤니티**에서 분류와 검색어로 글을 찾고 댓글을 읽을 수 있다.
- [ ] **글쓰기**에서 후기를 고르면 종료일이 지난 내 여행만 나오고 별점을 선택할 수 있다.
- [ ] 글과 댓글을 작성하고 본인이 쓴 글과 댓글만 수정·삭제할 수 있다. 좋아요를 누르고 다시 누르면 취소된다.
- [ ] **내 여행**에서 일정이 있는 여행을 공개하면 다른 계정의 **여행 코스** 목록에 나온다.
- [ ] **여행 코스**에서 여행지를 고르고 코스를 열면 날짜별 일정이 보인다. 설문 답변과 숙소 정보는 보이지 않는다.
- [ ] 시작일을 정해 **내 여행으로 복제**하면 새 날짜에 맞춘 비공개 일정이 열린다. 복제한 일정을 수정해도 원본은 그대로다.

## 작업하고 올리는 방법

### 1. 브랜치를 만들고 작업하기

```bash
git fetch origin
git switch develop
git pull
git switch -c feature/기능이름
```

작업이 끝나면 테스트를 실행하고 커밋합니다.

### 2. develop에 합치기

```bash
git fetch origin
git switch develop
git merge --ff-only origin/develop
git merge origin/master
git merge feature/기능이름
```

합친 뒤 테스트를 다시 실행합니다.

### 3. 간트차트 고치기

간트차트는 **작업을 한 단계 끝낼 때마다** 고칩니다. 엑셀과 워드를 닫고 실행합니다.

```bash
powershell -ExecutionPolicy Bypass -File tools/gantt.ps1 -Wbs 2.2 -Progress 50
git add "*간트차트.xlsx" "*품자.docx"
git commit -m "docs: 간트차트 갱신"
```

- 엑셀을 고치면서 기획서에 있는 간트차트 그림도 함께 바꿉니다.
- 진행률을 적으면 상태는 자동으로 바뀝니다. 100은 이번에 `master`까지 올릴 작업에만 적습니다.
- 날짜 바꾸기와 작업 추가 방법은 `tools/gantt.ps1` 맨 위에 있습니다.
- 엑셀을 직접 고쳤다면 `-Sync`를 붙여 실행해 기획서 그림을 맞춥니다.

### 4. develop과 master에 올리기

`develop`과 `master`는 항상 같게 유지합니다.

```bash
git push --atomic origin develop develop:master
```

푸시가 거절되면 상대가 먼저 올린 것입니다. `--force`는 쓰지 말고 다음 순서대로 합니다.

1. `git fetch origin`과 `git merge origin/develop`을 실행합니다.
2. 간트차트나 기획서가 충돌하면 상대가 올린 파일을 선택합니다.

   ```bash
   git checkout --theirs -- "*간트차트.xlsx" "*품자.docx"
   git add "*간트차트.xlsx" "*품자.docx"
   git commit --no-edit
   ```

3. 간트차트 고치기(3번)부터 다시 합니다.

## VS Code에서 Codex로 작업하기

1. VS Code에서 프로젝트 맨 위 폴더를 엽니다. `backend`나 `frontend` 폴더만 열면 안 됩니다.
2. Codex에 아래처럼 말합니다.

| 하고 싶은 일 | Codex에 할 말 |
|---|---|
| 진행 상황 점검 | 최신 코드를 받고 진행 상황을 점검해 줘 |
| 처음 구현 시작 | docs/implementation-prompt.md를 끝까지 읽고 그대로 진행해 줘 |
| 작업 시작 | 간트차트 2.3 작업을 시작해 줘 |
| 작업 마무리 | 작업을 마무리하고 간트차트를 갱신해서 올려 줘 |

Codex는 `AGENTS.md`를 자동으로 읽고 같은 규칙으로 작업합니다. `git push`나 Excel 실행을 허락해 달라고 하면 내용을 확인하고 허락합니다.

## 협업 규칙

| 브랜치 | 쓰임 |
|---|---|
| `master` | 최종 제출용 안정 버전 |
| `develop` | 개발 코드를 합치는 곳. 항상 `master`와 같게 유지 |
| `feature/*` | 기능 개발. `develop`에서 만듦 |
| `docs/*` | 문서 작성 |

- `settings.py`, `urls.py`처럼 함께 쓰는 파일은 고치기 전에 서로 알립니다.
- `.env`와 명세서 PDF는 Git에 올리지 않습니다.
- 사람별 담당과 작업 순서는 [플로우차트 문서](docs/flowchart.md#2인-작업-분담)에 있습니다.
