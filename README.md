# 품자 (PUMJA)

여행 준비가 어디까지 됐는지 먼저 묻고, 비어 있는 부분만 채워 주는 AI 여행 추천·일정 서비스입니다.

![홈에서 여행 설문을 시작하는 화면](산출물/실행화면/04_여행조건입력_베리가걸어가는장면.gif)

| 항목 | 내용 |
|---|---|
| 기간 | 2026-12-10 ~ 2026-12-23 |
| 인원 | 2명 (안재윤, 강현서) |
| 안재윤이 맡은 일 | 여행지·숙소 데이터 수집, 추천 점수, AI 일정, 여러 도시와 숙소 옮기기, 동행인 의견 |
| 강현서가 맡은 일 | 회원, 관광지 탐색, 지도, 커뮤니티와 코스 복제, 전체 화면 디자인(위 GIF의 게임형 설문 화면과 캐릭터 "베리" 포함) |
| 결과 | API 60개, 여행지 107곳, 관광지 2,198개, 숙소 1,555곳, 테스트 488개 통과 |

배포는 하지 않았습니다. 화면은 [실행 화면 32장](산출물/실행화면/README.md)에서 볼 수 있습니다.

## 먼저 볼 문서

- [내가 한 일 (안재윤)](docs/portfolio/my-work.md): 맡은 기능, 직접 정한 설계, 핵심 코드 위치
- [문제 해결 기록](docs/portfolio/troubleshooting.md): 동시 저장 오류, 빈 영업시간, 동점 문제 등 5건

## 핵심 기능

아래 세 가지는 안재윤이 맡은 기능입니다. 화면 디자인은 강현서와 함께 다듬었습니다.

### 1. 이유를 설명할 수 있는 여행지·숙소 추천

목적, 예산, 시기 같은 조건을 정해진 규칙으로 100점 만점 점수로 바꿔 Top 5를 보여 줍니다. 생성형 AI는 점수를 매기지 않고, 정해진 점수를 보고 추천 이유만 씁니다.

![여행지 추천 Top 5](산출물/실행화면/06_여행지추천_Top5.png)

### 2. 예약을 지키는 AI 일정

이미 예약한 일정은 고정해 두고 빈 시간만 채웁니다. AI는 갈 곳의 순서와 머무는 시간만 고르고, 시각 계산과 검증은 코드가 맡습니다. 여행 중에 비가 오거나 늦어지면 남은 일정만 다시 짭니다.

![AI 일정과 동선 지도](산출물/실행화면/09_AI일정과동선지도.png)

### 3. 여러 도시와 숙소 옮기기

"서울 2박 → 부산 2박"처럼 숙소 구간을 나누면 구간마다 숙소를 추천하고, 옮기는 날의 이동 시간까지 일정에 넣습니다.

![숙소 구간을 나누는 화면](산출물/실행화면/08_숙소옮기기.png)

