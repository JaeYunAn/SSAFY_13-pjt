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

> 프로젝트 폴더를 통째로 복사했다면 `venv`가 옛 폴더를 가리킵니다. `python -m venv --clear venv`로 다시 만든 뒤 패키지를 설치합니다.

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
python manage.py collect_lodgings korea     # 국내 숙소. Key 필요
python manage.py collect_lodgings world     # 해외 숙소 (1시간쯤)
python manage.py collect_lodgings nearby    # 숙소 주변 정류장, 식당 등까지의 거리 (1시간쯤)
python manage.py loaddata places lodgings   # 모은 데이터를 DB에 넣기
```

이미 모은 데이터는 건너뛰므로 여러 번 실행해도 됩니다. TourAPI는 하루에 1,000번까지 부를 수 있는데, `tourapi`를 처음부터 다 모으면 900번쯤 씁니다. `korea`를 모으다가 한도가 끝나면 모은 데까지 저장하므로 다음 날 다시 실행합니다.

데이터 출처

- [Wikidata](https://www.wikidata.org) (CC0): 국내외 여행지와 관광지. 사진은 [Wikimedia Commons](https://commons.wikimedia.org) (사진마다 이용 조건이 다름)
- [한국관광공사 TourAPI](https://www.data.go.kr/data/15101578/openapi.do) (이용허락범위 제한 없음): 국내 관광지와 영업시간, 국내 숙소. 사진은 공공누리 1유형 또는 3유형이라 출처를 표시하고, 3유형은 고치지 않음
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