그 밖에 동행인 의견 모으기, 공개 코스 복제, 커뮤니티, 여행 준비물이 있습니다. 전체 목록은 [결과 보고서](docs/project-report.md#e-핵심-기능)에 있습니다.

## 기술 스택

| 구분 | 사용한 것 |
|---|---|
| 프론트엔드 | Vue 3, Vite, Vue Router, Pinia, Axios |
| 백엔드 | Python 3.11, Django 5.2, Django REST Framework, JWT 로그인 |
| 데이터베이스 | SQLite |
| 생성형 AI | SSAFY GMS의 `gpt-6-luna` |
| 외부 API와 데이터 | 한국관광공사 TourAPI, Wikidata, OpenStreetMap, 네이버 지도, Google Maps, ODsay |

## 시스템 구성도

![Vue 화면, Django REST API, SQLite와 외부 API의 연결, 공개 데이터를 모아 데이터베이스에 넣는 흐름](docs/portfolio/architecture.svg)

- 여행지와 숙소 자료는 미리 모아 fixture로 저장합니다. 그래서 외부 자료 서버가 멈춰도 추천은 동작합니다.
- 생성형 AI와 국내 길찾기는 서버가 불러서 비밀 Key가 화면에 드러나지 않습니다. 지도는 화면이 직접 부릅니다.

## 문서

| 문서 | 내용 |
|---|---|
| [결과 보고서](docs/project-report.md) | 팀원과 역할, 구현 정도, ERD, 추천 알고리즘, AI 활용, 배운 점, Git 원칙 |
| [구현 명세](docs/spec.md) | 모델, 설문, 점수 규칙, API 60개 |
| [기능 흐름](docs/flowchart.md) | 기능별 플로우차트와 담당 |
| [산출물](산출물/README.md) | 기획서, 간트차트, ERD, Use Case, 실행 화면 |
| [팀원용 작업 안내](docs/team-guide.md) | 데이터 다시 모으기, 화면 점검 목록, 합치고 올리는 방법 |
| [AI 도구 작업 규칙](AGENTS.md) | AI 코딩 도구가 지킨 규칙 |

## 실행 방법

Windows의 Git Bash 기준입니다. API Key가 없어도 실행되고, 그때는 AI와 지도, 길찾기가 빠지거나 추정값으로 나옵니다.

### 백엔드

```bash
cd backend
python -m venv venv
source venv/Scripts/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
python manage.py migrate
python manage.py loaddata places lodgings
python manage.py runserver
```

- Python 3.11을 씁니다. `python --version`이 다르게 나오면 `py -3.11 -m venv venv`로 만듭니다.
- `loaddata places lodgings`는 여행지, 관광지, 숙소 데이터를 DB에 넣습니다. 다시 실행해도 겹치지 않습니다.
- 예시 게시글과 관리자 계정이 필요하면 [시연 데이터와 관리자 계정](docs/team-guide.md#시연-데이터와-관리자-계정)을 봅니다.

### 프론트엔드 (새 터미널)

```bash
cd frontend
npm ci
cp -n .env.example .env
npm run dev
```

화면은 http://localhost:5173, API 서버는 http://127.0.0.1:8000 입니다.

> `cp -n`은 `.env`가 이미 있으면 그대로 둡니다. `-n`을 빼면 적어 둔 Key가 빈칸으로 덮어써져 AI, 지도, 길찾기가 멈춥니다. `.env`를 고친 뒤에는 두 서버를 껐다가 다시 켭니다.

### API Key

발급받은 Key를 `backend/.env`와 `frontend/.env`에 직접 적습니다. 이름은 각 폴더의 `.env.example`에 있습니다. 아래는 따로 준비할 것이 있는 Key입니다.

| Key | 넣는 곳 | 준비할 것 |
|---|---|---|
| `ODSAY_API_KEY` | `backend/.env` | [ODsay LAB](https://lab.odsay.com)에서 서버용 Key를 받고 서버 IP를 등록. 무료는 하루 30번이라 걸어갈 구간은 부르지 않음. 없으면 대중교통 시간을 거리로 추정 |
| `NAVER_MAP_CLIENT_ID`, `NAVER_MAP_CLIENT_SECRET` | `backend/.env` | 네이버 클라우드 콘솔의 Maps Application에서 Directions 5를 켜고 Client ID와 Client Secret을 적음. 없으면 택시 시간을 거리로 추정 |
| `VITE_GOOGLE_MAP_KEY` | `frontend/.env` | Google Cloud에서 Maps JavaScript API, Places API (New), Places UI Kit, Routes API를 켬. 해외 일정의 평점·영업시간·경로와 국내외 추천 숙소의 사진·홈페이지에 씀 |

### 다른 컴퓨터에서 열기

동행인 의견 모으기를 두 컴퓨터에서 확인할 때 씁니다. `localhost`는 링크를 연 그 컴퓨터를 뜻합니다. 팀원이 자기 컴퓨터에서 `localhost` 링크를 열면 팀원의 DB에서 찾으므로 "잘못된 링크"가 나옵니다. 백엔드는 그대로 켜 두고 `npm run dev` 대신 아래처럼 켭니다.

```bash
npm run share
```

- 여행을 만든 회원은 터미널에 나온 `Network: http://192.168.…:5173/` 주소로 접속해 다시 로그인합니다. 의견 모으기 화면을 열면 다른 컴퓨터에서도 열리는 초대 링크가 나옵니다. `localhost`로 열어 두었던 화면의 링크는 보내지 않습니다.
- 동행인은 품자를 켤 필요 없이 받은 링크만 엽니다. 자기 컴퓨터에서 만든 계정은 여기에 없으므로, 로그인 화면이 나오면 회원가입부터 합니다.
- 두 컴퓨터가 같은 네트워크에 있어야 합니다. Windows 방화벽이 Node.js를 허용할지 물으면 허용합니다. 네트워크가 컴퓨터끼리의 연결을 막으면 열리지 않습니다.
- 이 주소는 지도 Key에 등록되어 있지 않아 지도가 나오지 않을 수 있습니다. 같은 네트워크의 누구나 열 수 있으므로 확인이 끝나면 끕니다.

### 테스트

```bash
cd backend
source venv/Scripts/activate
python manage.py test
cd ../frontend
node --test
npm run build
```

## 데이터 출처

| 데이터 | 출처와 이용 조건 |
|---|---|
| 국내 관광지·숙소·영업시간 | [한국관광공사 TourAPI](https://www.data.go.kr/data/15101578/openapi.do) (이용허락범위 제한 없음) |
| 국내외 여행지·관광지 | [Wikidata](https://www.wikidata.org) (CC0) |
| 해외 숙소 | [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL](https://opendatacommons.org/licenses/odbl/) |
| 관광지·숙소 사진 | 한국관광공사, [Wikimedia Commons](https://commons.wikimedia.org) (사진마다 이용 조건이 다름) |

`source`별 개수와 이용 조건은 [데이터 출처와 이용 조건](backend/places/fixtures/README.md)에, 지도·경로 API까지 포함한 목록은 [데이터 출처 전체](docs/team-guide.md#여행지-데이터-다시-모으기-필요할-때만)에 있습니다.
