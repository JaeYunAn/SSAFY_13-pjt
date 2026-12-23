# 품자 코드 구현 프롬프트 (13-pjt)

이 문서는 두 부분으로 되어 있습니다.

| 부분 | 내용 | 쓴 때 |
|---|---|---|
| [1부. 개발할 때 쓴 구현 지시서](#1부-개발할-때-쓴-구현-지시서) | 팀과 목표, 저장소 준비, 만드는 순서, 한 단계를 진행하는 방법 | 2026-12-11. 개발하면서 AI 코딩 도구에 실제로 보낸 지시서 |
| [2부. 기능별 재현 프롬프트](#2부-기능별-재현-프롬프트) | 기초 작업(00, 00b, 00c)과 F01~F43, 기능마다 프롬프트 하나 | 2026-12-23. 완성된 코드를 분석해 다시 쓴 재현용 글 |

1부는 제목 단계만 한 단계 내리고 글은 쓴 그대로 두었습니다. 1부의 "끝까지 읽고"는 1부의 끝까지를 뜻합니다.

---

## 1부. 개발할 때 쓴 구현 지시서

> **사용 방법**
>
> 1. GitLab에 새 저장소 `13-pjt`를 만들고, `12-pjt`가 있는 바탕 화면에 clone합니다.
> 2. VS Code로 `13-pjt` 폴더를 열고 AI 코딩 도구에 아래 한 줄을 보냅니다.
>
> | 언제 | 보낼 말 |
> |---|---|
> | 맨 처음 한 번 (13-pjt가 비어 있을 때) | `../12-pjt/docs/implementation-prompt.md를 끝까지 읽고, 그 안의 지시대로 13-pjt에서 품자 구현을 시작해 줘.` |
> | 그다음부터, 그리고 다른 팀원 | `docs/implementation-prompt.md를 끝까지 읽고, 내 담당의 다음 단계를 진행해 줘.` |

---

너는 새 저장소 `13-pjt`에서 여행 서비스 "품자"의 기능을 구현한다. 설계와 공통 틀은 `12-pjt`에서 끝났고 기능 코드는 아직 없다. 사용자에게 하는 말, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

### 1. 팀과 목표

| 팀원 | Git 사용자 이름 | 담당 단계 (6번 표) |
|---|---|---|
| 강현서 (팀장) | `kanghyeonseo`, `강현서` | 1, 3, 6, 7 |
| 안재윤 (팀원) | `JaeYunAn`, `안재윤` | 2, 4, 5 |

`git config user.name`으로 지금 작업하는 사람을 확인한다. 표에 없는 이름이면 묻는다.

**구현 범위: 작업하는 사람의 담당 단계만.** 8단계는 둘이 함께 한다. 사람이 "전체"라고 하면 모든 단계를 순서대로 만든다.

다음 세 가지가 되면 프로젝트가 끝난 것이다.

1. API Key 없이도 회원가입 → 여행 조건 입력 → Top 5 추천 → 일정 작성 → 코스 공개 → 후기 작성이 브라우저에서 끝까지 이어진다.
2. `docs/spec.md`에서 우선순위가 "높음"인 요구사항이 모두 작동하고, 테스트와 빌드가 통과한다.
3. 나중에 `.env`에 Key를 넣으면 지도와 데이터 수집이 작동한다. 생성형 AI는 호출 함수 하나만 채우면 작동한다.

우선순위 "중간"(F03, F23, F33)은 "높음"을 모두 끝낸 뒤 사람에게 묻고 만든다. "낮음"(F24)은 만들지 않는다. 기능 구현은 2026-12-21까지, 발표는 2026-12-23이다.

### 2. 먼저 읽을 것

`13-pjt`에 파일이 아직 없으면 3번의 0단계를 먼저 한다.

| 순서 | 파일 | 쓰임 |
|---|---|---|
| 1 | `AGENTS.md` | 작업 규칙. 브랜치, 검사, 올리기, 간트차트 규칙을 그대로 따른다 |
| 2 | `docs/spec.md` | 구현 기준. 모델, 설문 40문항, API 44개, 점수 규칙, 정하지 않은 것 |
| 3 | `docs/flowchart.md` | 기능별 흐름. 단계를 시작할 때 해당 차트만 읽는다 |
| 4 | `부울경1반_강안리조_품자.docx` | 기획서 원본. `spec.md`와 다르면 이것이 맞다. 화면 그림은 압축을 풀면 `word/media/s1.png`~`s6.png`에 있다 |

명세서 PDF는 대외비다. 커밋하거나 내용을 옮기거나 외부로 보내지 않는다. 13회차 명세서와 우리 계획의 대응은 `docs/spec.md` 12번에 있다. 기획서와 다른 점을 사람이 알려 주면, 어느 쪽을 따를지 묻는다.

#### 이미 있는 것

- 백엔드: Django 앱 4개(accounts, places, trips, community), User 모델과 첫 migration, JWT 설정. 앱마다 `urls.py`는 있지만 비어 있다.
- 프론트엔드: 14개 페이지의 주소와 "준비 중" 화면, 로그인 토큰 저장소(`stores/auth.js`), API 호출 도구(`api/client.js`).
- 2026-12-11에 테스트 5개와 빌드가 통과하는 것을 확인했다.

### 3. 시작하기

이미 준비가 끝났다면 `AGENTS.md` 1번의 진행 상황 점검만 하고, 간트차트와 Git 기록에서 다음 단계를 찾아 7번으로 간다.

#### 0단계. 새 저장소 준비 (둘 중 한 사람이 한 번만)

`origin/develop`에 `AGENTS.md`가 이미 있으면 다른 팀원이 끝낸 것이다. 건너뛰고 "내 컴퓨터 준비"로 간다.

1. **저장소를 확인한다.** `git remote -v`의 주소가 `13-pjt`여야 한다.
   - 주소가 `12-pjt`이면 옛 `.git`이 복사된 것이다. **커밋이나 push를 하지 말고** 바로 알린다.
   - `.git`이나 주소가 없으면 마음대로 만들지 말고 저장소 주소를 묻는다.
   - 저장소의 기본 브랜치가 `master`가 아니면 어떻게 할지 묻는다.
2. **파일을 가져온다.** `AGENTS.md`가 아직 없으면 `13-pjt` 폴더에서 실행한다. 옛 저장소 기록(`.git`)과 다시 만들 폴더는 빼고 모두 복사한다. 종료 코드는 1~7이 성공, 8 이상이 실패다. 13-pjt에 이미 다른 파일이 있으면 덮어쓸 수 있으니 먼저 알린다.

   ```
   powershell -Command "robocopy ..\12-pjt . /E /XD .git venv node_modules dist __pycache__ /NFL /NDL /NP"
   ```

3. **첫 커밋을 만든다.**

   ```
   git add .gitignore AGENTS.md README.md backend docs frontend tools "*간트차트.xlsx" "*품자.docx"
   git -c core.quotepath=false diff --cached --name-only
   git -c core.quotepath=false status --short
   ```

   `.env`, `db.sqlite3`, PDF가 커밋 목록에 있으면 안 된다. 문제가 없으면 커밋한다.

   ```
   git commit -m "chore: 12-pjt의 설계와 공통 틀 가져오기"
   git branch develop
   ```

4. "내 컴퓨터 준비"의 검사까지 통과하면 **사람에게 허락을 받고** 올린다.

   ```
   git push --atomic -u origin master develop
   ```

5. 다른 팀원에게 `13-pjt`를 clone하라고 전하도록 알린다.

#### 내 컴퓨터 준비 (사람마다 한 번)

1. 실행 환경을 만든다. 복사한 venv는 옛 폴더를 가리키므로 쓰지 않는다.

   ```
   cd backend
   python -m venv --clear venv
   venv/Scripts/python.exe -m pip install -r requirements.txt
   cd ../frontend
   npm ci
   cd ..
   ```

2. `backend/.env`와 `frontend/.env`를 확인한다. 없으면 `.env.example`을 복사한다. 있으면 `.env.example`에 있는 이름 중 빠진 것만 빈 값으로 추가한다. 값은 화면에 출력하지 않는다.
3. `backend` 폴더에서 `venv/Scripts/python.exe -X utf8 manage.py migrate`를 실행한다.
4. `AGENTS.md` 3번의 검사를 한다. 실패하면 기능을 만들기 전에 원인을 찾아 알린다.
5. 결과를 짧게 보고한다. 안재윤의 첫 단계라면 `docs/spec.md` 11번의 "모델을 만들기 전에 정할 것" 3가지를 임시 기준대로 해도 되는지 **한 번에** 묻고 답을 기다린다.

`12-pjt` 폴더와 저장소는 읽기만 한다. 고치거나 push하지 않는다.

### 4. API Key가 없는 동안

Key는 모두 발급받아 안재윤의 `.env`에 적었다. 그래도 Key가 없는 컴퓨터에서 아래처럼 작동하게 만든다.

| 외부 서비스 | `.env`에 넣을 이름 | Key가 없을 때 |
|---|---|---|
| TourAPI, 여행경보 | 백엔드 `PUBLIC_DATA_API_KEY` | 수집 명령은 Key 설정 안내를 출력하고 끝낸다. 여행경보는 비워 두고 "확인 필요"로 표시하며, 그 여행지를 추천에서 빼지 않는다 |
| 생성형 AI | 백엔드 `AI_API_KEY` | 추천 이유는 항목별 점수로 만든 기본 문구를 쓴다. AI 일정은 503을 돌려주고 화면에서 "다시 시도"와 "직접 작성"을 안내한다 |
| 네이버·구글 지도 | 프론트엔드 `VITE_NAVER_MAP_KEY`, `VITE_GOOGLE_MAP_KEY` | 지도 자리에 주소 목록을 방문 순서대로 보여 준다 |

- Key가 없다는 이유로 멈추거나 Key를 달라고 하지 않는다. Key는 사람이 `.env`에 직접 넣는다. 채팅에 붙여 달라고 하지 않는다.
- Key, 모델 이름, 호출 주소를 지어내지 않는다. 생성형 AI의 모델과 호출 주소는 `docs/spec.md` 11번의 16을 따른다. Key가 없으면 호출 함수가 "설정되지 않음" 오류를 내게 한다. 테스트에서는 이 함수를 가짜로 바꿔 성공과 실패를 모두 확인한다.
- 데이터는 Key가 필요 없는 Wikidata와 World Bank로 먼저 모은다. 출처를 저장하고 화면에 표시한다. 요청에 넣는 User-Agent에는 서비스 이름만 쓰고 개인 이메일은 넣지 않는다. 500개보다 적으면 모은 만큼 저장하고 보고한다.
- 화면과 fixture에 지어낸 가격, 영업시간, 경보 단계, AI 응답을 넣지 않는다. 예시 값은 테스트 코드 안에서만 쓴다.
- Key가 없어 확인하지 못한 동작은 "확인 필요"로 보고한다.

### 5. 틀리기 쉬운 규칙

1. **API**: 주소, 필드 이름, 상태 코드는 `spec.md` 10번과 똑같이 한다. 남의 여행은 403, 비공개 코스는 404다.
2. **설문**: `preferences`는 `spec.md` 4번의 표대로 검사한다. 표에 없는 키는 400이다. 오류는 `{"preferences": {"키": ["이유"]}}` 모양으로 돌려준다.
3. **점수**: 기본 조건만 쓴다. 추가 목적과 Q13~Q40은 점수에 더하지 않는다. 자료 없음, 미응답, 단순 선호를 이유로 여행지를 빼지 않는다.
4. **모르는 값**: 점수나 설명을 지어내지 않고 "확인 필요"로 표시한다.
5. **AI에 보내는 정보**: 알레르기, 종교, 아이디, 별명은 보내지 않는다.
6. **공개 범위**: 공개 코스, 게시글, 복제한 여행에는 설문 답변(예산·인원 포함)과 숙소가 들어가면 안 된다. 코스용 serializer를 여행용과 따로 만들고 보여 줄 필드를 하나씩 적는다. 일정은 공개될 수 있으므로 설문에 적은 숙소 이름과 주소를 일정 제목에 자동으로 넣지 않는다.
7. **임시 기준**: `spec.md` 11번의 숫자(예: 예산 1.5배)는 코드 곳곳에 흩지 말고 한 파일 위쪽에 상수로 모은다.

설계가 서로 어긋나거나 빠져 있으면 `spec.md` 11번을 먼저 본다. 거기 있으면 임시 기준대로 하고, 없으면 묻는다.

### 6. 만드는 순서

| 단계 | 담당 | 브랜치 | 만들 것 | 먼저 합쳐져야 할 단계 | 요구사항 | API | 차트 | 간트차트 |
|---|---|---|---|---|---|---|---|---|
| 1 | 강현서 | `feature/accounts` | 회원가입, 로그인, 프로필, 민감정보 동의, `client.js`의 토큰 자동 재발급 | 없음 | F01, F02, F04, F05 | 1~6, 8, 9 | 2-1, 2-2 | 2.2, 3.1 |
| 2 | 안재윤 | `feature/data` | places 모델 3개(관심 모델 포함), 여행지·관광지 조회 API, 수집 명령과 fixture | 없음 | F06~F10의 서버 쪽 | 10~13 | 10 | 2.3, 2.4 |
| 3 | 강현서 | `feature/places` | 관광지 목록·상세·관심 화면, 관심 API | 1, 2 | F09~F13 | 14~16 | 6 | 3.2 |
| 4 | 안재윤 | `feature/recommend` | trips 모델 4개, 여행 조건 저장, 추천 점수, 조건 입력·추천 결과 화면 | 2 (화면 확인은 1도) | F14~F18 | 17~23 | 3, 4 | 2.5, 3.4 |
| 5 | 안재윤 | `feature/schedule` | 일정 API, AI 일정, 일정 화면, 내 여행 화면, 조건 입력 화면의 "정한 일정"(Q11) 연결 | 4 | F19~F22 | 24, 26~29 | 5 | 2.6, 3.5 |
| 6 | 강현서 | `feature/map` | 지도, 일정 동선, 주소 목록 대체 화면, 관광지 화면의 "일정에 추가" 연결 | 3, 5 | F25, F26 | 없음 | 7 | 3.3 |
| 7 | 강현서 | `feature/community` | 게시글, 댓글, 좋아요, 후기, 글 수정 화면, 코스 공개·복제, 예시 데이터 fixture | 1, 5 | F27~F32, F34 | 30~42 | 8-1, 8-2 | 2.7, 2.8, 3.6 |
| 8 | 함께 | `feature/integration` | 홈 화면, 전체 시나리오 확인, 버그 수정 | 1~7 | 높음 전체 | 전체 | 1 | 4.1~4.3 |

- 1단계와 2단계는 두 사람이 동시에 시작한다.
- 먼저 합쳐져야 할 단계가 아직이면 상대의 단계를 대신 만들지 않는다. 내 담당에서 먼저 할 수 있는 것을 하고 사람에게 알린다. 로그인 화면만 없다면 테스트에서 로그인한 것으로 처리하고 화면은 나중에 확인한다.

#### 단계별 완료 기준

서버 쪽 기준은 모두 자동 테스트로 확인한다.

| 단계 | 확인할 것 |
|---|---|
| 1 | 겹치는 아이디는 400. 로그아웃한 refresh 토큰으로 재발급하면 401. 동의 없이 민감정보를 저장하면 400이고, 철회하면 DB에서 지워짐. access 토큰이 만료되면 화면이 스스로 재발급하고, 실패하면 로그인 화면으로 감 |
| 2 | 로그인 없이 목록·검색·분류·쪽 나누기가 됨. 수집한 fixture가 `loaddata`로 들어가고 겹치는 관광지가 없음. Key 없이 TourAPI 수집을 실행해도 오류로 죽지 않음 |
| 3 | 로그인하지 않고 관심을 누르면 로그인 뒤 보던 관광지로 돌아옴. 두 번 눌러도 한 번만 저장되고 두 번째는 200. 검색 결과가 없으면 안내가 나옴 |
| 4 | `spec.md` 4번 "서버가 확인할 것"의 모든 경우. `preferences` 없이도 201. Q13~Q40 답을 바꿔도 점수와 순위가 같음. 수집한 데이터로 목적 6가지를 각각 계산했을 때 1등 동점이 5곳을 넘지 않음. 자료가 없는 여행지도 후보에 남음. AI가 실패해도 추천이 저장됨. 후보가 없으면 200과 `[]` |
| 5 | 시간이 겹치면 400. AI 일정을 만들어도 고정 일정은 그대로임. 목록에 없는 관광지가 든 AI 응답은 저장하지 않음. AI Key가 없으면 503이고 직접 작성은 됨 |
| 6 | Key 없이 관광지 상세와 일정 화면에 주소 목록이 나옴 |
| 7 | 작성자가 아니면 수정·삭제가 403. 여행이 끝나기 전에는 후기를 쓸 수 없음. 공개 코스·게시글·복제 응답에 설문과 숙소가 없음. 복제본을 고쳐도 원본은 그대로임. 좋아요를 두 번 눌러도 한 번만 저장됨. 예시 데이터가 `loaddata`로 들어가고 이미 있던 회원과 글을 덮어쓰지 않음 |
| 8 | 1번 목표의 흐름이 브라우저에서 끝까지 됨. `spec.md` 9번의 "이미 정한 것" 다섯 가지 경우가 모두 올바른 화면으로 감 |

### 7. 한 단계를 진행하는 방법

1. 최신 `develop`에서 단계의 브랜치를 만든다.
2. 해당 차트와 API를 읽고, 모델 → migration → serializer → view → `urls.py` → 테스트 → 화면 순서로 만든다.
3. 화면은 "준비 중" 표시를 실제 화면으로 바꾸고 불러오는 중, 오류와 다시 시도, 결과 없음 상태를 함께 만든다.
4. `AGENTS.md` 3번의 검사를 하고, 두 서버를 켜서 브라우저로 확인한다. 브라우저를 열 수 없으면 사람이 따라 할 확인 순서를 적어 준다.
5. 기능 브랜치에 커밋하고 **멈춰서 보고한다.**
6. 사람이 허락하면 `AGENTS.md` 3번과 4번대로 합치고, 간트차트를 고쳐 올린 뒤 다음 단계로 간다.

지금 계획에는 새 패키지가 필요 없다. 필요해지면 이유와 함께 묻고 설치한다.

#### 보고에 넣을 것

- 만든 것 (요구사항 번호)
- 검사 결과 (테스트 개수, 빌드)
- 직접 확인한 것과 확인하지 못한 것
- 임시 기준으로 처리한 것
- 사람이 정하거나 할 일, 상대 팀원에게 알릴 것

---

## 2부. 기능별 재현 프롬프트

2부는 **2026-12-23에 완성된 코드를 분석해 다시 쓴 재현용 프롬프트**입니다. 개발하면서 실제로 AI 코딩 도구에 보낸 지시서가 아닙니다. 실제로 쓴 지시서는 이 문서의 [1부](#1부-개발할-때-쓴-구현-지시서)입니다.

품자의 기능 하나마다 프롬프트가 하나 있습니다. 빈 저장소에서 아래 순서대로 보내면 지금의 품자와 같은 기능을 다시 만들 수 있도록, 코드에 있는 모델 필드, API 주소, 상수, 화면 문구, 오류 메시지, 테스트 이름을 그대로 적었습니다.

### 쓰는 법

- 한 번에 기능 하나만 보냅니다. 기능 제목 아래 "프롬프트"부터 다음 기능 제목 전까지의 글을 모두 AI 코딩 도구에 보냅니다.
- 그 기능의 "끝났는지 확인"이 모두 통과하면 커밋하고 다음 기능으로 갑니다.
- 각 기능 맨 위 표의 "먼저 할 프롬프트"가 끝나 있어야 합니다. 아래 순서를 따르면 됩니다.
- 함께 보는 문서는 `docs/spec.md`(모델, 설문, API 60개, 점수 규칙)와 `docs/flowchart.md`(기능 흐름)입니다. 이 두 문서를 먼저 저장소에 넣어 둡니다.
- 검사 명령은 모든 프롬프트가 같습니다.

```
cd backend
source venv/Scripts/activate
python -X utf8 manage.py test
python -X utf8 manage.py makemigrations --check --dry-run
cd ../frontend
npm run build
node --test $(find src tests -name "*.test.js")
```

### 보내는 순서

| 순서 | 프롬프트 | 기능 |
|---|---|---|
| 기초 | [00](#00-기초-작업) | Django·Vue 틀, 로그인 토큰, 공통 디자인, 페이지 번호, 작업 규칙 |
| 기초 | [00b](#00b-베리-캐릭터-공통-그림-부품) | 픽셀 고양이 베리 `BerryCat`, 장식 `BerryGear` |
| 회원 | [F01](#f01-회원가입) | 회원가입 |
| 회원 | [F02](#f02-로그인로그아웃) | 로그인·로그아웃, 토큰 새로 고침 |
| 회원 | [F04](#f04-프로필-조회수정) | 프로필 조회·수정 |
| 회원 | [F03](#f03-회원-탈퇴) | 회원 탈퇴 |
| 회원 | [F05](#f05-민감정보-선택-입력) | 알레르기·종교 선택 입력 |
| 데이터 | [F07](#f07-해외-관광지-수집-여행지-목록-포함) | 여행지 목록, 해외 관광지 수집(공통 수집 코드 포함) |
| 데이터 | [F06](#f06-국내-관광지-수집) | TourAPI 국내 관광지 수집 |
| 데이터 | [F08](#f08-데이터-검사저장-여행지-지표-포함) | 수집 자료 검사·저장, 여행경보·물가 지표 |
| 데이터 | [F35](#f35-숙소-수집) | 숙소 수집 |
| 관광지 | [F09](#f09-여행지관광지-목록) | 여행지·관광지 목록, 인기 순서 |
| 관광지 | [F10](#f10-관광지-검색분류) | 검색·분류 |
| 관광지 | [F11](#f11-관광지-상세-보기) | 관광지 상세 |
| 관광지 | [F12](#f12-관심-등록취소) | 관심 등록·취소 |
| 관광지 | [F13](#f13-관심-목록-보기) | 관심 목록 |
| 추천 | [F14](#f14-여행-조건-입력-게임형-6단계-설문) | 게임형 여행 설문 |
| 추천 | [F15](#f15-추천-제외-처리) | 추천 제외 규칙 |
| 추천 | [F16](#f16-여행지-점수-계산) | 여행지 점수 |
| 추천 | [F17](#f17-top-5-표시선택) | 여행지 Top 5 |
| 추천 | [F18](#f18-ai-추천-이유) | AI 추천 이유 |
| 추천 | [F36](#f36-숙소-점수-계산) | 숙소 점수 |
| 추천 | [F37](#f37-숙소-top-5-표시선택) | 숙소 Top 5 |
| 추천 | [F38](#f38-여러-도시와-숙소-옮기기) | 여러 도시, 숙소 구간 |
| 일정 | [F20](#f20-일정-직접-작성수정) | 일정 직접 작성·수정 |
| 일정 | [F21](#f21-예약-일정-고정) | 예약 일정 고정 |
| 일정 | [F22](#f22-일정-확인) | 일정 확인, 경고, 여행 이름 |
| 일정 | [F25](#f25-나라별-지도-표시) | 네이버·구글 지도 |
| 일정 | [F26](#f26-일정-동선-표시) | 일정 동선 지도 |
| 일정 | [F39](#f39-이동-방법-추천) | 이동 방법 추천 |
| 일정 | [F40](#f40-장소-평점리뷰영업시간) | 구글 평점·리뷰·영업시간 |
| 일정 | [F19](#f19-ai-일정-작성) | AI 일정 작성 |
| 일정 | [F23](#f23-남은-일정-재설계) | 남은 일정 재설계 |
| 일정 | [F24](#f24-동행인-의견-조율) | 동행인 투표 |
| 커뮤니티 | [F27](#f27-게시글-작성조회) | 게시글 |
| 커뮤니티 | [F28](#f28-댓글) | 댓글 |
| 커뮤니티 | [F29](#f29-좋아요) | 좋아요 |
| 커뮤니티 | [F30](#f30-여행-후기) | 여행 후기 |
| 커뮤니티 | [F31](#f31-코스-공개-설정) | 내 여행 목록, 코스 공개 |
| 커뮤니티 | [F32](#f32-코스-복제개인화) | 코스 복제 |
| 커뮤니티 | [F41](#f41-코스-추천댓글) | 코스 추천·댓글 |
| 마무리 | [00c](#00c-홈-화면) | 홈 화면 |
| 마무리 | [F42](#f42-여행-준비물) | 여행 준비물 |
| 마무리 | [F43](#f43-여행-업적캐릭터-꾸미기) | 업적, 베리 옷장 |
| 마무리 | [F33](#f33-관리자) | 관리자 화면 |
| 마무리 | [F34](#f34-커뮤니티-예시-데이터) | 커뮤니티 예시 데이터 |

서로를 쓰는 기능이 있습니다. 위 순서로 보내되, 아래 연결은 뒤의 프롬프트에서 마저 붙입니다.

- F06과 F07: F07이 공통 수집 코드(`common.fetch_json`)를 만들고 F06이 그것을 씁니다.
- F19와 F20: 일정 모델과 API(F20)를 먼저 만들고, AI 일정(F19)은 F21·F38·F39까지 끝난 뒤에 만듭니다.
- F42와 F43: 준비물(F42)의 업적 알림 연결(`wardrobe.dialog`, `wardrobe.refresh()`)은 F43을 만든 뒤 확인합니다. F43의 "준비 끝" 업적은 F42의 준비물 기록을 읽습니다.

### 지킬 것

- `.env` 값과 API Key는 프롬프트에 적지 않았습니다. 키 이름은 00의 `backend/.env.example`, `frontend/.env.example` 설명을 봅니다. Key가 없거나 외부 API가 실패해도 서비스가 멈추지 않아야 합니다.
- 테스트는 실제 AI와 외부 API를 부르지 않습니다. 모두 가짜 응답(mock)으로 확인합니다.
- 외부 API는 하루 한도가 있습니다. ODsay 30번, TourAPI 1,000번이고, 구글은 꼭 필요할 때만 부릅니다.
- 알레르기·종교와 개인을 알 수 있는 정보는 AI에 보내지 않습니다. 설문 답변(`preferences`)과 숙소 위치는 본인 여행에서만 보여 줍니다.
- 요구사항은 번호(F01~F43, NF01~NF08)만 적었습니다. 명세서 원문은 옮기지 않았습니다.

### 이 프롬프트로 다 되지 않는 것

- 픽셀 그림(베리, 장식 37종, 풍경)의 도형 좌표 하나하나는 적지 않았습니다. 모양과 색, 크기만 적었습니다. 똑같은 그림이 필요하면 지금 저장소의 `.vue` 파일을 함께 줍니다.
- 수집한 관광지·숙소 데이터(`fixtures`) 자체는 프롬프트에 없습니다. 수집 명령을 다시 돌리거나 지금 저장소의 fixture 파일을 씁니다.
- 글꼴 파일과 배경 그림(`public/`의 png)은 파일을 그대로 가져와야 합니다.
- 다시 만든 코드가 지금 코드와 한 줄까지 같지는 않습니다. 동작과 화면 문구, 테스트가 같으면 맞게 만든 것입니다.

---

### 00 기초 작업

| 항목 | 내용 |
|---|---|
| 요구사항 | NF01 RESTful API, NF02 로그인 인증, NF03 API Key 보호, NF08 협업 환경 |
| 먼저 할 프롬프트 | 없음 (맨 처음) |
| 만드는 곳 | `backend/config/`, `backend/requirements.txt`, `backend/.env.example`, `frontend/` 전체 틀 |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

너는 여행 추천 서비스 "품자"의 빈 저장소에 백엔드(Django)와 프론트엔드(Vue)의 기본 틀을 만든다. 이 단계에서는 기능 화면을 만들지 않는다. 이후 기능 프롬프트(F01~F43)가 이 틀 위에 그대로 올라갈 수 있게, 아래 이름과 값을 정확히 지킨다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 폴더 구조

```
backend/   Django 프로젝트 config와 앱 4개(accounts, places, trips, community)
frontend/  Vue 3 + Vite 프로젝트
docs/      spec.md(구현 명세), flowchart.md(기능 흐름)
tools/     간트차트 도구
AGENTS.md  AI 코딩 도구 작업 규칙
```

##### 2. 백엔드

- Python 3.11, 가상환경은 `backend/venv`. `requirements.txt`에 정확히 아래 버전을 적는다.
  `Django==5.2.20`, `djangorestframework==3.18.3`, `djangorestframework_simplejwt==5.5.1`, `PyJWT==2.15.1`, `django-cors-headers==4.9.0`, `python-dotenv==1.2.4`, `asgiref==3.13.0`, `sqlparse==0.6.1`, `tzdata==2026.6`
- 외부 HTTP 호출은 추가 패키지 없이 표준 라이브러리 `urllib.request`로 한다.
- `django-admin startproject config .`로 만들고 앱 `accounts`, `places`, `trips`, `community`를 만든다.

###### settings.py

- `load_dotenv(BASE_DIR / '.env')`로 `.env`를 읽는다. 이미 있는 환경 변수는 덮어쓰지 않는다(기본 동작).
- `SECRET_KEY = os.environ['DJANGO_SECRET_KEY']`, `DEBUG = os.getenv('DJANGO_DEBUG', 'False') == 'True'`.
- `INSTALLED_APPS`에 `rest_framework`, `rest_framework_simplejwt.token_blacklist`, `corsheaders`와 앱 4개를 넣는다.
- `corsheaders.middleware.CorsMiddleware`를 `SessionMiddleware` 바로 뒤, `CommonMiddleware` 앞에 둔다.
- DB는 SQLite(`db.sqlite3`)이고 `OPTIONS: {'transaction_mode': 'IMMEDIATE'}`를 준다. 동시에 쓰기를 할 때 "database is locked" 대신 차례를 기다리게 하려는 설정이다.
- `AUTH_USER_MODEL = 'accounts.User'` (모델은 F01에서 만든다. 지금은 `AbstractUser`를 상속한 빈 `User`만 만들어 첫 migration을 만든다).
- `LANGUAGE_CODE = 'ko-kr'`, `TIME_ZONE = 'Asia/Seoul'`, `USE_TZ = True`.
- REST framework:
  - 인증 `JWTAuthentication`, 기본 권한 `IsAuthenticated` (모든 API는 로그인이 기본이고, 로그인 없이 쓰는 API에만 `AllowAny`를 적는다).
  - `DEFAULT_PAGINATION_CLASS = PageNumberPagination`, `PAGE_SIZE = 20`.
  - `EXCEPTION_HANDLER = 'config.exceptions.exception_handler'`.
- `SIMPLE_JWT`: Access 30분, Refresh 7일.

###### config/cors.py

- `DEFAULT_ORIGINS = ['http://localhost:5173', 'http://127.0.0.1:5173']`.
- `allowed_origins(extra)`: `.env`의 `CORS_ALLOWED_ORIGINS`(쉼표로 나눔, 끝의 `/` 제거)를 기본 주소 뒤에 중복 없이 붙인다.
- `origin_regexes(debug)`: DEBUG일 때만 `^http://(localhost|127\.0\.0\.1):\d+$`를 돌려준다(이 컴퓨터의 모든 포트). DEBUG가 아니면 빈 목록.
- settings.py에서 `CORS_ALLOWED_ORIGINS`, `CORS_ALLOWED_ORIGIN_REGEXES`에 쓴다.

###### config/exceptions.py (오류 문구를 한국어로)

DRF 기본 처리기를 감싸서 아래 셋만 바꾼다.

| 경우 | 바꾼 응답 |
|---|---|
| `Http404`이고 문구가 없거나 `No ... matches the given query.` | `404 {"detail": "찾을 수 없습니다. 이미 삭제되었거나 주소가 잘못되었을 수 있습니다."}`. 직접 쓴 한국어 문구는 그대로 둔다 |
| SimpleJWT `InvalidToken` | `401 {"detail": "로그인이 만료되었습니다. 다시 로그인해 주세요.", "code": "token_not_valid"}`. 상태 코드와 `code`, `WWW-Authenticate` 헤더는 유지한다(화면이 401을 보고 토큰을 다시 받는다) |
| `ParseError`이고 문구가 `JSON parse error`로 시작 | `400 {"detail": "보낸 내용을 읽을 수 없습니다. 형식을 확인해 주세요."}` |

###### config/urls.py

```
admin/                관리자 (site_header, site_title = '품자 관리자')
api/health/           {"message": "Django와 Vue 연결 성공!"} (한글이 깨지지 않게 ensure_ascii=False)
api/v1/accounts/      include('accounts.urls')
api/v1/               include('places.urls')
api/v1/               include('trips.urls')
api/v1/               include('community.urls')
```

앱마다 빈 `urls.py`(`urlpatterns = []`)를 만들어 둔다. 모든 API 주소는 `/api/v1/`로 시작한다.

###### .env와 .env.example

- `backend/.env.example`에 이름만 적고 값은 비운다(SECRET_KEY만 개발용 예시). 이름: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `PUBLIC_DATA_API_KEY`(공공데이터포털: TourAPI, 외교부 여행경보), `AI_API_KEY`(SSAFY GMS), `ODSAY_API_KEY`(국내 대중교통, 서버 IP 등록 필요), `NAVER_MAP_CLIENT_ID`, `NAVER_MAP_CLIENT_SECRET`(국내 자동차 길찾기와 택시 요금), `CORS_ALLOWED_ORIGINS`.
- `.env`, `db.sqlite3`, `venv/`는 `.gitignore`에 넣는다. Key 값은 화면에 출력하거나 커밋하지 않는다.
- 외부 API는 Key가 없거나 실패해도 서비스가 멈추지 않게 만든다(이후 모든 기능의 공통 규칙).

###### 테스트 (`config/tests.py`)

- 없는 여행 주소가 한국어 404 문구를 주는지, 직접 쓴 한국어 404 문구는 그대로인지.
- 잘못된 토큰이 401과 한국어 문구, `code: token_not_valid`를 주는지.
- 깨진 JSON이 한국어 400을 주는지.
- CORS: 기본 주소 + 추가 주소, DEBUG일 때만 다른 로컬 포트 허용, 5173은 항상 허용.
- API 목록 일치 테스트: `docs/spec.md`의 "## 10. API" 절에서 `#### 번호. 이름` 다음 줄의 `` `METHOD /api/v1/...` ``를 모두 읽고(`{id}`는 `{}`로 바꿈), 서버의 URL 패턴과 뷰 클래스의 메서드를 모아 둘이 같은지 비교한다. 마지막에는 60개여야 한다. 기능을 만들 때마다 spec.md에 API를 함께 적어야 이 테스트가 통과한다.

##### 3. 프론트엔드

- `npm create vue@latest`로 Vue 3 + Vite + Vue Router + Pinia + ESLint + Prettier + oxlint 프로젝트를 만든다. `package.json`의 이름은 `frontend`, `"type": "module"`, Node `^22.18.0 || >=24.12.0`.
- 의존성: `vue ^3.5`, `vue-router ^5`, `pinia ^4`, `axios ^1`. 개발 의존성: `vite ^8`, `@vitejs/plugin-vue`, `vite-plugin-vue-devtools`, eslint/oxlint/prettier.
- 스크립트: `dev`(vite), `share`(`vite --host --strictPort --mode share`), `build`, `preview`, `lint`, `format`.
- 단위 테스트는 따로 도구를 설치하지 않고 Node 내장 `node:test`와 `node:assert/strict`로 `*.test.js`를 만든다. 실행: `node --test $(find src tests -name "*.test.js")`.

###### vite.config.js

- `@` 별칭을 `./src`로.
- `share` 모드면 devtools를 끄고, `/api`를 `VITE_API_BASE_URL`(없으면 `http://127.0.0.1:8000`)로 넘기는 proxy를 두고, `import.meta.env.VITE_API_BASE_URL`을 `""`로 정의한다(같은 네트워크의 다른 컴퓨터에서 열 때).

###### frontend/.env.example

`VITE_API_BASE_URL=http://127.0.0.1:8000` (끝에 `/api/v1`을 붙이지 않는다), `VITE_NAVER_MAP_KEY`, `VITE_GOOGLE_MAP_KEY`, `VITE_GOOGLE_MAP_ID`(비우면 개발용 ID).

###### src/stores/auth.js (Pinia, setup 문법)

- `accessToken`, `refreshToken`을 `localStorage`의 같은 이름에서 읽는다. `isLoggedIn = accessToken !== ''`.
- `setTokens({ access, refresh })`: access는 항상 저장, refresh는 있을 때만 저장(재발급 응답에는 access만 온다).
- `clearTokens()`: 두 토큰과 `localStorage`의 `tripDraft`(F14의 임시 저장 설문)를 지운다.

###### src/api/client.js (모든 API 호출에 쓴다)

- `axios.create({ baseURL: `${import.meta.env.VITE_API_BASE_URL}/api/v1` })`.
- 요청: 로그인했고 `config.skipSession`이 아니며 주소가 `/accounts/signup/`, `/accounts/login/`, `/accounts/token/refresh/`가 아니면 `Authorization: Bearer <access>`를 붙이고, 그때의 refresh를 `config.sessionRefresh`에 적어 둔다.
- 응답 401 처리:
  - 401이 아니거나, `sessionRefresh`가 없거나, 이미 한 번 다시 보낸 요청(`retried`)이면 그대로 오류를 던진다.
  - 지금 저장된 refresh가 요청 때와 다르면(그사이 로그아웃·재로그인) 그대로 던진다.
  - 여러 요청이 동시에 401을 받으면 재발급은 한 번만 한다(진행 중인 `{refresh, promise}`를 함께 기다린다).
  - `/accounts/token/refresh/`로 새 access를 받아 `setTokens` 하고 원래 요청을 한 번 다시 보낸다.
  - 재발급이 실패하면 토큰을 지우고, 지금 페이지(`returnTo(router)`)가 로그인 화면이 아니면 `{ name: 'login', query: { redirect: 지금 주소 } }`로 `replace`한다.
- `src/api/returnTo.js`: 라우터가 아직 시작 위치(`START_LOCATION`)면 주소창의 주소를 `router.resolve`해서 돌려주고, 아니면 현재 경로를 돌려준다. 새로고침 직후 만료된 경우에도 원래 페이지로 돌아오게 하려는 것. 테스트를 쓴다.

###### src/router

- `index.js`: `createWebHistory`. 라우트는 `routes/` 폴더의 기능별 파일(`accounts.js`, `places.js`, `trips.js`, `courses.js`, `community.js`)에서 모아 넣고, `/`는 `HomeView`, 마지막에 `/:pathMatch(.*)*` → `NotFoundView`("페이지를 찾을 수 없습니다" + "홈으로 돌아가기" 링크).
- 모든 페이지는 `() => import(...)`로 나눠 불러온다.
- `beforeEach`: `meta.requiresAuth`인데 로그인하지 않았으면 `{ name: 'login', query: { redirect: to.fullPath } }`.
- 아직 만들지 않은 페이지는 `components/PagePlaceholder.vue`(제목 + "준비 중인 화면입니다.")로 연결해 두고, 기능을 만들면 실제 화면으로 바꾼다.

이 단계에서 만들어 둘 라우트 이름과 주소(화면은 해당 기능 프롬프트에서 만든다):

| 이름 | 주소 | 로그인 |
|---|---|---|
| signup / login / profile | `/signup`, `/login`, `/profile` | profile만 |
| places / place-detail / likes | `/places`, `/places/:id`, `/likes` | likes만 |
| trips / trip-new / trip-recommend / trip-lodging / trip-schedule / trip-votes / vote-board | `/trips`, `/trips/new`, `/trips/:id/recommend`, `/trips/:id/lodging`, `/trips/:id/schedule`, `/trips/:id/votes`, `/votes/:token` | 모두 |
| community / post-new / post-edit / post-detail | `/community`, `/community/new`, `/community/:id/edit`, `/community/:id` | new, edit |
| courses / course-detail | `/community/courses`, `/community/courses/:id` | 아니오 |

`/community/courses`는 `/community/:id`보다 앞에 둔다. 예전 주소 `/courses`, `/courses/:id`는 query와 hash를 유지한 채 새 주소로 redirect한다.

###### src/App.vue (공통 머리말과 꼬리말)

- 머리말: 왼쪽 `품자 <span>PUMJA</span>`(홈 링크), 메뉴 "관광지", "커뮤니티". 로그인하면 "내 여행", "관심 관광지", "프로필", 아니면 "로그인", "회원가입".
- 메뉴는 상세·작성 화면에서도 소속 메뉴를 표시한다: 경로가 `/places/`, `/community/`, `/trips/`로 시작하면 `aria-current="location"`, 정확히 같으면 `"page"`.
- 머리말은 화면 위에 붙어 있게(`position: sticky`) 한다.
- `<main class="page">`에 홈이면 `wide`, 내 여행이면 `trip-list` 클래스를 더한다.
- 꼬리말 문구(Google Maps Platform 약관 고지): "품자의 해외 지도, 장소 정보, 숙소 사진은 Google 지도 기능을 씁니다. 이 기능에는 [Google 지도 추가 약관](https://maps.google.com/help/terms_maps/)과 [Google 개인정보처리방침](https://policies.google.com/privacy)이 적용됩니다." 링크는 새 탭(`noopener noreferrer`).
- 맨 아래에 F43의 `RewardNotice` 자리를 남긴다.

###### src/theme.css (공통 디자인)

- 색 변수: `--paper #fbf8eb`(바탕), `--pine #285c48`(주 색), `--ink #293d35`(글자), `--sage #e2f2df`, `--edge #d8e5ce`(테두리), `--gold #ffcd65`(강조), `--surface #fffef8`(카드), `--card-shadow: 0 3px 0 #54744112, 0 9px 22px #4564370a`, `--control-radius: 12px`, `--gutter: max(6vw, calc((100vw - 1380px) / 2))`.
- 글꼴: NanumSquare Neo(400/700/800, woff2를 `src/assets/fonts`에 두고 `font-display: swap`), 픽셀 제목용 Galmuri11. 두 글꼴의 OFL 라이선스 문서를 `public/fonts/`에 둔다.
- `body`: 바탕색 + 위쪽 연두색 타원 그라데이션, 줄 간격 1.6, `accent-color: var(--pine)`.
- 키보드 초점: `#app :focus-visible { outline: 3px solid #a36413; outline-offset: 3px }`.
- 화면 묶음 클래스(`.board`, `.places-screen`, `.trip-page`, `.account-form`)에 같은 색 변수를 주고, 카드는 흰 바탕 + `--card-shadow`, 마우스를 올리면 살짝 떠오르게 한다. `prefers-reduced-motion`이면 움직임을 끈다.
- 화면 위 머리띠(`header.travel-log`, `header.journal`, `header.atlas`)는 화면마다 다른 픽셀 풍경 그림과 작은 영문 라벨(예: `PLACE EXPLORER`, `TRAVEL JOURNAL`, `MY TRAVEL LOG`)을 둔다.
- 구글 출처 표시용 `.google-maps`, `.google-attribution` 클래스(구글 글자는 번역되지 않게 `translate="no"`).

###### 공통 페이지 번호 (`components/PageNavigation.vue`)

- `pageNumbers.js`: `pageSize = 20`(DRF와 같음). `pageNumbers(page, total, size = 5)`는 현재 페이지를 가운데에 둔 숫자 `size`개를 만들고, size가 5면 앞뒤에 1과 마지막 페이지, 사이가 벌어지면 `'…'`를 넣는다(사이가 한 칸이면 그 숫자를 넣는다). size가 3이면 숫자만.
  - 예: `(1, 32) → [1,2,3,4,5,'…',32]`, `(8, 32) → [1,'…',6,7,8,9,10,'…',32]`, `(32, 32) → [1,'…',28,29,30,31,32]`, `(5, 9, 3) → [4,5,6]`.
- 컴포넌트: props `page`, `count`, `disabled`, emit `page`. 전체 쪽수가 1 이하면 그리지 않는다. 버튼 « ‹ 숫자 › », 현재 페이지는 `aria-current="page"`이고 누를 수 없다. 넓은 화면은 5개, 좁은 화면은 3개 묶음을 보여 준다. aria-label은 "첫 페이지", "이전 페이지", "N페이지", "다음 페이지", "마지막 페이지".
- `usePageChange(change)`: 페이지를 바꾼 뒤 목록이 다시 그려지면 `ref="resultsStart"` 요소로 초점과 화면을 옮긴다.
- `tests/pageNumbers.test.js`에 위 예시를 테스트로 쓴다.

##### 4. 작업 규칙 문서

- `AGENTS.md`를 만들어 AI 도구가 따를 규칙을 적는다: 쉬운 한국어, 확인 못 한 것은 "확인 필요", `develop`에서 `feature/기능이름` 브랜치, `docs/spec.md`·`docs/flowchart.md`를 먼저 읽고 그대로 따르기, 기능마다 테스트, 끝낼 때 검사(백엔드 테스트, `makemigrations --check --dry-run`, `npm run build`), `.env`와 Key를 출력·커밋하지 않기, 명세서 PDF는 커밋하지 않기, `git push --force`·`git reset --hard` 금지, `git add .` 대신 고친 파일만 추가, `develop`과 `master`를 같은 커밋으로 올리기(`git push --atomic origin develop develop:master`).

##### 5. 끝났는지 확인

- `python manage.py check`, `python manage.py test`가 통과한다.
- `/api/health/`가 한국어 메시지를 준다.
- `npm run build`가 통과하고 `npm run dev`로 열면 머리말, 꼬리말, "준비 중" 화면이 보인다.
- 로그인이 필요한 주소를 열면 `/login?redirect=...`로 간다.

---

### 00b 베리 캐릭터 (공통 그림 부품)

| 항목 | 내용 |
|---|---|
| 요구사항 | 화면 디자인 공통 (F14, F43, 홈, 회원 화면에서 씀) |
| 먼저 할 프롬프트 | 00 기초 작업 |
| 만드는 곳 | `frontend/src/components/home/BerryCat.vue`, `BerryGear.vue` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

품자의 안내 캐릭터 "베리"를 SVG 픽셀 그림 컴포넌트로 만든다. 베리는 배낭을 멘 회색 고양이다. 홈, 회원가입·로그인·프로필 머리띠, 여행 설문(F14), 여행 준비물(F42), 업적과 꾸미기(F43)에서 같은 컴포넌트를 쓴다. 답변과 주석은 쉬운 한국어로 쓴다.

##### 1. BerryCat.vue

- `<svg viewBox="44 12 64 70" shape-rendering="crispEdges" aria-hidden="true">`. 모든 도형은 정수 좌표의 `path`(직선만)로 그려 픽셀 그림처럼 보이게 한다. 장식용 그림이므로 `aria-hidden`.
- 색: 몸 `#64758b`, 외곽선 `#26354a`(stroke-width 2), 배·발 밝은 부분 `#96a6b7`, 귀 안 분홍, 눈은 초록(`#b1c98b`) 바탕에 짙은 남색 눈동자와 흰 하이라이트, 혀 `#f59b9a`.
- 부위를 `<g>`로 나눠 클래스로 움직인다: `.figure`(전체), `.tail`(꼬리), `.feet`(발), `.berry`(머리), `.right-paw`, `.rest`, `.groom`(앞발 들기: `.arm`, `.paw`), `.tongue`.
- 같은 화면에 베리가 여러 번 나와도 SVG `id`가 겹치지 않게 `useId()`로 눈 모양(`<g>`)과 깅엄 무늬(`<pattern>`, 연노랑·노랑 체크) id를 만든다.
- props: `preview`(Object, 꾸미기 미리 보기), `curious`, `walking`, `sleepy`, `still`(모두 Boolean).
- 입은 옷: `gear = preview ?? useWardrobe().outfit`. 슬롯은 `머리`, `얼굴`, `목`, `옷`, `가방`. 아무것도 없으면 기본 주황 배낭(`#c36c37`, 덮개 `#eea64b`, 버클 `#ffd881`)과 주황 어깨끈을 그린다. `가방 === 'bag'`이면 초록 배낭과 초록 끈, `'case'`면 보라 캐리어, `'satchel'`이면 갈색 크로스백 끈, 그 밖의 가방은 `BerryGear`가 그린다. `목`은 `'flag'`(빨간 스카프), `'star'`(별 목걸이) 등. (옷장 store는 F43에서 만든다. 그 전에는 `outfit = {}`인 빈 store를 둔다.)
- 움직임은 `@media (prefers-reduced-motion: no-preference)` 안에서만 준다. 움직임을 줄이는 설정이면 그대로 서 있다.
  - 기본: 그루밍 반복. 고개 끄덕임(nod), 꼬리 흔들기(sway 3s), 앞발 들어 핥기(lick, `steps(1)`), 얼굴 닦기(wipe), 손 뻗기(reach)를 같은 주기(`--cycle`)로 이어 붙인다.
  - `curious`: 머리를 한 번 갸웃(2.6s)하고 그루밍을 멈춘다.
  - `walking`: 몸이 통통 뛰고(hop 0.36s), 발을 번갈아 딛고(walk 0.72s), 꼬리를 흔든다(swing 0.72s). 그루밍은 멈춘다.
  - `sleepy`: 천천히 졸기(doze 2.5s).
  - `still`: 모든 움직임을 끈다.

##### 2. BerryGear.vue

- props `item`(String, 필수). `<g :data-item="item">` 안에 아이템별 픽셀 도형을 그린다. 좌표는 베리의 머리·목·몸통 위치(위 viewBox 기준)에 맞춘다.
- 이 단계에서는 F43 보상 아이템 자리만 만들어 둔다. 예: 머리 `beanie`(보라 털모자), `sunhat`(밀짚모자), `flower`(꽃 핀), `beret`(빨간 베레모), `santa-hat`, `reindeer-antlers`. 나머지 아이템은 F43에서 더한다.

##### 3. 확인

- 한 화면에 베리를 두 번 넣어도 눈이 제대로 보인다(id 충돌 없음).
- 운영체제의 "애니메이션 줄이기"를 켜면 움직이지 않는다.
- `walking`, `curious`, `still`을 바꿔 가며 움직임이 바뀐다.

---

### F01 회원가입

| 항목 | 내용 |
|---|---|
| 요구사항 | F01 회원가입 (우선순위 높음) |
| 먼저 할 프롬프트 | 00 기초 작업, 00b 베리 캐릭터 |
| API | 1. 회원가입 `POST /api/v1/accounts/signup/` (로그인 불필요) |
| 화면 | `/signup` (`views/accounts/SignupView.vue`) |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

아이디, 별명, 비밀번호로 가입하는 기능을 만든다. 아이디가 겹치거나 비밀번호가 규칙에 맞지 않으면 이유를 한국어로 알려 준다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다. 작업은 `feature/accounts-signup` 브랜치에서 한다.

##### 1. 모델 (`accounts/models.py`)

`User(AbstractUser)`에 아래 필드를 더한다. 아이디와 비밀번호는 Django 기본 기능을 그대로 쓴다.

| 필드 | 타입 | 설명 |
|---|---|---|
| `nickname` | `CharField('별명', max_length=30)` | 필수 |
| `has_license` | `BooleanField('운전면허', default=False)` | F04에서 수정 |
| `smokes` | `BooleanField('흡연', default=False)` | F04에서 수정 |
| `drinks` | `BooleanField('음주', default=False)` | F04에서 수정 |

migration을 만든다(`0001_initial`).

##### 2. API 1. 회원가입

- `SignupView(CreateAPIView)`, `authentication_classes = []`, `permission_classes = [AllowAny]`.
- 요청: `{"username", "password", "password_confirm", "nickname"}`. 응답 `201 {"id", "username", "nickname"}`(비밀번호는 `write_only`).
- `SignupSerializer(ModelSerializer)`:
  - `password`, `password_confirm`은 `write_only`, `trim_whitespace=False`(앞뒤 공백도 비밀번호의 일부).
  - `username` 필드의 기본 중복 검사 대신 `User._meta.get_field('username').validators`만 쓴다. `validate_username`에서 `User.normalize_username`으로 정리하고, 이미 있으면 `"이미 사용 중인 아이디입니다."`.
  - `validate`: 두 비밀번호가 다르면 `{"password_confirm": ["비밀번호가 서로 다릅니다."]}`. 같으면 `password_validation.validate_password(password, User(username, nickname))`로 Django 기본 규칙 4개(아이디와 비슷함, 8자 미만, 흔한 비밀번호, 숫자만)를 검사하고 실패하면 `{"password": [메시지들]}`.
  - `create`: `password_confirm`을 빼고 `User.objects.create_user(**data)`.
- 동시에 같은 아이디로 가입해 `IntegrityError`가 나면 `transaction.atomic()` 안에서 잡아 같은 `username` 오류(400)로 바꾼다.
- 관리자 화면(`accounts/admin.py`): `UserAdmin`을 상속해 목록에 `username`, `nickname`, `is_staff`, `date_joined`, 검색에 `nickname`을 더하고, 수정 화면에 "품자 프로필" 묶음(`nickname`, `has_license`, `smokes`, `drinks`), 추가 화면에 `nickname`을 둔다.

##### 3. 화면 `/signup`

- 공통 머리띠 `AccountHeader.vue`를 만든다: props `title`, `caption`. 왼쪽에 작은 영문 라벨(`caption`)과 `h1` 제목, 오른쪽에 우표처럼 살짝 기운(6도) 노란 상자 안의 `<BerryCat curious />`. 아래에 점선 구분선.
  - 회원가입: `title="회원가입"`, `caption="NEW TRAVELER"`.
- 공통 도우미 `accountForm.js`:
  - `accountError(error, fallback)`: 응답의 `detail`이 문자열이면 그것을, 아니면 응답 객체의 모든 값(배열은 펼침) 중 문자열을 공백으로 이어서, 없으면 `fallback`을 돌려준다.
  - `afterLogin(redirect)`: `redirect`가 `/`로 시작하고 `//`나 `/\`로 시작하지 않는 문자열이면 그대로, 아니면 `{ name: 'home' }` (다른 사이트로 보내는 주소를 막는다).
- 폼: `<fieldset>` "계정 정보" 안에
  - 아이디 (`autocomplete="username"`, `maxlength=150`, 필수)
  - 별명 (`autocomplete="nickname"`, `maxlength=30`, 필수)
  - 비밀번호 (`type=password`, `autocomplete="new-password"`, placeholder "8자 이상", `minlength=8`, 필수)
  - 비밀번호 확인 (필수)
  - 안내 문구: "비밀번호는 8자 이상이어야 하며, 숫자로만 이루어지거나 아이디와 비슷한 비밀번호는 사용할 수 없습니다."
- 버튼 "가입하기"(보내는 중에는 "처리 중…", 입력 칸 잠금). 오류는 `role="alert"` 문단에 `accountError(error, '연결을 확인하고 다시 시도해 주세요.')`.
- 가입에 성공하면 `/login?redirect=원래값&signup=done&username=아이디`로 `replace`한다.
- 아래 링크 "이미 계정이 있나요? 로그인"은 `redirect`를 그대로 넘긴다.
- (F05에서 이 화면에 "민감정보 (선택)" 칸을 더한다.)
- 스타일은 `accountForm.css`를 함께 쓴다: 가운데 좁은 흰 카드(`.account-form`), 위쪽에 진한 초록 띠, 입력 칸은 둥근 모서리(12px).

##### 4. 테스트 (`accounts/tests.py`)

- `User`에 `nickname` 등 필드가 있다.
- 가입이 201이고 비밀번호가 응답에 없으며, 같은 아이디로 다시 가입하면 400과 "이미 사용 중인 아이디입니다."
- 두 비밀번호가 다르면 `password_confirm` 오류, 숫자만이거나 짧으면 `password` 오류.
- 로그인 없이 부를 수 있다(인증 헤더를 보내도 무시).
- 관리자 화면에서 별명으로 검색된다.

##### 5. 끝났는지 확인

- `docs/spec.md` 10번에 API 1을 적어 `config` API 목록 테스트가 통과한다.
- 브라우저에서 가입 → 로그인 화면으로 이동하며 아이디가 채워진다.

---

### F02 로그인·로그아웃

| 항목 | 내용 |
|---|---|
| 요구사항 | F02 로그인·로그아웃 (우선순위 높음), NF02 로그인 인증 |
| 먼저 할 프롬프트 | 00 기초 작업, F01 회원가입 |
| API | 2. 로그인 `POST /api/v1/accounts/login/`, 3. 토큰 재발급 `POST /api/v1/accounts/token/refresh/`, 4. 로그아웃 `POST /api/v1/accounts/logout/` |
| 화면 | `/login` (`views/accounts/LoginView.vue`), 로그아웃 버튼은 프로필(F04) |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

JWT로 로그인 상태를 유지하고, Access가 만료되면 Refresh로 다시 받고, 로그아웃하면 Refresh를 쓸 수 없게 만든다. 토큰 저장소(`stores/auth.js`)와 자동 재발급(`api/client.js`)은 00 기초 작업에서 만들었으니 그대로 쓴다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 설정

- `INSTALLED_APPS`에 `rest_framework_simplejwt.token_blacklist`가 있어야 로그아웃(블랙리스트)이 된다. `migrate`로 블랙리스트 테이블을 만든다.
- `SIMPLE_JWT`: Access 30분, Refresh 7일. 응답 모양은 SimpleJWT 기본 그대로.

##### 2. API

**2. 로그인** `LoginView(TokenObtainPairView)`, `AllowAny`

- `LoginSerializer(TokenObtainPairSerializer)`: `default_error_messages = {'no_active_account': '아이디 또는 비밀번호가 맞지 않습니다.'}`. 비밀번호 칸은 `trim_whitespace = False`(가입 때와 같게).
- 요청 `{"username", "password"}` → `200 {"access", "refresh"}`, 틀리면 `401 {"detail": "아이디 또는 비밀번호가 맞지 않습니다."}`.

**3. 토큰 재발급** `RefreshView(TokenRefreshView)`, `AllowAny`

- 요청 `{"refresh"}` → `200 {"access"}`.
- 만료·차단·잘못된 토큰, 탈퇴한 회원(`User.DoesNotExist`), 빈 값 등 어떤 실패든 `401 {"detail": "다시 로그인해 주세요."}` 하나로 돌려준다.

**4. 로그아웃** `LogoutView(APIView)`, 로그인 필요

- 요청 `{"refresh"}`(필수, 없으면 400).
- 이미 만료되거나 차단된 토큰이면 그냥 `204`(이미 쓸 수 없으므로).
- 토큰 안의 회원 번호가 지금 로그인한 회원과 다르면 `400 {"refresh": ["내 로그인 토큰을 입력해 주세요."]}`. 남의 토큰을 막을 수 없게 한다.
- 같으면 `refresh.blacklist()` 후 `204`.

##### 3. 화면 `/login`

- `AccountHeader`에 `title="로그인"`, `caption="WELCOME BACK"`.
- 주소에 `signup=done`이 있으면 위에 `role="status"`로 "가입을 마쳤습니다. 로그인해 주세요."를 보이고, `username` query가 문자열이면 아이디 칸을 채운다.
- 아이디(`autocomplete="username"`, 필수), 비밀번호(`type=password`, `autocomplete="current-password"`, 필수), 버튼 "로그인"(보내는 중 "로그인 중…").
- 성공하면 `auth.setTokens(data)` 후 `router.replace(afterLogin(route.query.redirect))` — 원래 보던 페이지로, 없거나 바깥 주소면 홈으로.
- 실패하면 `role="alert"`로 `accountError(error, '로그인에 실패했습니다. 다시 시도해 주세요.')`.
- 아래 링크 "처음이신가요? 회원가입"은 `redirect`를 넘긴다.

##### 4. 로그아웃 (프로필 화면의 버튼, F04에서 화면을 만든다)

- `client.post('/accounts/logout/', { refresh: auth.refreshToken })` 성공 후 `auth.clearTokens()`(임시 저장 설문 `tripDraft`도 지움)하고 홈으로 `replace`.
- 실패하면 "로그아웃하지 못했습니다. 다시 시도해 주세요."

##### 5. 화면 공통 동작 (00에서 만든 것 확인)

- 머리말 메뉴는 로그인하면 "내 여행 / 관심 관광지 / 프로필", 아니면 "로그인 / 회원가입".
- 로그인이 필요한 페이지는 `/login?redirect=원래주소`로 보낸다.
- API가 401을 주면 한 번만 재발급하고 원래 요청을 다시 보낸다. 재발급도 실패하면 토큰을 지우고 로그인 화면으로 보낸다(`redirect`에 보던 주소).

##### 6. 테스트

- 로그인 없이 보호된 API를 부르면 401, Access 토큰을 보내면 통과.
- 틀린 비밀번호는 401과 한국어 문구.
- 재발급 → 새 access, 로그아웃 → 같은 refresh로 재발급하면 401.
- 다른 회원의 refresh로 로그아웃하면 400이고 그 토큰은 계속 쓸 수 있다.
- 블랙리스트에 넣은 refresh는 다시 쓸 수 없다.
- `/api/health/`는 로그인 없이 열린다.
- 프론트: `returnTo` 테스트(시작 위치면 주소창 주소, 아니면 현재 경로).

##### 7. 끝났는지 확인

- 가입 → 로그인 → 새로고침해도 로그인 유지 → 30분 뒤에도 화면이 저절로 이어짐 → 로그아웃 후 보호된 페이지는 로그인 화면으로 간다.

---

### F04 프로필 조회·수정

| 항목 | 내용 |
|---|---|
| 요구사항 | F04 프로필 조회·수정 (우선순위 높음) |
| 먼저 할 프롬프트 | F01, F02 |
| API | 5. 내 정보 조회 `GET /api/v1/accounts/me/`, 6. 내 정보 수정 `PATCH /api/v1/accounts/me/` |
| 화면 | `/profile` (`views/accounts/ProfileView.vue`, 로그인 필요) |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

별명과 여행 성향(운전면허, 흡연, 음주)을 보고 고치는 프로필 화면을 만든다. 이 성향은 여행 추천에 쓰인다(면허가 없으면 렌터카 교통 점수를 낮춘다 — F16). 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. API

`ProfileView(APIView)`, 로그인 필요, 주소 `me/` (`accounts/urls.py`).

- `ProfileSerializer(ModelSerializer)`: 필드 `id`, `nickname`, `has_license`, `smokes`, `drinks`, `sensitive_agreed`.
  - `sensitive_agreed`는 `SerializerMethodField`: 그 회원의 `SensitiveInfo`가 있으면 `true`(F05에서 모델을 만든다. 그 전에는 `false`).
  - `update`: 보낸 필드만 바꾸고 `save(update_fields=보낸 필드들)`. 다른 필드는 건드리지 않는다.
- `GET` → `200 {"id", "nickname", "has_license", "smokes", "drinks", "sensitive_agreed"}`.
- `PATCH`(partial) → 200 수정된 프로필. `nickname`이 비었거나 30자를 넘으면 400.
- 아이디(`username`)와 비밀번호는 이 API로 바꾸지 않는다.

##### 2. 화면 `/profile`

- `AccountHeader`에 `title="프로필"`, `caption="TRAVELER PROFILE"`. 바깥 클래스는 `account-form profile`(조금 더 넓은 카드).
- 들어오면 `GET /accounts/me/`. 불러오는 중이면 "프로필을 불러오는 중…", 실패하면 "프로필을 불러오지 못했습니다."와 "다시 시도" 버튼.
- 맨 위에 F43의 `<TravelBadges :key="profile.id" />`(여행 업적) 자리를 둔다. 업적 기능 전에는 비워 둔다.
- "기본 정보" 칸(`<section><h2>`):
  - 별명(`maxlength=30`, 필수)
  - 체크박스 "운전면허가 있어요", "흡연해요", "음주해요"
  - 버튼 "프로필 저장" → `PATCH`로 네 값만 보내고, 성공하면 `role="status"` "프로필을 저장했습니다.", 실패하면 "프로필을 저장하지 못했습니다. 다시 시도해 주세요."
- "민감정보 (선택)" 칸은 F05에서 만든다.
- 아래쪽 `.session` 칸: "로그아웃" 버튼(F02), "회원 탈퇴"(F03).
- 모든 동작은 하나의 `run(action, fallback)` 도우미로 처리한다: 시작할 때 `busy = true`, 알림과 오류를 비우고, 실패하면 `accountError(error, fallback)`를 `role="alert"`로, 끝나면 `busy = false`. 처리 중에는 버튼을 막고 "처리 중…"을 보인다.
- 넓은 화면에서는 "기본 정보"와 "민감정보"를 두 칸으로 나란히 둔다.

##### 3. 테스트

- 로그인 없이 401.
- `GET`이 6개 필드를 준다.
- `PATCH {"smokes": true}`가 흡연만 바꾸고 별명과 다른 값은 그대로 둔다.
- 빈 별명은 400.

---

### F03 회원 탈퇴

| 항목 | 내용 |
|---|---|
| 요구사항 | F03 회원 탈퇴 (우선순위 중간) |
| 먼저 할 프롬프트 | F01, F02, F04(프로필 화면) |
| API | 7. 회원 탈퇴 `DELETE /api/v1/accounts/me/` |
| 화면 | `/profile` 아래쪽 "회원 탈퇴" |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

현재 비밀번호로 본인을 확인한 뒤 계정과 그 회원의 모든 정보를 지운다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. API 7. 회원 탈퇴

- `ProfileView`(F04에서 만드는 `/accounts/me/`)에 `delete`를 더한다. 로그인 필요.
- 요청 본문 `{"password": "..."}`. 본문이 dict가 아니거나, `password`가 문자열이 아니거나, 비어 있거나, `request.user.check_password`가 틀리면 `400 {"password": ["현재 비밀번호를 확인해 주세요."]}`.
- 맞으면 `request.user.delete()` 후 `204`. 본문에 다른 회원 `id`를 넣어도 언제나 로그인한 본인만 지운다.
- 회원을 지우면 `on_delete=CASCADE`로 민감정보, 여행(일정·추천·숙소 구간·동행인 의견), 관심 관광지, 게시글, 댓글, 좋아요, 코스 추천·댓글이 함께 지워져야 한다. 이후 기능을 만들 때 회원을 가리키는 외래키는 모두 `settings.AUTH_USER_MODEL`, `CASCADE`로 만든다.
- 지운 뒤에는 그 회원의 Refresh로 재발급해도 401이 나온다(F02의 RefreshView가 `User.DoesNotExist`를 401로 바꾼다).

##### 2. 화면 (프로필 아래쪽)

- 로그아웃 버튼 옆에 `<details><summary>회원 탈퇴</summary>`를 둔다(평소에는 접혀 있어 실수로 누르지 않게).
- 안내: "회원 정보, 저장한 여행, 관심 관광지, 게시글과 댓글이 삭제됩니다. 삭제 후 복구할 수 없습니다."
- "현재 비밀번호" 칸(`type=password`, `autocomplete="current-password"`, 필수)과 버튼 "계정 삭제 및 탈퇴"(비밀번호가 비었거나 처리 중이면 누를 수 없음).
- 누르면 `window.confirm('계정과 여행, 게시글, 댓글을 삭제하고 탈퇴할까요? 복구할 수 없습니다.')`로 한 번 더 묻는다.
- `client.delete('/accounts/me/', { data: { password } })` 성공 후 `auth.clearTokens()`, 홈으로 `replace`. 성공이든 실패든 끝나면 비밀번호 칸을 비운다.
- 실패하면 `role="alert"`로 서버 문구, 없으면 "탈퇴 요청을 처리하지 못했습니다. 다시 시도해 주세요."

##### 3. 테스트

- 로그인 없이 401.
- 비밀번호 없음, 틀림, 숫자(문자열 아님)는 모두 400이고 회원이 남아 있다.
- 맞는 비밀번호 + 다른 회원 `id`를 보내도 본인만 지워지고 다른 회원은 남는다.
- 민감정보도 함께 지워진다.
- 탈퇴 뒤 같은 Access로 `/accounts/me/`는 401, 남은 Refresh로 재발급도 401.

---

### F05 민감정보 선택 입력

| 항목 | 내용 |
|---|---|
| 요구사항 | F05 민감정보 선택 입력 (우선순위 높음), NF04 개인정보 보호 |
| 먼저 할 프롬프트 | F01, F02, F04 |
| API | 8. 민감정보 저장 `PUT /api/v1/accounts/me/sensitive/`, 9. 민감정보 동의 철회 `DELETE /api/v1/accounts/me/sensitive/` |
| 화면 | `/signup`의 "민감정보 (선택)", `/profile`의 "민감정보 (선택)" |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

알레르기와 종교는 회원이 따로 동의한 경우에만 저장하고, 동의를 철회하면 바로 지운다. 동의하지 않아도 모든 서비스를 쓸 수 있다. 이 정보는 AI에 보내지 않고, 공개 코스·게시글·관리자 화면에도 나오지 않는다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 (`accounts/models.py`)

```python
class SensitiveInfo(models.Model):
    user = OneToOneField(AUTH_USER_MODEL, on_delete=CASCADE, related_name='sensitive_info')
    allergies = CharField('알레르기', max_length=200, blank=True)
    religion = CharField('종교', max_length=50, blank=True)
    agreed_at = DateTimeField('동의 시각')
```

migration `0002_sensitiveinfo`. 관리자 화면에는 등록하지 않는다(관리자도 볼 수 없게).

##### 2. API

**8. 민감정보 저장** `PUT /accounts/me/sensitive/`

- `SensitiveInfoSerializer`: 필드 `agree`(write_only Boolean, 기본 false), `allergies`, `religion`, `agreed_at`(읽기 전용).
- `agree`가 참이 아니면 `400 {"agree": ["동의가 필요합니다."]}`.
- 저장은 `update_or_create(user=본인)`. 보내지 않은 값은 빈 문자열로 덮어쓴다(이전 값이 남지 않게). `agreed_at`은 지금 시각.
- 응답 `200 {"allergies", "religion", "agreed_at"}`.

**9. 동의 철회** `DELETE /accounts/me/sensitive/` → 그 회원의 `SensitiveInfo`를 지우고 `204`(없어도 204).

F04의 `sensitive_agreed`가 이 행이 있는지로 정해진다.

##### 3. 회원가입 화면에 추가

"계정 정보" 아래에 두 번째 `<fieldset>` "민감정보 (선택)":

- 안내 "동의하지 않아도 모든 서비스를 이용할 수 있어요."
- 체크박스 "여행에 참고하기 위한 알레르기·종교 정보 저장에 동의합니다."
- 체크하면 "알레르기"(`maxlength=200`), "종교"(`maxlength=50`) 칸이 나온다.

가입 흐름:

- 동의하지 않았으면 F01과 같이 가입 후 로그인 화면으로.
- 동의했으면 가입 → 바로 로그인 API로 토큰을 받고 → 그 토큰으로 `PUT /accounts/me/sensitive/`(요청 설정에 `skipSession: true`와 직접 만든 `Authorization` 헤더를 줘서 저장소의 토큰과 섞이지 않게) → 성공하면 `auth.setTokens(data)` 후 `afterLogin(redirect)`로 이동.
- 민감정보 저장이 실패하면 방금 받은 refresh로 로그아웃 API를 불러 토큰을 버리고(실패해도 무시), 오류 문구를 "가입을 마쳤습니다. 민감정보 저장을 완료하지 못했습니다. {이유}"로 보인다. 이미 가입했으므로 계정 칸은 숨기고 버튼을 "다시 시도"로, 아래 링크를 "로그인으로 이동"으로 바꾼다. "다시 시도"를 누르면 가입은 건너뛰고 로그인과 민감정보 저장만 한다.

##### 4. 프로필 화면에 추가

"민감정보 (선택)" 칸:

- 이미 동의했으면 "저장에 동의한 상태입니다. 새로 저장하면 아래 입력값으로 바뀝니다."
- 같은 체크박스와 두 칸, 체크하면 "민감정보 저장" 버튼 → 성공 "민감정보를 저장했습니다."
- 동의한 상태면 "동의 철회 및 삭제" 버튼 → `DELETE` 후 입력을 비우고 "동의를 철회하고 저장된 정보를 삭제했습니다."
- 저장한 값을 다시 불러와 보여 주지는 않는다(화면에 민감정보를 띄우지 않는다).

##### 5. 쓰는 곳과 지킬 것

- 여행지 추천 화면(F17)은 `sensitive_agreed`가 참일 때만 "알레르기와 종교에 맞는 식당과 방문 예절을 확인해 주세요."라는 확인 항목을 하나 더 보여 준다. 값 자체는 쓰지 않는다.
- AI(F18, F19, F23, F37)에 보내는 글에 알레르기·종교, 아이디, 별명을 절대 넣지 않는다.

##### 6. 테스트

- `agree` 없이 저장하면 400, 동의하면 200이고 `agreed_at`이 있다.
- 다시 저장하면 빠진 값이 빈 문자열이 된다.
- 철회하면 행이 지워지고 `sensitive_agreed`가 false.
- 관리자 사이트에 `SensitiveInfo`가 등록되어 있지 않다.
- 회원 탈퇴 시 함께 지워진다(F03 테스트).

---

### F07 해외 관광지 수집 (여행지 목록 포함)

| 항목 | 내용 |
|---|---|
| 요구사항 | F07 해외 관광지 수집 (우선순위 높음), NF07 데이터 이용 조건 |
| 먼저 할 프롬프트 | 00 기초 작업 |
| 명령 | `python manage.py collect_places wikidata`, `collect_places picked`, `find_cities` |
| 만드는 곳 | `places/models.py`(Destination, Attraction), `places/collectors/common.py`, `cities.py`, `wikidata.py`, `candidates.py`, 관리 명령 |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

Wikidata(SPARQL, Key 없음, 데이터 CC0)에서 국내외 여행지 107곳의 좌표·사진과, 그 둘레의 한국어 이름이 있는 관광지를 모아 `places/fixtures/places.json`에 저장한다. 국내 관광지는 F06에서 TourAPI로 더 채운다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 (`places/models.py`)

**Destination(여행지 = 도시)** — 모르는 값은 비워 두고 화면에 "확인 필요"로 보인다. `ordering=['id']`, verbose_name "여행지".

| 필드 | 타입 |
|---|---|
| name | CharField 100 |
| country_code | CharField 2 (ISO, 예: KR, JP) |
| latitude, longitude | FloatField |
| image_url | URLField 1000, blank |
| alert_level | PositiveSmallInteger, null (여행경보 단계, 국내는 0) |
| daily_cost | PositiveInteger, null (한 사람 하루 경비, 원) |
| best_months | JSONField list (여행하기 좋은 달 1~12) |
| tags | JSONField list (그 도시 관광지의 분류 목록) |
| water, toilet, internet | PositiveSmallInteger, null (나라 단위 %, 도시 평가가 아님) |

**Attraction(관광지)** — `CATEGORIES = ['휴식', '맛집', '자연', '문화', '쇼핑', '활동']`(여행 목적과 같은 이름). verbose_name "관광지".

| 필드 | 타입 |
|---|---|
| destination | FK Destination, CASCADE, related_name `attractions` |
| name | CharField 200 |
| category | CharField 30, choices = CATEGORIES |
| address | CharField 300, blank |
| latitude, longitude | FloatField |
| open_hours | TextField, blank |
| image_url | URLField 1000, blank |
| source | CharField 30 (`Wikidata`, `TourAPI`) |
| source_id | CharField 50 |

`UniqueConstraint(fields=['source', 'source_id'], name='unique_attraction_source')`.

##### 2. 공통 코드 (`collectors/common.py`)

- `fetch_json(url, params, post=False)`: User-Agent `Pumja/1.0`, `Accept: application/json`, 시간 제한 100초, 최대 3번 시도(5초×시도 횟수 기다림, 429면 `Retry-After` 최대 180초). JSON이 아니면 "응답이 JSON이 아닙니다 (Key가 맞는지 확인하세요)". 끝내 실패하면 `CollectError('{서버 이름} 호출에 3번 실패했습니다: {이유}')`.
- `distance_km`(하버사인, 지구 반지름 6371km), `plain_name`(띄어쓰기 제거 + 소문자), `pick_evenly(items, limit)`(분류마다 하나씩 돌아가며 고름. items는 먼저 고를 순서로 정렬되어 있어야 함), `load_record(path)`.
- `PlaceBook(path=FIXTURE_PATH, only=None)`: fixture의 여행지와 관광지를 읽어 들고 고친 뒤 다시 저장한다.
  - **이미 있는 번호(pk)는 절대 바꾸지 않는다.** 새 줄은 지금 가장 큰 pk + 1. 그래야 `loaddata`를 다시 해도 회원의 여행·관심 목록이 이어진다.
  - `only`(여행지 이름 집합)를 주면 그 여행지만 모으고 다른 여행지 값은 건드리지 않는다. `targets()`가 대상 여행지를 준다.
  - `set_destination(name, country_code, **fields)`: 있으면 받은 값만 바꾸고, 없으면 기본값(빈 값)으로 추가.
  - `add_attraction(destination_pk, **fields)`: 필수 값(name, category, source, source_id, 좌표)이 없으면 `'빠진 값'`, 같은 `(source, source_id)`나 같은 여행지 안 같은 `plain_name`이 있으면 `'중복'`, 아니면 추가하고 `'추가'`.
  - `has_similar(name, lat, lng)`: 이름이 서로 포함되고 1km 안인 관광지가 있으면 참("해운대"와 "해운대해수욕장").
  - `save()`: `update_tags()`(도시 관광지에 있는 분류를 CATEGORIES 순서로 `tags`에)한 뒤 들여쓰기 2, `ensure_ascii=False`, 줄바꿈 LF로 쓴다.
- `CollectError`(메시지를 그대로 화면에), `KeyMissing(CollectError)`.

##### 3. 도시 목록 (`collectors/cities.py`)

`CITIES = [(이름, 나라 코드, Wikidata 번호, 수집 반경 km), ...]` 107곳. 국내 33곳(예: `('서울', 'KR', 'Q8684', 18)`, `('제주', 'KR', 'Q41164', 45)`)과 해외 74곳(일본, 중국, 대만, 홍콩, 마카오, 동남아, 미국, 유럽, 튀르키예, 호주 등). 반경은 보통 18~25km, 섬이나 넓은 곳은 더 크게. 한국어 이름이 있는 관광지를 찾지 못하는 도시(예: 치앙마이)는 넣지 않는다.

##### 4. 여행지와 관광지 모으기 (`collect_places wikidata`)

- 여행지: `VALUES ?city {...}`로 도시의 좌표(P625)와 대표 사진(P18)을 받아 `set_destination`. 국내 도시는 `alert_level = 0`. 사진은 위키미디어 공용 파일 이름을 `https://commons.wikimedia.org/wiki/Special:FilePath/...` 주소로 바꾼다(`commons_photo_url`).
- 관광지 SPARQL (도시마다, 2초 쉬며):
  ```sparql
  SELECT ?item ?name ?links ?xy ?kind WHERE {
    hint:Query hint:optimizer "None" .
    wd:{도시} wdt:P625 ?center .
    SERVICE wikibase:around { ?item wdt:P625 ?xy . bd:serviceParam wikibase:center ?center ; wikibase:radius "{반경}" . }
    ?item wikibase:sitelinks ?links . FILTER(?links >= {최소 링크})
    ?item rdfs:label ?name . FILTER(LANG(?name) = "ko")
    ?item wdt:P31 ?kind .
  }
  ```
  종류를 쿼리 안에서 고르면 시간 초과가 나므로 다 받은 뒤 코드에서 고른다. 처음에는 위키백과 언어 수(sitelinks) 3 이상, 결과가 10곳보다 적으면 1 이상으로 다시 찾는다.
- 종류(P31) → 분류 표 `KINDS`(Wikidata 번호 목록). 여러 종류면 우선순위 `맛집 → 쇼핑 → 활동 → 문화 → 자연 → 휴식` 중 앞의 것. 예: 식당 Q11707·카페 Q30022는 맛집, 쇼핑센터 Q11315·시장 Q37654는 쇼핑, 놀이공원 Q194195·동물원 Q43501·수족관 Q2281788은 활동, 박물관 Q33506·미술관 Q207694·성 Q23413·절 Q44539·전망대 등은 문화, 해변 Q40080·산 Q8502·국립공원 Q46169·폭포 Q34038·호수 Q23397은 자연, 공원 Q22698·정원 Q1107656·온천 Q177380은 휴식.
- 사라진 건물, 옛 박물관·절·식당, 공항, 기차역, 여객선 터미널, 경기장, 글·문서 종류가 하나라도 있으면 뺀다(`EXCLUDED_KINDS`). 사람이 확인해 뺀 곳은 `EXCLUDED_IDS`에 이유와 함께(예: `'Q17047405': '옥포랜드: 문을 닫음'`, `'Q197889': '중난하이: 들어갈 수 없는 정부 시설'`). 종류만으로 어색한 곳은 `FIXED_CATEGORIES`로 고정(하회마을·양동마을 → 문화, 파묵칼레 석회 계단 → 자연).
- 이름 끝의 구분용 괄호를 뗀다(`'오봉산 (춘천)'` → `'오봉산'`).
- 반경이 겹치면 관광지마다 **가장 가까운 도시**에 넣는다. 일부 도시만 모을 때(`--only`)도, 모으지 않는 다른 도시의 반경 안에서 그 도시에 더 가까운 곳은 넣지 않는다(예: 요코하마만 모아도 도쿄에 더 가까운 곳은 넣지 않음).
- 고르기: 도시마다 sitelinks가 많은 순, 같은 이름은 하나만, 분류가 고르게(`pick_evenly`). 문 닫은 곳을 뺄 것을 생각해 먼저 30곳을 고른 뒤, 50개씩 상세(주소 P6375/행정구역, 대표 사진, 폐업 여부 P576·P3999, 나라 P17)를 받아 문을 닫았거나 나라가 다른 곳을 빼고 **도시마다 15곳**을 넣는다.
- 주소는 거리 주소 → 행정구역 이름 → 도시 이름 순.
- 실패한 도시는 이름을 모아 마지막에 알리고 나머지는 저장한다.

##### 5. 골라 더한 관광지 (`collect_places picked`)

`PICKED = {'Q125474': ('상하이', '문화', '와이탄'), ...}`처럼 모으는 종류가 아니거나, 반경 밖이거나, 15곳 한도에 걸린 이름난 곳을 사람이 적어 둔다. 한도와 상관없이 넣고 이름은 한국에서 흔히 쓰는 표기로 한다. 다른 관광지는 다시 모으지 않는다.

##### 6. 관리 명령 `collect_places`

- `python manage.py collect_places {wikidata|worldbank|climate|costs|tourapi|alerts|hours|photos|picked} [--only 여행지 ...]`
- `--only`에 `cities.py`에도 fixture에도 없는 이름이 있으면 "모르는 여행지: …. places/collectors/cities.py에 먼저 넣으세요."로 멈춘다.
- `KeyMissing`이면 안내만 하고 저장하지 않는다. `CollectError`면 "{오류}\nfixture 파일은 바꾸지 않았습니다."
- 저장 후 "추가 N개, 중복 N개, 빠진 값 N개"와 "저장했습니다: 여행지 N곳, 관광지 N곳". 관광지가 500곳보다 적으면 도시를 더하라고 안내한다.

##### 7. 도시 후보 찾기 (`find_cities`, `candidates.py`)

`python manage.py find_cities [--countries TR JP] [--min 10] [--top 20]`: 영어 위키보이지 문서가 있고 한국어 이름이 있는 마을·도시와 기초자치단체 가운데 한국어 관광지가 충분한 곳을 찾아 `places/data/city_candidates.json`에 쓰고, `cities.py`에 붙여 넣을 줄을 출력한다. 나라 전체를 한 번에 훑으면 시간 초과가 나므로 나라마다 나눠 묻는다.

##### 8. 테스트 (실제 Wikidata는 부르지 않는다)

- `PlaceBook`: pk 유지, `only`일 때 다른 여행지 불변, 빠진 값·중복 판정, 비슷한 이름 1km, 태그 갱신.
- 종류 → 분류 우선순위, 제외 종류·번호, 괄호 떼기, 가장 가까운 도시, 15곳 한도와 고른 분류, 문 닫은 곳·다른 나라 제외, 링크 수 3 → 1로 넓히기.
- 관리 명령: 모르는 `--only` 이름, 실패하면 fixture 그대로.

##### 9. 끝났는지 확인

- `collect_places wikidata` → `loaddata places` → 여행지 107곳(국내 33, 해외 74)이 들어가고, 관광지는 F06과 합쳐 2,198곳(2026-12-23 기준).

---

### F06 국내 관광지 수집

| 항목 | 내용 |
|---|---|
| 요구사항 | F06 국내 관광지 수집 (우선순위 높음), NF07 데이터 이용 조건 |
| 먼저 할 프롬프트 | 00 기초 작업, F07 해외 관광지 수집(여행지 목록과 공통 코드를 먼저 만든다) |
| 명령 | `python manage.py collect_places tourapi`, `collect_places hours`, `collect_places photos` |
| 만드는 곳 | `places/collectors/public_data.py`, `places/collectors/photos.py`, `places/collectors/cities.py`의 `TOUR_AREAS` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

한국관광공사 TourAPI(국문 관광정보 서비스, 공공데이터포털)에서 국내 33개 도시의 관광지를 모아 `places/fixtures/places.json`에 더한다. 서비스는 이 API를 실시간으로 부르지 않고, 미리 모은 fixture를 `loaddata`로 넣어 쓴다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 공통

- Key: `.env`의 `PUBLIC_DATA_API_KEY`. 포털이 주는 인코딩된 Key와 디코딩된 Key를 모두 받도록 `urllib.parse.unquote`한다. 없으면 `KeyMissing`을 던지고 명령은 저장하지 않은 채 "API Key가 없어서 수집하지 않았습니다." 와 발급 방법 3줄을 보여 준다.
- 주소: `https://apis.data.go.kr/B551011/KorService2/{operation}`. 공통 인자 `serviceKey`, `MobileOS=ETC`, `MobileApp=Pumja`, `_type=json`.
- 호출은 F07에서 만드는 `common.fetch_json`(User-Agent `Pumja/1.0`, 시간 제한 100초, 3번까지 다시 시도, 429면 `Retry-After`만큼 최대 180초 기다림)으로 한다. 오류 메시지에는 주소 대신 서버 이름만 적는다(주소에 Key가 들어 있다).
- 개발 계정은 하루 1,000번이다. 목록에 약 50번, 영업시간에 관광지마다 1번 쓴다. 하루 호출 수를 넘겨 영업시간을 못 받으면 관광지만 저장하고 "영업시간을 더 받지 못했습니다. 내일 다시 실행하면 이어서 채웁니다."를 알린다.
- 출처는 `source='TourAPI'`, `source_id=contentid`. 사진은 공공누리 1·3유형이라 화면에 "사진 출처 한국관광공사"를 표시한다(F11).

##### 2. 도시 → 행정구역 (`cities.py`의 `TOUR_AREAS`)

`{'서울': '11', '부산': '26', '제주': '50', '경주': '47130', '전주': '52111 52113', ...}`처럼 도시마다 법정동 시도 코드(앞 2자리)와 시군구 코드(뒤)를 공백으로 나눠 적는다. 33개 국내 도시(서울, 부산, 제주, 경주, 전주, 강릉, 속초, 여수, 순천, 통영, 거제, 안동, 공주, 부여, 인천, 수원, 춘천, 대구, 대전, 광주, 울산, 포항, 진주, 목포, 군산, 평창, 단양, 남원, 강화, 파주, 창원, 화성, 청주) 모두 적는다.

##### 3. 관광지 모으기 (`collect_tour`)

- `areaBasedList2`를 `lDongRegnCd`, `lDongSignguCd`, `arrange=R`, `numOfRows=1000`으로 페이지가 끝날 때까지 부른다. 다른 도시의 코드에 속한 줄은 뺀다(인천을 부르면 강화도 나오므로).
- 제목 끝의 괄호 설명은 뗀다: `'경포대(강릉)'` → `'경포대'`, `'양동마을 [유네스코 세계유산]'` → `'양동마을'`.
- 분류는 `lclsSystm3`(새 분류 코드)의 앞 6자리, 없으면 앞 4자리로 정한다. 표에 없는 종류(숙박, 축제, 면세점, 편의점, 수영장, 낚시터 등)는 모으지 않는다.

| 우리 분류 | TourAPI 코드 (앞에 적은 것을 먼저 고름) |
|---|---|
| 휴식 | NA0407 수목원·정원, NA0406 휴양림, EX0501 온천, VE0305 주제공원, VE0301 시민공원 |
| 맛집 | FD01 관광식당, FD0501 카페, FD0301 제과점 |
| 자연 | NA0209 해변, NA0101 산, NA0208 해안절경, NA0103 폭포, NA0104 계곡, NA0205 섬, NA0301 동굴, NA0202 호수, NA0303 기암괴석, NA0401~NA0405·NA0304 자연공원·습지·생태관광지, NA0203 저수지, NA0201 강, NA0207 포구 |
| 문화 | VE0401 문화거리, HS0106 민속마을, VE0701 박물관, HS0301 절, HS0101 고궁, HS0102 성, VE0102 전망대, VE0706 미술관, HS0104 고택, HS0108 옛 무덤, VE0402 마을, HS0302 성당·교회, VE0702 기념관, HS0111 근대 건축물, HS0112 역사 유적 |
| 쇼핑 | SH0602·SH0601 시장, SH0201 쇼핑몰, SH0202 아웃렛, SH0101 백화점, SH0701 기타, SH0502 전문상가 |
| 활동 | RIDE(탈거리), VE0201 테마파크, EX0301 체험마을, EX0701 유람선, VE0203 동물원, VE0204 수족관, VE0202 워터파크, LS0208 래프팅, LS0108 스키, LS0119 둘레길, EX0302 목장, EX0303 농장, LS0103 카트, LS0303 패러글라이딩, LS0203 요트, VE0205 천문대, LS0401 복합 레저 |

- 이름에 "케이블카", "레일바이크", "모노레일"이 있고 코드가 EX·LS·NA·VE로 시작하면 `RIDE`(활동).
- 이름에 "체육공원", "안전체험", "휴게소", "도매시장", "도매센터", "여객선터미널"이 있으면 뺀다. 결과를 보고 Wikidata 관광지와 같은 곳으로 확인한 `contentid`는 `EXCLUDED_IDS`에 이유와 함께 적어 뺀다(예: `'126730': '순천만습지: 순천만과 같은 곳'`).
- 고르는 순서: 인기 순위가 없으므로 사진(`firstimage`)이 있는 곳만, 먼저 등록된 곳(`createdtime`)부터. 분류마다 코드 순서로 정렬하고 `pick_evenly`로 코드가 고르게 섞이게 한 뒤 **분류마다 4곳**(이미 있는 TourAPI 관광지도 센다), 도시마다 최대 24곳.
- 이미 있는 관광지와 이름이 서로 포함되고 1km 안이면(`has_similar`) 같은 곳으로 보고 넣지 않는다.
- 저장 값: `name`, `category`, `address = addr1 + ' ' + addr2`, `latitude = mapy`, `longitude = mapx`, `image_url = firstimage`(`http://`를 `https://`로), `source`, `source_id`.

##### 4. 영업시간

- 영업시간이 있는 종류만 `detailIntro2`(`contentId`, `contentTypeId`)를 부른다. 종류별 필드:

| contenttypeid | 영업시간 필드 | 쉬는 날 필드 |
|---|---|---|
| 12 관광지 | usetime | restdate |
| 14 문화시설 | usetimeculture | restdateculture |
| 28 레포츠 | usetimeleports | restdateleports |
| 38 쇼핑 | opentime | restdateshopping |
| 39 음식점 | opentimefood | restdatefood |

- 글은 `plain_text`로 정리한다: `<br>`을 줄바꿈으로, 나머지 HTML 태그 제거, HTML 문자 풀기, `[제목]`·`※` 앞과 "숫자/괄호 뒤의 '- '" 앞에서 줄을 나눔, 줄마다 공백 정리, 빈 줄 제거.
- 저장: `영업시간 글` + (쉬는 날이 있으면) `\n쉬는 날: {글}`. 모르면 빈 문자열.
- Wikidata에서 모은 국내 관광지도, 그 도시의 TourAPI 목록에 이름이 같고(띄어쓰기·대소문자 무시) 2km 안인 곳이 있으면 같은 방법으로 채운다.

##### 5. 빈 영업시간 채우기 (`collect_places hours`)

영업시간이 빈 국내 관광지마다 이름으로 `searchKeyword2`(30개)를 부르고 같은 곳을 찾는다.

- 영업시간이 있는 종류(12, 14, 28, 38, 39)이고 좌표가 있는 결과만 본다. 분류가 숙박(AC)인 캠핑장은 입실·퇴실 시간만 있어 뺀다.
- 결과 이름은 괄호를 떼고 띄어쓰기를 무시해 비교한다. 앞에 도시 이름이 띄어 붙어 있으면("부산 자갈치시장") 뗀 이름과 그대로 둔 이름을 모두 본다. 띄어쓰기가 없으면("서울랜드") 떼지 않는다.
- 이름이 같으면 5km 안, 결과 이름이 관광지 이름으로 시작하거나 끝나면 2km 안만 같은 곳으로 본다. "…점"으로 끝나는 가게 지점은 뺀다(관광지 이름이 "점"으로 끝나면 빼지 않음). 확인해 보니 다른 곳인 결과는 `NOT_SAME_PLACE`에 적어 뺀다(예: `'3032487': '공릉호: 파주 공릉(왕릉)이 아니라 근처 저수지'`).
- 같은 이름 → 앞뒤 일치 → 가까운 순으로 고른다(예: 창덕궁 → 창덕궁 인정문, 롯데월드 → 롯데월드 어드벤처).
- 관광지마다 1~2번 부르고, 이미 채운 곳은 건너뛰므로 다시 실행해도 된다. 채우면 `{관광지} → {결과 이름} (0.00km)`를 찍고, 끝에 "TourAPI를 N번 불렀습니다."와 "채움 / 같은 곳 없음 / 영업시간 글 없음" 개수를 알린다.
- 중간에 호출이 막히면 "TourAPI를 더 부르지 못해 멈췄습니다. 내일 다시 실행하면 이어서 채웁니다."를 알리고 `남은 곳` 수를 더해 그때까지 채운 것만 저장한다.

##### 6. 빈 사진 채우기 (`collect_places photos`, `photos.py`)

- 사진이 있는 관광지는 건드리지 않는다(여러 번 실행해도 됨).
- 국내: TourAPI `locationBasedList2`(`mapX`, `mapY`, `radius=2000`, `arrange=E` 가까운 순)로 관광지 둘레 2km 안의 장소를 받아, 가까운 곳부터 이름이 같고 사진이 있는 곳의 대표 사진을 쓴다. 이름 비교(`same_name`)는 띄어쓰기를 무시하고 "해수욕장"을 "해변"으로 바꾼 뒤, 앞에 붙은 도시 이름을 뗀다. 단 떼고 남는 글자가 2자보다 적으면 떼지 않는다("광주호"가 "호"가 되지 않게).
- 남은 곳: Wikidata에 연결된 위키백과 문서(한국어 → 영어 → 일본어 차례)의 대표 사진 가운데 위키미디어 공용의 `.jpg`·`.jpeg`만 쓴다. 이름에 map, logo, locator, 지도, 위치도가 있는 그림은 뺀다. 문서는 50개씩 묶어 부른다.
- 그래도 없으면 비워 둔다. 화면에는 "사진 확인 필요"가 보인다.
- Key가 없거나 하루 호출 수를 넘으면 국내 단계를 건너뛰고 위키 단계만 한다.

##### 7. 테스트 (`places/test_collectors.py`, 실제 API는 부르지 않는다)

`fetch_json`을 가짜 응답으로 바꿔서 확인한다.

- Key가 없으면 fixture가 바뀌지 않고 안내만 나온다. 인코딩된 Key도 받는다.
- 분류 코드가 우리 분류로 바뀌고, 숙박·축제·제외 낱말·제외 번호는 빠진다. 탈거리 이름은 활동이 된다.
- 분류마다 4곳까지만, 사진 없는 곳은 빠진다. 다른 도시 행정구역 줄은 빠진다.
- 제목 괄호 떼기, `plain_text` 줄 정리, 영업시간 + "쉬는 날:" 합치기.
- 키워드 검색의 같은 곳 규칙(5km/2km, 앞 도시 이름, "점" 지점 제외, 숙박 캠핑장 제외, 우선순위).
- 하루 한도로 실패하면 관광지는 저장되고 영업시간만 남는다.

##### 8. 끝났는지 확인

- `collect_places tourapi` 후 `loaddata places` → 국내 여행지마다 관광지가 들어가고 영업시간이 일부 채워진다(2026-12-22 기준 국내 1,255곳 가운데 1,058곳).

---

### F08 데이터 검사·저장 (여행지 지표 포함)

| 항목 | 내용 |
|---|---|
| 요구사항 | F08 데이터 검사·저장 (우선순위 높음), F15·F16에 쓰는 여행지 지표 |
| 먼저 할 프롬프트 | F07, F06 |
| 명령 | `collect_places worldbank`, `climate`, `costs`, `alerts`, `python manage.py loaddata places lodgings` |
| 만드는 곳 | `places/collectors/worldbank.py`, `climate.py`, `travel_costs.py`, `public_data.collect_alerts`, `places/data/*.json`, `places/fixtures/places.json` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

모은 데이터에서 빠진 값과 중복을 거르고, 여행지 추천에 필요한 지표(여행경보, 하루 경비, 좋은 달, 물·화장실·인터넷)를 채워 500곳 이상을 fixture로 저장한다. 누구나 `loaddata`로 같은 데이터를 쓴다. 근거는 `places/data/`의 기록 파일에 남긴다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 검사 규칙 (F07의 `PlaceBook`에 모두 있어야 함)

- 이름, 분류, 출처, 출처 번호, 위도, 경도 중 하나라도 없으면 넣지 않는다(`'빠진 값'`).
- 같은 출처 번호, 또는 같은 여행지 안에서 띄어쓰기·대소문자만 다른 같은 이름이면 넣지 않는다(`'중복'`).
- 출처가 달라도 이름이 서로 포함되고 1km 안이면 같은 곳으로 보고 넣지 않는다.
- 모델에도 `UniqueConstraint(source, source_id)`를 둔다.
- 이미 있는 pk는 바꾸지 않는다. 회원 데이터가 fixture의 번호를 가리키기 때문이다.
- 수집 명령은 끝에 개수를 알리고, 관광지가 500곳보다 적으면 도시를 더하라고 안내한다.

##### 2. 물·화장실·인터넷 (`worldbank.py`, Key 없음, CC BY 4.0)

- `https://api.worldbank.org/v2/country/all/indicator/{code}`, 지표: `water = SH.H2O.SMDW.ZS`(안전하게 관리되는 식수), `toilet = SH.STA.SMSS.ZS`(안전하게 관리되는 위생 시설), `internet = IT.NET.USER.ZS`(인터넷 이용).
- `format=json`, `per_page=400`, `mrnev=1`(나라마다 값이 있는 가장 최근 연도 하나)로 받고, 값을 반올림한 정수(%)로 넣는다. 같은 나라 도시는 같은 값. 자료가 없는 나라는 `None`.
- 모델에 기준 연도를 적을 칸이 없으므로 출처와 연도를 `places/data/indicators.json`에 남긴다. 일부 여행지만 모을 때는 이미 기록한 나라의 값을 쓴다. 지표가 없는 나라는 알린다.

##### 3. 하루 경비 (`travel_costs.py`, Key 없음)

- 하루 경비 = 일비 + 숙박비 상한액 + 식비(한 사람). 「공무원 여비 규정」 별표 2(국내), 별표 4(국외)의 일반 공무원("제2호") 금액. 법령은 저작권 보호를 받지 않는다.
- 국내: 일비 25,000 + 식비 25,000 + 숙박비(서울 100,000, 광역시 80,000 — 부산·대구·인천·강화·광주·대전·울산, 그 밖 70,000). 즉 서울 15만, 광역시 13만, 그 밖 12만 원.
- 국외: 등급별 달러(일비, 숙박, 식비) `가 (30,176,81)`, `나 (30,137,59)`, `다 (30,106,44)`, `라 (30,81,37)`. 도시 등급(도쿄·뉴욕·런던·LA·샌프란시스코·워싱턴 D.C.·파리·홍콩·싱가포르 가, 베이징 나)이 있으면 그것을, 없으면 나라 등급(`COUNTRY_GRADES`)을 쓴다. 마카오는 중국 등급.
- 환율은 World Bank 지표 `PA.NUS.FCRF`(1달러당 원, 그해 평균)의 한국 최근 값. `daily_cost = round(달러 합 × 환율 / 1000) × 1000`(천 원 단위). 등급을 모르는 여행지는 `None`으로 두고 "등급을 확인할 여행지: …"로 알린다. 일부만 모을 때는 기록한 환율을 그대로 쓴다. 지금 해외는 하루 211,000~408,000원.
- 법령 이름과 확인 날짜, 등급, 환율을 `places/data/travel_costs.json`에 남긴다.
- **항공권과 기차표 값은 들어 있지 않다.** 화면(F14)에도 그렇게 안내한다.

##### 4. 여행하기 좋은 달 (`climate.py`, NASA POWER, Key 없음)

- `https://power.larc.nasa.gov/api/temporal/daily/point`에서 2001~2025년 하루 날씨(`T2M_MAX` 최고 기온, `RH2M` 습도, `PRECTOTCORR` 강수, `CLOUD_AMT` 구름, `WS10M` 바람)를 받는다. 도시마다 1초 쉰다.
- 인자: `parameters=T2M_MAX,RH2M,PRECTOTCORR,CLOUD_AMT,WS10M`, `community=AG`, `start=20010101`, `end=20251231`, `format=JSON`. 응답의 `fill_value`(관측 못 한 날)는 뺀다.
- 도시 여행용 휴가 기후 지수 HCI:Urban(Scott 외 2016, doi 10.3390/atmos7060080, CC BY 4.0)으로 하루 점수를 낸다.
  - 체감 온도(Houghten 1923) `feels = T - 0.4 × (T - 10) × (1 - 습도/100)`
  - `점수 = 4 × 더위(round(feels)) + 2 × 구름(round(cloud)) + 3 × 비(rain) + 바람(round(m/s × 3.6))`
  - 점수표는 `(이 값 이하, 점수)` 목록과 마지막 점수: 더위 `(-6,1)(-1,2)(6,3)(10,4)(14,5)(17,6)(19,7)(22,9)(25,10)(26,9)(28,8)(30,7)(32,6)(34,5)(36,4)(38,2)`, 넘으면 0. 구름 `(0,8)(10,9)(20,10)(30,9)(40,8)(50,7)(60,6)(70,5)(80,4)(90,3)(99,2)`, 넘으면 1. 비 `(0,10)(2.99,9)(5.99,8)(8.99,5)(12,2)(25,0)`, 넘으면 -1. 바람(km/h) `(0,8)(9,10)(19,9)(29,8)(39,6)(49,3)(70,0)`, 넘으면 -10.
- 달마다 하루 점수 평균(반올림)과 최고 기온 평균을 낸다. 어느 달이라도 자료가 없으면 "NASA POWER 자료에 날씨가 없는 달이 있습니다."
- 최고 기온 평균이 **35℃(폭염경보 기준) 이상인 달은 먼저 뺀다.** 남은 달 가운데 **70점(매우 좋음) 이상**을 `best_months`에. 70점 넘는 달이 없으면 남은 달 중 가장 높은 점수의 달(같으면 모두).
- 출처, 버전, 수집일, 기간, 방법, 기준 점수, 폭염 기준과 여행지마다 1~12월 점수(`"서울(KR)": "45 52 ..."`)를 `places/data/climate.json`에 남긴다. 일부만 모으면 다른 여행지 기록은 그대로 두고 더한 여행지와 날짜를 `added`에 적는다.

##### 5. 여행경보 (`collect_places alerts`, 외교부, Key 필요)

- `https://apis.data.go.kr/1262000/TravelAlarmService2/getTravelAlarmList2`를 페이지가 끝날 때까지 받는다. 줄마다 `country_iso_alp2`(나라), `alarm_lvl`(단계 1~4), `region_ty`(`전체` 또는 일부 지역), `remark`를 `[단계, 지역 종류, 비고]`로 나라별로 모은다.
- 해외 여행지마다:
  - 그 나라의 경보가 모두 `전체`면 가장 높은 단계를 넣는다.
  - 일부 지역 경보가 섞여 있으면 `places/data/alert_checks.json`의 `countries[나라]`를 본다. 적어 둔 `alerts` 목록이 지금 받은 목록과 똑같을 때만 `cities[도시]` 값을 쓴다(사람이 지도를 보고 도시가 그 지역에 드는지 확인해 적은 값).
  - 그 밖(외교부가 경보를 바꿨거나, 적어 둔 것이 없거나, 자료에 나라가 없음)은 `None`으로 두고 화면에 "확인 필요"가 보인다.
- 끝에 "단계를 정하지 못해 "확인 필요"로 둔 여행지: …"를 알린다.
- 국내는 F07에서 0으로 넣었으므로 건드리지 않는다.

##### 6. 저장과 불러오기

- `places/fixtures/places.json`: 여행지 다음에 관광지. `python manage.py loaddata places`.
- 숙소는 F35의 `lodgings.json`. 함께 `loaddata places lodgings`.
- README에 처음 실행할 때 `migrate` 뒤 `loaddata places lodgings`를 하라고 적는다.

##### 7. 테스트

- 빠진 값·중복·비슷한 이름 판정, 500곳 미만 안내.
- World Bank 최근 값 고르기와 반올림, 기록 파일.
- 하루 경비: 서울 150,000, 광역시 130,000, 그 밖 120,000, 해외 등급과 환율 계산.
- HCI 점수표 구간 경계, 70점 이상 달, 35℃ 이상 달 제외, 좋은 달이 없을 때 최고 달.
- 경보: 나라 전체 단계, 일부 지역은 기록 파일의 도시만, 기록과 달라지면 비움.
- fixture를 실제로 불러와 관광지 500곳 이상, 여행지마다 좌표가 있는지 확인하는 테스트.

##### 8. 끝났는지 확인

- `loaddata places lodgings` 후 여행지 107곳, 관광지 2,198곳, 숙소 1,555곳(2026-12-23 기준).

---

### F35 숙소 수집

| 항목 | 내용 |
|---|---|
| 요구사항 | F35 숙소 수집 (우선순위 높음), NF07 데이터 이용 조건 |
| 먼저 할 프롬프트 | F07, F06, F08 |
| 명령 | `python manage.py collect_lodgings {korea|world|nearby} [--only 여행지 ...]` |
| 만드는 곳 | `places/models.py`의 `Lodging`, `places/collectors/lodgings.py`, `places/fixtures/lodgings.json` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

국내외 숙소의 이름, 위치, 종류, 등급, 시설, 참고 요금을 모아 `places/fixtures/lodgings.json`에 저장한다. 자료에 적힌 값만 저장하고 모르는 값은 비워 둔다(화면에 "확인 필요"). 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 `Lodging`

- `KINDS = ['호텔', '리조트', '게스트하우스·호스텔', '펜션·독채', '아파트형']` (설문 Q25와 같은 이름)
- `FACILITIES = ['wifi', 'breakfast', 'pool', 'gym', 'parking', 'laundry', 'climate_control', 'elevator', 'kitchen', 'luggage_storage']` (설문 Q33 코드)

| 필드 | 타입 | 설명 |
|---|---|---|
| destination | FK Destination, CASCADE, related_name `lodgings` | |
| name | CharField 200 | 해외는 영어·현지 이름 그대로 |
| kind | CharField 30, choices KINDS | |
| address | CharField 300, blank | |
| latitude, longitude | FloatField | |
| image_url | URLField 1000, blank | |
| grade | PositiveSmallInteger, null | 별 개수 |
| price | PositiveInteger, null | 가장 싼 객실의 비수기 주중 1박 요금(원) |
| capacity | PositiveSmallInteger, null | 그 객실의 최대 인원 |
| facilities | JSONField dict | `{"parking": true, "kitchen": false}`. 확인한 시설만 |
| nearby | JSONField dict | `{"transit": 120, "shops": null}` 가장 가까운 곳까지 직선거리(m). 3km 안에 없으면 null, 자료가 없으면 키를 넣지 않음 |
| source, source_id | CharField 30, 50 | `TourAPI` 또는 `OpenStreetMap` |

`UniqueConstraint(source, source_id, name='unique_lodging_source')`. verbose_name "숙소".

##### 2. 공통 규칙

- 도시마다 **15곳**까지. 국내는 숙소마다 상세를 두 번 더 불러야 해서 하루 1,000번 안에 모든 도시를 모으기 위함이다.
- 고르는 순서: 정렬 키 = (가까운 관광지 5곳까지의 평균 직선거리 km − 자료 점수, 이름). 자료 점수 = 시설 개수 + 등급 있음(1) + 사진 있음(3). 즉 자료 하나를 1km와 같게, 사진은 3km로 본다. 그다음 `(종류, 등급 묶음)`이 고르게 `pick_evenly`. 등급 묶음은 설문 Q26: 1~2성 실속형, 3성 표준형, 4~5성 고급형, 없음.
- 모텔과 캠핑장은 모으지 않는다.
- `LodgingBook`(PlaceBook처럼): 이미 있는 pk를 바꾸지 않는다. `--only`면 그 여행지 숙소만. 중간에 실패해도 그때까지 모은 숙소는 저장한다("그 전까지 모은 숙소는 저장했습니다.").
- `--only`의 이름이 여행지 자료에 없으면 "여행지 자료에 없는 이름: …. collect_places wikidata를 먼저 실행하세요."

##### 3. 국내 (`collect_lodgings korea`, TourAPI, Key 필요)

- F06의 `load_city(key, 도시, contentTypeId=32)`로 도시 행정구역의 숙박을 받는다.
- 종류: `lclsSystm3` 앞부분 `AC01` 호텔, `AC0201` 콘도 → 리조트, `AC0202` 레지던스 → 아파트형, `AC0301·AC0302·AC0303` 펜션·한옥·농어촌민박 → 펜션·독채, `AC0304` 홈스테이·`AC06` 유스호스텔·게스트하우스 → 게스트하우스·호스텔. 이름에 "리조트"나 "resort"가 있으면 리조트.
- 고른 숙소마다 `detailInfo2`(객실)와 `detailIntro2`(소개)를 부른다.
  - 요금: 객실의 `roomoffseasonminfee1`(비수기 주중 최소)에서 쉼표·공백·"원"을 빼고 숫자로. 10,000원보다 싸면 잘못 적은 값으로 보고 버린다. 가장 싼 객실의 요금과 `roommaxcount`를 `price`, `capacity`에.
  - 객실 시설: 객실 가운데 하나라도 `roomcook == 'Y'`면 kitchen, `roomaircondition == 'Y'`면 climate_control을 true.
  - 소개 시설: `parkinglodging`, `chkcooking` 글에 "불가"나 "없음"이 있으면 false, "가능"이나 "있"이 있으면 true, 알 수 없으면 넣지 않는다. `fitness`가 `'1'`이면 gym true(0이나 빈 값은 없다는 뜻인지 몰라 넣지 않음). `subfacility` 글에서 낱말로 찾는다: wifi `무료 ?(와이파이|wi-?fi|무선 ?인터넷)`, breakfast `조식`, pool `수영장|(인피니티|온수|야외|실내|루프탑) ?풀`, gym `휘트니스|피트니스|헬스장|헬스클럽|체력단련`, laundry `세탁|빨래방|런드리`, elevator `엘리베이터|승강기`, kitchen `공용 ?주방|공동 ?취사`, luggage_storage `(짐|수하물|물품) ?보관`. 무료인지 알 수 없는 인터넷은 wifi로 치지 않는다.
  - 시설은 한 곳에라도 있다고 적혀 있으면 있는 것으로 본다(`saved.get(code, False) or value`).
  - 두 상세 호출은 `numOfRows=100`, `contentTypeId=32`. 한쪽이 실패하면 그 호출만 멈추고 "시설과 요금을 더 받지 못했습니다. 내일 다시 실행하면 이어서 채웁니다."를 알린다.
  - 사진 `firstimage`(https로), 주소 `addr1 addr2`.
- 하루 호출 수를 다 쓰면 거기까지 저장하고, 다음 날 다시 실행하면 이어서 채운다.

##### 4. 해외 (`collect_lodgings world`, OpenStreetMap Overpass, Key 없음, ODbL)

- 서버는 `https://overpass.private.coffee/api/interpreter`(어느 프로젝트나 쓸 수 있다고 밝힌 서버). `overpass-api.de`는 OSM 편집용이라 쓰지 않는다. 호출 사이 4초 쉬고, 502·504면 20, 40, 80초 기다렸다가 다시 묻는다.
- 도시 중심 8km 안과 관광지마다 1.5km 안에서 `tourism=hotel|hostel|guest_house|apartment|chalet`을 찾는다. 종류: hotel 호텔, hostel·guest_house 게스트하우스·호스텔, apartment 아파트형, chalet 펜션·독채, 이름에 resort가 있으면 리조트.
- 좌표가 없거나 `access`가 no·private이면 뺀다. 넓은 건물은 `center` 좌표를 쓴다(소수점 6자리). 이름은 `name:ko` → `name:en` → `name`.
- 주소는 `addr:full`, 없으면 `addr:street addr:housenumber, addr:city`. 사진은 `wikimedia_commons` 태그가 `File:`로 시작할 때만 `https://commons.wikimedia.org/wiki/Special:FilePath/{파일}?width=800`.
- 웹사이트, 전화, 이메일, 주소, 브랜드, `stars`, `internet_access`, `rooms` 태그가 하나도 없으면 기숙사·상가를 잘못 적은 곳이 많아 뺀다. 확인해 뺀 곳은 `OSM_EXCLUDED_IDS`.
- 등급: `stars` 태그가 1~5로 시작하면 그 숫자.
- 시설 태그: breakfast `breakfast`, pool `swimming_pool`, gym `gym|fitness_centre`, parking `parking`, laundry `laundry_service|laundry|washing_machine`, climate_control `air_conditioning`, elevator `elevator|lift`, kitchen `kitchen`, luggage_storage `luggage_storage`. 값 가운데 no가 아닌 것이 있으면 true, 모두 no면 false.
- wifi는 설문이 묻는 것이 무료 Wi-Fi라서 요금까지 본다: `internet_access == 'no'`이거나 `internet_access:fee == 'yes'`면 false, `internet_access`가 wlan·yes·wifi이고 fee가 no·customers면 true, 그 밖에는 넣지 않는다.
- 국내외 모두 `facilities`는 `Lodging.FACILITIES` 순서로 저장한다. 해외는 요금·인원을 모르므로 null.
- `source_id`는 `node/123`, `way/456` 모양. 화면에는 "© OpenStreetMap contributors"를 표시한다(F37).

##### 5. 주변 시설 거리 (`collect_lodgings nearby`)

- 숙소마다 가장 가까운 `transit`(railway station·halt·tram_stop·subway_entrance, highway bus_stop), `restaurants`(amenity restaurant·fast_food·food_court), `shops`(shop convenience·supermarket), `medical`(amenity hospital·clinic·doctors·pharmacy)까지의 직선거리(m).
- 응답을 작게 하려고 400m 안에서 먼저 찾고, 못 찾은 것만 3km로 넓힌다. 한 번에 도시 3곳씩 묻는다. 3km 안에도 없으면 `null`.
- 서비스(F36)는 이 값이 없으면 실시간으로 Overpass를 부르지 않고 "확인 필요"로 둔다.

##### 6. 테스트 (`places/test_lodgings.py`, 실제 API를 부르지 않음)

- 종류 코드 변환, 모텔·캠핑장 제외, 리조트 이름 규칙.
- 요금 숫자 정리와 1만 원 미만 버림, 가장 싼 객실, 시설 낱말과 "가능/불가".
- OSM: 정보 태그 없는 곳 제외, stars 등급, 시설 태그, 제외 번호.
- 15곳 한도, 고르는 순서(사진·자료·거리), 종류와 등급이 고르게.
- pk 유지, `--only`, 실패해도 그때까지 저장.
- 주변 거리 400m → 3km, 못 찾으면 null.

##### 7. 끝났는지 확인

- 국내 33개 도시 455곳, 해외 74개 도시 1,100곳, 합계 1,555곳(2026-12-23 기준).

---

### F09 여행지·관광지 목록

| 항목 | 내용 |
|---|---|
| 요구사항 | F09 여행지·관광지 목록 (우선순위 높음) |
| 먼저 할 프롬프트 | 00 기초 작업, F07(모델과 fixture) |
| API | 10 여행지 목록, 11 여행지 상세, 12 관광지 목록 |
| 화면 | `/places` 관광지 찾기 (`PlaceListView.vue` → `PlaceCatalog.vue`) |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

로그인하지 않아도 나라와 도시별로 여행지와 관광지를 볼 수 있게 한다. 검색어·분류 거르기는 F10, 상세는 F11에서 더하지만, 이 프롬프트에서 API 12와 목록 화면의 틀을 먼저 만든다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. API (`places/urls.py`, `config/urls.py`에 `path('api/v1/', include('places.urls'))`)

```python
urlpatterns = [
    path('destinations/', views.DestinationListView.as_view()),
    path('destinations/<int:pk>/', views.DestinationDetailView.as_view()),
    path('attractions/', views.AttractionListView.as_view()),
    path('attractions/<int:pk>/', views.AttractionDetailView.as_view()),
    path('attractions/<int:pk>/likes/', views.AttractionLikeView.as_view()),  # F12
]
```

모두 `AllowAny`, 읽기만 된다(POST 등은 405). 쪽 나누기는 settings의 `PageNumberPagination`, `PAGE_SIZE = 20` → 응답은 `{count, next, previous, results}`.

**API 10 `GET /api/v1/destinations/`** (`DestinationListView`)

- 응답 줄: `{id, name, country_code, image_url}` (`DestinationListSerializer`)
- `?country=JP`(대소문자 무시), `?q=도쿄`(이름 포함).
- `?order=popular`: `Count('attractions__likes')`로 관심 등록 수를 세어 0보다 큰 도시만 `-interests, name, pk` 순. 홈의 "인기 여행지"가 쓴다.

**API 11 `GET /api/v1/destinations/{id}/`** (`DestinationDetailSerializer`)

- `id, name, country_code, latitude, longitude, image_url, alert_level, daily_cost, best_months, tags, water, toilet, internet, nearby, country_cities`
- `nearby`: 근교 여행지(같은 나라 또는 묶인 지역, 도시 중심끼리 직선 100km 안). `country_cities`: 같은 나라(묶인 지역이면 그 지역)의 다른 모든 여행지. `?nights=N`이 있으면 다른 나라 도시는 그 박 수의 거리 한도 안만.
- 둘 다 가까운 순 `[{id, name, country_code, distance_km(반올림), sights}]`. `sights`는 그 도시의 맛집을 뺀 관광지 수.
- 계산은 `places/nearby.py`:
  - `NEARBY_KM = 100`, `STAY_KM = ((3, 500), (6, 1000))`(3박까지 500km, 6박까지 1,000km, 7박부터 같은 나라는 한도 없음), `ABROAD_KM = 1500`(7박부터 다른 나라 한도).
  - `REGIONS = {'홍콩·마카오': {'HK','MO'}, '유럽': {AT BE CH CZ DE DK ES FI FR GB GR HR HU IE IS IT LU MC NL NO PL PT SE SI SK}}`. 튀르키예는 도시 대부분이 아시아 쪽이라 넣지 않는다.
  - `region_codes(code)`, `stay_km(nights, abroad=False)`, `nearby_destinations(destination, km=NEARBY_KM, abroad_km=None)` → `[(거리, 여행지)]` 거리·pk 순, `schedule_destination_ids(destination)` → 여행지와 근교 여행지 번호(F20에서 일정에 넣을 수 있는 관광지 범위).
  - 거리는 F07의 `distance_km`.

**API 12 `GET /api/v1/attractions/`** (`AttractionListView`)

- `select_related('destination')`. 응답 줄: `{id, name, category, destination, destination_name, address, image_url, source, source_id}` (`AttractionListSerializer`, `destination_name = destination.name`).
- 이 프롬프트에서는 `?country=`(여행지 나라 코드, 대소문자 무시)와 `?destination=`만 만든다. `destination`은 숫자만, 18자리까지. 아니면 400 `{"destination": ["여행지 번호를 숫자로 보내 주세요."]}`(너무 긴 숫자는 DB가 처리하지 못한다).
- 순서는 모델 기본(`id`).

##### 2. 화면 `/places` (이름 `places`, 로그인 불필요)

`router/routes/places.js`에 `{ path: '/places', name: 'places', component: () => import('@/views/places/PlaceListView.vue') }`. `PlaceListView.vue`는 `<PlaceCatalog />`만 그린다. 관심 목록(F13)도 같은 부품을 `favorites`로 쓴다.

`PlaceCatalog.vue` (props `favorites: Boolean`, `places.css`를 가져온다)

- 머리(`header.atlas`): 작은 글 `PLACE EXPLORER`, 제목 `관광지 찾기`. 오른쪽에 `viewBox="0 0 390 110"` SVG 그림(노란 해 `#ffd475`, 겹친 산 `#b9d5bc`·`#80ad90`, 점선 길 `#315c48`, 끝에 빨간 깃발 `#db6541`)과 `<BerryCat curious />`. 그림은 `aria-hidden`.
- 나라·도시 목록: 화면이 열리면 API 10을 `next`가 없을 때까지 모두 받는다. 나라는 `new Intl.DisplayNames(['ko'], { type: 'region' })`로 한국어 이름을 만들고 가나다순(`localeCompare(…, 'ko')`). 도시 select는 고른 나라의 도시만. 실패하면 `나라와 도시를 불러오지 못했습니다.` + `다시 시도` 버튼.
- 거르기 form(`.place-filters`): `나라`(`모든 나라`), `도시`(`모든 도시`). 나라를 바꾸면 도시를 비우고 바로 다시 찾는다. 도시를 고르면 바로 찾는다. (분류와 이름 검색은 F10)
- 주소의 `?destination=숫자`가 바뀌면 나라를 비우고 그 도시로 거른다(홈·추천 화면에서 넘어올 때).
- 관광지 불러오기: `watch([filters, page, reload])`에서 `AbortController`로 이전 요청을 끊고 `client.get('/attractions/', { params: { ...filters, page } })`.
  - 불러오는 중 `관광지를 불러오는 중입니다.`(role status)
  - 실패 `관광지를 불러오지 못했습니다.` + `다시 시도`(`reload += 1`)
  - 2쪽 이상에서 404면 한 쪽 앞으로.
- 결과: `관광지 <strong>1,234</strong>곳`(`toLocaleString('ko-KR')`, `ref="resultsStart" tabindex="-1" role="status"`). 0개면 F10의 안내.
- 카드 목록 `ul.place-grid`(`grid-template-columns: repeat(auto-fill, minmax(min(100%, 295px), 1fr))`, 간격 24px). 카드마다:
  - `<PlacePhoto :place>`(F11; 아직 없으면 사진과 "사진 확인 필요"만)
  - `.place-meta`: `<span>{분류}</span> {도시}`
  - `h2` 안에 상세로 가는 `RouterLink`(`place-detail`, F11)
  - 주소, 없으면 `확인 필요`
- 아래에 `<PageNavigation :page :count @page="changePage" />`. `changePage = usePageChange((number) => { page.value = number })`(쪽을 바꾸면 결과 첫 줄로 스크롤, 00 기초 작업).
- 사진은 16:10(`aspect-ratio: 16/10; object-fit: cover; background: #e7efe8`).

##### 3. 테스트

`places/tests.py`

- 여행지 목록이 로그인 없이 되고, `country`·`q`로 걸러진다. 상세에 모든 필드가 있고, 없는 번호는 404 한국어 문구. 쓰기는 405.
- `order=popular`: 관심 수를 모두 세고 관심이 없는 도시는 빠진다.
- 관광지 목록: 로그인 없이, `country`와 `destination`이 함께 걸러지고, 잘못된 `destination`은 400, 20개씩 쪽이 나뉜다.
- 빈 값은 빈 채로 온다(모르는 값을 지어내지 않음).

`nearby`와 `country_cities`는 여행 앱의 테스트가 확인한다.

- `trips/test_day_trip.py`: `test_nearby_is_same_country_within_100km`, `test_nearby_places_only_when_asked`(근교 당일치기를 고를 때만 근교 관광지를 넣고, 근교 맛집은 빼기).
- `trips/test_regions.py`: `test_regions`, `test_distance_limit_follows_nights`, `test_nearby_crosses_border_in_region`(묶인 지역, 예: 유럽), `test_stay_city_list_uses_nights`.
- `trips/test_stays.py`: `test_destination_lists_same_country_cities`.

##### 4. 끝났는지 확인

- `/places`에서 나라를 고르면 도시 목록이 줄고, 도시를 고르면 그 도시 관광지만 20개씩 보인다.

---

### F10 관광지 검색·분류

| 항목 | 내용 |
|---|---|
| 요구사항 | F10 관광지 검색·분류 (우선순위 높음) |
| 먼저 할 프롬프트 | F09 |
| API | 12 관광지 목록 (`category`, `q`, `region` 거르기) |
| 화면 | `/places`의 거르기 form, 결과가 없을 때 안내 |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

F09에서 만든 관광지 목록에 이름 검색과 분류 거르기, 국내·해외 거르기를 더한다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. API 12에 더할 것 (`places/views.py`)

```python
def filter_region(queryset, region):
    if region == 'domestic':
        return queryset.filter(destination__country_code__iexact='KR')
    if region == 'overseas':
        return queryset.exclude(destination__country_code__iexact='KR')
    if region:
        raise ValidationError({'region': ['domestic 또는 overseas를 선택해 주세요.']})
    return queryset
```

- `AttractionListView.get_queryset`: `filter_region(...)`을 먼저 하고, 그다음 `country`, `destination`(F09), `category`(정확히 같음), `q`(`name__icontains`). 값은 모두 `.strip()`하고 빈 값은 무시한다. 여러 조건은 함께 걸린다.
- 쪽 나누기 전에 거르므로 `count`가 거른 뒤의 개수다.
- `filter_region`은 관심 목록(F13, API 16)에서도 쓴다.

##### 2. 화면 (`PlaceCatalog.vue`, `favorites`가 아닐 때만)

- 분류 상수 `const categories = ['휴식', '맛집', '자연', '문화', '쇼핑', '활동']`.
- form `.place-filters`(`@submit.prevent="applyFilters"`)에 F09의 나라·도시 다음으로:
  - `분류` select: `모든 분류` + 6개. 바꾸면 바로 `applyFilters`.
  - `관광지 이름` `<input type="search" placeholder="관광지 이름으로 검색">`
  - `검색` 버튼(`class="primary"`).
- `applyFilters()`는 `filters = { country, destination, category, q: search.trim() }`로 바꾸고 `page = 1`. 검색어는 버튼이나 Enter로만 적용한다(글자마다 요청하지 않음).
- 결과가 0개면 `검색 결과가 없습니다. 다른 검색어나 분류를 선택해 보세요.`
- 각 카드의 `.place-meta` 앞 `<span>`에 분류를 배지로 보인다.

##### 3. 테스트

- `category`와 `q`와 `country`가 함께 걸린다.
- `region=domestic`은 KR만, `overseas`는 KR을 뺀 곳. 다른 값은 400 `domestic 또는 overseas를 선택해 주세요.`
- `region`을 쪽 나누기 전에 걸러 `count`가 맞다.
- 대소문자가 다른 이름도 찾는다.

##### 4. 끝났는지 확인

- "궁"을 검색하면 이름에 "궁"이 있는 곳만, 분류 "자연"을 고르면 자연만 보인다. 없는 이름이면 안내 문구가 보인다.

---

### F11 관광지 상세 보기

| 항목 | 내용 |
|---|---|
| 요구사항 | F11 관광지 상세 보기 (우선순위 높음), NF07 데이터 이용 조건(출처 표시) |
| 먼저 할 프롬프트 | F09. 지도는 F25, 해외 영업시간은 F40, 후기 게시글은 F30에서 완성된다 |
| API | 13 관광지 상세 |
| 화면 | `/places/:id` (`PlaceDetailView.vue`), `PlacePhoto.vue`, `commonsCredit.js` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

관광지의 사진, 주소, 영업시간, 위치, 다녀온 사람의 후기를 보여 준다. 사진과 데이터의 출처를 이용 조건에 맞게 표시한다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. API 13 `GET /api/v1/attractions/{id}/` (`AllowAny`)

`AttractionDetailSerializer`:

- 필드: `id, name, category, destination, destination_name, country_code(destination.country_code), address, latitude, longitude, open_hours, image_url, liked, source, source_id, reviews`
- `liked`: 로그인했고 내가 관심 등록했으면 true. 다른 사람의 관심은 보이지 않는다.
- `reviews`: 이 관광지가 일정에 있는 여행에 연결된 "후기" 게시글(F30). 그 여행의 주인이 쓴 글만.
  ```python
  Post.objects.filter(
      category='후기', trip__schedules__attraction=attraction, user_id=F('trip__user_id'),
  ).order_by('-created_at', '-pk').values(
      'id', 'title', 'rating', 'created_at', nickname=F('user__nickname'),
  ).distinct()
  ```
  같은 장소를 여러 번 방문했어도 후기 한 건만. 아이디나 여행 조건 같은 개인정보는 넣지 않는다. (community 앱이 아직 없으면 빈 목록을 돌려주고, F27에서 이 코드를 넣는다.)
- 없는 번호는 404 "찾을 수 없습니다. 이미 삭제되었거나 주소가 잘못되었을 수 있습니다."

##### 2. 사진과 출처 `PlacePhoto.vue` (props `place`, emit `image-error`)

- `<figure class="place-photo">` 안에 `<img loading="lazy" :alt="place.name">`. 주소가 없거나 불러오지 못하면 `<div class="place-photo-empty"><slot name="empty">사진 확인 필요</slot></div>`. 주소가 바뀌면 실패 상태를 지운다.
- `figcaption` 두 줄:
  - `데이터 출처`: `source`가 Wikidata이고 `source_id`가 `Q숫자`면 `https://www.wikidata.org/wiki/{Q}` 링크 `Wikidata`, 아니면 출처 글자, 없으면 `확인 필요`.
  - `사진 출처`: 위키미디어 공용 사진이면 `Wikimedia Commons`(파일 페이지 링크) + ` · {작가}` + ` · {라이선스}`(라이선스 주소가 있으면 링크). 작가·라이선스를 확인하지 못하면 ` · 작가·라이선스 확인 필요`. 주소가 `.visitkorea.or.kr`이거나 출처가 TourAPI면 `한국관광공사`(공공누리). 그 밖에는 `확인 필요`. 점(` · `)은 복사하거나 화면 낭독기로 읽어도 나뉘도록 글자로 넣는다.
- Wikidata 관광지라도 사진을 TourAPI로 채운 곳이 있어 사진 주소로도 판단한다.

`commonsCredit.js` (서버에 저장하지 않고 화면을 쓰는 동안만 기억):

- `commonsFileName(imageUrl)`: `commons.wikimedia.org/wiki/Special:FilePath/{파일}` 또는 `upload.wikimedia.org/wikipedia/commons/...`(thumb이면 끝에서 두 번째 조각)에서 파일 이름을 꺼낸다. `decodeURIComponent` 후 `_`를 공백으로. 아니면 빈 글자.
- `commonsFilePage(name)` → `https://commons.wikimedia.org/wiki/File:` + 인코딩한 이름(공백은 `_`).
- `createCreditLoader({ request = fetch })`: 같은 때 그려지는 사진을 `setTimeout(0)`으로 모아 한 번에 묻는다. 한 번에 50개, 제목 길이 합 3,000자까지 나눔. `https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&origin=*&redirects=1&prop=imageinfo&iiprop=extmetadata&iiextmetadatafilter=Artist|Attribution|LicenseShortName|LicenseUrl&titles=File:...`. `normalized`와 `redirects`를 3번까지 따라간다. 실패하면 null을 주고 기억에서 지워 다음에 다시 묻는다.
- `creditFromMetadata(meta)` → `{author: Attribution 또는 Artist의 글자만, license: LicenseShortName, licenseUrl: http를 https로 바꾼 안전한 주소}`. 작가와 라이선스가 둘 다 없으면 null.
- `text(value)`: HTML에서 글자만(`DOMParser`, 없으면 태그 제거). `secureUrl(value, host)`: 아이디·비밀번호가 없는 https 주소만. `shortAuthor(author, max = 60)`: 공백을 정리하고 60자를 넘으면 59자 + `…`.
- `export const loadCommonsCredit = createCreditLoader()`.

##### 3. 상세 화면 `/places/:id` (이름 `place-detail`, 로그인 불필요)

- 맨 위 `← 관광지 목록` 링크(`places`).
- `GET /attractions/{인코딩한 id}/`를 `watch([endpoint, reload])`와 `AbortController`로 부른다. 불러오는 중 `관광지를 불러오는 중입니다.`, 404면 `관광지를 찾을 수 없습니다.`, 그 밖은 `관광지를 불러오지 못했습니다.` + `다시 시도`.
- `.place-meta`(`<span>{분류}</span> {도시}`), `h1` 이름.
- 두 칸 `.place-detail`(`repeat(auto-fit, minmax(min(100%, 360px), 1fr))`):
  - 왼쪽: `<PlacePhoto>`, 관심 버튼(F12), `<AddToTrip>`(F13).
  - 오른쪽 `.visit-panel` `h2 방문 정보`의 `dl`:
    - `주소`: 없으면 `확인 필요`
    - `영업시간`: 국내는 `open_hours`(줄바꿈 유지), 없으면 `확인 필요`. 해외이고 위치가 있으면 F40의 `<GoogleHours :name :location :fallback="open_hours">`.
    - `위치`: 위도 −90~90, 경도 −180~180의 유한한 숫자일 때만 F25의 `<PlaceMap>`과 `지도에서 보기` 새 탭 링크(`target="_blank" rel="noopener noreferrer"`). 국내는 `https://map.naver.com/p?c={경도},{위도},15,0,0,0,dh`(이름으로 찾으면 같은 이름의 다른 곳이 열릴 수 있어 좌표로), 해외는 `https://www.google.com/maps/search/?api=1&query={위도},{경도}`. 위치가 없으면 `확인 필요`.
- 아래 `section.reviews` `h2 이곳을 일정에 담은 여행 후기`: 없으면 `아직 등록된 여행 후기가 없어요.`, 있으면 글마다 `/community/{id}` 링크와 `{별명 또는 '여행자'} · 여행 별점 {별점 또는 '미입력'}`.

##### 4. 테스트

- 백엔드: 로그인 없이 상세, `liked`는 내 관심만, 없는 번호 404, 후기는 그 여행의 주인이 쓴 "후기"만 한 번씩 오고 아이디·여행 조건이 없다.
- 프론트(`commonsCredit.test.js`, `node:test`): 파일 이름 꺼내기(FilePath, upload, thumb, 잘못된 주소), 파일 페이지 주소, 메타데이터에서 작가·라이선스, http 라이선스 주소를 https로, 위험한 주소 거절, 작가 줄이기, 묶어 묻기와 50개 나누기, normalized·redirects 따라가기, 실패 후 다시 묻기.

##### 5. 끝났는지 확인

- 국내 관광지 상세에 "사진 출처 한국관광공사", 해외 Wikidata 관광지에 "Wikimedia Commons · 작가 · CC BY-SA 4.0"처럼 보인다.

---

### F12 관심 등록·취소

| 항목 | 내용 |
|---|---|
| 요구사항 | F12 관심 등록·취소 (우선순위 높음) |
| 먼저 할 프롬프트 | F11, F02(로그인 후 원래 화면으로 돌아오기) |
| API | 14 관심 등록, 15 관심 취소 |
| 화면 | 관광지 상세의 `관심 등록`/`관심 취소` 버튼 |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

관심 있는 관광지를 저장하고 취소한다. 로그인하지 않았으면 로그인 화면으로 보내고, 로그인한 뒤 원래 관광지 화면으로 돌아오게 한다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 `AttractionLike` (`places/models.py`)

```python
class AttractionLike(models.Model):
    """관심 관광지"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='attraction_likes')
    attraction = models.ForeignKey(Attraction, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField('등록한 때', auto_now_add=True)

    class Meta:
        ordering = ['-id']
        constraints = [models.UniqueConstraint(fields=['user', 'attraction'], name='unique_attraction_like')]
```

회원을 지우면 관심도 지워진다.

##### 2. API (`AttractionLikeView`, `IsAuthenticated`)

- **API 14 `POST /api/v1/attractions/{id}/likes/`**: `get_or_create`. 새로 만들면 201, 이미 있으면 200. 응답 `{"attraction": id, "liked": true}`. 두 번 눌러도 한 번만 저장된다.
- **API 15 `DELETE /api/v1/attractions/{id}/likes/`**: 내 관심만 지운다. 없어도 204.
- 없는 관광지는 404. 로그인하지 않으면 401.
- 업적 API 55(F43)는 `user.attraction_likes.count()`를 `likes`로 쓴다.

##### 3. 화면 (`PlaceDetailView.vue`의 `.place-actions`)

- 로그인했으면 `button.primary`: 저장 중 `처리 중`, `liked`면 `관심 취소`, 아니면 `관심 등록`. 저장 중에는 막는다.
- `toggleLike()`: 그때의 관광지 객체를 잡아 두고 `liked`에 따라 `client.delete(url)` 또는 `client.post(url)`. 끝났을 때 화면이 같은 관광지일 때만 `liked`를 뒤집는다(다른 관광지로 넘어간 뒤 늦게 온 응답을 무시). 실패하면 `관심 상태를 변경하지 못했습니다. 다시 시도해 주세요.`(role alert).
- 로그인하지 않았으면 같은 모양의 링크 `관심 등록` → `{ name: 'login', query: { redirect: route.fullPath } }`. 로그인 화면(F02)은 `returnTo`로 안전한 내부 주소일 때만 그 주소로 돌아온다.
- 로그인했으면 옆에 `관심 관광지 목록` 링크(`likes`).

##### 4. 테스트

- 로그인 없이 POST·DELETE는 401.
- 등록 201 → 다시 등록 200(한 줄만) → 상세의 `liked` true → 취소 204 → `liked` false.
- 다른 회원의 관심은 지워지지 않고, 내 상세에도 보이지 않는다.
- 같은 회원·관광지 두 줄은 DB 제약으로 막힌다.

##### 5. 끝났는지 확인

- 로그아웃한 채 상세에서 `관심 등록`을 누르면 로그인 화면으로 가고, 로그인하면 그 관광지 화면으로 돌아온다.

---

### F13 관심 목록 보기

| 항목 | 내용 |
|---|---|
| 요구사항 | F13 관심 목록 보기 (우선순위 높음) |
| 먼저 할 프롬프트 | F12. "내 일정에 추가"는 F14(여행)와 F20(일정 추가 API 27)이 있어야 저장된다 |
| API | 16 관심 목록, 18 내 여행 목록, 27 일정 추가 |
| 화면 | `/likes` 관심 관광지 (`LikeListView.vue`), `AddToTrip.vue` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

저장한 관광지를 모아 보고, 그 관광지를 내 여행 일정에 바로 넣을 수 있게 한다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. API 16 `GET /api/v1/accounts/me/likes/` (`IsAuthenticated`)

- `accounts/urls.py`에 `path('me/likes/', MyAttractionListView.as_view(), name='likes')`. 뷰는 `places/views.py`에 둔다.
- `Attraction.objects.select_related('destination').filter(likes__user=request.user).order_by('-likes__id')` → 최근에 등록한 순. `?region=domestic|overseas`는 F10의 `filter_region`.
- 응답은 F09의 `AttractionListSerializer`, 20개씩.

##### 2. 화면 `/likes` (이름 `likes`, `meta: { requiresAuth: true }`)

`LikeListView.vue`는 `<PlaceCatalog favorites />`만 그린다. `PlaceCatalog.vue`에서 `favorites`일 때:

- API 10을 부르지 않고, 나라·도시·분류 거르기 form을 보이지 않는다. 주소의 `?destination=`도 무시한다.
- 머리: `MY COLLECTION` / `관심 관광지`. 배경 `linear-gradient(110deg, #fbeadf, #fff2cf)`.
- 그 아래 `.collection` 줄: `저장한 장소를 내 여행 일정에 추가해 보세요.`와 `관광지 더 찾기 →`(`places`).
- 목록 주소는 `/accounts/me/likes/`. 0개면 `저장한 관광지가 없습니다.`
- 카드 오른쪽 위에 책갈피 `♥`(`.bookmark`: 흰 글자, 배경 `#ad4940`, `clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 80%, 0 100%)`).
- 주소 아래 점선, 그 아래 `<AddToTrip :place>`(버튼은 가득 찬 너비, 배경 `var(--pine)`, 흰 글자)와 `관심 취소` 버튼(`aria-label="{이름} 관심 취소"`, 글자 `#934340`).
  - 누르면 `client.delete('/attractions/{id}/likes/')`. 누르는 동안 그 카드는 `취소 중`, 모든 취소 버튼과 쪽 버튼을 막는다.
  - 성공하면 그 쪽의 마지막 하나를 지운 것이고 2쪽 이상이면 한 쪽 앞으로, 아니면 다시 불러온다.
  - 실패하면 `관심 등록을 취소하지 못했습니다. 다시 시도해 주세요.`

##### 3. `AddToTrip.vue` (관심 목록 카드와 관광지 상세에서 씀)

- 로그인하지 않았으면 `로그인하고 내 일정에 추가` 링크(`login`, `redirect: route.fullPath`).
- 로그인했으면 `내 일정에 추가` / `닫기` 버튼(`aria-expanded`). 열 때:
  - API 18 `/trips/`를 `next`가 없을 때까지 받아, 이 관광지의 도시를 여행지로 고른 여행(`t.destination === place.destination`) 또는 숙소를 옮기며 묵는 도시에 이 도시가 있는 여행(`t.cities.includes(place.destination_name)`, F38)만 남긴다.
  - 받는 동안 `내 여행을 찾고 있어요.`. 실패하면 `accountError(e, '여행 목록을 불러오지 못했습니다.')`(F01의 도우미).
  - 맞는 여행이 없으면 `{도시}을 여행지로 선택한 여행이 없어요.`와 `여행 만들기` 링크(`/trips/new`).
- form(`fieldset`의 `legend`는 관광지 이름):
  - `내 여행` select: `{제목} · {시작일}`. 바꾸면 날짜를 그 여행의 시작일로, 시각을 비운다.
  - `방문 날짜` `type="date"`, `min`=시작일, `max`=종료일, 필수.
  - `시작`, `종료` `type="time"`, 필수.
  - `일정 저장`(`primary`).
- 저장: 시작 ≥ 종료면 `종료 시각은 시작 시각보다 늦어야 합니다.`. 맞으면 API 27 `POST /trips/{id}/schedules/`에 `{attraction, date, start_time, end_time}`. 실패하면 `accountError(e, '일정을 추가하지 못했습니다.')`(서버가 보낸 이유, 예: 시간이 겹침).
- 성공하면 닫고 `{여행 제목}에 추가했어요.` + `일정 보기`(`trip-schedule`) 링크.

##### 4. 테스트

- 백엔드: 로그인 없이 401. 내 관심만 최근 순으로. `region`이 걸린다. 다른 사람의 관심은 보이지 않는다.
- 프론트 빌드가 통과한다.

##### 5. 끝났는지 확인

- 관심 목록에서 관광지를 그 도시 여행 일정에 넣으면 일정 화면에 보이고, 관심 취소하면 목록에서 사라진다.

---

### F14 여행 조건 입력 (게임형 6단계 설문)

| 항목 | 내용 |
|---|---|
| 요구사항 | F14 여행 조건 입력 (우선순위 높음). 설문 40문항은 `docs/spec.md` 3번, 입력 규칙은 4번 |
| 먼저 할 프롬프트 | 00, 00b 베리 캐릭터, F04 프로필, F09·F10(관광지 찾기) |
| API | 17 여행 생성, 18 내 여행 목록, 19 여행 상세, 20 여행 수정, 21 여행 삭제 |
| 화면 | `/trips/new` (`TripNewView.vue`), 홈에서 여는 몰입형 설문(`AdventureJourney.vue`), `SurveyQuestion.vue`, `AttractionPicker.vue` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

회원이 여행 조건을 6단계로 입력한다. 이미 정한 여행지·관광지·숙소·일정이 있으면 먼저 묻고, 나머지는 건너뛸 수 있는 선택 설문으로 받는다. 홈에서 시작하면 베리가 길을 따라 걸어 내려가며 묻는 게임 같은 화면이 된다. 설문 답(`preferences`)은 본인에게만 보여 주고 공개 코스·게시글·복제에는 넣지 않는다. 알레르기·종교는 이 설문에서 묻지 않는다(F05). 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 (`trips/models.py`, 이 프롬프트에서 만드는 것)

`Trip` (`ordering=['-id']`, `days` 속성 = 종료일 − 시작일 + 1)

| 필드 | 타입 |
|---|---|
| user | FK AUTH_USER_MODEL, CASCADE, related_name `trips` |
| destination | FK Destination, SET_NULL, null, related_name `trips` |
| lodging | FK Lodging, SET_NULL, null, related_name `+` (본인에게만) |
| copied_from | FK self, SET_NULL, null, related_name `copies` (F32) |
| title | CharField 100 |
| purpose | CharField 20, choices `PURPOSES = [*Attraction.CATEGORIES, '상관없음']` |
| start_date, end_date | DateField |
| people | PositiveInteger, `MinValueValidator(1)` |
| budget | PositiveInteger, null (전체 예산, 원) |
| transport | CharField 20, choices `['대중교통', '렌터카', '도보 위주', '상관없음']`, 기본 상관없음 |
| need_water, need_toilet, need_internet | PositiveSmallInteger 기본 0, `MaxValueValidator(2)` (0 상관없음, 1 고려하면 좋음, 2 중요) |
| is_public | Boolean 기본 False (F31) |
| preferences | JSONField dict (추가 목적과 Q13~Q41) |
| wanted_attractions | M2M Attraction through `TripAttraction`, related_name `+` |
| excluded_attractions | M2M Attraction, blank, related_name `+`, verbose "뺀 관광지" (일정에서 지운 곳, F19) |

`TripAttraction(trip, attraction)`, `ordering=['id']`, `UniqueConstraint(['trip','attraction'], name='unique_trip_attraction')`.

숙소 구간 `TripStay`, 추천 결과, 일정, 의견 모으기 모델은 뒤의 프롬프트(F38, F15, F20, F24)에서 만든다.

##### 2. 선택 설문 검사 (`trips/preferences.py`)

- `StrictIntegerField`: bool이나 `"3"`, `3.0`을 받지 않고 정수만.
- `ChoiceListField(choices)`: 배열만(`배열로 보내 주세요.`), 보기 밖 값은 `{보기를 ", "로 이은 것} 중에서 골라 주세요.`, 같은 값 두 번은 `같은 값을 두 번 고를 수 없습니다.`. 상관없음은 빈 배열.
- `LodgingAnchorField`: 키가 정확히 `name`, `address`(`숙소 이름과 주소를 보내 주세요.`), 둘 다 공백 제거 후 비면 `숙소 이름과 주소를 모두 적어 주세요.`, 200자 초과면 `숙소 이름과 주소는 200자까지 적을 수 있습니다.`
- 숫자 문항 오류: `{min} 이상의 정수를 입력하세요.` 또는 `{min}~{max}의 정수를 입력하세요.`
- `PreferencesSerializer` 필드(모두 선택):
  - `extra_purposes` 여러 개(6분류)
  - 안전 중요도 0~2: `general_safety`, `night_safety`, `lodging_area_safety`, `medical_access`
  - 숙소 위치: `lodging_status`(정했어요/아직이에요/상관없음), `lodging_anchor`, 중요도 `city_center`, `attractions_nearby`, `transit_nearby`, `restaurants_nearby`, `shops_nearby`, `neighborhood`(조용한 지역/번화가/상관없음)
  - 숙소 수준: `lodging_types`(Lodging.KINDS 여러 개), `lodging_grade`(실속형/표준형/고급형/상관없음), 중요도 `lodging_cleanliness`, `room_comfort`, `noise_control`, `value_for_money`, `nightly_lodging_budget`(0 이상, null 가능), `lodging_facilities`(Lodging.FACILITIES 여러 개)
  - 위생: `restaurant_hygiene`
  - 일정 선호: `walk_limit_minutes`(1 이상, null), `daily_travel_limit_minutes`(1~1440, null), `crowd_preference`(혼잡한 곳 피하기/한산한 시간대 선호/상관없음), `meal_preferences`(현지 음식/한식/채식 메뉴/간단한 식사/맛집 중심), `pace`(여유롭게/보통/알차게/상관없음), `accessibility`(계단 피하기/엘리베이터 또는 경사로 우선), `hard_requirements`(`medical_15min`, `lodging_elevator`), `day_trip`(넣기/넣지 않기/숙소 옮기기/상관없음)
- 모르는 키는 `{키: ['없는 설문 항목입니다.']}`. `lodging_anchor`는 `lodging_status == '정했어요'`일 때만(`숙소를 정했을 때만 적을 수 있습니다.`).
- 답하지 않은 문항은 키를 넣지 않는다. 응답도 저장한 그대로 돌려준다.

`trips/dates.py`: `today()`는 `timezone.localdate()`(서울 시간, 테스트에서 바꿔 끼움). `check_start(start)`: 지난 날이면 `{'start_date': ['출발일이 이미 지났습니다. 오늘(YYYY-MM-DD)이나 그 뒤의 날짜를 다시 골라 주세요.']}`. 오늘 출발은 된다.

##### 3. API (`trips/urls.py`, `config/urls.py`에 include)

`IsTripOwner`(`message = '내 여행이 아닙니다.'`, `trip.user_id == request.user.pk`) → 남의 여행은 403.

- **17 `POST /api/v1/trips/`**, **18 `GET /api/v1/trips/`** (`TripListView`, ListCreate). 목록은 내 여행만 `-id` 순, `annotate(schedule_count=Count('schedules'))`(개수를 세면 기본 정렬이 빠지므로 `.order_by('-id')`를 다시 적는다). 목록 줄 `TripListSerializer`: `id, title, destination, destination_name, cities(묵는 도시 이름 목록, F38), start_date, end_date, people, is_public, schedule_count`. **답(`preferences`)은 목록에 없다.**
- **19 GET, 20 PATCH, 21 DELETE `/api/v1/trips/{id}/`** (`TripDetailView`, `http_method_names = ['get','patch','delete','head','options']`, PATCH는 `select_for_update` + `transaction.atomic`).

`TripSerializer` (정수 모델 필드는 `StrictIntegerField`로):

- 읽기 필드: `id, title, purpose, start_date, end_date, people, budget, transport, destination, destination_name, country_code, lodging, lodging_name, lodging_location({lat,lng} 또는 null), lodging_address, stays(F38), wanted_attractions, excluded_attractions, need_water, need_toilet, need_internet, is_public, preferences, copied_from(읽기 전용)`. 쓰기 전용 `stay_plan`(F38).
- `title`은 선택. 오류 `여행 이름을 입력해 주세요.`, `여행 이름은 100자까지 쓸 수 있습니다.`. 비우고 만들면 서버가 `"{도시} 여행"`, 도시가 없으면 `"{시작일} 여행"`. 이름을 따로 정하지 않은 여행은 여행지를 바꾸면 이름도 다시 만든다.
- 검사:
  - 종료일 < 시작일 → `{'end_date': ['종료일은 시작일보다 빠를 수 없습니다.']}`. 당일치기(같은 날)는 된다.
  - 출발일을 새로 고를 때만 `check_start`. 이미 떠난 여행도 출발일을 그대로 두면 다른 조건은 고칠 수 있다.
  - 고칠 때 저장된 일정이 새 기간 밖이면 `{'start_date': '저장된 일정이 새 여행 기간을 벗어납니다.'}`. 여행지를 바꿨는데 일정에 다른 도시(근교 제외) 관광지가 있으면 `{'destination': '저장된 일정에 다른 여행지의 관광지가 있습니다.'}`.
  - 대표 목적을 추가 목적에 넣으면 `{'preferences': {'extra_purposes': ['대표 목적은 추가 목적으로 고를 수 없습니다.']}}`.
  - 가고 싶은 관광지: 여행지를 골랐으면 그 도시(숙소를 옮기면 고른 도시들)의 관광지만 → 아니면 `{'wanted_attractions': ['여행지로 고른 {도시들}의 관광지만 고를 수 있습니다.']}`. 여행지를 안 골랐는데 관광지가 여러 도시에 있으면 `{'destination': ['고른 관광지가 여러 도시에 있습니다. 여행할 도시를 하나 골라 주세요.']}`, 한 도시면 그 도시를 여행지로 정한다.
  - 숙소를 고르면 여행지의 숙소여야 한다(`여행지에 있는 숙소를 골라 주세요.`). 공개는 F31.
- 만들 때: 회원이 숙소를 정했고(`lodging_status == '정했어요'`) 적은 숙소 이름이 그 도시의 수집 숙소 이름과 같으면(띄어쓰기·대소문자 무시) 그 숙소를 `lodging`으로(`stays.own_lodging`). 적은 이름과 주소는 밖으로 보내지 않는다.
- 고칠 때: 추천 점수에 쓰는 값(`purpose, start_date, end_date, people, budget, transport, need_water, need_toilet, need_internet`)이나 `day_trip`이 바뀌면 여행지 추천 결과를 지운다. `destination, people, preferences`나 가고 싶은 관광지가 바뀌면 숙소 추천 결과를 지운다. 여행지를 바꾸면 숙소와 숙소 구간을 지운다. 지웠던 관광지를 다시 가고 싶은 곳으로 고르면 `excluded_attractions`에서 꺼낸다.
- 삭제는 204. 일정·추천·구간이 함께 지워진다.

##### 4. 프론트 공통 파일

`router/routes/trips.js`(모두 `requiresAuth`): `/trips`(trips), `/trips/new`(trip-new), `/trips/:id/recommend`, `/trips/:id/lodging`, `/trips/:id/schedule`, `/trips/:id/votes`, `/votes/:token`(vote-board).

`views/trips/survey.js` (문항 정의, 서버와 같은 이름):

- `ANY = '상관없음'`, `PURPOSES`, `TRANSPORTS`, 중요도 보기 `[{0,'상관없음'},{1,'고려하면 좋음'},{2,'중요'}]`.
- 만들기 함수 `level(key, name, text)`, `one(key, name, text, choices)`, `many(key, name, text, choices, none = ANY)`, `number(key, name, text, {unit, none, min, max})`. `name`은 추천 결과에 답을 보일 때 쓰는 짧은 이름.
- `NEEDS`(Q08~Q10): `need_water` "안전한 식수와 수질이 얼마나 중요한가요?", `need_toilet` "화장실 청결이 얼마나 중요한가요?", `need_internet` "인터넷과 통신 환경이 얼마나 중요한가요?"
- `LODGING_STATUS` "숙소를 정했나요?" [정했어요, 아직이에요, 상관없음]. `FIXED_SCHEDULE` "이미 정한 일정이 있나요?" [없음, 일부, 전부] — 답은 저장하지 않고 다음 화면만 정한다.
- `CARDS` 6장(`lodging: true`인 카드는 숙소를 정했으면 접어 둔다):
  - `치안과 의료`: general_safety "여행지의 전반적인 치안이…", night_safety "야간 활동과 이동의 안전이…", lodging_area_safety "숙소 주변 치안이…", medical_access "병원과 약국 접근성이…"
  - `숙소 위치`(help "숙소에서 걸어서 15분 안에 갈 수 있는 곳을 묻습니다."): city_center "도심·중심지가 가까운 것이 중요한가요?", attractions_nearby "주요 관광지가…", transit_nearby "지하철역·버스 정류장이…", restaurants_nearby "식당가가…", shops_nearby "편의점·마트가…", neighborhood "어떤 주변 환경을 선호하나요?"
  - `숙소 수준`: lodging_types "선호하는 숙소 유형은 무엇인가요?", lodging_grade "어느 정도의 숙소 수준을 원하나요?", lodging_cleanliness "객실·침구·공용 공간의 위생과 청결이…", room_comfort "객실 크기와 쾌적함이…", noise_control "방음과 낮은 객실 소음이…", value_for_money "가격 대비 시설과 서비스 만족도가…", nightly_lodging_budget "전체 일행의 1박 숙소 희망 예산은 얼마인가요?"(원, 없음 "미정", min 0)
  - `숙소 시설`: lodging_facilities, 보기 `{value:'wifi', label:'무료 Wi-Fi'}`, 조식, 수영장, 헬스장, 주차장, 세탁 시설, 냉난방 시설, 엘리베이터, 주방 및 취사 시설, 짐 보관 서비스
  - `식당 위생`: restaurant_hygiene
  - `일정 선호`: walk_limit_minutes "한 번에 최대 몇 분까지 걷기 괜찮나요?"(분, min 1), daily_travel_limit_minutes "하루 이동 시간은 최대 몇 분이 좋나요?"(1~1440), crowd_preference, meal_preferences, pace(라벨 "여유롭게(휴식 넉넉히)", "알차게(휴식 짧게)"), accessibility, hard_requirements(라벨 "숙소에서 도보 15분 이내 병원 또는 약국", "숙소 엘리베이터", 없음 보기 "없음"), day_trip "한 도시만 다닐까요, 다른 도시도 함께 다닐까요?"(라벨 "근교 당일치기 넣기(100km 안, 관광지가 모자라면 근교로 채움)", "숙소를 옮기며 여러 도시 다니기(같은 나라, 유럽과 홍콩·마카오는 이웃 나라도. 여행이 길수록 먼 도시까지)", "한 도시만")
- `optionsOf(question)`: 보기를 `{value, label}`로. `describeAnswers(preferences)`: "치안: 중요", "1박 숙소 예산: 150,000원"처럼. 상관없음·0·빈 값은 뺀다(추천 화면 F17에서 씀).

`surveyProgress.js`:

- `required = [['destination','stay_plan'], ['purpose'], ['start_date','end_date','stay_nights','people']]` (1~3단계 필수).
- `stageErrors(index, missing, decided)`: 그 단계의 빠진 항목. 1단계에서 "아직 못 정했어요"(`decided === false`)는 올바른 답.
- `unlockedStage(reached, missing, decided)`: 빠진 것이 있는 첫 단계와 지금까지 간 단계 중 작은 값.
- `surveyDetailProgress(form, preferences, wantedCount)`: 구체적으로 답한 조건 수 / 전체. 숙소가 필요 없는 여행(F14 `needsLodging` 거짓)은 숙소 카드와 `lodging_area_safety`를 뺀다. 상관없음·0은 답으로 치지 않는다. `level`은 3분의 1 미만 `basic`, 3분의 2 미만 `learning`, 그 이상 `ready`.

`steps.js`:

- `needsLodging(start, end, preferences)` = (당일치기가 아님) 그리고 `lodging_status !== '정했어요'`.
- `nextStep(trip, hasAllSchedules)`: 여행지가 없으면 `trip-recommend`, 일정을 모두 정했으면 `trip-schedule`, 숙소가 필요하면 `trip-lodging`, 아니면 `trip-schedule` + `query: { auto: '1' }`(들어가자마자 AI 일정, F19).

`surveyDrafts.js` (임시 저장, 브라우저 localStorage):

- `DRAFT_KEY = 'tripDraft'`. 모양 `{ version: 1, activeId, drafts: [{ id, updatedAt, data }] }`. `emptyDraftBook()`.
- `readDraftBook(raw)`: 예전 한 개짜리 저장(버전 없음)은 `id: 'legacy'` 첫 항목으로 옮긴다. 모양이 틀리면 `임시 저장 내용을 읽지 못했습니다.` 또는 `임시 저장 목록을 읽지 못했습니다.`를 던진다. 망가진 항목은 뺀다.
- `saveDraftEntry(book, activeId, snapshot, empty, now)`: 빈 설문이면 그 항목을 지운다. 내용이 같으면 그대로. 새 항목 id는 `now.toString(36) + '-' + 무작위 8자`. 최근 것을 맨 앞에.
- `removeDraft(book, id)`.
- 로그아웃하면 auth store가 `tripDraft`를 지운다(00 기초 작업). 여행을 만들면 그 설문만 지운다.

`surveyStops.js` (여러 도시와 박 수. 저장하면 숙소 구간 F38):

- 줄 `{ key, destination, nights, main }`. 대표 줄은 꼭 하나이고 도시는 위의 여행지 칸을 따른다(destination 비움). 줄이 없으면 한 곳에만 묵는다.
- `tripNights(start, end)`, `addNights(start, n)`, `stopsTotal`, `nightsReady`, `restoreStops(saved)`(2줄 미만이면 []), `stopsOf(trip)`(저장된 구간 → 줄), `startStops(nights)`(대표 줄 nights−1박 + 새 줄 1박, 2박 미만이면 빈 칸), `withStop(stops, nights)`(합계가 기간과 맞으면 가장 오래 묵는 도시에서 1박을 떼어 새 줄에), `withoutStop(stops, i)`(뺀 박 수를 앞 줄(첫 줄이면 다음 줄)에 더함, 1줄 남으면 []), `movedTo(stops, from, to)`, `dropIndex(rows, from, y)`(이웃 줄의 가운데를 넘어야 자리를 바꿈), `stayPlan(stops, main)`.
- `stopProblem(stops, options, nameOf)`: `{n}번째 도시를 골라 주세요.`, `{도시}은(는) 대표 여행지와 함께 다닐 수 없습니다. 다른 도시를 골라 주세요.`, `{n}번째 도시의 박 수를 1박 이상으로 적어 주세요.`
- `nightsProblem(stops, nights)`: 2박 미만이면 `여러 도시에 묵으려면 2박 이상인 여행이어야 합니다. 날짜를 바꾸거나 여행지에서 도시를 하나만 남겨 주세요.`, 합계가 다르면 `여행지에서 고른 도시별 박 수를 더하면 {합}박인데 여행 기간은 {n}박입니다. 날짜나 박 수를 맞춰 주세요.`

`rowDrag.js` `useRowDrag(rows, list, nameOf)`: 손잡이(`class="handle"`)를 마우스·손가락으로 끌거나(`pointerdown/move/up/cancel`) 위·아래 화살표로 옮긴다. 옮기면 `{이름}을(를) {n}번째로 옮겼습니다.`를 화면 낭독기용 `moveNotice`에. 옮긴 뒤에도 같은 줄 손잡이에 초점. 숙소 화면(F38)도 쓴다.

`startDate.js`: `startProblem(start, saved, today)`(서버와 같은 문구, 고치는 여행의 원래 출발일은 통과). 오늘은 `community/travel.js`의 `koreanDate()`(서울 날짜).

##### 5. 설문 부품

`SurveyQuestion.vue` (props `question`, `error`, `required`, `v-model`):

- `<fieldset class="question">` + `<legend>{문항} <span class="required-mark">(필수)</span></legend>` + `.chips`.
- `one`: 라디오 칩. `many`: 체크박스 칩 + 맨 끝 없음 보기(`[]`). 하나도 안 고르면 `undefined`(답하지 않음). `number`: 숫자 칸 + 단위 + 없음 보기(null).
- 목적 문항(`purpose`, `extra_purposes`)은 칩 앞에 `SurveyPurposeIcon`(분류별 작은 픽셀 그림).
- 오류가 있으면 `.error` role alert.

`AttractionPicker.vue` (props `destination`, `cities`, `single`, `v-model` 배열):

- 고른 곳: `{이름} <span class="sub">{도시}</span>` + `×`(`{이름} 빼기`).
- 도시가 정해지지 않았으면 지역 버튼 `전체/국내/해외`(`region`).
- 여러 도시면 `찾을 도시` select. 이름 칸(Enter로 검색) + `검색` + `관심 목록 보기`(single이 아니면).
- 검색: API 12 `{q, destination, region}`, 결과 끝에 `더 보기`. 관심 목록: API 16을 끝까지 받아 그 도시 것만. 여행지를 바꾸기 전에 보낸 요청의 답은 버린다(`latest` 번호).
- 문구: `불러오는 중입니다.`, `관광지를 불러오지 못했습니다. 다시 시도해 주세요.`, `이 여행지에서 찾은 관광지가 없습니다.`, `찾은 관광지가 없습니다.`, `관심 목록에 이 여행지의 관광지가 없습니다.`, `선택한 지역의 관심 관광지가 없습니다.`, `관심 목록이 비어 있습니다.`. 결과 줄 `{이름} {도시} · {분류}` + 추가 버튼(이미 고르면 막힘).

##### 6. 화면 `TripNewView.vue`

props `immersive`, `cameraArrival`, `journeyReady`, `cameraArrivalPoint`, emit `close`. `/trips/new`로 열면 보통 화면, 홈에서 열면 `immersive`(7번).

- `?trip=7`이면 7번 여행을 고친다(API 19로 불러와 채우고, 가고 싶은 관광지는 API 13으로 이름을 받는다). 오류 `내 여행이 아닙니다.`(403), `여행을 찾을 수 없습니다.`(404), `여행 조건을 불러오지 못했습니다.` + `다시 시도`. 고칠 때는 임시 저장 버튼이 없다.
- 6단계 `stages = [이름, 베리의 말, 보조 글]`:
  1. `여행지` / "안녕, 난 베리야! 어디로 떠날까?" / "아직 못 정했다면 네 취향에 맞는 도시를 추천해 줄게."
  2. `여행 취향` / "이번 여행에서 제일 하고 싶은 건 뭐야?" / "하나만 먼저 골라 줘. 더 하고 싶은 건 여러 개 골라도 돼."
  3. `날짜와 인원` / "언제, 몇 명이 함께 떠나?" / "당일치기라면 같은 날짜를 두 번 고르면 돼."
  4. `예산과 이동` / "어떻게 다니면 편할까?" / "예산과 이동 방법, 꼭 필요한 환경을 알려 줘. 아직 모르면 넘어가도 돼."
  5. `관광지와 숙소` / "꼭 들르고 싶은 곳이 있어?" / "가고 싶은 관광지나 정해 둔 숙소가 있다면 알려 줘."
  6. `세부 취향` / "마지막으로 더 챙겨 줄 게 있을까?" / "궁금한 항목만 펼쳐 봐. 바로 여행 조건을 저장해도 돼."
- 머리(`header.dialog`): 말풍선 `.bubble`(aria-live polite, 몰입형이면 `STAGE 0{n}`) 안 `h1#trip-survey-heading`(단계를 옮기면 초점) + 옆에 `<BerryCat :walking class="guide">`.
- 위 막대(`.top`): 보통 화면은 `✦　여행 조건 입력`, 몰입형은 `← 홈으로`. 임시 저장 버튼 3개 `임시 저장`, `새로 쓰기`, `저장 목록 ({개수})`. `STEP 0{n} / 06`. 진행 막대 `.survey-progress`: `기본 정보` / `취향 파악 중` / `충분한 여행 정보`, `구체적인 조건 {n} / {전체}개`, `role="meter"`.
- 임시 저장 목록 `section#survey-draft-list`: `임시 저장 목록` + `닫기`. 없으면 `저장한 설문이 없습니다.`. 항목마다 제목(도시 이름, 관광지가 한 도시면 그 도시, 아니면 `여행지 미정`), 요약(`목적 · 시작 ~ 끝 · n명`, 없으면 `여행 조건 입력 중`), `STEP n / 6 · {M. D. 오전 HH:MM}`(시각이 없으면 `이전 임시 저장`), 지금 것은 `작성 중`, 버튼 `이어 쓰기`, `삭제`(`window.confirm('이 임시 저장 내용을 삭제할까요?')`).
- 알림: `임시 저장한 내용을 불러왔습니다.`, `임시 저장했습니다.`, `저장할 답변을 먼저 입력해 주세요.`, `새로운 설문을 시작합니다.`, `임시 저장 내용을 삭제했습니다.`. 오류: `임시 저장한 내용을 불러오지 못했습니다.`(저장소를 지운다), `임시 저장 목록을 읽지 못했습니다.`, `브라우저에 임시 저장하지 못했습니다.`.
- 답이 바뀔 때마다(deep watch) 자동 임시 저장. 고치는 여행, 불러오는 중, 저장 중, 로그인하지 않은 보통 화면에서는 저장하지 않는다.
- 단계 nav(보통 화면은 위, 몰입형은 아래): 단계 이름 버튼, 지난 단계는 `✓`, 아직 열리지 않은 단계는 막힘.

단계별 내용:

1. `여행지를 정했나요?`(필수) [아직 못 정했어요, 정했어요]. 정했으면 select `여행지를 골라 주세요` + 나라별 `optgroup`(한국어 나라 이름 가나다순, 도시 가나다순). 실패하면 `여행지를 불러오지 못했습니다.` + `다시 시도`. 도시를 고르면 `.box.stops` `어느 도시에 몇 박 묵나요?`:
   - 처음: "{도시} 한 곳에만 묵나요? 숙소를 옮기며 여러 도시를 다니려면 도시를 더해 주세요. 나중에 숙소 화면에서 바꿀 수도 있습니다." + `다른 도시도 함께 다니기`.
   - 줄 목록 `ol.stop-list`: 손잡이(점 6개 SVG, `끌어서 순서 바꾸기`), 대표 줄은 `{도시} (대표 여행지)`, 다른 줄은 도시 select(`{도시 이름(다른 나라면 나라 표시)} · {거리}km · 관광지 {n}곳`, 목록 밖이면 `(함께 다닐 수 없음)`), 박 수 칸 + `박`, `×` 빼기. 목록은 API 11의 `country_cities`(`?nights=` 박 수, 날짜를 모르면 박 수 합계).
   - `합계 {n}박 / 여행 기간 {m}박`, `도시 더하기`, `한 도시에만 묵기`. 불러오지 못하면 `함께 다닐 도시를 불러오지 못했습니다.` + `다시 시도`.
2. `가장 원하는 여행 목적은 무엇인가요?`(필수, 6분류 + 상관없음), `추가로 원하는 목적이 있나요?`(대표 목적을 뺀 보기).
3. `언제 출발하고 돌아오나요? (필수)` 시작일(`min` 오늘)·종료일(`min` 시작일). 지난 출발일은 고르자마자 알린다. 여러 도시면 `고른 도시: 서울 2박 → 부산 1박 (합계 3박)`과 `박 수에 맞춰 종료일 정하기({날짜})` 버튼, 종료일이 비어 있으면 자동으로 채움. `몇 명이 여행하나요? (필수)` placeholder `나를 포함한 인원`.
4. `전체 인원의 여행 예산은 얼마인가요?` placeholder `원. 정하지 않았으면 비워 두세요`, 설명 "숙소, 식사, 현지 교통비를 더한 금액입니다. 항공권과 기차표 값은 빼고 적어 주세요." `주로 어떻게 이동하나요?`. 렌터카를 골랐는데 프로필에 면허가 없으면 `프로필에 운전면허가 없어서 교통 점수가 0점이 됩니다.` + `프로필 수정` → 체크박스 `운전면허가 있어요`, `실제 면허 보유 여부를 확인하고 저장해 주세요.`, `취소`/`프로필 저장`(API 6 `{has_license}`). 저장하면 `✓ 운전면허 정보를 저장했어요. 렌터카 교통 점수에 반영돼요.`. 실패 `운전면허 정보를 저장하지 못했습니다. 다시 시도해 주세요.`. 그 아래 NEEDS 3문항.
5. `.box` `가고 싶은 관광지가 있나요?` + `AttractionPicker`(여러 도시면 그 도시들). 다른 도시 관광지가 남아 있으면 "{도시들}에 없는 관광지가 들어 있습니다: {이름들}. 빼야 저장할 수 있습니다." + `다른 도시 관광지 빼기`. 여행지를 안 골랐고 관광지가 한 도시면 "고른 관광지가 모두 {도시}에 있어서 여행지를 {도시}(으)로 정합니다." 그다음 `숙소를 정했나요?`. 정했으면 "품자에 등록된 숙소와 이름이 같으면 일정의 거점으로 씁니다. 나만 볼 수 있고, 비워 두어도 됩니다." + `숙소 이름`, `도시를 포함한 주소`(각 200자). 그다음 `이미 정한 일정이 있나요?`. 일부·전부면 "일정 작성 화면의 "직접 일정 추가"로 날짜와 시간을 넣어 주세요. 직접 넣은 일정은 고정됩니다."(일부면 "AI가 먼저 짠 일정과 시간이 겹치면 그 일정을 지우고 넣은 뒤, "고친 내용으로 다시 짜기"를 누르세요."를 더함).
6. `더 자세한 조건 <span class="sub">답하지 않아도 됩니다</span>`. CARDS마다 `<details class="box">`: summary에 카드 이름과 `{n}개 답함` 또는 `숙소를 정해서 접어 두었습니다`, help 글, 문항들, `건너뛰기`(그 카드 답을 지우고 접음). 맨 아래 `프로필에서 불러온 정보: 면허 있음/없음 · 흡연 함/안 함 · 음주 함/안 함` + `수정`(profile).

- 베리의 팁 `.preference-tip`(`베리의 팁` / 글 / `모르는 항목은 비워 두고 계속 진행해도 괜찮아.`): 4단계는 비운 것 `예산, 이동 방법, 필요한 환경`을 모아 "…도 알려 주면 더 잘 어울리는 여행을 추천할 수 있어!", 5단계에 관광지가 없으면 "꼭 가고 싶은 곳이 있다면 알려 줘. 숙소와 일정을 준비할 때 참고할게!", 6단계는 ready면 "네 여행 취향을 충분히 알려 줬네! 이제 잘 어울리는 여행을 준비해 볼게.", 아니면 "여행 취향을 자세히 알려 줄수록 더 잘 어울리는 여행을 찾을 수 있어!".
- 아래 버튼: `← 이전`, 4·5단계 `건너뛰기`, `다음 →`, 마지막 단계는 저장 버튼 `저장하는 중` / `여행지 추천받기`(도시 미정) / `일정 작성하기`(일정을 모두 정함 또는 숙소 불필요) / `숙소 추천받기`.
- `다음`은 그 단계의 빠진 항목을 보이고 멈춘다. 날짜를 바꿔 앞 단계 도시가 너무 멀어지면 그 단계로 돌아가 알린다.
- 빠진 항목 문구(`findMissing`): `여행 목적을 골라 주세요.`, `시작일을 골라 주세요.`, `종료일을 골라 주세요.`, `종료일은 시작일보다 빠를 수 없습니다.`, `인원을 적어 주세요.`, `인원은 1명 이상의 정수로 입력해 주세요.`, `여행지를 정했는지 알려 주세요.`, `여행지를 골라 주세요.`, `고른 관광지가 여러 도시에 있습니다. 여행할 도시를 하나 골라 주세요.`, `숙소를 정했다면 여행할 도시도 골라 주세요.`, 그리고 `stopProblem`·`nightsProblem`.
- 저장 요청(`makeRequest`): form + `destination`(정하지 않았으면 null) + `budget`(빈칸은 null) + `wanted_attractions`(id 목록) + `preferences`(추가 목적에서 대표 목적을 빼고, 숙소를 정했고 이름이나 주소를 적었을 때만 `lodging_anchor`). 여러 도시면 `stay_plan`, 구간이 있던 여행을 한 도시로 줄이면 `stay_plan: []`. 새 여행은 API 17, 고치면 API 20.
- 성공하면 그 임시 저장만 지우고 `router.push(nextStep(data, hasAllSchedules))`. 400이면 서버 오류를 칸마다 보이고(선택 설문 오류면 그 카드를 펼침) 첫 오류로 스크롤, 오류 칸이 없으면 `여행 조건을 다시 확인해 주세요.`. 그 밖은 `저장하지 못했습니다. 다시 시도해 주세요.`. 몰입형에서 401이면 임시 저장한 뒤 `login?redirect=/trips/new`.

##### 7. 몰입형(홈에서 시작하는 게임형 설문)

- 홈 히어로의 `새로운 모험 시작하기　→`(또는 홈 아래 `여행 시작하기 →`)를 누르면 `HomeView`가 `<AdventureJourney :source="히어로 요소" @close>`를 연다. 내 여행 목록(F31)의 새 여행 버튼은 `<AdventureJourney fade>`.
- `AdventureJourney.vue`: 열리면 `body` 스크롤을 막고, ESC로 닫는다.
  - 기본: 홈 히어로를 `cloneNode`로 복사해(`aria-hidden`, `inert`, id 제거) 그 자리에서 화면 가득 커지게 한다. 단계 `preparing → expanding(850ms) → zooming(720ms, 베리 머리 위치로 확대) → lifting(620ms) → survey(720ms) → settled`. 움직임 줄이기 설정이면 모두 0ms.
  - `fade`: 설문 배경 사진을 `decode()`한 뒤 300ms 동안 투명도 0→1.
  - `lifting`부터 `<TripNewView immersive :camera-arrival="phase === 'lifting'" :journey-ready="phase === 'settled'" :camera-arrival-point>`를 그린다.
- 몰입형 TripNewView:
  - `role="dialog" aria-modal="true"`, ESC는 저장 목록이 열려 있으면 닫고 아니면 임시 저장 후 홈으로.
  - 배경: `public/`의 픽셀 그림 `/siberia-snow-pixel.png`, `/desert-pixel.png`, `/ocean-pixel.png`, `/mountains-pixel.png`, `/city-pixel.png` 중 하나를 무작위로. 못 불러오면 `TravelScene`(홈 프롬프트)으로.
  - 시작 전 말풍선 "안녕, 난 베리야! 나를 따라와!" / "베리가 길을 따라 내려오면 여행 설문이 시작돼."; `journeyReady`가 되면 베리가 520ms 걸은 뒤 설문 시작.
  - 단계를 옮길 때마다 베리가 520ms 걷고(`walking`, `--journey-walk-direction` ±1), 길(`.journey-road`)이 단계마다 52px씩 내려간다(`--journey-road-offset: -step*52px`). 몰입형에서는 한 번에 한 단계씩만 옮긴다. 걷는 동안 버튼을 막는다.
  - 로그인하지 않아도 임시 저장되고, 저장할 때 로그인으로 보낸다.

##### 8. 테스트

- 백엔드(`trips/tests.py`, `test_past_date.py`): 로그인 필요, 필수 항목만으로 만들기, 모든 항목, 당일치기, `user`·`copied_from`은 보내도 바뀌지 않음, 틀린 값(정수 아닌 값, 0명, 날짜 순서, 없는 목적), 틀린 설문(모르는 키, 범위, 중복, 숙소 미정인데 `lodging_anchor`), 한국어 오류, 관광지로 도시 정하기, 여러 도시 관광지 오류, 목록에 내 여행만·답 없음, 남의 여행 403, 삭제, 설문을 보내면 통째로 바뀌고 안 보내면 그대로, PATCH가 저장된 값과 함께 검사, 여행지 고르기, 이름 바꾸기와 자동 이름, 점수 조건이 바뀌면 추천 결과 삭제, 지난 출발일 거절과 떠난 여행 고치기.
- 프론트(`node:test`): `surveyDrafts.test.js`(옛 저장 옮기기, 망가진 저장, 빈 설문 지우기, 최근 순), `surveyProgress.test.js`(단계 잠금, 도시 미정 통과, 진행 단계 계산), `surveyStops.test.js`(박 수 나누기·더하기·빼기·옮기기·문구), `steps.test.js`(다음 화면), `startDate.test.js`.

##### 9. 끝났는지 확인

- 홈에서 `새로운 모험 시작하기`를 누르면 화면이 베리 쪽으로 확대되며 설문이 열리고, 베리가 길을 따라 한 단계씩 내려간다. 6단계를 마치면 도시를 정하지 않은 여행은 추천 화면으로, 정한 여행은 숙소 또는 일정 화면으로 간다.

---

### F15 추천 제외 처리

| 항목 | 내용 |
|---|---|
| 요구사항 | F15 추천 제외 처리 (우선순위 높음). 기준은 `docs/spec.md` 5번, 11번 4·5 |
| 먼저 할 프롬프트 | F14, F08(여행경보와 하루 경비) |
| 만드는 곳 | `trips/scoring.py`의 `is_excluded`, `expected_cost` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

여행경보가 높거나 예산을 크게 넘는 여행지를 추천 후보에서 뺀다. 자료가 없다는 이유로는 빼지 않는다. 점수 계산(F16)과 같은 파일 `trips/scoring.py`에 둔다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 상수

```python
EXCLUDED_ALERT_LEVEL = 3  # 이 단계(출국권고)부터 추천하지 않는다.
OVER_BUDGET_LIMIT = 1.5   # 예상 경비가 예산의 이 배수를 넘으면 추천하지 않는다.
```

##### 2. 함수

```python
def expected_cost(trip, destination):
    """일행 모두의 예상 경비. 여행지까지 가는 교통비는 들어 있지 않다."""
    if destination.daily_cost is None:
        return None
    return destination.daily_cost * trip.days * trip.people


def is_excluded(trip, destination):
    """추천에서 뺄 여행지인지 확인한다. 모르는 값 때문에 빼지는 않는다."""
    if (destination.alert_level or 0) >= EXCLUDED_ALERT_LEVEL:
        return True
    cost = expected_cost(trip, destination)
    if cost is None or trip.budget is None:
        return False
    return cost > trip.budget * OVER_BUDGET_LIMIT
```

- 여행경보를 모르는(`None`) 곳은 빼지 않고, 화면(F17)에 "확인 필요"로 보인다.
- 국내는 경보 0이다.
- 예산을 정하지 않았거나(`budget is None`) 하루 경비를 모르면 예산으로 빼지 않는다.
- 예산의 1.5배와 같으면 빼지 않는다(넘을 때만).
- `trip.days`는 F14의 속성(종료일 − 시작일 + 1). 당일치기는 1일.
- `rank_destinations`(F16)가 점수를 매기기 전에 `is_excluded`로 거른다. 숙소를 옮기며 함께 다닐 도시(F38)도 빠지지 않은 도시 중에서 고른다.

##### 3. 화면 안내 (F17에서 그림)

- 후보가 하나도 없으면 `조건에 맞는 여행지가 없습니다. 예산을 늘리거나 날짜와 인원을 바꿔 보세요.` + `조건 다시 입력`.
- 추천 결과 아래에 "예상 현지 경비는 공무원 여비 규정으로 계산한 참고 금액이며, 항공권과 기차표 값은 빠져 있습니다. … 여행경보는 외교부 자료이며, 떠나기 전에 다시 확인해 주세요."
- 경보가 1~2단계인 곳은 카드에 `여행경보 · 1단계 여행유의`, `여행경보 · 2단계 여행자제`.

##### 4. 테스트 (`trips/tests.py`의 `test_exclusions`, `test_no_candidates` 등)

- `test_exclusions`: 2명 × 3일, 예산 40만 원(1.5배는 60만 원)일 때 경보 3단계 도시와 하루 경비 100,001원 도시는 빠지고, 경보 2단계 도시, 딱 1.5배인 하루 100,000원 도시, 자료가 없는 도시는 남는다.
- 예산이 없거나 하루 경비를 모르면 빠지지 않는다.
- `test_no_candidates`: 모든 도시를 4단계로 바꾸면 API 22가 200 `[]`을 주고, 예전 결과는 지워지고, AI는 부르지 않는다.

##### 5. 끝났는지 확인

- 예산을 아주 적게 적으면 추천 화면에 "조건에 맞는 여행지가 없습니다."가 보인다.

---

### F16 여행지 점수 계산

| 항목 | 내용 |
|---|---|
| 요구사항 | F16 여행지 점수 계산 (우선순위 높음). 기준은 `docs/spec.md` 5번, 11번 2·5~8 |
| 먼저 할 프롬프트 | F15 |
| 만드는 곳 | `trips/scoring.py` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

여행 목적, 예산, 시기, 교통·동행, 위생 다섯 항목으로 여행지마다 100점 점수를 매긴다. 점수는 기본 조건으로만 계산하고, 추가 목적과 선택 설문(Q13~Q40)은 넣지 않는다. 계산할 수 없는 항목은 `None`으로 두고 남은 항목의 만점을 100점으로 바꿔 비교한다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 상수

```python
MAX_SCORES = {'purpose': 35, 'budget': 25, 'season': 20, 'transport': 15, 'hygiene': 5}
SAVED_COUNT = 10          # 저장할 여행지 수. 화면에는 5곳씩 보여 준다.
MIN_ATTRACTIONS = 10      # 관광지가 이보다 적으면 이 수로 나눠 비율을 구한다.
# 국내만 더 모은 TourAPI까지 세면 국내가 유리해지므로 같은 기준으로 모은 것만 센다.
PURPOSE_SOURCE = 'Wikidata'
```

##### 2. 항목별 점수

- **목적 35** `purpose_score(trip, count, best_ratio)`
  - `_count_categories()`: Wikidata 관광지만 세어 `{여행지 번호: Counter(분류별 수)}`.
  - `_ratio(count, category) = count[category] / max(합계, 10)`.
  - `best_ratio` = 모든 여행지 중 그 목적 비율의 최댓값. 점수 = `35 × 이 도시 비율 / best_ratio`(가장 좋은 도시가 만점).
  - 목적이 상관없음이거나, 그 도시에 Wikidata 관광지가 없거나, `best_ratio`가 0이면 `None`.
- **예산 25** `budget_score`: 예상 경비(F15) ≤ 예산이면 25. 예산의 1.5배 이상이면 0. 그 사이는 `25 × (1.5×예산 − 경비) / (1.5×예산 − 예산)`. 경비나 예산을 모르면 `None`.
- **시기 20** `season_score`: 시작일의 달이 `best_months`에 있으면 20, 앞뒤 한 달이면 10(1월의 앞은 12월), 아니면 0. `best_months`가 비면 `None`. 여행이 두 달에 걸쳐도 시작일의 달로 본다.
- **교통·동행 15** `transport_score(trip)`: 렌터카를 골랐는데 `trip.user.has_license`가 거짓이면 0, 그 밖에는 15.
- **위생 5** `hygiene_score`: 회원이 중요도(1 또는 2)를 고른 지표 중 값이 있는 것만, 중요도로 가중 평균한 % × 5 / 100. 고른 것이 없거나 값이 모두 없으면 `None`. 물·화장실·인터넷은 나라 전체 지표다.

##### 3. 합계와 순위

```python
def total_score(detail, max_scores=MAX_SCORES):
    """계산한 항목의 만점 합계를 100점으로 바꾼 점수"""
    known = [name for name, score in detail.items() if score is not None]
    if not known:
        return 0
    return 100 * sum(detail[name] for name in known) / sum(max_scores[name] for name in known)
```

예: 위생이 없으면 95점 만점에 76점 → 80점.

`rank_destinations(trip, limit=SAVED_COUNT)`:

- 모든 여행지에서 `is_excluded`(F15)인 곳을 빼고 `{'destination', 'detail', 'total', 'counts'}`를 만든다.
- 정렬(동점 규칙, spec 5번):
  1. `-round(total, 6)`(소수 계산의 아주 작은 차이는 동점)
  2. 점수 항목에 `None`이 적은 곳
  3. 회원이 관심 등록한 관광지가 많은 도시(`AttractionLike`를 `attraction__destination_id`로 셈)
  4. 관광지 분류가 다양한 도시(`len(counts)`, Wikidata 기준)
  5. 이름 가나다순
- `limit`곳까지. `limit=None`이면 빼지 않은 여행지를 모두(함께 다닐 도시 F38에 씀).
- 저장할 때 점수는 `round_score(x) = int(x + 0.5)`로 반올림한다(파이썬 `round()`는 2.5를 2로 만들어 쓰지 않는다). `score_detail`의 각 항목도 같은 방법, `None`은 그대로.

##### 4. 테스트 (`trips/tests.py`)

- `test_purpose`: 목적 비율이 가장 높은 도시가 35점, 절반이면 17.5점. 10곳보다 적으면 10으로 나눈다. 상관없음은 `None`. TourAPI 관광지는 세지 않는다(`test_only_one_source_counts_for_purpose`).
- `test_budget`: 예산 안 25, 1.25배 12.5, 1.5배 0, 예산 없음 `None`.
- `test_season`: 좋은 달 20, 1월 여행인데 12월이 좋은 달이면 10, 그 밖 0, 자료 없음 `None`.
- `test_transport`: 렌터카 + 면허 없음 0, 그 밖 15.
- `test_hygiene`: 중요도 가중 평균, 고른 것이 없으면 `None`.
- `test_total_uses_known_scores_only`: 95점 만점 76점 → 80.
- `test_same_score_order`, `test_not_too_many_ties`: 동점 규칙 순서.
- `test_survey_does_not_change_scores`: 선택 설문을 바꿔도 점수가 같다.
- `test_saves_ten`: 10곳까지 저장.

##### 5. 끝났는지 확인

- 같은 조건이면 몇 번을 계산해도 같은 순서가 나온다.

---

### F17 Top 5 표시·선택

| 항목 | 내용 |
|---|---|
| 요구사항 | F17 Top 5 표시·선택 (우선순위 높음), spec 11번 9(다음 순위 보기) |
| 먼저 할 프롬프트 | F16. AI 이유는 F18, 함께 다닐 도시와 나눠서 가기는 F38 |
| API | 22 여행지 추천, 23 추천 결과 조회, 20 여행 수정(여행지 고르기) |
| 화면 | `/trips/:id/recommend` (`TripRecommendView.vue`), `BerryWalk.vue`, `ScoreCoverage.vue`, `loadRecommendations.js` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

점수가 높은 여행지 5곳을 보여 주고 회원이 직접 고르게 한다. 10위까지 저장하고 "다음 순위 보기"로 6~10위를 보인다. 5곳보다 적으면 있는 만큼 보여 주고 조건을 바꾸라고 안내한다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 `Recommendation` (`trips/models.py`)

| 필드 | 타입 |
|---|---|
| trip | FK Trip, CASCADE, related_name `recommendations` |
| destination | FK Destination, CASCADE, related_name `+` |
| rank | PositiveSmallInteger (순위) |
| score | PositiveSmallInteger (점수) |
| score_detail | JSONField (항목별 점수, 계산할 수 없는 항목은 null) |
| ai_reason | TextField (추천 이유, F18) |
| companions | JSONField list, 기본 [] (F38) |
| stay_plan | JSONField list, 기본 [] (F38) |
| plan_score | PositiveSmallInteger, null (F38) |

`ordering=['rank']`, `UniqueConstraint(['trip','destination'], name='unique_recommendation')`.

##### 2. API (`RecommendationView`, `IsAuthenticated` + `IsTripOwner`)

- **22 `POST /api/v1/trips/{id}/recommendations/`**
  - `ranked = rank_destinations(trip, limit=None)`, `results = ranked[:SAVED_COUNT]`.
  - 이유는 **DB를 붙잡지 않도록 저장하기 전에** `make_reasons(trip, results)`(F18)로 만든다.
  - `transaction.atomic()` 안에서 이 여행의 예전 결과를 지우고 `bulk_create`. 점수와 `score_detail`은 `round_score`.
  - 결과가 있으면 201, 없으면 200 `[]`.
- **23 `GET` 같은 주소**: 저장한 결과를 순위대로. 단 렌터카 여행은, 저장한 `score_detail.transport`가 지금 `transport_score(trip)`(프로필의 면허를 바꿨을 수 있음)과 다르면 `[]`을 돌려 화면이 다시 계산하게 한다.
- 응답 줄 `RecommendationSerializer`: `rank, destination, name, country_code, image_url, tags, alert_level, water, toilet, internet, expected_cost, best_months, score, score_detail, ai_reason, companions, stay_plan, plan_score`.
- 점수 조건이 바뀌면 F14의 PATCH가 결과를 지운다.

##### 3. 기다리는 화면 (`loadRecommendations.js`)

```js
export async function loadRecommendations(client, url, minimumMs, onCreate,
  { config, showIntro = false, painted = performance.now() } = {}) {
  let { data } = await client.get(url, config)
  if (data.length) {
    if (!showIntro) return data
  } else {
    onCreate?.()
    data = (await client.post(url, null, config)).data
  }
  const start = await painted
  const remaining = minimumMs - (performance.now() - start)
  if (remaining > 0) await new Promise((resolve) => setTimeout(resolve, remaining))
  return data
}
```

저장한 결과가 있으면 바로 보이고, 새로 만들 때만 최소 `minimumMs`(여행지 2,000ms) 동안 기다리는 화면을 보인다. 숙소(F37)도 쓴다.

`recommendationMessage(nickname, kind)`: 별명이 없으면 `여행자`, `님`이 없으면 붙인다. 여행지는 `베리가 {별명}님에게 딱 맞는 여행지를 찾고 있어요!`, 숙소는 `베리가 {별명}님을 위해 편안하게 머물 수 있는 숙소를 찾고 있어요!`.

`BerryWalk.vue` (props `transparent`, `luggage`): `viewBox="0 0 440 112"` `crispEdges` 언덕 그림(해 `#ffe29a`, 구름, 언덕 `#c2dbcc`·`#91ba92`, 흙길 `#f4dcad`와 점선, 양 끝 나무) 위를 `<BerryCat walking>`이 걷는다. `luggage`면 노란 여행 가방(`#ffc454`)을 끈다. `aria-hidden`.

##### 4. 화면 `/trips/:id/recommend` (이름 `trip-recommend`, 로그인 필요)

- 상수 `TOP_COUNT = 5`, `SCORES = [{purpose,'여행 목적',35}, {budget,'예산',25}, {season,'여행 시기',20}, {transport,'교통·동행',15}, {hygiene,'물·화장실·인터넷',5}]`, `ALERTS = ['없음','1단계 여행유의','2단계 여행자제','3단계 출국권고','4단계 여행금지']`.
- 머리 `header.intro`: `✦　YOUR NEXT ADVENTURE`, `h1 나에게 맞는 여행지 <em>Top {보이는 수}</em>`. 요약 `2027.01.10 – 2027.01.12`, `n명`, 목적(상관없음이 아니면), `조건 수정`(`trip-new?trip=id`). 오른쪽 `추천 점수와 예상 경비를<br>함께 비교해 보세요.` + `<BerryCat curious>`.
- 불러오기: API 19로 여행을 받고 `loadRecommendations(client, '/trips/{id}/recommendations/', 2000)`. 기다리는 동안 `<BerryWalk luggage>`와 별명 문구. 오류 `내 여행이 아닙니다.`(403), `여행을 찾을 수 없습니다.`(404), `여행지를 추천하지 못했습니다.` + `다시 시도`. 프로필(API 5)도 받는다.
- 0곳: F15의 안내 + `조건 다시 입력`.
- 안내 상자 `.coverage-notice`: `추천 점수와 반영 항목을 함께 확인해 보세요.` / `반영 항목은 취향과 여행지 자료를 바탕으로 실제 점수를 계산한 항목의 수예요.`. 회원이 답하지 않은 항목(목적 상관없음, 예산 없음, 위생 모두 0)이 있으면 `베리의 팁 · {항목들} 조건을 더 알려 주면 취향에 맞는 여행지를 찾는 데 도움이 돼요!` + `조건 더 입력하기 →`.
- 5곳보다 적으면 `조건에 맞는 여행지가 {n}곳입니다. 예산이나 날짜를 바꾸면 더 볼 수 있습니다.`
- 카드 `ol.results > li.result`(1위는 `.first`):
  - `{n}위` 배지, `<PlacePhoto :place="{ name, image_url, source: 'Wikidata' }">`(F11)
  - `h2 {도시} <span class="sub">{한국어 나라 이름}</span>`, AI 이유 `.reason`
  - `.facts`: `예상 현지 경비` `{1,234,000}원` 또는 `확인 필요`; `여행하기 좋은 달` `3, 4, 5월` / `일 년 내내`(12개) / `확인 필요`
  - 경보 1단계 이상이면 `.warning` `여행경보 · {단계}`
  - `<details>` `점수 자세히 보기`: 항목마다 `{점수} / {만점}점`, 답하지 않았으면 `고르지 않음`, 자료가 없으면 `확인 필요`; `여행경보`; `관광지 특징`(tags, 없으면 확인 필요); `나라 전체의 지표: 안전한 물 n% · 위생 시설 n% · 인터넷 이용 n% (World Bank)`
  - 오른쪽 `.result-score`: `추천 점수` `<b>{점수}점</b> / 100점`, 막대(`width: 점수%`), `<ScoreCoverage>`(`반영 항목 {n} / 5개`, 칸 5개 중 채운 수, `role="meter"`. 0점도 계산된 점수다), `여행지 선택 →`(누르는 동안 `저장하는 중`, 모든 버튼 막힘).
- 아래: 5곳보다 많으면 `다음 순위 보기` / `다음 순위 접기`, `조건 다시 입력`.
- `.box.conditions`:
  - `점수에 넣은 조건`: 답한 항목 중 어느 도시라도 점수가 계산된 것(`여행 목적: 문화`, `예산: 1,000,000원`, `여행 시기: 1월`, `교통: 대중교통`, `안전한 물 중요, …`)
  - 숙소 설문을 답했으면 `숙소 조건은 여행지를 고른 뒤 숙소를 추천할 때 씁니다.`
  - `day_trip`을 답했으면 `함께 다니기 좋은 도시는 설문 답({답})에 맞춰 고르고, 점수에는 넣지 않습니다.`
  - `확인이 필요한 조건` / `아직 자료가 없어 점수에 넣지 못했습니다.`: 답했는데 계산되지 못한 항목 + 숙소·Q41을 뺀 선택 설문 답(`describeAnswers`)
  - `주의할 점`: 프로필에 흡연이면 `흡연 규정은 나라마다 다릅니다.`, 음주면 `음주 규정은 나라마다 다릅니다.`, 민감정보에 동의했으면 `알레르기와 종교에 맞는 식당과 방문 예절을 확인해 주세요.`(민감정보 내용은 보이지도 보내지도 않는다)
- 맨 아래 출처 문단: "점수는 자료가 있는 항목만 100점 만점으로 바꾼 값입니다. 예상 현지 경비는 공무원 여비 규정으로 계산한 참고 금액이며, 항공권과 기차표 값은 빠져 있습니다. 여행하기 좋은 달은 NASA POWER의 날씨 자료(2001~2025년)로 골랐습니다. 여행경보는 외교부 자료이며, 떠나기 전에 다시 확인해 주세요."
- 고르기 `choose(place, plan = [])`: API 20 `PATCH {destination}`. 나눠서 가기(F38)를 골랐거나 이미 구간이 있으면 API 47 `PUT stays/ {stays}`. 성공하면 `router.push(nextStep(data))`(F14의 steps.js). 실패하면 서버의 `wanted_attractions[0]`, `destination[0]`, `stays[0]` 중 있는 것, 없으면 `여행지를 저장하지 못했습니다. 다시 시도해 주세요.`

##### 5. 테스트

- 백엔드: `test_recommend_and_read_again`(POST 201 → GET 같은 결과), `test_rental_recommendations_use_saved_license_change`(면허를 바꾸면 GET이 []),`test_saves_ten`, `test_no_candidates`(200 []), `test_old_recommendations_are_removed`(조건을 바꾸면 지워짐), 남의 여행 403.
- 프론트: `loadRecommendations.test.js`(저장된 결과는 바로, 없으면 POST 후 최소 시간), `recommendationMessage.test.js`(별명 없음, `님` 중복 없음), `recommendationCoverage.test.js`(0점은 센다, null은 안 셈).

##### 6. 끝났는지 확인

- 여행지를 정하지 않고 설문을 마치면 베리가 가방을 끌며 걷는 화면이 2초쯤 보인 뒤 Top 5 카드가 나오고, `여행지 선택 →`을 누르면 숙소 또는 일정 화면으로 간다.

---

### F18 AI 추천 이유

| 항목 | 내용 |
|---|---|
| 요구사항 | F18 AI 추천 이유 (우선순위 높음), spec 6번 AI 기능 규칙, 11번 16(모델) |
| 먼저 할 프롬프트 | F17 |
| 만드는 곳 | `trips/ai.py`(AI를 부르는 함수 하나), `trips/reasons.py` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

추천한 여행지마다 AI가 이유를 쉬운 존댓말 2문장으로 쓴다. AI는 1~5위만 한 번에 묻고(여행지 추천 1번당 AI 1번), 6~10위와 AI가 실패한 곳에는 점수로 만든 기본 문구를 쓴다. Key가 없거나 AI가 실패해도 추천은 멈추지 않는다. 개인을 알 수 있는 정보, 알레르기·종교, 선택 설문은 AI에 보내지 않는다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. AI 호출 (`trips/ai.py`)

```python
URL = 'https://gms.ssafy.io/gmsapi/api.openai.com/v1/chat/completions'
MODEL = 'gpt-6-luna'
TIMEOUT_SECONDS = 40

class AiError(Exception):
    """AI를 쓸 수 없을 때"""

class NoKeyError(AiError):
    """AI Key가 없을 때. 다시 시도해도 소용없다."""
```

- `ask(prompt, timeout=TIMEOUT_SECONDS)`: Key는 `os.getenv('AI_API_KEY', '').strip()`. 없으면 `NoKeyError('AI_API_KEY가 설정되지 않았습니다.')`.
- 본문 `{'model': MODEL, 'messages': [{'role': 'user', 'content': prompt}], 'response_format': {'type': 'json_object'}}`. 헤더 `Authorization: Bearer {key}`, `Content-Type: application/json`, `User-Agent: Pumja/1.0`. 표준 라이브러리 `urllib.request`만 쓴다(새 패키지 없음).
- 돌려주는 값: `json.loads(data['choices'][0]['message']['content'])`.
- 오류: `HTTPError` → `AiError(f'HTTP {code}')`(오류 내용에 Key가 들어 있을 수 있어 상태 코드만), `OSError`·`HTTPException` → 오류 이름, 모양이 틀리면 `AiError('AI 응답 모양이 예상과 다릅니다.')`. 모두 `from None`.
- 자동으로 다시 시도하지 않는다.

##### 2. 추천 이유 (`trips/reasons.py`)

```python
AI_COUNT = 5             # 이 순위까지만 AI가 이유를 쓴다.
EXAMPLE_COUNT = 3        # AI에게 알려 줄 관광지 수
MAX_REASON_LENGTH = 400  # 이보다 긴 답은 쓰지 않는다.
SCORE_NAMES = {'purpose': '여행 목적', 'budget': '예산', 'season': '여행 시기',
               'transport': '교통·동행', 'hygiene': '물·화장실·인터넷'}
INDICATOR_NAMES = {'water': '안전한 물', 'toilet': '위생 시설', 'internet': '인터넷 이용'}
LEVELS = {1: '고려하면 좋음', 2: '중요'}
```

AI에 보내는 글 `PROMPT`(그대로 쓴다):

```text
당신은 여행 상담가입니다. 아래 여행 조건과 항목별 점수만 근거로, 여행지마다 추천하는 이유를 쉬운 한국어 존댓말 2문장으로 쓰세요.

지킬 것
- 주어지지 않은 내용은 쓰지 마세요. 가격, 영업시간, 기온과 비, 치안, 숙소, 이동 시간은 자료가 없으므로 쓰지 마세요.
- 예산 점수가 만점이면 현지 경비가 예산 안이라는 뜻입니다. 항공권 같은 교통비는 빠진 값이므로 "현지 경비"라고 쓰고, 금액은 쓰지 마세요.
- 여행 시기는 "여행하기 좋은 달"인지만 쓰세요.
- "확인 필요"인 항목은 좋다거나 나쁘다고 쓰지 마세요.
- 물·화장실·인터넷은 나라 전체의 지표입니다. 도시나 시설의 평가처럼 쓰지 마세요.
- 점수의 숫자는 쓰지 마세요.
- 결과는 아래 모양의 JSON으로만 쓰세요. 번호는 여행지의 번호입니다.
{"reasons": {"번호": "추천하는 이유 2문장"}}

[여행 조건]
%s

[여행지와 항목별 점수]
%s
```

- `fill_prompt(prompt, *values)`: `%s` 자리에 `json.dumps(value, ensure_ascii=False, indent=1)`.
- 여행 조건 `_describe_trip(trip)` — 회원 정보와 선택 설문은 넣지 않는다: `{'여행 목적', '날짜': '2027-01-10 ~ 2027-01-12 (3일)', '인원': '2명', '예산': '정하지 않음' 또는 '1000000원', '교통', '중요하게 보는 것': {'안전한 물': '중요', ...}(고른 것만)}`.
- 여행지 `_describe_result(trip, result, records)`: `{'번호', '이름', '나라 코드', '조사한 관광지의 분류별 수', '관광지 예'(그 목적의 Wikidata 관광지 이름 3개, 목적이 상관없음이면 아무 분류), '항목별 점수': {'여행 목적': '35점 (만점 35점)' / '확인 필요'(답했는데 자료 없음) / '회원이 고르지 않음'}, '여행하기 좋은 달'(없으면 '확인 필요'), '나라 전체의 지표': {'안전한 물': '98% (World Bank, 2022)' 또는 '확인 필요'}}`. 기준 연도는 F08의 `places/data/indicators.json`.
- `ask_reasons(prompt, pks)`: `answer['reasons']`가 dict가 아니면 `AiError('AI 응답에 추천 이유가 없습니다.')`. 번호마다 글자이고 공백을 뺀 길이가 1~400자일 때만 쓰고, 공백을 한 칸으로 정리한다. 이상한 답은 버리고 기본 문구를 남긴다.
- `make_reasons(trip, results)`: 먼저 모두 `basic_reason`으로 채우고, `results[:AI_COUNT]`만 AI에 물어 덮어쓴다. `AiError`면 `logger.warning('AI 추천 이유 대신 기본 문구를 씁니다: %s', error)`.
- 기본 문구 `basic_reason(trip, result)`:
  - 첫 문장: 목적 점수가 없으면 `여행 목적을 뺀 다른 조건으로 {도시}의 점수를 계산했습니다.`, 그 목적 관광지가 있으면 `{도시}에서 조사한 관광지 {합계}곳 중 {n}곳이 {목적} 관광지입니다.`, 없으면 `{도시}에서 조사한 관광지 중에는 {목적} 관광지가 없습니다.`
  - 둘째 문장: 답했는데 자료가 없어 계산하지 못한 항목이 있으면 `{항목들} 점수는 자료가 없어 확인이 필요합니다.`, 없으면 `고른 조건을 모두 점수에 반영했습니다.`

##### 3. 테스트 (실제 AI는 부르지 않는다. `ai.ask`를 바꿔 끼운다)

- `test_without_key`: Key가 없으면 `AiError`이고 `urlopen`을 부르지 않는다. 추천은 기본 문구로 저장된다.
- `test_answer`: JSON을 받아 돌려준다. 주소는 `ai.URL`, 모델은 `gpt-6-luna`.
- `test_errors`: Key를 `SECRET`으로 두고 HTTP 401, URLError, TimeoutError, ConnectionResetError, HTML 응답, `[]`, 빈 `choices`, JSON이 아닌 답, `None`이 모두 `AiError`이고 오류 글에 `SECRET`이 없다.
- `test_ai_reason`: AI 답이 1~5위에 들어간다.
- `test_only_five_places_go_to_ai`: AI에 보낸 여행지는 5곳, 6위부터는 기본 문구.
- `test_strange_ai_answers`: 빈 글, 400자 초과, 글자가 아닌 값, 없는 번호는 기본 문구.
- `test_basic_reason_when_purpose_does_not_matter`.
- `test_private_information_is_not_sent_to_ai`: 흡연·음주를 켜고 제목 "비밀 제목", 정한 숙소 "비밀 숙소"/"비밀 주소"로 추천했을 때, AI에 보낸 글에 도시 이름(부산)은 있고 아이디, 별명, "비밀", "흡연", "음주", "알레르기", "종교"는 없다.

##### 4. 끝났는지 확인

- `.env`에 `AI_API_KEY`가 있으면 1~5위 카드에 2문장 이유가, 6위부터는 "…곳이 문화 관광지입니다. 고른 조건을 모두 점수에 반영했습니다." 같은 기본 문구가 보인다. Key를 비워도 추천은 그대로 된다.

---

### F36 숙소 점수 계산

| 항목 | 내용 |
|---|---|
| 요구사항 | F36 숙소 점수 계산 (우선순위 높음). 기준은 `docs/spec.md` 5번 "숙소 추천", 11번 18 |
| 먼저 할 프롬프트 | F35(숙소 자료), F14(숙소 설문), F16(`total_score`) |
| 만드는 곳 | `trips/lodging_scoring.py` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

선택 설문의 숙소 문항(위치, 종류·등급, 시설, 가격)으로 숙소마다 100점 점수를 매긴다. 치안·청결·방음처럼 자료가 없는 조건은 점수에 넣지 않고 화면에 "확인 필요"로 알린다. 답하지 않았거나 자료가 없는 항목은 `None`으로 두고 남은 만점을 100점으로 바꾼다(F16의 `total_score(detail, MAX_SCORES)`를 그대로 씀). 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 상수

```python
MAX_SCORES = {'location': 45, 'kind': 20, 'facilities': 20, 'price': 15}
SAVED_COUNT = 5
NEAR_SPOTS = 5            # 가고 싶은 관광지가 없을 때 거리를 잴 가까운 관광지 수
FULL_SCORE_METERS = 1000  # 이 거리까지 만점
ZERO_SCORE_METERS = 3000  # 이 거리부터 0점
OVER_BUDGET_LIMIT = 1.5   # 요금이 예산의 이 배수가 되면 0점
DEFAULT_CAPACITY = 2      # 객실 최대 인원을 모를 때
NEARBY_KEYS = {'transit_nearby': 'transit', 'restaurants_nearby': 'restaurants',
               'shops_nearby': 'shops', 'medical_access': 'medical'}  # 문항 → Lodging.nearby 이름
LOCATION_KEYS = ('city_center', 'attractions_nearby', *NEARBY_KEYS)
GRADES = {'실속형': (1, 2), '표준형': (3,), '고급형': (4, 5)}
# 넓은 섬이라 여행지 좌표가 도심이 아닌 곳. 도심까지의 거리를 재지 않는다.
NO_CENTER = {('제주', 'KR'), ('오키나와', 'JP'), ('발리', 'ID')}
```

##### 2. 거리 재기 `Distances(trip)`

- `center`: 여행지 좌표(NO_CENTER면 None).
- `wanted`: 이 여행지에 있는 가고 싶은 관광지 좌표(숙소를 옮기는 여행은 그 구간 도시의 것만). 없으면 `spots` = 그 도시 모든 관광지 좌표.
- `measure(lodging)` → `{문항: 미터}`:
  - `city_center`: 도심까지 직선거리(반올림 m).
  - `attractions_nearby`: 가고 싶은 관광지가 있으면 그 모두의 평균, 없으면 가까운 5곳의 평균.
  - `transit_nearby` 등: `lodging.nearby`에 키가 있을 때만(값이 null이면 3km 안에서 못 찾음). 키가 없으면 넣지 않는다(모름).

##### 3. 항목별 점수

- **위치 45** `location_score(preferences, distances)`
  - `wanted_places`: 위치 문항 중 중요도(1, 2)를 고른 것. 하나도 안 골랐으면 `{'attractions_nearby': 1}`.
  - `measured_places`: 그중 거리를 잰 것. 하나도 못 재면 관광지 거리라도 있으면 `{'attractions_nearby': 1}`.
  - 가까움 `_closeness(m)`: 1km까지 1, 3km부터 0, 그 사이 비례. null은 0.
  - 점수 = 45 × 중요도로 가중 평균한 가까움. 잴 것이 없으면 `None`.
- **종류·등급 20** `kind_score`: 종류를 골랐으면 `kind in lodging_types`, 등급을 골랐고 숙소 등급을 알면 `grade in GRADES[...]`. 맞은 비율 × 20(둘 다 골랐으면 반씩). 판단할 것이 없으면 `None`.
- **시설 20** `facilities_score`: 고른 시설 가운데 숙소 자료에 있는지 없는지 적혀 있는 것만으로 `있음 수 / 확인된 수 × 20`. 확인된 것이 없으면 `None`.
- **가격 15** `price_score`: 일행 1박 요금 `total_price = price × room_count`, `room_count = ceil(인원 / (capacity or 2))`. `nightly_lodging_budget` 이하면 15, 1.5배 이상이면 0, 사이는 비례. 예산이나 요금을 모르면 `None`.

##### 4. 순위 `rank_lodgings(trip)`

- 그 여행지의 숙소 모두 `{'lodging', 'detail', 'total', 'distances'}`.
- 정렬: `-round(total, 6)` → `None`이 적은 곳 → 고른 시설 중 있다고 확인된 수가 많은 곳(`confirmed_facilities`) → 관광지 평균 거리가 짧은 곳 → 이름.
- 5곳(`SAVED_COUNT`).
- `skipped_scores(preferences)`: 회원이 답하지 않아 계산하지 않는 항목(`kind`: 종류도 없고 등급이 상관없음, `facilities`: 시설 없음, `price`: 예산 없음). 이유 글(F37)과 화면이 "고르지 않음"과 "확인 필요"를 나누는 데 쓴다.

##### 5. 테스트 (`trips/test_lodgings.py`의 점수 부분)

- `test_location`: 1km까지 만점, 3km부터 0, 그 사이 비례, 중요도 가중 평균, 아무것도 고르지 않으면 관광지 거리, `nearby`에 키가 없으면 모름.
- `test_wanted_attractions`: 가고 싶은 관광지가 있으면 그곳까지의 거리만 본다.
- `test_wide_islands_have_no_center`: 제주·오키나와·발리는 도심 거리를 재지 않는다.
- `test_kind`: 종류와 등급을 둘 다 고르면 반씩, 등급을 모르면 종류만으로.
- `test_facilities`: 확인된 시설만 분모, 모두 모르면 `None`.
- `test_price`, `test_price_for_the_whole_group`: 객실 수 올림(정원을 모르면 2명), 예산 안 15점, 1.5배 0점.
- `test_same_score_order`, `test_five_places`, `test_only_five`: 동점 규칙과 5곳까지.

##### 6. 끝났는지 확인

- 같은 도시에서 "고급형 + 수영장"을 고르면 4~5성이고 수영장이 확인된 숙소가 위로 온다.

---

### F37 숙소 Top 5 표시·선택

| 항목 | 내용 |
|---|---|
| 요구사항 | F37 숙소 Top 5 표시·선택 (우선순위 높음), NF07 출처 표시 |
| 먼저 할 프롬프트 | F36, F17(`loadRecommendations`, `ScoreCoverage`), F18(`ask_reasons`, `fill_prompt`). 구간은 F38, 구글 정보는 F40 |
| API | 43 숙소 추천, 44 숙소 추천 결과 조회, 20 여행 수정(숙소 고르기), 48 구간 숙소 고르기 |
| 화면 | `/trips/:id/lodging` (`TripLodgingView.vue`), `LodgingMedia.vue`, `GoogleLodgingPhoto.vue`, `wikimediaLodging.js` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

여행지를 고른 뒤 그 도시의 숙소 5곳과 AI 추천 이유를 보여 주고 회원이 직접 고르게 한다. 건너뛸 수 있다. 고른 숙소는 일정의 거점이 되고 본인에게만 보인다. 예약 기능은 없다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 `LodgingRecommendation`

| 필드 | 타입 |
|---|---|
| trip | FK Trip, CASCADE, related_name `lodging_recommendations` |
| stay | FK TripStay, CASCADE, null (구간마다 따로 추천, F38) |
| lodging | FK Lodging, CASCADE, `+` |
| rank, score | PositiveSmallInteger |
| score_detail | JSONField |
| ai_reason | TextField |

`ordering=['rank']`. 제약 둘: `UniqueConstraint(['trip','lodging'], condition=Q(stay__isnull=True), name='unique_lodging_recommendation')`, `UniqueConstraint(['stay','lodging'], condition=Q(stay__isnull=False), name='unique_stay_lodging_recommendation')`.

##### 2. API (`LodgingRecommendationView`, F17의 `RecommendationView`를 이어받음)

- **43 `POST /api/v1/trips/{id}/lodging-recommendations/[?stay=구간번호]`**: 여행지가 없으면 400 `{"detail": "여행지를 먼저 골라 주세요."}`. 구간이 있으면 `stay_trip(trip, stay)`(그 구간의 도시·숙소·날짜로 바꾼 저장하지 않는 복사본, F38)으로 계산. `rank_lodgings` → `lodging_reasons.make_reasons`(저장 전에) → 그 구간 결과만 지우고 `bulk_create`. 결과가 있으면 201, 없으면 200.
- **44 `GET`**: 저장한 결과. 없는 `stay` 번호는 404.
- 응답 줄 `LodgingRecommendationSerializer`(context에 `trip`과 `distances`): `rank, lodging, name, kind, address, grade, price, rooms, total_price, facilities, distances, image_url, latitude, longitude, source, source_id, score, score_detail, ai_reason`. `distances`는 매번 `Distances.measure`로 잰다.
- 고르기: 구간이 없으면 API 20 `PATCH {lodging}`(그 여행지의 숙소여야 함, 구간이 있는 여행은 `숙소를 옮기는 여행은 구간마다 숙소를 골라 주세요.`), 구간이 있으면 API 48(F38). `null`이면 숙소 없이.

##### 3. AI 이유 (`trips/lodging_reasons.py`)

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

##### 4. 화면 `/trips/:id/lodging` (이름 `trip-lodging`)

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

##### 5. 숙소 사진 (`LodgingMedia.vue`)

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

##### 6. 테스트

- 백엔드(`trips/test_lodgings.py`): `test_recommend_and_read_again`, `test_recommending_again_replaces_the_result`, `test_before_choosing_destination`(400), `test_city_without_lodgings`(200 []), `test_other_persons_trip`(403), `test_choose_and_cancel`, `test_lodging_in_another_city`(거절), `test_list_does_not_show_lodging`(목록에 숙소 없음), `test_choosing_lodging_keeps_the_result`, `test_own_lodging_with_a_known_name_is_the_base`, `test_changes_that_remove_lodging`, `test_ai_reason`, `test_strange_ai_answers`, `test_basic_reason`, `test_what_is_sent_to_ai`(숙소 이름·주소와 회원 정보가 AI에 가지 않음).
- `trips/test_stays.py`의 `test_recommends_lodgings_of_each_stay`: 구간마다 그 도시 숙소만, 결과가 섞이지 않음.
- 프론트: `wikimediaLodging.test.js`(숙소가 아닌 항목 제외, 이름·거리 조건, 라이선스 거르기, P180 찾기), `stayEstimate.test.js`.

##### 7. 끝났는지 확인

- 숙소가 필요한 여행에서 여행지를 고르면 베리가 자는 화면이 잠깐 보인 뒤 숙소 5곳이 나오고, 고르면 일정 화면에서 AI 일정이 바로 시작된다.

---

### F38 여러 도시와 숙소 옮기기

| 항목 | 내용 |
|---|---|
| 요구사항 | F38 여러 도시와 숙소 옮기기 (우선순위 높음). spec 5번(함께 다닐 도시), 6번(숙소 구간) |
| 먼저 할 프롬프트 | F17, F37, F14(설문의 여러 도시 `surveyStops.js`, `rowDrag.js`), F09(`nearby.py`) |
| API | 46 숙소 구간 조회, 47 숙소 구간 바꾸기, 48 구간 숙소 고르기. 17·20의 `stay_plan`, 22의 `companions`·`stay_plan` |
| 화면 | 추천 카드의 "함께 다니기 좋은 도시"와 `나눠서 가기`, 숙소 화면의 `숙소 구간` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

여행지 카드에 함께 다니기 좋은 도시와 박 수 나누기 안을 보여 주고, 숙소를 옮기며 여러 도시에 묵을 수 있게 한다. 구간마다 그 도시의 숙소를 추천하고 고른다. 숙소 구간과 숙소 위치는 본인에게만 보이고, 공개 코스에는 도시와 박 수만, 복제에는 도시와 박 수만 넘긴다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 `TripStay`

```python
class TripStay(models.Model):
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='stays')
    order = models.PositiveSmallIntegerField('순서')
    destination = models.ForeignKey(Destination, on_delete=models.CASCADE, related_name='+', verbose_name='여행지')
    lodging = models.ForeignKey(Lodging, on_delete=models.SET_NULL, null=True, blank=True, related_name='+', verbose_name='숙소')
    nights = models.PositiveSmallIntegerField('박 수', validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['order']
        constraints = [models.UniqueConstraint(fields=['trip', 'order'], name='unique_trip_stay_order')]
```

구간이 없으면 여행 전체가 대표 여행지(`Trip.destination`)와 고른 숙소(`Trip.lodging`) 한 구간이다. 날짜는 시작일부터 박 수를 차례로 더한다. 구간이 바뀌는 날은 아침에 앞 숙소에서 나와 밤에 다음 숙소에 묵는다.

##### 2. 구간 도우미 (`trips/stays.py`)

- `stays_of(trip)`: 구간을 순서대로, 구간마다 `check_in`, `check_out`을 붙여서. 구간이 없으면 저장하지 않은 한 구간(박 수 = 일수 − 1).
- `day_stays(stays, day)` → `(아침 구간, 밤 구간)`. 첫날 아침과 마지막 날 밤은 같은 구간. `is_moving(morning, night)`.
- `where(stay)`(숙소 좌표 또는 None), `center(stay)`(없으면 도시 중심), `stay_trip(trip, stay)`(도시·숙소·날짜만 바꾼 복사본, 저장하지 않음), `cities(stays)`(처음 나온 순서, 겹치지 않게), `trip_destination_ids(trip)`(구간 도시와 그 근교).
- `_name_key(name) = re.sub(r'[\W_]+', '', name).casefold()`, `own_lodging(trip, destination)`(F14).
- `save_stays(trip, entries)`(`transaction.atomic`): 빈 목록이면 구간을 지우고(`end_stays`: 대표 여행지 구간에서 고른 숙소는 `Trip.lodging`으로 남김) 한 숙소로. 같은 자리에 같은 도시가 오면 그 구간(과 숙소 추천)을 그대로 쓴다. 처음 구간을 만들 때 이미 고른 숙소는 그 도시의 첫 구간으로 옮기고 `Trip.lodging`은 비운다.
- `fit_stays(trip)`: 여행 기간이 바뀌면 마지막 구간부터 박 수를 줄이거나 마지막 구간에 더한다. 0박 구간은 지우고, 한 구간만 남으면 구간을 모두 지운다. F14의 PATCH가 날짜가 바뀌면 부른다.

##### 3. 구간 검사 (`trips/serializers.py`)

- `StayInputSerializer`: `destination`(PK), `nights`(정수 1~365), `lodging`(PK, null, 선택).
- `check_stays(main, nights, value)` — API 47과 설문의 `stay_plan`이 함께 쓴다. 빈 목록은 한 숙소.
  - 대표 여행지가 없으면 `여행지를 먼저 골라 주세요.`
  - 1개면 `숙소를 옮기려면 구간을 두 개 이상 넣어 주세요. 한 숙소에만 묵으려면 빈 목록을 보내 주세요.`
  - 2박 미만 여행이면 `여러 도시에 묵으려면 2박 이상인 여행이어야 합니다.`
  - 합계가 다르면 `구간의 박 수를 더하면 {n}박이 되어야 합니다.`
  - 다른 나라 도시: 묶인 지역(F09의 `REGIONS`)이 아니면 `{대표}와(과) 같은 나라의 여행지만 고를 수 있습니다. 유럽 나라끼리, 홍콩과 마카오는 함께 고를 수 있습니다.`, 거리가 `stay_km(nights, abroad=True)`보다 멀면 `{도시}은(는) {대표}에서 {1,234}km 떨어져 있어 {n}박 여행에는 너무 멉니다. 다른 나라 도시는 {한도}km 안에서 골라 주세요.`
  - 숙소가 그 도시 것이 아니면 `{도시}에 있는 숙소를 골라 주세요.`
  - 대표 여행지가 어느 구간에도 없으면 `대표 여행지인 {대표}을(를) 한 구간에 넣어 주세요.`
  - 같은 나라 도시는 거리를 막지 않는다. 도시 수도 막지 않는다(구간마다 1박 이상이라 박 수만큼까지).
- `StaySerializer`(본인만): `id, order, destination, destination_name, nights, check_in, check_out, lodging, lodging_name, lodging_location, lodging_address`.
- `TripSerializer.stays`는 저장된 구간만(없으면 []). `stay_plan`이 오면 `{'stay_plan': 오류}`로 감싼다. 숙소를 옮기는 여행은 가고 싶은 관광지와 일정에 구간 도시의 관광지도 넣을 수 있다.
- `TripListSerializer.cities`: 묵는 도시 이름 목록.

##### 4. API (`TripScheduleView`를 이어받아 `get_trip(lock=)`과 `IsTripOwner`)

- **46 `GET /api/v1/trips/{id}/stays/`**: 저장된 구간 목록(없으면 []).
- **47 `PUT` 같은 주소** `{ "stays": [{destination, nights, lodging?}] }`: `select_for_update`로 잠그고 `StayPlanSerializer`(`check_stays(trip.destination, trip.days - 1, value)`) → `save_stays` → 구간 목록.
- **48 `PATCH /api/v1/trips/{id}/stays/{stay_id}/`** `{ "lodging": 번호 또는 null }`: `StayLodgingSerializer`, 그 구간 도시의 숙소가 아니면 `{도시}에 있는 숙소를 골라 주세요.` 응답은 날짜가 붙은 그 구간.

##### 5. 함께 다니기 좋은 도시와 나누기 안 (`trips/companions.py`, 설문 Q41)

```python
COMPANION_COUNT = 3
ISLANDS = {('제주', 'KR'), ('오키나와', 'JP'), ('발리', 'ID'), ('호놀룰루', 'US')}
FLIGHT_KM = 500     # 이보다 멀면 비행기로 가는 도시로 본다.
FLIGHT_NIGHTS = 4   # 비행기로 가는 도시는 이 박 수부터 권한다.
FLIGHT_STAY = 2     # 비행기로 가는 도시에는 이만큼 이상 묵는다. 이동에 반나절을 쓰기 때문이다.
MOVE = '숙소 옮기기'
ONE_CITY = '넣지 않기'
```

- `round_score(x) = int(x + 0.5)`, `count_sights()`(도시별 맛집을 뺀 관광지 수), `by_air(destination, name, km)`(500km 초과이거나 출발·도착 도시가 섬).
- `companions_for(trip, destination, ranked, sights)`:
  - `day_trip == '넣지 않기'`면 [].
  - 후보는 추천에서 빠지지 않았고(`rank_destinations(trip, limit=None)`의 결과) 관광지가 있는 도시.
  - 숙소 옮기기면 거리 한도 `stay_km(nights)`(다른 나라 `stay_km(nights, abroad=True)`), 그 밖(넣기·상관없음·답 없음)은 근교 100km.
  - 비행기로 가는 도시는 숙소 옮기기이고 4박 이상일 때만.
  - 점수 높은 순 → 가까운 순 → 번호, 3곳. `[{destination, name, country_code, distance_km, score, sights, flight}]`.
- `stay_plan(trip, destination, score, companions)`: 숙소 옮기기이고 2박 이상이고 함께 다닐 도시가 있을 때만.
  - 2~4박은 두 도시, 5박부터 세 도시(후보가 둘 이상이면).
  - 함께 다닐 도시는 `max(1, 박 수 // (도시 수 + 1))`박, 비행기 도시는 2박 이상. 대표 여행지는 어느 도시보다 적지 않게 묵는다. 안 되면 도시 수를 줄인다.
  - 순서: 대표 여행지 먼저, 그다음 고른 도시를 가까운 순으로. `[{destination, name, nights}]`.
  - 안의 점수 `plan_score` = 도시 점수를 박 수로 가중 평균해 `round_score`.
- API 22(F17)가 도시마다 이 둘을 계산해 `Recommendation.companions`, `stay_plan`, `plan_score`에 저장한다. `day_trip`이 바뀌면 F14의 PATCH가 추천 결과를 지운다.

##### 6. 화면

`stays.js`: `nightsOf(trip)`, `staysOf(trip)`(구간이 없으면 여행 전체 한 구간 객체), `dayStays`, `cityNames`, `citiesOf(trip)`(`[{id, name}]`), `stayText(stays)`(`서울 2박 → 부산 1박`), `isMove(item)`(관광지가 없고 제목이 `숙소 이동`으로 시작), `withDates(stays, start)`, `countryOf(city, home)`(다른 나라면 한국어 나라 이름. 나라 이름에 도시 이름이 들어 있으면 빈칸, 예: 홍콩), `cityLabel(city, home)`(`런던(영국)`), `placeText(trip, empty = '여행 코스')`.

추천 카드(F17 `TripRecommendView.vue`):

- `companions`가 있으면 `함께 다니기 좋은 도시`(숙소 옮기기) 또는 `근교 당일치기로 가기 좋은 도시`: `{도시}({거리}km · {점수}점), …` — 괄호 안은 다른 나라면 나라 이름, 거리, 비행기면 `비행기`, 점수.
- `stay_plan`이 있으면 `.stay-plan`: `나눠서 가기: <b>{stayText(stay_plan)}</b> · <b>{plan_score}점</b> <span class="sub">(도시 점수를 묵는 날수로 평균)</span>` + 버튼 `나눠서 가기`(누르는 동안 `저장하는 중`). 누르면 API 20 `{destination}` 후 API 47 `{stays}`.

숙소 화면(F37 `TripLodgingView.vue`)의 `section.box.stays` `숙소 구간`(2박 이상 여행만):

- 한 구간: `{도시}에서 {n}박 동안 한 숙소에 묵습니다. 중간에 숙소를 옮기거나 다른 도시에 묵으려면 숙소 옮기기를 눌러 주세요.` + `숙소 옮기기`.
- 여러 구간: 탭 버튼 `{n}. {도시} {박}박 ({체크인 MM-DD}~{체크아웃 MM-DD}) · {숙소 이름 또는 '숙소 미선택'}`(`aria-pressed`). 누르면 그 구간 추천을 불러온다. + `구간 바꾸기`.
- 고치기 form: 설명 "여행 기간 {n}박을 나눠 주세요. 같은 도시에서 숙소만 바꿀 수도 있습니다. 같은 나라의 도시를 고를 수 있고, 유럽 나라끼리와 홍콩·마카오는 다른 나라 도시도 고를 수 있습니다(여행이 길수록 먼 도시까지). 대표 여행지({도시})는 한 구간에 넣어야 합니다. 숙소를 옮기는 날은 아침에 숙소를 옮기고 그 도시를 다닙니다. 왼쪽 손잡이를 끌어 순서를 바꿀 수 있습니다."
  - 처음 열 때 구간이 하나면 대표 도시 두 줄(반을 올림해서 나눔). 도시 목록은 API 11 `?nights=`의 `country_cities`. 못 받으면 `다른 도시 목록을 불러오지 못했습니다. 같은 도시에서 숙소만 옮길 수 있습니다.`
  - 줄: 손잡이(`useRowDrag`), 도시 select(`{도시} (대표 여행지)`, `{도시(나라)} · {km}km · 관광지 {n}곳`), 박 수, `×`(2줄 이하면 막힘, title `구간은 두 개 이상이어야 합니다`).
  - `합계 {n}박 / {m}박`(다르면 빨간 `error`). `구간 더하기`(박 수만큼 줄이 있으면 막힘, `withStop` 후 새 줄 도시는 대표 여행지), `구간 저장`(합계가 맞을 때만, `저장하는 중`), 구간이 여럿이면 `한 숙소에만 묵기`(빈 목록 PUT), `취소`. 오류는 서버의 `stays[0]` 또는 `숙소 구간을 저장하지 못했습니다.`

설문(F14)의 1단계 "어느 도시에 몇 박 묵나요?"는 같은 `surveyStops.js` 규칙으로 `stay_plan`을 보낸다.

##### 7. 테스트

- `trips/test_stays.py`: `test_no_stays_means_one_stay`, `test_destination_lists_same_country_cities`, `test_split_moves_chosen_lodging_into_its_city`, `test_replacing_keeps_same_city_in_same_place`, `test_same_city_lodging_change`, `test_empty_list_goes_back_to_one_stay`, `test_rejects_wrong_plans`(박 수 합계, 2박 미만, 한 구간, 대표 여행지 없음, 다른 도시 숙소), `test_choose_lodging_for_a_stay`, `test_trip_lodging_is_chosen_per_stay`, `test_destination_change_removes_stays`, `test_own_lodging_is_used_in_its_city`, `test_own_lodging_clears_stay_lodgings`, `test_date_change_fits_last_stay`, `test_day_stays`, `test_survey_answer`, `test_move_suggests_far_cities_and_split`, `test_short_trip_reaches_500km_without_flights`, `test_longer_trip_reaches_farther`, `test_flight_city_gets_two_nights`, `test_five_nights_use_three_cities`, `test_day_trip_suggests_nearby_only`, `test_one_city_suggests_nothing`, `test_changing_answer_clears_recommendations`, `test_public_course_shows_cities_without_lodging`. (일정·경로 쪽 테스트는 F19, F39에서)
- `trips/test_stay_plan.py`: 설문의 도시가 구간이 됨, 도시 수 제한 없음, 한 도시면 구간 없음, 다른 도시의 가고 싶은 관광지, 도시를 빼면 그 관광지도 빠짐, 틀린 안이면 아무것도 저장 안 함, 고칠 때 고른 숙소 유지와 구간 끝내기, 대표 도시를 바꾸면 구간 교체.
- `trips/test_regions.py`: 묶인 지역, 박 수별 거리 한도, 지역 안 국경 넘기, `?nights=`로 도시 목록, 구간의 다른 나라 도시 거리, 함께 다닐 도시의 국경 넘기.
- 프론트: `stays.test.js`(staysOf, dayStays, cityLabel, countryOf, withDates).

##### 8. 끝났는지 확인

- 설문에서 "숙소를 옮기며 여러 도시 다니기"를 고르고 2박 이상 여행을 추천받으면 카드에 "나눠서 가기: {대표 도시} n박 → {다른 도시} n박"이 보이고, 누르면 숙소 화면에 구간 탭이 생긴다.

---

### F20 일정 직접 작성·수정

| 항목 | 내용 |
|---|---|
| 요구사항 | F20 일정 직접 작성·수정 (우선순위 높음), spec 10번 API 26~29, 순서도 6 |
| 먼저 할 프롬프트 | F14(여행), F38(숙소 구간과 `trip_destination_ids`) |
| API | 26 `GET`, 27 `POST /api/v1/trips/{id}/schedules/`, 28 `PATCH`, 29 `DELETE /api/v1/trips/{id}/schedules/{schedule_id}/` |
| 화면 | `/trips/:id/schedule`(trip-schedule)의 "일정 추가" 창, `ScheduleDayList.vue` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

회원이 여행 일정을 한 칸씩 직접 넣고, 고치고, 지운다. 일정은 여행 기간 안이어야 하고, 같은 날 다른 일정과 시간이 겹치면 안 된다(끝나는 시각과 다음 시작 시각이 같은 것은 된다). 관광지를 고른 일정은 그 여행지나 근교 도시의 관광지여야 한다. 회원이 지운 관광지는 AI가 다시 짤 때 넣지 않도록 기억해 두고, 직접 다시 넣으면 그 기억을 지운다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 (`trips/models.py`, migration은 이 앱 담당자만 만든다)

`ScheduleItem` — 일정 한 칸

| 필드 | 내용 |
|---|---|
| trip | FK Trip, CASCADE, related_name `schedules` |
| attraction | FK Attraction, SET_NULL, null/blank, related_name `+` (식사·숙소 이동처럼 관광지가 없는 일정은 null) |
| title | CharField '제목' 100 |
| date | DateField '날짜' |
| start_time, end_time | TimeField '시작 시각', '끝 시각' |
| cost | PositiveIntegerField '비용(원)', 기본 0 |
| is_fixed | BooleanField '고정', 기본 False (이미 예약해서 바꾸면 안 되는 일정, F21) |

`Meta.ordering = ['date', 'start_time', 'id']`, `__str__`은 `f'{self.date} {self.title}'`.

`Trip.excluded_attractions`(F14에서 만든 M2M, "뺀 관광지")를 여기서 쓴다.

##### 2. 직렬화 (`ScheduleItemSerializer`)

- 필드 순서: `id, attraction, attraction_name, title, date, start_time, end_time, cost, is_fixed, open_hours, category, latitude, longitude, address, warnings`. `title`은 `required=False`.
- `start_time`, `end_time`은 `TimeField(format='%H:%M')`. `cost`는 `StrictIntegerField(min_value=0, max_value=2_147_483_647, required=False)`(문자 숫자 "8000"은 받지 않는다).
- 읽기 전용(관광지가 없으면 기본값): `attraction_name`(`attraction.name`, None), `address`(''), `open_hours`(''), `category`(None), `latitude`(None), `longitude`(None). 위치와 분류는 일정 지도(F26)에서 쓴다.
- `warnings`는 `SerializerMethodField`. 규칙은 F22에서 만든다.
- `validate(attrs)` (고칠 때는 보내지 않은 값을 원래 값으로 채워 검사한다. 순서대로):
  1. 날짜가 여행 기간 밖 → `{'date': '여행 기간 안의 날짜를 골라 주세요.'}`
  2. `start >= end` → `{'end_time': '종료 시각은 시작 시각보다 늦어야 합니다.'}`
  3. 관광지의 여행지가 `trip_destination_ids(trip)`(여행지·숙소 구간 도시·근교 100km, F38) 밖 → `{'attraction': PLACE_OUTSIDE}`, `PLACE_OUTSIDE = '이 여행지나 근교 도시의 관광지를 골라 주세요.'`
  4. 같은 날 `start_time__lt=end, end_time__gt=start`인 일정이 있으면(고칠 때는 자기 자신 제외) → `{'start_time': '다른 일정과 시간이 겹칩니다.'}`
  5. 관광지가 있고 `title`을 보내지 않았으면(새로 만들 때, 또는 고칠 때 관광지를 바꿨으면) `title = attraction.name[:100]`
  6. 그래도 제목이 비면 → `{'title': '일정 이름을 입력해 주세요.'}`
- serializer context에 `trip`을 넣는다.

##### 3. API (`trips/urls.py`)

```python
path('trips/<int:pk>/schedules/', views.ScheduleListView.as_view()),
path('trips/<int:pk>/schedules/<int:schedule_id>/', views.ScheduleDetailView.as_view()),
```

- 공통 부모 `TripScheduleView(GenericAPIView)`: `permission_classes = [IsAuthenticated, IsTripOwner]`, `serializer_class = ScheduleItemSerializer`. `get_trip(lock=False)`은 `lock`이면 `select_for_update()`로 읽고 `check_object_permissions`. 남의 여행은 403, 로그인하지 않으면 401.
- **26 GET**: 이 여행의 일정만 `select_related('attraction')`, 날짜·시각 순 목록(페이지 없음). 없으면 `[]`.
- **27 POST**: `transaction.atomic` 안에서 여행을 잠그고 저장 → 201. 저장한 관광지는 `include_again(trip, item.attraction_id)`.
- **28 PATCH**(부분 수정): 다른 여행의 일정 번호면 404. 저장 후 `include_again`.
- **29 DELETE**: 관광지가 있는 일정이면 `trip.excluded_attractions.add(attraction_id)`("회원이 뺀 곳은 AI가 다시 짤 때 넣지 않는다"), 지우고 `unpublish_if_empty(trip)` → 204.
- `include_again(trip, *attractions)`: 비어 있지 않은 번호만 `excluded_attractions.remove`.
- `unpublish_if_empty(trip)`: 공개한 여행(F31)인데 일정이 하나도 없으면 `is_public=False`로 저장.

##### 4. 화면 (`views/trips/TripScheduleView.vue`의 일정 추가 창)

일정 화면의 머리와 지도는 F22·F26, AI 상자는 F19에서 만든다. 여기서는 일정 추가·수정 창과 하루 목록을 만든다.

- 창은 `<dialog ref="editorSheet" class="sheet wide" aria-labelledby="editor-title">`. 머리: `<small>MY PLAN</small>`, 제목 `일정 수정`/`일정 추가`, `닫기`(aria-label `일정 추가 닫기`, autofocus).
- 일정 추가 창과 날짜별 일정 창(F22)은 한 번에 하나만 연다(`openSheet(name)`이 다른 창을 닫고 `showModal()`). 열린 창을 `wardrobe.dialog`에 넣어 업적 알림(F43)이 창 뒤에 가려지지 않게 한다. 화면을 떠나면 모두 닫는다(`onBeforeUnmount(closeSheets)`).
- 바로가기 단추로 열면 남은 안내를 지운다. 날짜별 일정 창에서 `수정`을 눌러 왔으면(`returnTo = 'timeline'`) 저장하거나 `수정 취소`하면 그 창으로 돌아간다. 창을 닫으면 고치던 일정은 취소한다.
- 폼(`fieldset :disabled="busy" class="schedule-fields"`):
  - `날짜` date(min 시작일, max 종료일, 필수), `시작 시각`·`종료 시각` time(필수).
  - 여행지가 있으면 `<details>` `관광지 선택 (선택)` + `AttractionPicker single`(F14, 여러 도시면 `cities`). 고른 관광지가 있으면 펼쳐 둔다.
  - `일정 이름`(maxlength 100, 관광지를 안 골랐으면 필수, placeholder는 고른 관광지 이름 또는 `예: 점심 식사`).
  - `비용 (원)` number(min 0, max 2147483647, step 1). 빈 값은 0으로 보낸다.
  - `고정` 체크(F21). 기본으로 켜 둔다.
- 단추: `일정 추가`/`수정 저장`(primary, submit), 고칠 때만 `수정 취소`.
- 저장: 보낼 때 제목은 앞뒤 공백을 지우고, 비었으면 보내지 않는다(관광지 이름이 들어간다). `attraction`은 고른 관광지 번호 또는 null. 성공하면 목록을 바꾸고 선택 날짜를 그 날로, 폼을 비우고, 뺀 관광지 목록에서 그 관광지를 꺼내고, `changed = true`(F19의 다시 짜기 안내), 안내 `일정을 추가했습니다.`/`일정을 수정했습니다.`. 새로 넣을 때는 창을 그대로 둬서 이어서 넣을 수 있다. 실패하면 `accountError(err, '일정을 저장하지 못했습니다.')`.
- 수정 시작: 폼을 그 일정으로 채우고(고정은 켠다), 관광지가 있으면 고른 칸에 넣는다(숙소를 옮기는 여행이면 도시 이름은 비운다).
- 삭제: `window.confirm('{제목} 일정을 삭제할까요?')`. 성공하면 관광지는 뺀 목록에 넣고 `일정을 삭제했습니다. 다시 짤 때 이곳은 넣지 않습니다.`(관광지가 없으면 `일정을 삭제했습니다.`). 실패 `일정을 삭제하지 못했습니다.`.
- 창 오른쪽 `section.schedule-day.day-peek`: `{날짜} <span>{n}개 일정</span>`, `날짜를 바꾸면 그날 일정이 여기에 보입니다. 시간이 겹치면 표시합니다.` 일정이 없으면 `이 날짜에는 아직 일정이 없습니다.` 넣으려는 시간과 겹치는 일정 번호(`overlapIds`: 같은 날, 고치는 일정 제외, `item.start < end && start < item.end`)를 넘긴다.
- 요청이 끝나기 전에 다른 여행으로 바뀌었으면(`trip.value !== currentTrip`) 결과를 버린다.

`ScheduleDayList.vue` (props `items`, `busy`, `editingId`, `overlaps`; emits `toggle`, `edit`, `remove`):

- `ul.day-list`의 항목마다 `data-stop`(1부터)을 두고, `::before`로 날짜 색(`--route-color`) 동그라미 번호, `::after`로 다음 항목까지 점선(`3px dashed`)을 그린다.
- `{시작}~{끝} · {비용}원`(`Intl.NumberFormat('ko-KR')`), 제목, 태그 `고정`, `수정 중`(고치는 일정), `시간 겹침`(겹치는 일정), `영업시간 · {open_hours}`, 경고 목록(F22).
- 단추 `고정 해제`/`고정`(F21), `수정`(고치는 중이면 막음), `삭제`.

##### 5. 테스트

`trips/tests.py`:

- `ScheduleListTests`
  - `test_returns_only_this_trip_in_date_and_time_order`: 다른 여행 일정은 빠지고 `['오전', '오후', '다음 날']` 순서. 첫 줄 `date '2027-01-10'`, `start_time '10:00'`, `end_time '11:00'`, `attraction` 번호, `warnings`는 F22의 기본 문구.
  - `test_empty_schedule_returns_an_empty_list`
  - `test_schedule_requires_the_trip_owner`: 남의 여행 403, 로그아웃 401.
- `ExcludedAttractionTests.test_deleting_and_adding_again`: 관광지 일정을 지우면 204이고 `excluded_attractions`에 들어가며 API 19에도 보인다. 직접 다시 넣으면 빠진다. 여행 조건에서 되돌리거나 가고 싶은 곳으로 다시 고르면 빠진다.
- `ScheduleWriteTests` (값 `{'date': '2027-01-10', 'start_time': '10:00', 'end_time': '11:30', 'attraction': 해변, 'cost': 8000, 'is_fixed': True}`)
  - `test_create_edit_and_delete_an_attraction_schedule`: 201, 제목은 관광지 이름, 고정, 비용 8000. PATCH `end_time '12:00'` → 200, DELETE 204 → 빈 목록.
  - `test_rejects_invalid_time_date_and_attraction`: `end_time '10:00'`→end_time, 기간 밖 날짜→date, 다른 도시 관광지→attraction, 관광지 없음+제목 없음→title. 하나도 저장되지 않는다.
  - `test_checks_overlaps_for_create_and_edit_but_accepts_adjacent_times`: 11:00~12:00은 400, 11:30~12:00은 201, 그 일정을 11:29 시작으로 고치면 400.
  - `test_other_users_and_other_trips_cannot_modify_a_schedule`: 다른 여행 주소로 지우면 404, 남은 POST·PATCH·DELETE 모두 403.
  - `test_warnings_and_existing_schedule_trip_constraints`: F22.

##### 6. 끝났는지 확인

- 일정 화면에서 `직접 일정 추가`를 눌러 관광지를 고르고 이름을 비운 채 저장하면 관광지 이름으로 들어간다. 같은 시간에 하나 더 넣으면 `다른 일정과 시간이 겹칩니다.`가 나오고, 오른쪽 목록에 `시간 겹침`이 붙는다.
- 관광지 일정을 지우면 "다시 짤 때 이곳은 넣지 않습니다."가 나온다.
- 남의 여행 일정 주소는 403이다.

---

### F21 예약 일정 고정

| 항목 | 내용 |
|---|---|
| 요구사항 | F21 예약 일정 고정 (우선순위 중간), spec 6번 AI 기능 규칙(고정 일정) |
| 먼저 할 프롬프트 | F20(`ScheduleItem.is_fixed`, API 28) |
| 쓰는 곳 | F19 API 24의 `keep_fixed`, F23 API 25의 `split_at` |
| 화면 | `ScheduleDayList.vue`의 `고정`/`고정 해제` 단추, 일정 추가 창의 `고정` 체크 |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

이미 예약한 공연, 식당, 투어처럼 바꾸면 안 되는 일정을 "고정"한다. AI가 일정을 다시 짜도(F19), 남은 일정을 다시 짜도(F23) 고정한 일정은 그대로 두고, 그 시간을 비워 두고 짠다. 회원이 직접 넣거나 고친 일정은 고정으로 시작하고, 회원이 언제든 풀 수 있다. AI에는 고정 일정의 **시간만** 알리고 제목은 보내지 않는다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 서버

- `ScheduleItem.is_fixed`(BooleanField '고정', 기본 False, 주석 "이미 예약해서 바꾸면 안 되는 일정")는 F20에서 만들었다. API 27·28로 바꾼다(PATCH `{"is_fixed": true}`만 보내도 된다).
- AI가 만든 일정은 고정하지 않은 상태(False)로 저장한다.
- API 24(`make_schedule`, F19):
  - `keep_fixed`(기본 True)면 고정 일정을 남기고 고정하지 않은 일정만 지운 뒤 새로 넣는다. false면 모두 지운다.
  - 고정 일정에 이미 있는 관광지는 후보에서 뺀다(`taken`). 꼭 갈 곳에서도 뺀다.
  - [날짜]의 `'고정 일정'`에 `"10:00~12:00"`처럼 시간만 적는다. 제목은 넣지 않는다.
  - `build_items`는 고정 일정과 겹치는 자리를 그 일정 끝 + (그 일정 위치에서 다음 곳까지 이동 분) 뒤로 미룬다.
  - 고정 일정이 식사면(`_meal_taken`: 제목이 `점심 식사`·`저녁 식사`이거나 맛집 관광지 — 15시 전 시작이면 점심, 아니면 저녁) 그날 그 식사는 다시 넣지 않는다.
  - 고정된 `숙소 이동` 일정(관광지 없음, 제목이 `숙소 이동`으로 시작)이 있으면 새로 넣지 않고 그 일정을 따른다.
- API 25(F23): `split_at(items, begin)`에서 고정 일정은 기준 시각 뒤여도 남기는 쪽(`kept`)에 넣는다.

##### 2. 화면 (`views/trips/TripScheduleView.vue`)

- 일정 추가 창의 `<label><input v-model="form.is_fixed" type="checkbox" /> 고정</label>`과 설명 `고정한 일정은 AI가 다시 짜도 그대로 둡니다.`
- 새 폼은 `is_fixed: true`로 시작한다(주석 "직접 넣거나 고친 일정은 AI가 다시 짜도 남도록 고정해 둔다. 회원이 풀 수 있다."). `수정`을 눌러도 고정을 켠다.
- `ScheduleDayList`에서 고정한 일정에 태그 `고정`, 단추 이름은 `고정 해제`(고정일 때) / `고정`.
- `toggleFixed(item)`: API 28에 `{ is_fixed: !item.is_fixed }`. 성공하면 그 줄을 바꾸고 `changed = true`(F19의 다시 짜기 안내), 안내 `{제목}을(를) 고정했습니다. 다시 짜도 그대로 둡니다.` 또는 `{제목}의 고정을 풀었습니다. 다시 짜면 AI가 바꿀 수 있습니다.` 실패 `accountError(err, '일정을 고정하지 못했습니다.')`.
- AI 상자(F19)의 안내:
  - 고정 일정이 없으면 `이미 정한 일정이 있으면 직접 일정 추가로 넣어 주세요. 직접 넣은 일정은 고정되어 AI가 그 시간은 비워 두고 짭니다.`
  - 일정이 있으면 `고정한 일정은 그대로 둡니다. AI가 바꿔도 되는 일정은 고정 해제를 눌러 주세요.`
  - 다시 짜기 확인 창 `고정하지 않은 일정 {n}개를 AI가 다시 짭니다. 고정한 일정은 그대로 두고 …`
- 화면은 언제나 `keep_fixed: true`를 보낸다. AI가 바꿔도 되는 일정은 회원이 일정마다 고정을 풀어 정한다.

##### 3. 테스트

- `trips/test_schedules.py`
  - `test_fixed_items_stay_and_the_rest_is_replaced`: 고정 일정(10:00~12:00, 제목 "비밀 약속")은 남고, AI가 고른 미술관 90분은 그 뒤 `12:10~13:40`에 들어가며, 고정하지 않은 옛 일정은 지워진다. AI 글에 `10:00~12:00`은 있고 `비밀 약속`은 없다. `keep_fixed: false`로 부르면 모두 바뀌어 `(일요일, '09:40', '11:10', '미술관', False)`만 남는다.
  - `test_deleted_and_fixed_places_are_not_planned_again`: 고정 일정에 있는 관광지는 후보에 없다.
- `trips/test_reschedule.py`
  - `test_ai_schedule_skips_a_meal_already_fixed`: 18:00~19:00 `저녁 식사`를 고정해 두고 AI가 `[미술관, {"meal": "저녁"}]`을 답하면 201이고 `[('09:40', '미술관'), ('18:00', '저녁 식사')]`. `저녁 식사`는 그 하나뿐이다.
  - `test_preview_keeps_started_and_fixed_items`: F23.
- `trips/tests.py`의 `ScheduleWriteTests.test_create_edit_and_delete_an_attraction_schedule`: `is_fixed: True`로 넣으면 그대로 저장된다.

##### 4. 끝났는지 확인

- 일정 하나를 `고정`하고 `AI 일정 재추천`을 누르면, 그 일정은 같은 시간에 남고 다른 일정은 그 시간을 피해 들어간다.
- `고정 해제`를 누르면 버튼 이름이 `고정 해제` → `고정`으로 바뀌고, 다시 짜면 AI가 그 일정을 바꿀 수 있다.

---

### F22 일정 확인

| 항목 | 내용 |
|---|---|
| 요구사항 | F22 일정 확인 (우선순위 높음), 순서도 6 |
| 먼저 할 프롬프트 | F20(일정 API와 `ScheduleDayList`), F21 |
| API | 26(일정 목록), 19·20(여행 읽기·이름 바꾸기) |
| 화면 | `/trips/:id/schedule`의 머리, 바로가기, "날짜별 일정" 창, `ScheduleDays.vue`, `TripNameEditor.vue`, `tripName.js` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

작성한 일정을 날짜별로 확인한다. 일정마다 영업시간과 경고(정기 휴무, 영업시간 밖)를 보여 주고, 날짜별·전체 비용을 더해 예산을 넘으면 알린다. 화면 머리에서 여행 이름을 바로 바꿀 수 있다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 경고 (`ScheduleItemSerializer.get_warnings`, F20에서 만든 필드)

- 관광지가 없는 일정(식사, 숙소 이동, 직접 쓴 일정)은 `[]`.
- 영업시간 글(`attraction.open_hours`, F06·F40)을 줄로 나눈다. 그날 요일이 `rf'쉬는 날:\s*(?:매주\s*)?{요일}요일'`에 딱 맞는 줄이 있으면 `정기 휴무 요일입니다. 방문 전 예외 운영을 확인해 주세요.`
- 줄이 1개이거나, 2개이고 둘째 줄이 `쉬는 날: 연중무휴`일 때만 첫 줄을 `rf'{CLOCK}\s*[~–-]\s*{CLOCK}'`(`CLOCK = r'([01]\d|2[0-3]):([0-5]\d)'`)로 읽는다. 여는 < 닫는이고 일정이 그 밖(시작이 여는 시각 전이거나 끝이 닫는 시각 뒤)이면 `등록된 영업시간을 벗어납니다.`
- 경고가 하나도 없으면 `['방문 전 영업시간과 쉬는 날을 확인해 주세요.']`.

##### 2. 일정 화면 머리 (`views/trips/TripScheduleView.vue`)

- `← 내 여행`(trips). 불러오는 중에는 제목 `일정 작성`과 `BerryWalk luggage` + `베리가 여행 일정을 가져오고 있어요!`(role status). 실패하면 `accountError(err, '일정을 불러오지 못했습니다.')` + `다시 시도`(`reload += 1`).
- 여행(API 19)과 일정(API 26)을 `Promise.all`로 함께 받는다. 주소가 바뀌면 `AbortController`로 앞 요청을 끊고 상태를 모두 비운다.
- `header.journey`:
  - `✦　YOUR ITINERARY`(가운데 전각 공백).
  - 제목 `{title || destination_name || '여행 일정'}` + `✎ 이름 바꾸기`(aria-label `{제목} 이름 바꾸기`). 누르면 같은 자리에 `TripNameEditor large`, 끝나면 이름 바꾸기 단추로 초점을 돌린다. 바꿨으면 안내 `여행 이름을 "{이름}"(으)로 바꿨습니다.`
  - `{시작일} – {종료일}　·　{n}명　` + `조건 수정`(`trip-new`에 `?trip={id}`).
  - 구간이 있으면 `stayText(stays)`(F38), 없으면 `{destination_name || '여행지 미선택'}`과 ` · {lodging_name}`. 여행지가 없으면 `여행지 선택`(trip-recommend).
  - 회원이 정한 숙소인데 위치를 못 찾은 구간이 있으면 `정한 숙소 · {이름}`.
  - `div.expense`: `입력한 일정 비용` `{합계}원`, 예산이 있으면 `예산 {예산}원`. 금액은 `Intl.NumberFormat('ko-KR')` + `원`.
- 바로가기 `nav aria-label="일정 바로가기" class="shortcuts"`: `AI 일정 만들기`(여행지가 있을 때, AI 상자로 초점·스크롤), `직접 일정 추가`(F20 창), `선택일 일정 보기 ({n}개)`(아래 창), `PackingQuest`(F42). 앞 두 창 단추는 `aria-haspopup="dialog"`.
- 창이 닫혀 있을 때 안내는 `p.page-notice`(role status). 창이 열려 있으면 창 안에 보이고, 창을 닫으면 지운다.
- 여행지와 일정이 있으면 `section.box` `동선 지도` + `ScheduleDays` + 일정 지도(F26). 고른 날 일정이 없으면 `{날짜}에 등록된 일정이 없어요.` + `＋ 일정 추가`.

##### 3. 날짜별 일정 창

- `<dialog ref="timelineSheet" class="sheet" aria-labelledby="timeline-title">`, 머리 `<small>DAY BY DAY</small>`, `날짜별 일정`, `닫기`(aria-label `날짜별 일정 닫기`, autofocus). F20의 일정 추가 창과 한 번에 하나만 열린다.
- 안 내용:
  - 오류·안내, AI가 짜는 중이면 `AI가 일정을 짜고 있어요.`
  - `ScheduleDays` — 날짜 고르기.
  - `선택한 날짜의 일정 비용 {합계}원`.
  - 예산이 있고 전체 합계가 넘으면 `전체 일정 비용이 여행 예산 {예산}원을 초과합니다.`(role status)
  - `section.schedule-day`: `{날짜} <span>{n}개 일정</span>` + `＋ 일정 추가`(그 날짜로 F20 창을 연다). `ScheduleDayList`(날짜 색). 비었고 짜는 중이 아니면 `이 날짜에는 아직 일정이 없어요.`
- 일정은 날짜가 같으면 `start_time` 글자 비교, 같으면 `id` 순.
- 여행 날짜는 `travelDates(trip)`(`travelDates.js`): 날짜만 있는 ISO 글을 UTC로 계산해 시차·서머타임 영향을 피한다. 고른 날짜가 목록에 없으면 첫날로.

`ScheduleDays.vue` (`defineModel` 고른 날짜, props `dates`):

- `div.day-tabs role="group" aria-label="날짜 선택"`, 단추마다 `{n}일차 · {MM-DD}`, 고른 날은 `primary`와 `aria-pressed="true"`.
- 날짜 색은 `routeStyle(index)` = `{'--route-color': colors[index % 5]}`, `colors = ['#28654d', '#325d94', '#924925', '#75518e', '#096870']`. 단추 아래 줄(`inset 0 -3px`), 고르면 배경이 그 색. 지도 선(F26)과 하루 목록 번호도 같은 색.

##### 4. 여행 이름 바꾸기 (`TripNameEditor.vue`, `tripName.js`)

`tripName.js`:

- `exampleTripName(trip)`: `WHO = {1: '혼자 떠나는', 2: '둘이 떠나는', 3: '셋이 떠나는', 4: '넷이 떠나는'}`, 그 밖은 `{n}명이 함께하는`. 계절은 출발 달로 12·1·2월 겨울, 3~5월 봄, 6~8월 여름, 9~11월 가을. 도시는 묵는 도시가 여럿이면 첫 도시, 아니면 `destination_name`. `[누구, 도시, 계절, '여행']` 중 빈 것을 빼고 띄어 쓴다. 예: `둘이 떠나는 부산 겨울 여행`.
- `renamedNotice(title)` = `여행 이름을 "${title}"(으)로 바꿨습니다.`
- `tripNameProblem(name)`: 앞뒤 공백을 지우고 비면 `여행 이름을 입력해 주세요.`, 글자 수(`[...trimmed].length`, 이모지도 한 글자)가 100을 넘으면 `여행 이름은 100자까지 쓸 수 있습니다.`(서버와 같은 규칙).

`TripNameEditor.vue` (props `trip`, `large`; emits `saved`, `cancel`, `busy`) — 내 여행 목록(F31)에서도 쓴다:

- `form.trip-name-editor novalidate`: `여행 이름` 라벨, 입력칸(maxlength 100, autocomplete off, placeholder 예시 이름, Esc면 취소), `저장`(저장 중 `저장 중…`), `취소`.
- 도움말 `누구와, 어떤 여행인지 담아 보세요. 예: {예시}`, 공개한 여행이면 `공개한 코스에도 이 이름이 보입니다.`
- 열리면 지금 이름을 선택해 둔다. 이름이 그대로면 저장하지 않고 `cancel`.
- API 20 `{title}`. 실패하면 403 `내 여행이 아닙니다.`, 404 `여행을 찾을 수 없습니다. 이미 삭제했을 수 있습니다.`, 그 밖 `accountError(err, '여행 이름을 바꾸지 못했습니다. 다시 시도해 주세요.')`. 실패하면 입력칸으로 초점을 돌린다. 저장 중에 사라지면 `busy(false)`를 보낸다.

##### 5. 테스트

- `trips/tests.py`
  - `ScheduleWriteTests.test_warnings_and_existing_schedule_trip_constraints`: 해변 영업시간을 `12:00~18:00\n쉬는 날: 연중무휴`로 두고 10:00~11:30 일정을 넣으면 201이고 `warnings == ['등록된 영업시간을 벗어납니다.']`. 일정이 있는 여행의 시작일을 일정 뒤로 바꾸거나 여행지를 다른 도시로 바꾸면 400(F14 규칙).
  - `ScheduleListTests.test_returns_only_this_trip_in_date_and_time_order`: 영업시간이 없는 관광지 일정은 `['방문 전 영업시간과 쉬는 날을 확인해 주세요.']`.
- `frontend/src/views/trips/tripName.test.js`
  - `예시 이름은 인원, 도시, 계절로 만든다`
  - `이름은 앞뒤 공백을 빼고 1~100자`
  - `이름을 바꾸면 새 이름을 넣어 알린다`

##### 6. 끝났는지 확인

- `선택일 일정 보기`를 누르면 `DAY BY DAY` 창이 열리고, `1일차 · 01-10` 같은 날짜 단추로 그날 일정과 비용 합계가 보인다.
- 일요일 휴무인 곳을 일요일에 넣으면 `정기 휴무 요일입니다. 방문 전 예외 운영을 확인해 주세요.`가 보인다.
- 예산보다 비용을 많이 넣으면 `전체 일정 비용이 여행 예산 …원을 초과합니다.`가 보인다.
- 제목 옆 `✎ 이름 바꾸기`로 이름을 바꾸면 `여행 이름을 "…"(으)로 바꿨습니다.`가 보인다.

---

### F25 나라별 지도 표시

| 항목 | 내용 |
|---|---|
| 요구사항 | F25 나라별 지도 표시 (우선순위 중간), spec 5번 지도 규칙 |
| 먼저 할 프롬프트 | 00(기초 작업, `frontend/.env.example`), F11(관광지 상세) |
| 만드는 곳 | `frontend/src/views/places/placeMapSdk.js`, `PlaceMap.vue` |
| 쓰는 곳 | F11 관광지 상세의 `위치`, F26 일정 지도, F40 구글 정보 |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

국내 장소는 네이버 지도, 해외 장소는 구글 지도로 보여 준다. 지도 SDK는 새 패키지를 설치하지 않고 `<script>`로 한 번만 불러온다. Key가 없거나, 불러오지 못하거나, Key가 이 주소에서 막혀도(인증 실패) 화면은 멈추지 않고 "지도를 표시할 수 없습니다."로 바꾼다. Key 값은 화면이나 기록에 출력하지 않는다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 환경 변수 (`frontend/.env.example`에 이름만)

- `VITE_NAVER_MAP_KEY`: 네이버 클라우드 Maps의 Client ID(`ncpKeyId`). 콘솔에 개발 주소(`http://localhost:5173`)를 등록해야 한다.
- `VITE_GOOGLE_MAP_KEY`: Google Maps JavaScript API Key. 같은 Key로 Places API (New)와 Routes API도 쓴다(F39, F40).
- `VITE_GOOGLE_MAP_ID`: 지도 ID(선택). 비면 `DEMO_MAP_ID`를 쓴다(AdvancedMarker에 지도 ID가 필요하다).

##### 2. SDK 불러오기 (`placeMapSdk.js`)

```js
const sdks = {
  naver: {
    url: 'https://oapi.map.naver.com/openapi/v3/maps.js',
    params: { ncpKeyId: import.meta.env.VITE_NAVER_MAP_KEY?.trim() },
    authCallback: 'navermap_authFailure',
    getMaps: () => window.naver?.maps,
    isReady: (maps) => maps?.Map && maps.LatLng && maps.Marker,
  },
  google: {
    url: 'https://maps.googleapis.com/maps/api/js',
    params: { key: import.meta.env.VITE_GOOGLE_MAP_KEY?.trim(), loading: 'async', libraries: 'marker' },
    authCallback: 'gm_authFailure',
    getMaps: () => window.google?.maps,
    isReady: (maps) => maps?.Map && maps.marker?.AdvancedMarkerElement,
  },
}
```

- `hasMapKey(provider)`: `key`나 `ncpKeyId`가 있는지.
- `onMapAuthFailure(provider, listener)`: `EventTarget`에 듣는 함수를 붙이고, 떼는 함수를 돌려준다.
- `loadMaps(provider)` → `Promise<maps>`:
  - 인증에 실패한 적이 있는 provider는 바로 `Error('지도 SDK 인증에 실패했습니다.')`.
  - 같은 provider는 한 번만 불러온다(`Map`에 Promise를 기억). 실패하면 기억을 지워 다시 시도할 수 있다.
  - 콜백 이름 `pumjaMapReady_${provider}`를 주소의 `callback`으로 넘기고, `script.async = true`로 `document.head`에 붙인다.
  - 12초(`12000`) 안에 준비되지 않거나 `script.onerror`면 `fail()`: 타이머를 지우고, 콜백을 지우고, 인증 콜백을 원래 것으로 돌리고, script를 지우고 `Error('지도 SDK를 불러오지 못했습니다.')`.
  - 인증 콜백(`window.navermap_authFailure`, `window.gm_authFailure`)이 불리면 그 provider를 막힌 목록에 넣고, 이벤트를 보내고, 아직 불러오는 중이면 `fail()`, 원래 콜백도 부른다.
  - 콜백이 불려도 `isReady`가 아니면 50ms마다 다시 본다(네이버 SDK는 콜백 뒤에 지도 함수를 등록하기도 한다).

##### 3. 한 곳 지도 (`PlaceMap.vue`)

- props `location`(`{lat, lng}`, 필수), `name`(필수), `countryCode`. `countryCode === 'KR'`이면 `naver`, 아니면 `google`.
- 처음 상태는 Key가 있으면 `loading`, 없으면 `unavailable`. 인증 실패를 들으면 마커를 지우고 `unavailable`.
- 네이버: `new maps.Map(container, { center: new maps.LatLng(lat, lng), zoom: 15, scrollWheel: false })` + `new maps.Marker({ position, map, title: name })`. 지울 때 `marker.setMap(null)`, `map.destroy()`.
- 구글: `new maps.Map(container, { center: {lat, lng}, zoom: 15, mapId, scrollwheel: false })` + `new maps.marker.AdvancedMarkerElement({ position, map, title: name })`. 지울 때 `marker.map = null`.
- 화면: `div.place-map-canvas`(height 17rem, 둥근 테두리, `role="region"`, aria-label `{name} 위치 지도`). 불러오는 중 `지도를 불러오는 중입니다.`, 쓸 수 없으면 `지도를 표시할 수 없습니다.`(role status).
- 화면을 떠나면(`onBeforeUnmount`) 듣기를 떼고 마커와 지도를 지운다. 떠난 뒤에 SDK가 준비되면 지도를 만들지 않는다.

##### 4. 관광지 상세와 연결 (F11)

- 위도 −90~90, 경도 −180~180의 유한한 숫자일 때만 `<PlaceMap :location :name :country-code>`와 `지도에서 보기`(새 탭, `rel="noopener noreferrer"`)를 보인다. 국내는 네이버 지도 검색 주소, 해외는 구글 지도 주소.
- 구글 정보(영업시간·리뷰)는 해외 장소에서만 보여 준다. 국내는 네이버 지도를 쓰므로 구글 정보를 함께 보여 주지 않는다(구글 약관, F40).

##### 5. 테스트

- 지도 SDK는 브라우저에서만 돌아서 node 테스트가 없다. `npm run build`가 통과해야 한다.
- 점검 서버(Vite 5199)에서 브라우저로 확인한다: 국내 관광지 상세는 네이버 지도, 해외 관광지 상세는 구글 지도. `.env`의 지도 Key를 비우고 다시 켜면 `지도를 표시할 수 없습니다.`가 나오고 나머지 상세 내용은 그대로 보인다.

##### 6. 끝났는지 확인

- 국내 관광지 상세에서 네이버 지도와 마커가, 해외 관광지 상세에서 구글 지도와 마커가 보인다.
- 네이버 콘솔에 등록하지 않은 주소로 열면(인증 실패) 지도 자리가 `지도를 표시할 수 없습니다.`로 바뀌고 다른 기능은 그대로다.

---

### F26 일정 동선 표시

| 항목 | 내용 |
|---|---|
| 요구사항 | F26 일정 동선 표시 (우선순위 중간), 순서도 6 |
| 먼저 할 프롬프트 | F25(지도 SDK), F22(일정 화면과 `ScheduleDays`), F38(`stays.js`의 `staysOf`, `dayStays`, `isMove`) |
| API | 19(여행: `lodging_location`, `lodging_address`, `country_code`, `stays`), 26(일정: `latitude`, `longitude`, `category`, `address`) |
| 화면 | `frontend/src/views/trips/ScheduleMap.vue`(일정 화면의 `동선 지도` 상자) |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

고른 날짜의 동선을 지도에 그린다. 숙소에서 출발해 일정 순서대로 들르고 숙소로 돌아오는 선을 긋고, 숙소·관광지·식당을 색이 다른 번호 마커로 보여 준다. 국내는 네이버 지도, 해외는 구글 지도. 지도를 쓸 수 없으면 방문 순서와 주소를 글로 보여 준다. 숙소 위치와 주소는 본인 여행에서만 보이고 목록 API에는 넣지 않는다. 선을 누르면 이동 방법(F39), 장소를 누르면 영업시간과 리뷰(F40)를 보여 준다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 서버에서 받을 값

- API 19(`TripSerializer`, F14): `lodging_location`(`{lat, lng}` 또는 null), `lodging_address`, `country_code`(여행지의 나라), 구간마다 `lodging_location`, `lodging_address`, `lodging_name`(F38). 주석 "일정 지도에 쓴다. 본인 여행에서만 보여 준다."
- API 18(목록)에는 `lodging_location`, `lodging_address`를 넣지 않는다.
- API 26(F20): 일정마다 `latitude`, `longitude`, `category`, `address`(관광지가 없으면 null·'').

##### 2. 화면 (`ScheduleMap.vue`, props `trip`, `schedules`, `selectedDate`)

일정 화면(F22)에서 고른 날 일정이 있을 때만 `<ScheduleMap :selected-date :trip :schedules :style="routeStyle(...)">`를 그린다.

상수:

```js
const COLORS = { lodging: '#0f172a', place: '#1d4ed8', meal: '#ea580c' }
const LINE = '#2563eb'
const LINE_SELECTED = '#dc2626'
const provider = props.trip.country_code === 'KR' ? 'naver' : 'google'
```

멈춤 곳(stop):

- 그날 아침 숙소와 밤 숙소는 `dayStays(staysOf(trip), 날짜)`로 구한다. 서로 다르면 `moving`.
- 숙소 stop(`lodgingStop`): 위치가 없으면 null. `{key: 'lodging' | 'lodging-night', id: stay.id ? 'stay-{id}' : 'lodging', label: '숙', name: lodging_name || '숙소', address, kind: 'lodging', lat, lng}`. `id`는 이동 방법 API(F39)의 `from`·`to` 값이다.
- 일정 stop: 그날 일정에서 숙소 이동(`isMove`)을 뺀 것을 시작 시각(같으면 id) 순으로. `{key: String(id), id, label: '1'부터, name: title, kind, lat: latitude, lng: longitude, item}`. `kind`는 분류가 `맛집`이거나 관광지 없이 제목에 `식사`가 들어 있으면 `meal`, 아니면 `place`.
- 선 `path`: 위치가 있는 일정이 없으면 옮기는 날만 `[아침 숙소, 밤 숙소]`, 아니면 `[]`. 있으면 `[아침 숙소, (옮기는 날이면 밤 숙소), ...일정, 밤 숙소]`에서 null을 뺀 것. `segments`는 이웃한 두 곳을 이은 `{key: 'line-{n}', from, to}`.
- 숙소 이동 일정은 번호를 붙이지 않고 두 숙소를 잇는 선으로 보여 준다.

그리기(`draw`, `path`나 고른 것이 바뀌면 다시):

- 선: 고르면 `LINE_SELECTED`, 굵기 9, zIndex 2. 아니면 `LINE`, 굵기 6. 투명도 0.85, 누를 수 있다. 네이버 `maps.Polyline` + `maps.Event.addListener(line, 'click', …)`, 구글 `maps.Polyline` + `addListener('click', …)`.
- 마커: 지름 숙소 44px, 그 밖 38px, 동그라미에 `COLORS[kind]` 배경, 흰 테두리 3px(고르면 `LINE_SELECTED` 4px), 그림자, 흰 굵은 17px 글자(`label`). 같은 key는 한 번만. 네이버는 `icon: {content: '<div style="…">', anchor: new maps.Point(size/2, size/2)}`, 구글은 `AdvancedMarkerElement`의 `content`(div), `gmpClickable: true`, `gmp-click` 이벤트. title은 숙소면 이름, 아니면 `{번호}. {이름}`.
- 화면 맞추기(`fit`): 모든 점이 같은 곳이면 그 점을 가운데, zoom 15. 아니면 모든 점을 담는 범위(구글은 여백 48).
- 그리다 오류가 나면(지도 Key가 막힌 경우 등) `showFallback()`: 그린 것을 지우고 `unavailable`.

지도 만들기(`onMounted`): Key가 없으면 처음부터 `unavailable`. 인증 실패를 듣는다. 가운데는 첫 점, 없으면 서울시청(37.5665, 126.978), zoom 13. 구글은 `mapId: VITE_GOOGLE_MAP_ID || 'DEMO_MAP_ID'`, `clickableIcons: false`. 떠날 때 그린 것을 지우고 네이버는 `map.destroy()`.

글:

- 지도가 준비되면 `지도에서 선을 누르면 이동 방법과 소요 시간을, 장소를 누르면 영업시간과 리뷰를 볼 수 있어요.` 숙소가 없으면 `숙소를 고르면 숙소에서 출발하고 돌아오는 선도 그립니다.`
- `div.map-layout`(넓으면 두 칸): 왼쪽 `div.map-canvas`(height 28rem, `role="region"`, aria-label `하루 동선 지도`), `지도를 불러오는 중입니다.` / `지도를 표시할 수 없습니다. 방문 순서대로 주소와 이동 방법을 확인해 주세요.`, 준비되면 범례 `● 숙소 ● 관광지 ● 식당`.
- 오른쪽 `div.map-panel`: 고른 선(F39)이나 장소(F40)의 설명, 그 아래 `<h3>방문 순서</h3>`와 `ol.map-stops`:
  - 숙소가 있으면 `[숙] {숙소 이름} 출발`(누르면 그 숙소를 고름). 지도를 쓸 수 없으면 아래에 주소(없으면 `숙소 주소 확인 필요`).
  - 옮기는 날: `이동 경로 확인 ↗`(숙소→숙소 선) + `[숙] {시작 시각} {숙소 이동 제목} · {밤 숙소 이름}`. 새 숙소를 안 골랐으면 `(새 숙소를 고르지 않음)`.
  - 일정마다: 앞 선이 있으면 `이동 경로 확인 ↗`, 위치가 있으면 `[번호] {시작} {이름}` 단추, 없으면 `· 식당 미정`(식사) 또는 `· 위치 미등록`. 위치 없는 식사는 F40의 근처 식당 찾기. 지도를 쓸 수 없으면 주소(없으면 `주소 확인 필요`).
  - 마지막 선이 숙소로 가면 `이동 경로 확인 ↗`와 `[숙] 숙소로 돌아가기`.
  - 누른 단추는 `aria-pressed="true"`. 번호 배지는 마커와 같은 색.
- 일정이나 날짜가 바뀌면 고른 것과 경로 설명을 지운다.

일정 화면(F22)의 `section.box`: `<h2>동선 지도</h2>` + `ScheduleDays` + 이 지도, 고른 날 일정이 없으면 `{날짜}에 등록된 일정이 없어요.` + `＋ 일정 추가`.

##### 3. 테스트

- `trips/test_schedules.py`
  - `test_map_locations_are_in_my_trip_and_schedules`: API 19의 `lodging_location == {'lat': 35, 'lng': 129}`, `lodging_address`, `country_code 'KR'`. API 26의 `address`는 관광지 주소, 관광지가 없는 일정은 `''`이고 위치는 null. API 18 목록에는 `lodging_location`, `lodging_address`가 없다.
- 지도는 브라우저에서 확인한다(점검 서버 5199). `npm run build`가 통과해야 한다.

##### 4. 끝났는지 확인

- 숙소를 고른 여행의 일정 화면에서 `동선 지도`를 보면 `숙` 마커에서 1, 2, 3 번호 마커를 지나 다시 `숙`으로 오는 선이 그려진다. 날짜 단추를 바꾸면 그날 선으로 바뀐다.
- 숙소를 옮기는 날은 아침 숙소에서 밤 숙소로 가는 선이 먼저 그려진다.
- 지도 Key를 비우면 `지도를 표시할 수 없습니다. 방문 순서대로 주소와 이동 방법을 확인해 주세요.`와 방문 순서·주소 목록이 보인다.

---

### F39 이동 방법 추천

| 항목 | 내용 |
|---|---|
| 요구사항 | F39 이동 방법 추천 (우선순위 중간), spec 5번 "이동 방법" 표 |
| 먼저 할 프롬프트 | F20(일정), F26(일정 지도의 선) |
| API | 45 `GET /api/v1/trips/{id}/routes/?from=…&to=…` |
| 만드는 곳 | `backend/trips/routes.py`, `frontend/src/views/trips/routeChoice.js`, `googleInfo.js`의 `googleRouteOptions` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

일정 지도에서 두 곳 사이의 선을 누르면 도보·자전거·대중교통·택시의 시간과 요금을 보여 주고, 여행 조건에 맞는 하나를 추천한다. 국내 대중교통은 ODsay, 국내 택시는 네이버 Directions 5로 알아본다. 해외는 화면에서 구글 Routes로 바꾼다. Key가 없거나 실패하면 직선거리로 추정하고 "추정"이라고 적는다. ODsay는 하루 30번만 무료이고 약관상 결과를 동의 없이 저장하면 안 되므로, 결과를 저장하지 않고 쓰지 않을 구간은 부르지 않는다. 오류 글과 서버 기록에 Key가 들어가지 않게 한다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 추정 (`trips/routes.py`)

```python
MODES = ['walk', 'bicycle', 'transit', 'taxi']
DETOUR = 1.3  # 실제 길은 직선보다 이만큼 길다고 본다.
SPEEDS = {'walk': 4, 'bicycle': 12, 'transit': 20, 'taxi': 25}  # 시속(km)
WAIT_MINUTES = {'transit': 10, 'taxi': 5}
# 먼 곳은 고속버스·기차(택시·렌터카는 고속도로) 시간과 비교해 짧은 쪽. (시속 km, 터미널·역까지 가고 기다리는 분)
INTERCITY = {'transit': ((60, 40), (150, 110)), 'taxi': ((70, 25), (90, 45))}
FLIGHT = (900, 240)  # 아주 먼 곳은 비행기(대중교통만, 약 300km부터). 공항 오가기·수속 4시간.
FLIGHT_DETAIL = '비행기'  # 화면(routeChoice.js)이 이 글자로 비행기 추정임을 안다.
FLIGHT_NOTE = '먼 거리라 비행기로 가는 시간(공항 오가기·수속 4시간 포함)으로 어림잡았습니다.'
STATION_MINUTES = 60
STATION_NOTE = f'역·터미널까지 오가는 시간 {STATION_MINUTES}분(추정)을 더했습니다.'
INTERCITY_LINES = {4: '기차', 5: '고속버스', 6: '시외버스', 7: '비행기'}
TAXI_SEATS = 4
TIMEOUT_SECONDS = 10
DEFAULT_WALK_LIMIT = 15  # 화면의 routeChoice.js와 같은 값
ODSAY_URL = 'https://api.odsay.com/v1/api/searchPubTransPathT'
NAVER_URL = 'https://maps.apigw.ntruss.com/map-direction/v1/driving'
ODSAY_TOO_CLOSE = '-98'  # 출발지와 도착지가 700m 안
ODSAY_MIN_KM = 0.7
TOO_CLOSE_NOTE = '700m 안이라 대중교통 경로가 없습니다.'
WALKABLE_NOTE = '걸어서 갈 거리라 대중교통은 조회하지 않았습니다.'
```

- `_minutes(km, speed, extra) = km × 1.3 / speed × 60 + extra`.
- `_ground_minutes(mode, km)`: 도시 안 속도(+기다리기)와 `INTERCITY` 값 중 가장 짧은 것.
- `by_air(mode, km)`: `transit`이고 비행기 분이 땅 위 분보다 짧은지.
- `estimate_minutes(mode, km)`: 비행기면 비행기 분, 아니면 땅 위 분. `max(1, math.ceil(분))`. 예: 걷기 0km 1분, 걷기 1km 20분, 대중교통 10km 49분, 택시 10km 37분.
- `walk_limit(preferences)`: `walk_limit_minutes` 또는 15. F19의 일정 시각 계산에도 쓴다.
- 오류 `RouteError`(글을 화면에 보인다), `KeyMissing(RouteError)`.

##### 2. 경로 (`route_options(start, goal, people, korea, walk_minutes=15)`)

- `start`, `goal`은 `(위도, 경도)`. 먼저 네 수단 모두 추정: `{'mode', 'minutes', 'fare': 걷기만 0 나머지 None, 'source': '추정', 'detail': 비행기면 '비행기', 'note': 비행기면 FLIGHT_NOTE}`.
- 국내(`korea`)만 서버에 묻는다:
  - 대중교통: 700m 안이면 `minutes=None`, `note=TOO_CLOSE_NOTE`(부르지 않는다). 걸어서 `walk_minutes` 안이면 `note=WALKABLE_NOTE`(화면이 도보를 추천하므로 부르지 않는다). 아니면 ODsay.
  - 택시: 네이버.
- `_replace(options, mode, load)`: `KeyMissing`면 note `Key가 없어 거리로 추정했습니다.`, `RouteError`면 `logger.warning('%s 경로를 받지 못해 거리로 추정합니다: %s', mode, error)`와 note `{오류} 거리로 추정했습니다.`
- 돌려주는 값 `{'distance_m': round(km × 1000), 'options': [MODES 순서]}`.

ODsay(`_transit`): Key `ODSAY_API_KEY`. 변수 `SX`·`SY`는 출발 경도·위도, `EX`·`EY`는 도착, `apiKey`.

- 응답에 `error`가 있으면(목록이면 첫째) 코드가 `-98`이면 `{'minutes': None, 'source': 'ODsay', 'note': TOO_CLOSE_NOTE}`. 그 밖(Key 인증 실패도 여기로 온다)은 `logger.warning('ODsay 오류: %s', Key를 지운 글[:300])` 후 `RouteError('대중교통 경로를 찾지 못했습니다.')`.
- 첫 경로 `result.path[0].info`: `totalTime`, 요금은 `payment`(도시 안) 또는 `totalPayment`(도시 사이) × 인원, `totalWalk`. 모양이 틀리면 `RouteError('대중교통 응답 모양이 예상과 다릅니다.')`.
- `detail` = 노선 이름을 ` → `로 이은 것 + `(걷기 {n:,}m)`. 노선 이름(`_line_name`): 지하철(trafficType 1)은 `lane[0].name`(없으면 `지하철`), 버스(2)는 `{busNo}번 버스`(없으면 `버스`), 4~7은 `INTERCITY_LINES` + ` {출발}→{도착}`, 걷기는 빈 글.
- 도시 사이 경로(`searchType == 1`)면 `minutes += 60`, `note = STATION_NOTE`.

네이버(`_taxi`): Key `NAVER_MAP_CLIENT_ID`, `NAVER_MAP_CLIENT_SECRET`, 헤더 `x-ncp-apigw-api-key-id`, `x-ncp-apigw-api-key`. 변수 `start='{경도},{위도}'`, `goal`.

- `code != 0`이면 `RouteError('자동차 경로를 찾지 못했습니다.')`.
- `route.traoptimal[0].summary`: `duration`(밀리초)을 분으로 올림, 택시 `cars = ceil(인원 / 4)`, 요금 `taxiFare × cars`. `detail`은 2대 이상이면 `택시 {n}대`. `source '네이버'`. 모양이 틀리면 `RouteError('자동차 응답 모양이 예상과 다릅니다.')`.

공통 `_get_json(url, params, headers)`: `User-Agent: Pumja/1.0`, 10초. `HTTPError` → `경로 서버가 응답하지 않았습니다(HTTP {code}).`, `OSError`·`HTTPException`·`ValueError` → `경로 서버에 연결하지 못했습니다.`, dict가 아니면 `경로 응답 모양이 예상과 다릅니다.` 주소와 헤더에 Key가 있으므로 오류 글에는 넣지 않는다. `_without_keys(text)`는 세 Key 값을 `…`로 바꾼다.

##### 3. API 45 (`RouteView`, `trips/urls.py`의 `trips/<int:pk>/routes/`)

- F20의 `TripScheduleView`를 이어받는다(본인만, 남의 여행 403, 로그아웃 401).
- `from`, `to` 값: `lodging`(여행의 숙소), `stay-{구간 번호}`(그 구간의 숙소), 일정 번호(관광지가 있는 이 여행의 일정). 위치를 모르면 400 `{이름: ['위치를 알 수 있는 숙소나 일정이 아닙니다.']}`.
- 국내 = 여행지가 있고 `country_code == 'KR'`. `route_options(from, to, trip.people, korea, walk_limit(trip.preferences))`를 200으로.

##### 4. 추천 (`frontend/src/views/trips/routeChoice.js`)

```js
export const MODE_NAMES = { walk: '도보', bicycle: '자전거', transit: '대중교통', taxi: '택시' }
const DEFAULT_WALK_LIMIT = 15
const NO_TRANSIT_WALK = 30   // 대중교통이 없을 때 이만큼까지는 걷는다.
const TAXI_GROUP = 3         // 이 인원부터 택시 요금을 나눠 내면 대중교통과 비슷해진다.
const TAXI_FARE_RATIO = 1.5
const TAXI_SAVES = 20        // 예산이 넉넉할 때 택시가 이만큼(분) 빠르면 택시
const ROOMY_BUDGET = 150000  // 1인 하루 예산(원)
const BICYCLE_MAX = 20
const BICYCLE_SAVES = 5
export const FLIGHT = '비행기'  // routes.py의 FLIGHT_DETAIL과 같은 값
```

- `dailyBudget(trip)`: 예산이 없으면 null, 있으면 `floor(예산 / max(인원,1) / max(일수,1))`.
- `chooseMode(options, trip)` → `{mode, label, reason}`. 위에서부터 처음 맞는 것:
  1. 걷기 분 ≤ 한 번에 걷는 시간 → 도보, `걸어서 {n}분으로, 한 번에 걷는 시간({m}분) 안입니다.`
  2. 대중교통 `detail === '비행기'`이고 분이 있으면 → `{mode: 'transit', label: '비행기', reason: '먼 거리라 비행기로 가는 것을 권합니다.'}`
  3. 교통이 `렌터카` → `{mode: 'taxi', label: '자동차(렌터카)', reason: '렌터카로 다니는 여행입니다.'}`
  4. 대중교통 분이 없으면 → 걸어서 30분 안이면 도보 `대중교통 경로가 없고 걸어서 갈 만한 거리입니다.`, 아니면 택시 `대중교통 경로가 없습니다.`
  5. 3명 이상이고 택시 요금 ≤ 대중교통 요금 × 1.5 → 택시 `일행이 {n}명이라 택시 요금이 대중교통과 비슷합니다.`
  6. 1인 하루 예산 ≥ 150,000원이고 택시가 20분 이상 빠르면 → 택시 `예산이 넉넉하고 택시가 {n}분 빠릅니다.`
  7. 접근성 답이 없고, 자전거 ≤ 20분이고, 자전거 + 5 ≤ 대중교통 → 자전거 `자전거로 {n}분이라 대중교통보다 빠릅니다.`
  8. 그 밖 → 대중교통 `예산을 아끼면서 갈 수 있는 방법입니다.`
- `formatMinutes(minutes)`: null이면 `경로 없음`, `{h}시간 {m}분`(0분이면 `{h}시간`, 1시간 안이면 `{m}분`).
- `formatFare(option)`: `fare_text`가 있으면 그것, 요금이 null이면 `요금 확인 필요`, 0이면 `무료`, 아니면 `{n}원`.

##### 5. 해외 경로 (`googleInfo.js`의 `googleRouteOptions(maps, start, goal, options, people)`)

- `maps.importLibrary('routes')`의 `Route.computeRoutes({origin, destination, travelMode, fields: ['durationMillis', 'distanceMeters', 'legs', 'travelAdvisory']})`를 `TRANSIT`, `WALKING`, `DRIVING`으로 함께(`Promise.allSettled`). 자전거는 서버 추정 그대로.
- 실패한 수단은 서버 추정을 둔다. 경로가 없으면 대중교통만 `{minutes: null, source: 'Google Maps', note: '대중교통 경로가 없습니다.'}`(비행기 추정이면 그대로).
- 분 = `max(1, ceil(durationMillis / 60000))`. 서버의 비행기 추정이 더 빠르면 비행기 추정을 둔다(구글 대중교통은 비행기를 모른다).
- 바꾼 값은 `source: 'Google Maps'`. 대중교통은 `detail` = 노선 짧은 이름을 ` → `로(이어서 같은 이름은 한 번), `fare_text` = `1명 {통화 금액}`(+ ` × {n}명`), `note: '지금 출발 기준입니다.'`. 자동차는 `note: '자동차 시간입니다. 택시 요금은 확인이 필요합니다.'`

##### 6. 화면 (`ScheduleMap.vue`의 선 설명)

- 선을 누르면(`selectSegment`) `<h3>{출발} → {도착}</h3>`(숙소는 이름, 일정은 `{번호}. {이름}`), `이동 방법을 찾는 중입니다.`
- 같은 위치 쌍은 이 화면을 보는 동안만 `Map`에 기억해 다시 부르지 않는다(ODsay 하루 30번, 저장 금지). 실패하면 잊는다. 늦게 온 앞 요청의 답은 버린다.
- 구글 지도(해외)면 `googleRouteOptions`로 바꾸고, 실패하면 `구글 경로를 받지 못해 거리로 추정했습니다.`
- 결과: `추천 · {label} {시간}` + 이유, `직선거리 {n.n}km`, 수단마다 `{이름} {시간} · {요금} ({출처})`(추천은 `best` 클래스, 렌터카 여행의 택시는 `자동차`, 출처 `Google Maps`는 `translate="no"`), detail, note.
- `요금은 일행 {n}명 전체 기준이고, 택시는 4명마다 1대로 계산합니다. "추정"은 직선거리로 어림한 값입니다.`
- 출처에 ODsay가 있으면 약관에 따라 `powered by www.ODsay.com` 링크(`https://www.odsay.com`, 새 탭).
- 실패 `accountError(err, '이동 방법을 불러오지 못했습니다.')`.

##### 7. 테스트 (실제 서버는 부르지 않는다. `urlopen`을 바꿔 끼운다)

`trips/test_schedules.py`:

- `test_estimate_minutes`: 걷기 0km 1분, 1km 20분, 대중교통 10km 49분(39분 + 10분), 택시 10km 37분(31.2분 + 5분).
- `RouteOptionTests`
  - `test_korea_uses_odsay_and_naver`: ODsay·네이버 답으로 대중교통과 택시를 채운다. 20.5분은 21분으로 올리고, 5명은 택시 2대. 걷기 요금 0·추정, 자전거 요금 None. 주소에 `SX=129.0&SY=35.1&EX=129.08&EY=35.18`(경도가 X), `start=129.0%2C35.1`, 네이버 헤더, `User-Agent Pumja/1.0`.
  - `test_overseas_is_estimated_without_calling_servers`: 해외는 부르지 않고 모두 `추정`.
  - `test_missing_keys`: 부르지 않고 대중교통·택시 note `Key가 없어 거리로 추정했습니다.`
  - `test_too_close_for_transit`: ODsay `-98`이면 분 None, `700m 안이라 대중교통 경로가 없습니다.`
  - `test_walkable_or_too_close_hops_do_not_call_odsay`: 걸어서 한도 안이거나 700m 안이면 네이버만 부른다. 1km(걸어서 20분)는 15분을 넘으므로 ODsay도 부른다.
  - `test_failures_fall_back_to_estimates_without_keys_in_messages`: 실패하면 추정과 `{오류} 거리로 추정했습니다.`, 서버 기록에 `ODsay 오류: {"code": "-99"…`는 남기되 Key 글은 없다.
- `RouteApiTests`
  - `test_between_lodging_and_schedules`: 숙소→일정, 일정→일정, 일정→숙소가 200이고 `distance_m`이 맞고 수단 순서가 `MODES`.
  - `test_overseas_trip_is_estimated`: Key가 있어도 해외는 부르지 않는다.
  - `test_walk_limit_comes_from_my_answers`: 답이 없으면 2번(ODsay+네이버), `walk_limit_minutes: 20`이면 1번.
  - `test_points_without_a_location`: 빈 값, `abc`, `-1`, 위치 없는 식사, 남의 여행 일정은 400. 숙소 없는 여행의 `lodging`도 400.
  - `test_owner_only`: 남의 여행 403, 로그아웃 401.

`frontend/src/views/trips/routeChoice.test.js`:

- `먼 거리를 비행기로 어림잡았으면 비행기를 권한다`
- `비행기가 아닌 대중교통은 그대로 고른다`

`googleInfo.test.js`: `구글로 바꾼 이동 시간에는 출처를 번역하지 않은 Google Maps로 적는다`.

##### 8. 끝났는지 확인

- 국내 여행 일정 지도에서 선을 누르면 `추천 · 대중교통 …분`과 ODsay 노선, 네이버 택시 요금, `powered by www.ODsay.com`이 보인다. 같은 선을 다시 눌러도 ODsay를 다시 부르지 않는다.
- Key를 비우면 모두 `(추정)`으로 보이고 화면은 멈추지 않는다.
- 해외 여행 일정 지도에서는 `(Google Maps)` 출처로 시간이 바뀐다.

---

### F40 장소 평점·리뷰·영업시간

| 항목 | 내용 |
|---|---|
| 요구사항 | F40 장소 평점·리뷰·영업시간 (우선순위 낮음), spec 5번 지도 규칙 |
| 먼저 할 프롬프트 | F25(지도 SDK), F26(일정 지도), F11(관광지 상세), F06(국내 영업시간) |
| 만드는 곳 | `frontend/src/views/trips/googleInfo.js`, `placeIdentity.js`, `frontend/src/views/places/GoogleHours.vue`, `ScheduleMap.vue`의 장소 설명 |
| 서버 | 없음(구글 정보는 저장하지 않는다) |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

해외 장소는 Google Maps(Places API New)에서 평점, 리뷰, 영업시간, 영업 상태를 **그때그때** 받아 보여 준다. 받은 내용은 저장하거나 AI에 보내지 않고, 지도 밖에 보여 줄 때는 번역하지 않은 `Google Maps` 출처를 단다. 리뷰는 구글이 정한 순서 그대로 앞의 3개만 보여 주고, 작성자·원본 링크·신고 링크를 함께 보인다. 국내는 네이버 지도를 쓰므로 구글 정보를 함께 보여 주지 않고, 저장한 영업시간(TourAPI, F06)과 네이버 지도 링크를 보여 준다. 사진·장소 비용이 들지 않게 이름 검색은 번호만 받는다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 상수와 도우미 (`googleInfo.js`)

```js
const SAME_PLACE_KM = 1      // 이름으로 찾은 곳이 이보다 멀면 다른 곳으로 본다.
const NEARBY_RADIUS = 800    // 근처 식당을 찾는 반경(m)
export const GOOD_RATING = 4.0
export const ENOUGH_REVIEWS = 50
export const REVIEW_LIMIT = 3  // 구글이 정한 순서(관련성 순) 그대로 앞에서부터
const DETAIL_FIELDS = ['displayName', 'location', 'rating', 'userRatingCount', 'regularOpeningHours', 'reviews', 'googleMapsURI']
const HOURS_FIELDS = ['displayName', 'location', 'regularOpeningHours', 'businessStatus', 'googleMapsURI']
export const CLOSED_STATUS = { CLOSED_TEMPORARILY: '임시 휴업', CLOSED_PERMANENTLY: '폐업' }
const LODGING_FIELDS = ['displayName', 'location', 'types', 'photos', 'websiteURI', 'googleMapsURI']
const LODGING_TYPES = new Set(['lodging', 'hotel', 'hostel', 'guest_house', 'bed_and_breakfast', 'motel',
  'resort_hotel', 'extended_stay_hotel', 'inn', 'private_guest_room', 'cottage', 'japanese_inn',
  'budget_japanese_inn', 'farmstay'])
const NEARBY_FIELDS = ['id', 'displayName', 'location', 'rating', 'userRatingCount', 'regularOpeningHours', 'googleMapsURI']
```

`placeIdentity.js`: `distanceKm(a, b)`(하버사인, 지구 반지름 6371km), `normalizedPlaceName(name)`(글자가 아니면 `''`, `NFKC` → 소문자 → 글자·숫자만 남김).

- `httpUrl(value)`: `new URL`로 읽어 `https:`·`http:`이고 아이디·비밀번호가 없을 때만 `href`, 아니면 `''`. 구글이 준 주소는 이것을 거쳐야 링크가 된다.
- `findPlace(maps, name, location, { fields = DETAIL_FIELDS, maxDistance = 1, includedType } = {})`: `maps.importLibrary('places')`의 `Place.searchByText({ textQuery: name, fields: ['id'], locationBias: location, maxResultCount: 1, includedType })`로 번호만 받고, `places[0].fetchFields({ fields })`. 위치가 없거나 `maxDistance` km보다 멀면 null.
- `openDuring(hours, date, start, end)`: `periods`가 없으면 `undefined`(모름). 일주일을 분으로 펴서(`day × 1440 + 시 × 60 + 분`, `hour`/`hours`, `minute`/`minutes` 둘 다 읽는다), `close`가 없는 기간은 24시간 영업, 닫는 시각이 여는 시각 이하면 일주일을 더한다. 일정 시작~끝이 한 기간 안에 들어가면(0 또는 일주일 밀어서) true.

##### 2. 일정 지도의 장소 설명 (`ScheduleMap.vue`, F26)

장소 마커나 방문 순서 단추를 누르면(`selectStop`) `<h3>{번호}. {이름}</h3>`와 `{시작}~{끝} · {분류}`.

- 숙소: `하루는 숙소에서 출발해 숙소로 돌아옵니다.`, 옮기는 날이면 `이날은 아침에 숙소를 옮깁니다.`
- 국내(naver): `영업시간 · {open_hours || '확인 필요'}`, 경고 목록(F22), `리뷰 · 확인 필요` + `네이버 지도에서 보기`(`https://map.naver.com/p/search/{encodeURIComponent(이름)}`, 새 탭).
- 해외(google): 일정마다 화면을 보는 동안만 기억한다(`Map`). 늦게 온 앞 요청은 버린다.
  - `findPlace(maps, attraction_name || title, {lat, lng})` → `placeSummary(found, item)`: `{name, rating, count, uri: httpUrl(googleMapsURI), hours: weekdayDescriptions, open: openDuring(…), reviews: 앞 3개를 reviewSummary로}`. 못 찾으면 `{missing: true}`.
  - `reviewSummary(review)`: `author`(authorAttribution.displayName), `authorUri`, `photo`(`//`로 시작하면 `https://`를 붙여 httpUrl), `rating`(없으면 null), `when`(relativePublishTimeDescription), `text`(앞뒤 공백 제거), `translated`(원문이 있고 원문 언어와 글 언어가 다를 때), `original`, `originalLanguage`, `uri`(googleMapsURI), `reportUri`(flagContentURI).
  - 글: `구글 지도 정보를 불러오는 중입니다.` / `구글 지도 정보를 불러오지 못했습니다.` / `구글 지도에서 이 장소를 찾지 못했습니다. 확인 필요`.
  - `★ {평점 또는 '확인 필요'} (리뷰 {n}개)`. 평점이 4.0보다 낮으면 `평점이 4.0보다 낮습니다. 다른 곳도 살펴보세요.`
  - `open === false`면 `일정 시간에 문을 닫는 때가 있습니다. 시간을 옮겨 주세요.`(role alert), true면 `일정 시간에 영업합니다.`
  - `<details><summary>영업시간</summary>` 요일마다 한 줄.
  - 리뷰가 있으면 `리뷰는 Google Maps가 정한 관련성 순서 그대로 앞의 {n}개를 보여 줍니다. 따로 거르거나 다시 정렬하지 않습니다.` 리뷰마다 작성자 사진(24px, `referrerpolicy="no-referrer"`, alt 빈 글), 작성자 이름(프로필 링크가 있으면 링크), ` · ★ {별점}`, ` · {언제}`, 번역이면 ` · 번역된 리뷰`와 `<details>원문 보기</details>`(원문 `lang`), 글(없으면 `글 없이 별점만 남긴 리뷰입니다.`), `Google Maps에서 이 리뷰 보기`, `리뷰 신고`.
  - 리뷰 글이 없고 수만 있으면 `리뷰 글은 Google Maps에서 볼 수 있습니다.`, 리뷰가 없으면 `아직 리뷰가 없습니다.`
  - `Google Maps에서 장소 보기`, 맨 아래 `<p class="google-attribution" translate="no">Google Maps</p>`(주석: Google Maps 정책).
  - 화면의 `Google Maps` 글자는 모두 `<span class="google-maps" translate="no">`.

근처 식당 (위치 없는 식사 일정, 해외이고 지도가 준비됐을 때만 `근처 식당 찾기`):

- 기준 위치(`mealAnchor`)는 그 식사 전에 들른 마지막 곳, 없으면 밤 숙소 → 아침 숙소 → 첫 장소.
- `nearbyRestaurants(maps, location, date, start, end)`: `Place.searchNearby({ locationRestriction: {center, radius: 800}, includedPrimaryTypes: ['restaurant'], maxResultCount: 10, fields: NEARBY_FIELDS })`. 평점 ≥ 4.0, 리뷰 ≥ 50, 식사 시간에 닫지 않는(`openDuring !== false`) 곳을 평점 → 리뷰 수 순으로 3곳.
- 글: 이름 링크 ` · ★ {평점} (리뷰 {n}개)`, 없으면 `식사 시간에 영업하고 평이 좋은 식당이 근처에 없습니다.`, 실패 `식당을 찾지 못했습니다.`, 설명 `식사 시간에 영업하고 평점 4.0 이상, 리뷰 50개 이상인 곳을 평점 높은 순으로 보여 줍니다.` + 출처 `Google Maps`.
- 국내는 `식당은 관광지 목록의 맛집에서 골라 주세요.`

##### 3. 해외 관광지 상세의 영업시간 (`GoogleHours.vue`, F11에서 씀)

- props `name`, `location`, `fallback`(저장된 영업시간). 구글 Key가 없으면 바로 `fallback || '확인 필요'`.
- `findPlaceHours(maps, name, location)` = `findPlace(…, { fields: HOURS_FIELDS })` → `hoursSummary(found)` = `{hours: weekdayDescriptions, closed: CLOSED_STATUS[businessStatus] ?? '', uri}`. 1km 안에서 못 찾으면 null.
- 글: `영업시간을 확인하는 중입니다.`, 임시 휴업·폐업이면 `Google Maps에 {임시 휴업|폐업}으로 나옵니다. 방문 전에 확인해 주세요.`(role alert), 요일마다 한 줄(없으면 fallback), `Google Maps에서 장소 보기`, 출처 `Google Maps`. 못 찾거나 실패하면 fallback.

##### 4. 숙소 사진·홈페이지 찾기 (`findLodgingDetails(maps, lodging, cityName)`, F37에서 씀)

- 좌표가 유한한 숫자가 아니면 null(외부 조회 안 함).
- 검색어 `[숙소 이름, 도시, 주소]`를 띄어 이은 것, `fields: LODGING_FIELDS`, `maxDistance: 0.5`, `includedType: 'lodging'`.
- `types`에 `LODGING_TYPES`가 하나도 없으면 null(같은 자리의 식당 등).
- 이름(`normalizedPlaceName`)이 같거나, 둘 다 4자 이상이고 한쪽이 다른 쪽을 포함하며 150m 안이거나, 40m 안일 때만 그 장소를 돌려준다(현지어와 번역 이름이 다를 수 있다).

##### 5. 테스트 (`frontend/src/views/trips/googleInfo.test.js`, 가짜 `maps`로)

- `숙소 이름과 위치가 일치하면 사진과 홈페이지 정보를 돌려준다`
- `이름이 같아도 먼 숙소는 사용하지 않는다`
- `같은 거리에 검색된 식당이나 이름이 다른 숙소의 정보는 사용하지 않는다`
- `좌표가 제공되지 않으면 외부 조회를 하지 않는다`
- `리뷰는 구글이 준 순서대로 앞의 3개만, 작성자와 원본·신고 링크를 함께 넘긴다`
- `번역된 리뷰는 표시하고 원문을 넘기며, 글이 없는 리뷰와 이상한 주소도 다룬다`
- `http(s) 주소만 링크로 쓴다`
- `구글로 바꾼 이동 시간에는 출처를 번역하지 않은 Google Maps로 적는다`(F39)
- `영업 요일·시간은 요일마다 한 줄로, 임시 휴업과 폐업은 알림 글로 바꾼다`
- `관광지 영업시간은 필요한 칸만 받고, 1km 밖에서 찾은 곳은 쓰지 않는다`

##### 6. 끝났는지 확인

- 해외 여행 일정 지도에서 장소를 누르면 `★ 4.5 (리뷰 n개)`, 요일별 영업시간, 리뷰 3개와 `Google Maps` 출처가 보인다. DB에는 아무것도 저장되지 않는다.
- 국내 여행 일정 지도에서 장소를 누르면 저장된 영업시간과 `리뷰 · 확인 필요`, `네이버 지도에서 보기`가 보인다.
- 해외 관광지 상세의 영업시간이 구글 요일별 시간으로 바뀌고, 구글 Key를 비우면 저장된 영업시간(없으면 `확인 필요`)이 보인다.
- 구글 장소 검색이 안 되면(하루 한도 429 등) 화면은 멈추지 않고 `확인 필요`로 보인다.

---

### F19 AI 일정 작성

| 항목 | 내용 |
|---|---|
| 요구사항 | F19 AI 일정 작성 (우선순위 높음), spec 6번 AI 기능 규칙(일정 작성), 순서도 6 |
| 먼저 할 프롬프트 | F18(`trips/ai.py`, `fill_prompt`), F20(일정 모델과 API), F21(고정), F38(숙소 구간), F39(이동 시간 추정 `routes.estimate_minutes`, `walk_limit`, `by_air`) |
| API | 24 `POST /api/v1/trips/{id}/ai-schedules/` |
| 화면 | `/trips/:id/schedule`의 "AI로 일정 짜기" 상자, `ScheduleAvailability.vue`, `scheduleCapacity.js` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

AI가 고른 여행지와 숙소를 기준으로 날짜별 일정을 짠다. AI는 날짜마다 갈 곳의 **순서와 머무는 시간만** 고르고, 시각은 코드가 숙소에서 출발해 이동 시간을 더하며 정한다. 그래서 시간이 겹치거나 이동할 틈이 없는 일정은 만들어지지 않는다. 영업시간, 쉬는 날, 점심·저녁, 고정 일정, 하루 이동 시간 상한을 지킨다. 회원 정보, 숙소 이름과 주소, 일정 제목은 AI에 보내지 않는다. AI가 실패해도 원래 일정은 그대로 둔다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 상수 (`trips/schedule_ai.py`)

```python
DAY_HOURS = {'여유롭게': (time(10), time(19)), '보통': (time(9, 30), time(20)),
             '알차게': (time(9), time(21))}   # 하루에 다니는 시간 (설문 pace, Q38)
PLACES_PER_DAY = {'여유롭게': 3, '보통': 4, '알차게': 5}
DEFAULT_PACE = '보통'
MEAL_START = {'점심': time(11, 30), '저녁': time(17, 30)}  # 이보다 일찍 먹지 않는다.
LUNCH_UNTIL = time(15)  # 이 시각 전에 가는 맛집은 점심이다.
MEAL_DUE = {'점심': time(12, 30), '저녁': time(18, 30)}  # 이때가 지나면 남은 식사를 먼저 넣는다.
STAY_MINUTES = (30, 180)
DEFAULT_STAY = 60
CANDIDATE_COUNT = 30  # AI에게 보여 줄 장소 수. 여행이 길면 늘린다.
MAX_CANDIDATES = 60
MEAL_COUNT = 8        # 그중 맛집 수
DAY_TRIPS = ('넣기', '숙소 옮기기')  # 설문 Q41(day_trip)이 이 답이면 근교 당일치기 후보도 보여 준다.
MOVE_TITLE = '숙소 이동'
MOVE_MINUTES = 30     # 짐 챙기기와 체크아웃·체크인을 넣은 가장 짧은 숙소 이동
AI_TIMEOUT_SECONDS = 90  # 긴 여행은 답이 길어서 기본(40초)보다 오래 기다린다.
STEP_MINUTES = 10     # 시작 시각을 10분 단위로 올린다.
WEEKDAYS = '월화수목금토일'
CLOCK = r'([01]\d|2[0-3]):([0-5]\d)'
HOURS_LINE = re.compile(rf'(?:-\s*)?{CLOCK}\s*[~–-]\s*{CLOCK}(?:\s*\(.*\))?')
```

`_pace(trip)`은 `preferences['pace']`가 `DAY_HOURS`에 있으면 그 값, 아니면 `보통`.

##### 2. AI에 보내는 글 (글자 그대로)

```python
_TASK = '아래 [장소 목록]에서만 골라 날짜마다 갈 곳의 순서와 머무는 시간을 정하세요.'
_RULES = '''지킬 것
- 장소는 목록의 번호로만 쓰고, 한 곳은 한 번만 넣으세요.
- [꼭 갈 곳]은 모두 넣으세요.
- 하루에 관광지는 %s곳쯤 넣고, 가까운 곳끼리 같은 날에 묶으세요. 하루는 숙소에서 출발해 숙소로 돌아옵니다.
- 날마다 점심과 저녁을 넣고, 점심은 12시 무렵, 저녁은 18시 무렵이 되도록 순서를 정하세요. 근처에 목록의 맛집이 있으면 그 번호를 쓰고, 없으면 {"meal": "점심"}이나 {"meal": "저녁"}으로 쓰세요.
- 쉬는 날이 적힌 곳은 그 요일에 넣지 마세요.
- 고정 일정의 시간에는 다른 곳을 넣지 마세요.
- 머무는 시간은 30~180분입니다.
'''
_ANSWER = '''- 결과는 아래 모양의 JSON으로만 쓰세요.
{"days": [{"date": "YYYY-MM-DD", "items": [{"attraction": 번호, "minutes": 90}, {"meal": "점심", "minutes": 60}]}]}

[여행 조건]
%s

[날짜]
%s

[꼭 갈 곳]
%s

[장소 목록]
%s
'''
PROMPT = f'당신은 여행 일정 설계자입니다. {_TASK}\n\n{_RULES}{_ANSWER}'
# 여러 도시에 묵거나 숙소를 옮기는 여행일 때만 [지킬 것]에 더한다.
_STAY_RULES = '''- 숙소를 옮기는 여행입니다. 날마다 [날짜]의 "머무는 도시"에 있는 장소를 넣고, 다른 도시의 장소는 넣지 마세요. 장소 목록의 "도시"가 그 장소가 있는 도시입니다.
- "숙소 이동"이 적힌 날은 아침에 숙소를 옮깁니다. 이동은 따로 넣으므로 쓰지 말고, 그날은 관광지를 1~2곳 적게 넣으세요.
'''
# 장소 목록에 근교 장소가 있을 때만 [지킬 것]에 더한다.
_NEARBY_RULES = '''- "근교"가 적힌 장소는 가까운 도시로 가는 당일치기 후보입니다. 여행이 3일 이상이면 근교 당일치기를 하루쯤 넣고, 근교가 아닌 장소만으로 날짜를 채우기 어려우면 근교에 가는 날을 늘리세요.
- 근교에 가는 날에는 한 근교 도시의 장소만 넣고, 식사는 {"meal": "점심"}이나 {"meal": "저녁"}으로 쓰세요.
'''
```

- `_with_city_rules(prompt, stays, candidates)`: 구간이 2개 이상이면 `_STAY_RULES`를, 후보 중 묵는 도시가 아닌 곳이 있으면 `_NEARBY_RULES`를 `_RULES` 끝에 붙여 `prompt.replace(_RULES, rules, 1)`.
- `%s`는 F18의 `fill_prompt`로 채운다(JSON, `ensure_ascii=False`, `indent=1`). 순서: 하루 관광지 수, 여행 조건, 날짜, 꼭 갈 곳(후보에 있는 번호만 정렬), 장소 목록.

`_describe_trip(trip, stays)` — 회원 정보, 숙소 이름과 주소, 일정 제목은 넣지 않는다:

```python
{'여행지': trip.destination.name,
 '숙소 구간': ['오사카 2박', ...],   # 구간이 2개 이상일 때만
 '대표 목적': trip.purpose, '추가 목적': answers.get('extra_purposes', []),
 '인원': f'{trip.people}명', '교통': trip.transport,
 # 아래는 값이 None, [], '상관없음'이 아닐 때만
 '여유': _pace(trip), '식사': meal_preferences, '혼잡': crowd_preference, '접근성': accessibility,
 '한 번에 걷는 시간(분)': walk_limit_minutes, '하루 이동 시간 상한(분)': daily_travel_limit_minutes}
```

`_describe_days(trip, fixed, begin=None, stays=None)` — 날짜마다:

- `{'date': 'YYYY-MM-DD', '요일': '일', '다니는 시간': '09:30~20:00', '고정 일정': ['10:00~12:00']}`. 고정 일정은 **시간만** 적고 제목은 적지 않는다.
- 구간이 2개 이상이면 `'머무는 도시'`(그날 밤 묵는 도시), 옮기는 날이면 `'숙소 이동'`: 같은 도시면 `같은 도시의 다른 숙소로`, 아니면 `{아침 도시}에서 {밤 도시}(으)로`.
- `begin`(F23)이 있으면 시작을 `max(아침, begin을 10분 단위로 올린 값)`으로 바꾸고, 다닐 시간이 끝난 날은 뺀다. 고정 일정도 `begin` 뒤에 끝나는 것만 적는다.

`_describe_place(place, stays)`:

- `{'번호', '이름', '분류', '위도': round(4), '경도': round(4)}`.
- 묵는 도시가 아니면 `'근교': 그 도시 이름`, 묵는 도시가 여럿이면 `'도시': 이름`.
- `'숙소에서 거리(km)'`: 그 도시에 묵을 때의 숙소(근교는 가장 가까운 숙소)에서 잰 거리, `round(1)`. 숙소 위치를 모르면 뺀다.
- 영업시간 글에서 `쉬는 날`이 든 줄이 있으면 `'쉬는 날': [그 줄들]`.

##### 3. 후보 고르기

`candidate_limit(trip)` = `min(60, max(30, 일수 × 하루 관광지 수 + 8))`.

`pick_candidates(trip, must, skip=frozenset(), keep=frozenset(), indoor=False, stays=None)`:

- 목적 = `{대표 목적, *추가 목적} - {'상관없음'}`.
- 정렬 기준(앞이 먼저): 꼭 갈 곳 → (`indoor`이고 자연이면 뒤로) → `keep`(F23의 원래 계획) → 목적에 맞는 곳 → 그 도시 숙소(없으면 도시 중심)들에서 가장 가까운 거리.
- 도시마다 머무는 날수(`_city_days`: 옮기는 날은 밤에 묵는 도시로 센다)의 비율로 나눈다. 도시마다 `math.ceil(limit × 비율)`곳, 그중 맛집은 `math.ceil(8 × 비율)`곳. 맛집이 아닌 곳(꼭 갈 곳이면 맛집도)을 먼저 채우고 맛집을 붙인다. `skip`은 뺀다.
- `day_trip`이 `DAY_TRIPS`일 때만 근교(묵는 도시들의 `nearby_destinations`에서 묵는 도시를 뺀 곳)의 맛집이 아닌 관광지를 더한다. 자리 = `min(max(limit − 고른 수, 하루 관광지 수 × 2), 60 − 고른 수)`(적어도 이틀치). 근교의 식사는 위치 없는 `{"meal"}`로 넣는다.

##### 4. 일정 만들기

`make_schedule(trip, must_visit=(), keep_fixed=True)` — 아직 저장하지 않는다:

1. `fixed` = `keep_fixed`면 고정 일정(`select_related('attraction')`), 아니면 `[]`.
2. `taken` = 고정 일정에 이미 있는 관광지. `excluded` = 회원이 지운 관광지 − `must_visit`. `wanted` = 가고 싶은 관광지(F14).
3. `must = ((wanted − excluded) | must_visit) − taken`. 후보는 `skip = taken | excluded`.
4. `ai.ask(..., timeout=AI_TIMEOUT_SECONDS)` → `read_plan` → `build_items`.

`read_plan(answer, trip, candidates)` → `{날짜: [(장소 또는 '점심'·'저녁', 분)]}`:

- `answer['days']`가 list가 아니면 `ai.AiError('AI 응답에 일정이 없습니다.')`.
- 날짜가 아니거나 여행 기간 밖인 날은 버린다. 항목은 dict만 본다.
- 분은 `_stay`: 정수가 아니면 60, 정수면 30~180으로 맞춘다(`type(x) is int`라 `True`도 60).
- `attraction`이 정수이고 후보에 있고 처음 나온 번호면 쓴다. 아니면 `meal`이 `점심`·`저녁`일 때 식사로 쓴다. 목록에 없는 장소와 두 번째로 나온 장소는 버린다.
- 쓴 장소가 하나도 없으면 `ai.AiError('AI가 고른 장소가 없습니다.')`.

`build_items(trip, plan, fixed, begin=None, stays=None)` — 날짜마다:

- `cursor` = 그날 다니는 시간의 시작, `close` = 끝. `here` = 그날 아침 숙소 좌표(숙소 이동을 그대로 두는 날이면 밤 숙소). 숙소가 없으면 None(이동 시간 0, 그날은 여는 시각부터).
- 그날 일정(`fixed`)을 `busy`로 정렬(시작, 끝, 위치).
- 숙소를 옮기는 날이고 그대로 두는 이동이 없으면 `_move_item`을 먼저 넣는다: 시간 = `max(30, 아침 숙소→밤 도시 중심 이동 분)`, 고정 일정과 겹치면 뒤로, 끝이 다음 날로 넘어가면 넣지 않는다. 제목 `숙소 이동: {아침 도시} → {밤 도시}` 또는 `숙소 이동: {도시} 안에서`(숙소 이름은 쓰지 않는다, 100자까지). 그 뒤 `here`는 밤 숙소.
- 그날 넣을 수 있는 관광지는 밤에 묵는 도시의 `schedule_destination_ids`(도시와 근교).
- 이미 먹은 식사(`_meal_taken`: 제목이 `점심 식사`·`저녁 식사`이거나, 맛집 관광지면 15시 전 시작은 점심, 아니면 저녁)는 다시 넣지 않는다.
- 줄에서 하나씩 꺼낸다(`_next_entry`): 지금 시각이 `MEAL_DUE`를 지났고 그 식사를 아직 안 먹었으면 뒤에 남은 식사(또는 맛집)를 먼저 꺼낸다.
  - 맛집이면 `_meal_of`: 15시 전이고 점심 전이면 점심, 아니면 저녁. 그 식사를 이미 먹었으면 건너뛴다(하루에 점심·저녁 한 번씩).
  - `{"meal"}`이면 목표는 지금 위치, 제목 `{점심|저녁} 식사`, 관광지 없음.
  - 관광지가 그 요일 쉬는 날(`closed_on`)이거나 그날 묵는 도시에서 먼 곳이면 건너뛴다.
  - 가장 이른 시작 = 식사면 `MEAL_START`, 영업시간이 한 가지(`open_range`)면 여는 시각도.
  - 이동 분 = `travel_minutes(trip, here, target)`. `daily_travel_limit_minutes`가 있고 오늘 이동 합이 넘으면 건너뛴다.
  - 시작 = `_round_up(max(cursor + 이동, 가장 이른 시작))`(10분 단위로 올림). 고정 일정과 겹치면 그 일정 끝 + (그 일정 위치에서 오는 이동 분)으로 미루고 다시 올린다.
  - 끝이 `close`를 넘으면 그날을 멈춘다(`break`). 영업 끝 시각을 넘으면 그 곳만 뺀다(`continue`).
  - `ScheduleItem(trip, attraction, title=이름[:100], date, start_time, end_time)`을 더하고 `cursor`, `here`, 이동 합을 바꾼다.

`travel_minutes(trip, start, goal)` (일정 사이 비워 둘 이동 시간 추정, 정확한 값은 F39):

- 한쪽이라도 위치가 없으면 0.
- 걷기 분이 `walk_limit(preferences)`(기본 15분) 이하면 걷기 분.
- 아니면 렌터카면 `taxi`, 아니면 `transit` 추정. `by_air('transit', km)`(아주 먼 곳)면 `transit` 추정과 비교해 짧은 쪽.

`closed_on(open_hours, day)`: 줄마다 `rf'쉬는 날:\s*(?:매주\s*)?(?:[월화수목금토일]요일,\s*)*{요일}요일.*'`에 맞으면 True. `open_range(open_hours)`: `HOURS_LINE`에 맞는 줄의 시간이 **한 가지**면 `(여는, 닫는)`(여는 < 닫는일 때만), 계절·요일마다 다르면 None.

##### 5. API 24 (`AiScheduleView`, `trips/urls.py`의 `trips/<int:pk>/ai-schedules/`)

- 요청 `AiScheduleRequestSerializer`: `must_visit`(1 이상 정수 목록, 기본 `[]`, 최대 30개, 묵는 도시들의 관광지만 → 아니면 `이 여행지에 속한 관광지를 골라 주세요.`, 겹치면 하나로), `keep_fixed`(기본 True).
- 여행지가 없으면 400 `{'destination': ['여행지를 먼저 골라 주세요.']}`(AI를 부르지 않는다).
- **AI를 기다리는 동안 DB를 잠그지 않는다.** AI가 끝나면 `transaction.atomic` 안에서 여행을 잠그고, 고정하지 않은 일정(`keep_fixed`가 false면 모두)을 지우고 `bulk_create`, 꼭 갈 곳은 `include_again`, `unpublish_if_empty`.
- 201로 고정 일정까지 모든 일정을 돌려준다. 화면은 이 목록으로 바꾼다.
- `ai.AiError`면 `ai_failed(error, 'AI가 일정을 만들지 못했습니다. 다시 시도하거나 직접 작성해 주세요.')`: `logger.warning('AI 일정을 만들지 못했습니다: %s', error)`, `NoKeyError`면 글을 `서버에 AI Key가 없어 AI를 쓸 수 없습니다. 일정을 직접 작성해 주세요.`로 바꾸고 503. 원래 일정은 그대로 남는다.

##### 6. 화면

**들어오자마자 짜기** (`startFromRoute`): 숙소를 고르고 오면 `?auto=1`(F37의 `nextStep`, 숙소를 고를 필요가 없는 여행도), 동행인 의견을 반영하고 오면 `?changed=1`(F24). 쿼리는 `router.replace`로 지운다. 여행지가 없으면 아무것도 하지 않는다. `auto`이고 고정하지 않은 일정이 없으면 묻지 않고 `makeWithAi(true)`. 아니면 `changed = true`와 안내 `이미 짠 일정이 있어 그대로 두었습니다. 숙소나 조건을 바꿨다면 다시 짜 주세요.` 또는 `동행인과 정한 곳을 넣어 일정을 다시 짤 수 있습니다.`

**AI 상자** (`section.box.planner`, 여행지가 있을 때, 고친 것이 있으면 `edited` 클래스):

- `BerryCat curious`(짜는 중에는 숨김), 제목 `AI로 일정 짜기`(일정이 있으면 `AI 일정 재추천`), `가까운 장소끼리 묶고 영업시간과 휴무일, 식사와 이동 시간을 고려해요.`
- 짜는 중: `BerryWalk luggage` + `베리가 방문 순서와 시간을 정리하고 있어요.`
- 고친 것이 있으면(`changed` && 일정 있음): `고친 내용이 있어요. 고정한 일정은 그대로 두고, 지운 관광지는 빼고, 동행인과 정한 곳은 넣어서 AI가 나머지를 다시 짭니다.`
- 숙소를 안 고른 구간이 있고 숙소를 고르는 여행이면 `(숙소를 고르지 않은 구간이 있습니다. )숙소를 고르면 숙소를 기준으로 동선을 짭니다.` + `숙소 고르기`. 회원이 정한 숙소인데 위치를 못 찾았으면 `정한 숙소의 위치를 찾지 못해 도시 중심을 기준으로 동선을 짭니다.`
- 고정 일정이 없으면 `이미 정한 일정이 있으면 직접 일정 추가로 넣어 주세요. 직접 넣은 일정은 고정되어 AI가 그 시간은 비워 두고 짭니다.`
- 가고 싶은 관광지가 있으면 `가고 싶은 관광지로 저장한 {n}곳은 따로 고르지 않아도 먼저 넣습니다.` + `동행인 의견 모으기`(F24).
- 지운 관광지가 있으면 `일정에서 지운 관광지는 다시 짤 때 넣지 않습니다.` + 이름마다 `다시 넣기`. 이름은 화면을 열 때 API 13으로 받는다(실패하면 `{번호}번`). `다시 넣기`는 API 20에 나머지 `excluded_attractions`를 보내고 `{이름}을(를) 다시 짤 때 넣을 수 있게 했습니다.` 실패 `되돌리지 못했습니다.`
- `<details>` `꼭 갈 관광지 (선택)` + `AttractionPicker`(여러 도시면 `cities`).
- 일정이 있으면 `고정한 일정은 그대로 둡니다. AI가 바꿔도 되는 일정은 고정 해제를 눌러 주세요.`
- 단추는 `ScheduleAvailability`가 그린다. 이름(`label`): 일정이 없으면 빈 글(기본 이름), 있으면 `AI 일정 재추천`, 고친 것이 있으면 `고친 내용으로 다시 짜기`.

**`makeWithAi(auto)`**: 고정하지 않은 일정이 있고 `auto`가 아니면 `window.confirm('고정하지 않은 일정 {n}개를 AI가 다시 짭니다. 고정한 일정은 그대로 두고, 지운 관광지 {m}곳은 넣지 않습니다. 계속할까요?')`(지운 곳이 없으면 `…그대로 두고 짭니다. 계속할까요?`). `must_visit`과 `keep_fixed: true`를 보낸다. 성공하면 목록을 바꾸고, 꼭 갈 곳은 뺀 목록에서 꺼내고, `changed = false`, 안내는 처음이면 `AI가 일정을 짰습니다. 마음에 드는 일정은 고정하고, 빼고 싶은 일정은 지운 뒤 다시 짜 보세요.`, 다시 짰으면 `AI가 고친 내용을 바탕으로 일정을 다시 짰습니다.` 실패하면 `accountError(err, 'AI가 일정을 만들지 못했습니다. 다시 시도해 주세요.')`(서버 글을 먼저 보인다).

**`ScheduleAvailability.vue`** (props `trip`, `busy`, `label`; emits `generate`, `datesChanged`, `saving`) — 만들기 전에 관광지가 모자라지 않은지 알려 준다:

- 묵는 도시마다 API 11(`nearby` 포함)과 API 12 두 번(전체, `category=맛집`)을 8초 제한으로 부른다. 수는 도시마다 더한다. 근교는 `sights > 0`이고 묵는 도시가 아닌 곳.
- `scheduleCapacity(trip, total, restaurants, nearbySights = 0)` (`scheduleCapacity.js`, 서버와 같은 규칙):
  - `days` = 일수, `daily` = 여유롭게 3 / 알차게 5 / 그 밖 4, `target = daily × days`, `sights = max(0, total − restaurants)`.
  - `limit = min(60, max(30, target + 8))`, `meals = min(restaurants, 8)`, `available = min(sights, limit − meals)`.
  - `dayTrip` = `day_trip`이 `넣기`·`숙소 옮기기`. `room = min(max(limit − available − meals, daily × 2), 60 − available − meals)`, `nearby = dayTrip ? min(nearbySights, max(room, 0)) : 0`.
  - 돌려주는 값 `{days, daily, target, sights, available, nearby, dayTrip, limited: available < sights, short: available + nearby < target}`.
- 세는 중 `관광지 수를 확인하고 있어요.` 실패 `관광지 수를 확인하지 못했어요. 일정은 그대로 생성할 수 있어요.` + `다시 확인`, `확인 없이 생성`.
- 모자라면(`short`) 또는 기간을 고치는 중이면:
  - 굵게 `등록된 관광지가 없어요.`(0곳) 또는 `일부 날짜에 자유 시간이 많을 수 있어요.`
  - `{days}일 동안 하루 {daily}곳씩 방문하려면 총 {target}곳이 필요해요. {도시들}에 등록된 관광지는 맛집을 제외하고 {sights}곳이에요.`
  - `limited`면 `현재 AI가 한 번에 검토할 수 있는 관광지는 맛집을 제외하고 최대 {available}곳이에요.`
  - 근교를 세면 `여러 도시 다니기를 골라서 근교 {이름들}의 관광지 {n}곳도 함께 검토해요.` 근교가 있는데 안 골랐으면 `여행 조건의 여러 도시 다니기에서 근교 당일치기를 고르면 가까운 {이름들}의 관광지 {n}곳도 넣을 수 있어요.` + `조건 다시 입력`.
  - 2박 이상이고 숙소를 고르는 여행인데 구간이 하나면 `숙소를 옮겨 다른 도시에 묵으면 그 도시의 관광지도 넣을 수 있어요.` + `숙소 옮기기`.
  - 관광지가 있으면 `같은 장소를 반복해서 추천하지 않아요. 영업시간과 이동 시간에 따라 방문할 곳이 더 줄어들 수 있어요.`
  - 단추: 관광지가 있으면 `여행 기간 변경`과 `{label 또는 '이대로 일정 생성'}`, 없으면 `다른 여행지 찾기`(trip-recommend).
  - 기간 바꾸기 폼: `저장된 일정의 날짜는 그대로 유지돼요. 기간을 바꾸면 기존 여행지 추천 결과가 초기화돼요.` `시작일`(원래 출발일이 아니면 min 오늘), `종료일`(min 시작일). 지난 출발일이면 F14의 `startProblem` 글. `기간 저장`(바뀐 게 없으면 막음)은 API 20, 실패 `여행 기간을 저장하지 못했습니다.`, 성공하면 `datesChanged`로 알리고 일정 화면은 `여행 기간을 변경했습니다.`. `취소`.
- 모자라지 않으면 단추 하나 `{label 또는 'AI로 일정 짜기'}`. 바쁘면 `처리 중입니다…`.

##### 7. 테스트 (실제 AI는 부르지 않는다. `ai.ask`를 바꿔 끼운다)

`trips/test_schedules.py`:

- `test_closed_on`, `test_open_range`: 쉬는 날 줄과 한 가지 영업시간만 읽는다.
- `test_times_follow_the_ai_order`: AI가 정한 순서대로 시각이 정해진다. 숙소에서 1분 걸어 9:31에 닿으면 10분 단위로 올리고, 점심은 11:30 전에 먹지 않는다. 식사 일정은 `attraction`이 없다.
- `test_fixed_items_stay_and_the_rest_is_replaced`: F21.
- `test_closed_days_and_opening_hours`: 일요일에 쉬는 곳은 빠지고, 늦게 여는 곳은 여는 시각(14:00)에 넣는다. AI에 `쉬는 날: 매주 일요일`을 보낸다.
- `test_one_lunch_and_one_dinner_a_day`: 점심과 저녁은 하루 한 번씩.
- `test_a_late_meal_comes_first`: 13:50에 박물관을 나오면 12:30이 지났으므로 공원보다 점심을 먼저 넣는다.
- `test_unusable_parts_of_the_answer_are_dropped`: 없는 번호, 두 번 나온 번호, 이상한 날짜는 버리고, 머무는 시간은 30~180분, 모르면 60분.
- `test_daily_travel_limit_and_transport`: 하루 이동 상한 60분이면 대중교통 49분인 북쪽만 가고, 남쪽까지 66분을 더 가면 넘으므로 뺀다. 렌터카면 차로 36분이라 10:10에 닿는다.
- `test_without_lodging_the_day_starts_at_opening`: 숙소가 없으면 그날 다니는 시간의 시작부터. `여유롭게`면 AI 글에 `하루에 관광지는 3곳쯤`.
- `test_must_visit_and_wanted_places_go_to_the_ai`: [꼭 갈 곳]은 꼭 갈 곳과 가고 싶은 곳의 정렬 목록. 다른 도시 관광지나 이상한 값은 400 `must_visit`.
- `test_deleted_and_fixed_places_are_not_planned_again`: 지운 곳은 가고 싶은 곳이어도 후보에 없고, 고정 일정에 있는 곳도 없다. 꼭 갈 곳으로 다시 고르면 후보에 들어가고 뺀 목록에서도 꺼낸다.
- `test_prompt_has_no_private_data`: 아이디, 별명, 여행 제목, 숙소 이름·주소, 일정 제목, 알레르기·종교가 AI 글에 없다. `한식`(식사), `하루에 관광지는 5곳쯤`(알차게), `"숙소에서 거리(km)": 0.0`은 있다.
- `test_ai_failure_keeps_the_schedule`: AI가 실패하면 503 `다시 시도하거나 직접 작성`, Key가 없으면 503 `AI Key가 없어`이고 서버 기록에 `AI_API_KEY`. 쓸 수 있는 장소가 없는 답도 503. 원래 일정은 남는다.
- `test_needs_destination_and_owner`: 여행지가 없으면 400 `destination`이고 AI를 부르지 않는다. 남의 여행 403, 로그아웃 401.

`frontend/src/views/trips/scheduleCapacity.test.js`:

- `14일 여행에서 15곳만 등록된 도시라면 생성 전에 안내한다`
- `윤일을 포함한 3일 여행에서 설문별 방문 목표와 경계를 확인한다`
- `맛집과 후보 제한을 반영하고 식당만 있는 도시를 구분한다`
- `근교 당일치기를 고르면 근교 관광지도 세고, 고르지 않으면 세지 않는다`

##### 8. 끝났는지 확인

- `.env`에 `AI_API_KEY`가 있으면, 숙소를 고른 뒤 일정 화면이 열리자마자 베리가 걷고 일정이 만들어진다. 같은 날 일정끼리 시간이 겹치지 않고, 점심·저녁이 한 번씩 들어 있다.
- Key를 비우면 503 글 `서버에 AI Key가 없어 AI를 쓸 수 없습니다. 일정을 직접 작성해 주세요.`가 보이고 직접 작성은 된다.

---

### F23 남은 일정 재설계

| 항목 | 내용 |
|---|---|
| 요구사항 | F23 남은 일정 재설계 (우선순위 중간), spec 6번 AI 기능 규칙(재설계), 순서도 6 |
| 먼저 할 프롬프트 | F19(일정 AI), F21(고정) |
| API | 25 `POST /api/v1/trips/{id}/reschedules/` (미리 보기와 저장을 한 주소로) |
| 화면 | `/trips/:id/schedule`의 `<details>` "남은 일정 다시 짜기" |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

여행 중에 비가 오거나, 지치거나, 일정이 늦어졌을 때 **기준 시각 뒤의 일정만** AI가 다시 짠다. 기준 시각 전에 시작한 일정과 고정한 일정은 그대로 둔다. 먼저 바뀔 일정을 미리 보여 주고, 회원이 동의하면 그 내용 그대로 저장한다(저장할 때 AI를 다시 부르지 않는다). 미리 본 뒤에 일정이 바뀌었으면 저장하지 않는다. 회원이 쓴 글은 AI에 보내지 않고, 목록에서 고른 이유와 정해 둔 안내만 보낸다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 이유와 AI 글 (`trips/schedule_ai.py`)

```python
# 회원은 이유를 목록에서 고른다. AI에는 고른 이유와 이 안내만 보내고 회원이 쓴 글은 보내지 않는다.
REASONS = {
    '비가 옴': '비가 와서 바깥 활동이 어렵습니다. 실내에서 즐길 수 있는 곳 위주로 고르고, 자연 분류는 되도록 넣지 마세요.',
    '너무 덥거나 추움': '날씨가 너무 덥거나 추워서 바깥 활동이 어렵습니다. 실내에서 즐길 수 있는 곳 위주로 고르고, 자연 분류는 되도록 넣지 마세요.',
    '피곤함': '여행자가 지쳤습니다. 관광지 수를 줄이고 머무는 시간을 넉넉히 주세요.',
    '일정이 늦어짐': '예정보다 늦어졌습니다. 남은 시간 안에 갈 수 있는 곳만 넣으세요.',
    '기타': '계획이 바뀌었습니다. 남은 시간에 맞게 다시 짜세요.',
}
INDOOR_REASONS = {'비가 옴', '너무 덥거나 추움'}  # 자연 분류를 후보의 뒤로 미룬다.
TIRED_REASON = '피곤함'  # 하루 관광지 수를 1곳 줄인다(2곳까지).

# 남은 일정 재설계(API 25). [날짜]에는 남은 시간만 적는다.
RESCHEDULE_PROMPT = (
    '당신은 여행 일정 설계자입니다. 여행 중에 계획이 바뀌어 [날짜]에 적힌 남은 시간만 다시 짭니다. '
    f'{_TASK}\n\n[바뀐 이유]\n%s\n\n{_RULES}'
    '- 이미 다녀온 곳과 고정 일정의 장소는 목록에 없습니다.\n'
    '- [원래 계획]에 있던 장소는 바뀐 이유에 맞으면 되도록 남기세요.\n'
    f'{_ANSWER}\n[원래 계획]\n%s\n'
)

class NoTimeLeft(Exception):
    """기준 시각 뒤로 다닐 시간이 남지 않았을 때"""
```

`_TASK`, `_RULES`, `_ANSWER`, `_with_city_rules`는 F19와 같다. `%s` 순서: `{'이유': 이유, '안내': REASONS[이유]}`, 하루 관광지 수, 여행 조건, 날짜, 꼭 갈 곳, 장소 목록, 원래 계획.

##### 2. 나누고 다시 짜기

`split_at(items, begin)` → `(kept, remaining)`: 고정이거나 `datetime.combine(date, start_time) < begin`(이미 시작함)이면 `kept`, 아니면 `remaining`.

`make_reschedule(trip, begin, reason, kept, remaining)` — 아직 저장하지 않는다:

- `days = _describe_days(trip, kept, begin, stays)`(F19). 비면 `NoTimeLeft`. 그날은 `begin`을 10분 단위로 올린 시각부터, 다닐 시간이 끝난 날은 뺀다. 지난 고정 일정은 적지 않는다.
- `visited` = `kept`에 있는 관광지, `planned` = `remaining`의 관광지(순서대로), `excluded` = 지운 관광지.
- 꼭 갈 곳 = 가고 싶은 관광지 − 다녀온 곳 − 지운 곳.
- 후보 `pick_candidates(trip, must, skip=visited | excluded, keep=set(planned), indoor=reason in INDOOR_REASONS, stays=stays)`: 원래 계획의 장소를 먼저, 실내가 필요하면 자연을 뒤로.
- 하루 관광지 수: `피곤함`이면 `max(2, 원래 − 1)`.
- [원래 계획]은 후보에 있는 `planned`(중복 없이 순서대로).
- `build_items(trip, read_plan(answer, trip, candidates), kept, begin, stays)`(F19): `begin` 전 날은 건너뛰고, 그날은 `cursor = max(아침, begin 올림)`, 출발 위치는 `begin` 전에 시작한 마지막 관광지(`_last_place`, 숙소 이동이 있으면 그 뒤의 곳만), 모르면 숙소. 이미 먹은 식사(`kept`의 식사)는 다시 넣지 않는다.

##### 3. API 25 (`RescheduleView`, `trips/urls.py`의 `trips/<int:pk>/reschedules/`)

요청 `RescheduleRequestSerializer`:

- `from`: `DateTimeField`. `from`은 파이썬 예약어라 `get_fields()`에서 `{'from': serializers.DateTimeField(), **super().get_fields()}`로 더한다. 여행지의 현지 시각이다. 시간대가 있으면 `timezone.localtime`으로 바꾸고 시간대·초를 지운다. 여행 기간 밖이면 `{'from': ['여행 기간 안의 시각을 넣어 주세요.']}`.
- `reason`: `ChoiceField(choices=list(REASONS))`.
- `items`(선택, 최대 60개) `RescheduleItemSerializer`: `date`, `start_time`, `end_time`, `title`(100자), `attraction`(없으면 null). 검사: 기간 밖 `여행 기간 안의 날짜만 넣을 수 있습니다.`, 기준 시각 전 `기준 시각 뒤의 일정만 넣을 수 있습니다.`, 거꾸로 된 시간 `종료 시각은 시작 시각보다 늦어야 합니다.`, 다른 도시 관광지 `PLACE_OUTSIDE`. 모두 `{'items': [글]}`.
- `removed`: 1 이상 정수 목록, 기본 `[]`.

보기:

- 여행지가 없으면 400 `{'destination': ['여행지를 먼저 골라 주세요.']}`.
- **미리 보기**(`items`가 없을 때, DB를 잠그지 않는다):
  - `remaining`이 없으면 400 `{'detail': '다시 짤 일정이 없습니다. 기준 시각 뒤에 고정하지 않은 일정이 있어야 합니다.'}`
  - `NoTimeLeft` → 400 `{'detail': '기준 시각 뒤로 다닐 시간이 남지 않았습니다.'}`
  - `ai.AiError` → F19의 `ai_failed(error, 'AI가 일정을 다시 짜지 못했습니다. 다시 시도하거나 일정을 직접 고쳐 주세요.')`(503, Key가 없으면 Key 글).
  - 200 `{'from': begin.isoformat(timespec='minutes'), 'reason': 이유, 'removed': [빠질 일정], 'schedules': [남는 일정과 새 일정을 날짜·시각 순]}`. 새 일정은 아직 저장하지 않았으므로 `id`가 null이다. 저장하지 않는다.
- **저장**(`items`가 있을 때, `transaction.atomic` + 여행 잠금):
  - 지금 다시 나눈 `remaining`의 번호와 보낸 `removed`(중복 제거)가 다르면 409 `{'detail': '그사이 일정이 바뀌었습니다. 남은 일정을 다시 짜 주세요.'}`.
  - 새 일정끼리 또는 남는 일정과 시간이 겹치면(`_overlaps`: 같은 날, `a.start < b.end and b.start < a.end`) 400 `{'items': ['다른 일정과 시간이 겹칩니다.']}`.
  - `remaining`을 지우고 새 일정을 `bulk_create`(고정 아님, 비용 0), `unpublish_if_empty` → 201 모든 일정. `items: []`로 보내면 남은 일정만 지운다.

##### 4. 화면 (`TripScheduleView.vue`)

여행지와 일정이 있을 때 `<details class="box redo">` `<summary>남은 일정 다시 짜기</summary>`:

- 짜는 중: `BerryWalk luggage` + `베리가 고정 일정은 남겨 두고 새 동선을 찾고 있어요.`
- 설명 `비가 오거나 일정이 늦어졌을 때 쓰세요. 기준 시각 전에 시작한 일정과 고정한 일정은 그대로 두고, 그 뒤의 일정만 AI가 다시 짭니다. 바꾸기 전에 먼저 보여 드립니다.`
- `기준 시각` `datetime-local`(min `{시작일}T00:00`, max `{종료일}T23:59`, 필수). 기본값(`resetRedo`): 여행 중이면 지금 시각, 아니면 `{시작일}T09:00`.
- `바뀐 이유` select: `const REASONS = ['비가 옴', '너무 덥거나 추움', '피곤함', '일정이 늦어짐', '기타']`, 기본 첫째.
- `다시 짠 일정 보기`(바쁘면 `처리 중입니다…`) → `{from, reason}`만 보낸다. 실패 `accountError(err, '남은 일정을 다시 짜지 못했습니다. 일정을 직접 고쳐 주세요.')`.
- 미리 보기 `div.redo-preview`:
  - `<h3>{from의 T를 공백으로}부터 · {이유}</h3>`
  - `새로 넣을 일정 {n}개`(`id === null`인 것). 없으면 `새로 넣을 일정이 없습니다. 남은 일정만 빠집니다.` 있으면 날짜·시각, 제목, 경고(F22).
  - `빠지는 일정 {n}개`, 제목은 `<del>`.
  - `이대로 바꾸기`(primary): `{from, reason, removed: 빠질 일정 번호, items: 새 일정의 date, start_time, end_time, title, attraction}`. 성공 `남은 일정을 바꿨습니다.` 실패 `바꾼 일정을 저장하지 못했습니다.`, 409면 미리 보기를 닫는다.
  - `그대로 두기`: 미리 보기를 닫는다.
- 여행 기간이 바뀌면(F19의 `datesChanged`) 기준 시각을 다시 넣는다.

##### 5. 테스트 (`trips/test_reschedule.py`, 실제 AI는 부르지 않는다)

준비: 일요일 13:00 기준. 미술관 10~11시와 `점심 식사` 11~12시는 지났고, `비밀 공연` 16~17시는 고정, 공원 14~15시, `저녁 식사` 18~19시, 월요일 해변 10~11시는 다시 짠다.

- `test_preview_keeps_started_and_fixed_items`: AI가 [박물관, 점심, 미술관(다녀온 곳), 저녁] / 월요일 [해변]을 답하면 200이고 `(10:00 미술관), (11:00 점심 식사), (13:10~14:10 박물관), (16:00 비밀 공연), (17:30~18:30 저녁 식사), (월 09:40~10:40 해변)`. 13시에 미술관에서 1분 걸어 10분 단위로 올리고, 점심은 이미 먹어 빼고, 저녁은 고정 공연 뒤. 새 일정 3개(`id` null), `removed`는 공원·저녁·월요일 해변. 미리 보기는 저장하지 않는다(일정 6개 그대로).
- `test_prompt_has_only_the_time_left`: [날짜]는 일·월·화 3일, 일요일 `다니는 시간 '13:00~20:00'`, `고정 일정 ['16:00~17:00']`(지난 일정은 알리지 않는다), 월요일 `09:30~20:00`. 다녀온 미술관은 장소 목록에 없다. [원래 계획]은 `[공원, 해변]`, [바뀐 이유]의 `이유`는 `비가 옴`. 고정 일정 제목(`비밀 공연`), 숙소 이름·주소, 아이디, 별명은 AI 글에 없다.
- `test_reasons_change_the_places`: 비가 오면 자연은 원래 계획에 있던 곳이라도 뒤로 미룬다. 보통은 `하루에 관광지는 4곳쯤`, 피곤함이면 `3곳쯤`. 원래 계획(공원, 해변)을 먼저 보여 준다.
- `test_save_what_was_previewed`: 미리 본 새 일정과 `removed`를 보내면 201, 박물관이 저장되고(고정 아님, 비용 0) AI는 한 번만 불렸다.
- `test_save_checks_the_items`: 기준 시각 전, 고정 공연과 겹침, 기간 밖, 거꾸로 된 시간, 다른 도시 관광지는 400. 새 일정끼리 겹쳐도 400. `removed`가 다르면 409이고 일정 6개 그대로. 아무것도 넣지 않으면 201이고 3개만 남는다.
- `test_when_there_is_nothing_to_redo`: 월요일 12:00이면(모두 시작함) 400 `다시 짤 일정이 없습니다…`, `2027-01-12T20:30`이면 `시간이 남지 않았습니다`. 기간 밖 `from`, 목록에 없는 이유 `그냥`, `내일`, `from` 없음은 400이고 AI를 부르지 않는다.
- `test_ai_failure_keeps_the_schedule`: 503 `직접 고쳐`, 일정 6개 그대로.
- `test_owner_and_destination`: 남의 여행 403, 여행지 없으면 400 `destination`, 로그아웃 401.
- `test_ai_schedule_skips_a_meal_already_fixed`: F21.

##### 6. 끝났는지 확인

- AI로 짠 일정이 있는 여행에서 `남은 일정 다시 짜기`를 펼치고 이유 `비가 옴`으로 `다시 짠 일정 보기`를 누르면, `새로 넣을 일정`과 `빠지는 일정`이 보인다. 이때 DB는 바뀌지 않는다.
- `이대로 바꾸기`를 누르면 `남은 일정을 바꿨습니다.`가 나오고 고정 일정은 같은 시간에 남는다.
- 다른 창에서 일정을 하나 지운 뒤 `이대로 바꾸기`를 누르면 `그사이 일정이 바뀌었습니다. 남은 일정을 다시 짜 주세요.`가 나온다.

---

### F24 동행인 의견 조율

| 항목 | 내용 |
|---|---|
| 요구사항 | F24 동행인 의견 조율 (우선순위 낮음), spec 5번 "동행인 의견 모으기" |
| 먼저 할 프롬프트 | F14(여행과 `wanted_attractions`), F19(AI 일정이 가고 싶은 곳을 먼저 넣음), F38(`stays_of`, `cities`) |
| API | 49 `GET`, 50 `PUT`, 51 `DELETE /api/v1/trips/{id}/votes/`, 52 `POST /api/v1/trips/{id}/votes/results/`, 53 `GET`, 54 `PUT /api/v1/votes/{token}/` |
| 화면 | `/trips/:id/votes`(trip-votes, `TripVotesView.vue`), `/votes/:token`(vote-board, `VoteView.vue`), `VoteForm.vue`, `votes.js` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

여행을 만든 회원이 관광지 후보를 고르면 초대 링크가 생긴다. 링크를 가진 회원(로그인 필요)은 후보마다 찬성·반대를 고른다. 찬성이 더 많은 곳과, 동점인 곳 중 만든 회원이 고른 곳을 "가고 싶은 관광지"에 넣고, AI 일정(F19)은 그곳을 먼저 넣는다. 링크로 들어온 사람에게는 여행 이름, 날짜, 도시, 후보, 참여한 사람의 별명만 보여 주고 설문 답변, 숙소, 예산은 보여 주지 않는다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 (`trips/models.py`)

```python
def make_token():
    """초대 링크에 쓰는, 짐작할 수 없는 글자"""
    return secrets.token_urlsafe(16)
```

| 모델 | 필드 |
|---|---|
| `VoteBoard` (여행마다 하나) | `trip` OneToOne Trip CASCADE related_name `vote_board`, `token` CharField '초대 링크' 32 unique default `make_token`. `__str__` `'{여행} 의견 모으기'` |
| `VoteCandidate` (찬성·반대를 고를 관광지) | `board` FK related_name `candidates`, `attraction` FK Attraction CASCADE related_name `+`. ordering `['id']`, `UniqueConstraint(board, attraction, name='unique_vote_candidate')` |
| `Vote` (한 사람이 한 곳에 낸 의견, 고르지 않은 곳은 저장하지 않음) | `candidate` FK related_name `votes`, `user` FK `settings.AUTH_USER_MODEL` CASCADE related_name `+`, `agree` BooleanField '찬성'. `UniqueConstraint(candidate, user, name='unique_candidate_vote')` |

##### 2. 규칙과 응답 (`trips/votes.py`)

```python
MAX_CANDIDATES = 30  # API 24의 "꼭 갈 관광지"와 같다.
AGREE, TIE, DISAGREE = 'agree', 'tie', 'disagree'

def result_of(agree, disagree):
    """찬성이 많으면 넣고, 반대가 많으면 빼고, 같으면(아무도 고르지 않은 곳도) 만든 회원이 정한다."""
```

`board_data(board, user)` — 모든 GET·PUT의 응답:

- 후보는 지금 묵는 도시(`cities(stays_of(trip))`)의 관광지만. 의견을 모으는 동안 여행지나 구간을 바꿨으면 이제 가지 않는 도시의 후보는 보여 주지 않는다.
- 후보 줄 `{attraction, name, category, destination, destination_name, agree, disagree, result, my_vote(true/false/null)}`. 찬성이 많은 순, 같으면 반대가 적은 순.
- `{token, trip, title, start_date, end_date, cities: [도시 이름], owner: 만든 회원 별명, is_owner, members: [의견을 낸 동행인 별명(만든 회원 제외, 회원 번호 순)], candidates}`.

요청 검사:

- `CandidateSerializer.attractions`: 1 이상(최대 `2**63 - 1`) 정수 1~30개. 비면 `의견을 물어볼 관광지를 한 곳 이상 골라 주세요.`, 많으면 `관광지는 30곳까지 고를 수 있습니다.` 묵는 도시들의 관광지가 아니면 `이 여행지에 속한 관광지를 골라 주세요.` 겹치면 하나로.
- `VoteSerializer.votes`: `[{attraction, agree}]` 최대 30개. 같은 곳 두 번이면 `같은 관광지에 의견을 두 번 낼 수 없습니다.`, 후보가 아니면 `후보에 없는 관광지입니다. 화면을 새로 고쳐 주세요.`
- `ResultSerializer.ties`: 정수 목록(기본 `[]`, 최대 30).

API (`trips/urls.py`):

```python
path('trips/<int:pk>/votes/', votes.TripVoteView.as_view(), name='trip-votes'),
path('trips/<int:pk>/votes/results/', votes.VoteResultView.as_view(), name='vote-results'),
path('votes/<str:token>/', votes.VoteBoardView.as_view(), name='vote-board'),
```

- 만든 회원만(`OwnerVoteView`: `IsAuthenticated, IsTripOwner`, 남은 403). 의견 모으기가 없으면 404.
- **49 GET**: `board_data`.
- **50 PUT**(`transaction.atomic`, 여행 잠금): 여행지가 없으면 400 `{'destination': ['여행지를 먼저 골라 주세요.']}`. 없으면 만들고(201), 있으면 후보를 바꾼다(200). 빠진 후보만 지우고 남는 후보의 의견은 그대로 둔다. 링크(token)는 그대로다.
- **51 DELETE**: 지운다(204). 링크가 닫히고 의견도 지워진다. 다시 시작하면 새 링크.
- **52 POST** results(잠금):
  - 의견을 낸 동행인이 없으면 400 `{'detail': '아직 의견을 낸 동행인이 없습니다. 초대 링크를 다시 보내 주세요.'}`
  - `ties`에 동점이 아닌 곳이 있으면 409 `{'ties': ['그사이 의견이 바뀌었습니다. 결과를 다시 확인해 주세요.']}`
  - `chosen` = 찬성이 많은 곳 + 고른 동점. 가고 싶은 관광지 = (원래 것 − 후보였던 곳) ∪ chosen(후보가 아니었던 곳은 그대로). chosen은 지운 관광지 목록에서 꺼낸다(다시 넣는다). 가고 싶은 관광지가 바뀌면 숙소 추천 결과를 지운다(API 20과 같은 규칙).
  - 200 `{chosen, wanted_attractions: 정렬}`.
- **53 GET**, **54 PUT** `votes/{token}/`(`APIView`, 로그인만 필요): 잘못된 token은 404. PUT은 내 의견을 모두 지우고 보낸 것으로 바꾼다(넣지 않은 후보는 의견 없음).

##### 3. 화면

`votes.js`:

```js
export const RESULT_TEXT = { agree: '찬성이 많아 넣어요', disagree: '반대가 많아 빼요' }
export const myOpinions = (candidates) => Object.fromEntries(candidates.map((row) => [row.attraction, row.my_vote]))
export const toVotes = (candidates, opinions) => // 고르지 않은 곳은 보내지 않는다.
  candidates.map((row) => ({ attraction: row.attraction, agree: opinions[row.attraction] }))
    .filter((vote) => typeof vote.agree === 'boolean')
export const isUnanimous = (candidates) => // 의견이 갈리거나 동점인 곳이 하나도 없는지
  candidates.length > 0 && candidates.every((row) => row.result !== 'tie' && !(row.agree && row.disagree))
export const chosenBy = (candidates, ties) =>
  candidates.filter((row) => row.result === 'agree' || (row.result === 'tie' && ties.includes(row.attraction)))
```

`VoteForm.vue` (props `board`, emit `saved`) — 만든 회원과 동행인이 함께 쓴다:

- 후보마다 `fieldset.question`: legend에 관광지 상세 링크(새 탭)와 `{도시} · {분류}`, 칩 라디오 `찬성`(true) / `반대`(false) / `아직 모름`(null), `찬성 {n} · 반대 {m}`.
- 새 의견을 불러와도 아직 저장하지 않은 내 고름은 그대로 둔다.
- `내 의견 저장`(저장 중 `저장 중입니다…`) → API 54. 성공 `의견을 저장했습니다. 다시 고르고 저장하면 바뀝니다.`, 실패 `의견을 저장하지 못했습니다. 다시 시도해 주세요.`

`TripVotesView.vue` (만든 회원, `requiresAuth`):

- `← 일정 작성`, `<h1>동행인 의견 모으기</h1>`, `의견을 불러오는 중입니다.`, 실패 `의견을 불러오지 못했습니다.` + `다시 시도`. `{제목} · {시작} ~ {끝}`. 여행지가 없으면 `여행지를 먼저 골라 주세요.` + `여행지 선택`.
- 시작 전: `의견을 물어볼 관광지` 상자, `관광지를 고르면 초대 링크가 생깁니다. 링크를 받은 동행인이 로그인하고 관광지마다 찬성이나 반대를 고릅니다.`, `AttractionPicker`(처음에는 여행의 가고 싶은 관광지를 넣어 둔다), `의견 모으기 시작`. 성공 `의견 모으기를 시작했습니다. 아래 링크를 동행인에게 보내 주세요.`
- 시작 후:
  - `초대 링크`: `링크를 가진 회원에게는 여행 이름, 날짜, 도시, 후보, 참여한 사람의 별명만 보입니다. 숙소, 예산, 설문 답변은 보이지 않습니다.` 읽기 전용 입력칸(`window.location.origin` + `vote-board` 주소, 누르면 전체 선택) + `링크 복사`(`navigator.clipboard`, 없으면 입력칸을 골라 `document.execCommand('copy')`). 성공 `초대 링크를 복사했습니다.`, 실패 `링크를 복사하지 못했습니다. 주소를 직접 골라 복사해 주세요.`
  - `localhost`·`127.0.0.1`에서 열었으면 `localhost 주소는 이 컴퓨터에서만 열립니다. 다른 컴퓨터에서 열면 "잘못된 링크"가 나옵니다. 다른 컴퓨터로 보내려면 README의 "다른 컴퓨터에서 열기"를 봐 주세요.`
  - `의견을 낸 동행인 {n}명: {별명들}` 또는 `아직 의견을 낸 동행인이 없습니다. 링크를 보내 주세요.`
  - `내 의견`: `VoteForm`, 후보가 없으면 `지금 여행지에 맞는 후보가 없습니다. 아래에서 후보를 바꿔 주세요.`
  - `모인 의견`: 모두 같으면 `모두 의견이 같습니다. 바로 반영할 수 있어요.`, 아니면 `찬성이 더 많은 곳을 넣고, 반대가 더 많은 곳은 뺍니다. 동점이거나 의견이 없는 곳은 가고 싶은 곳만 체크해 주세요.` 후보마다 `찬성 {n} · 반대 {m}`, 동점이면 체크 `{동점|의견 없음} · 넣기`, 아니면 `RESULT_TEXT`. 줄 클래스는 결과(agree/tie/disagree).
  - `{n}곳 반영하기`(동행인이 없으면 막음) + `새 의견 불러오기`. 반영하면 `{n}곳을 가고 싶은 관광지에 넣었습니다.` + `일정 작성`(`?changed=1`) + `에서 고친 내용으로 다시 짜기를 누르면 이곳들을 넣어 다시 짭니다.` 409면 새로 불러오고 오류 글을 남긴다. 새로 불러오면 동점이 아니게 된 체크는 뺀다.
  - `<details>` `후보 바꾸기`: `남겨 둔 후보의 의견은 지워지지 않습니다.` + `AttractionPicker` + `후보 저장`. 성공 `후보를 바꿨습니다. 남은 후보의 의견은 그대로 있습니다.`
  - `의견 모으기 끝내기`: `window.confirm('의견 모으기를 끝낼까요? 모인 의견이 지워지고 초대 링크가 닫힙니다.')`, 성공 `의견 모으기를 끝냈습니다. 이미 반영한 관광지는 그대로 있습니다.`

`VoteView.vue` (`/votes/:token`, `requiresAuth`라 로그인하지 않았으면 로그인한 뒤 돌아온다):

- `<h1>함께 갈 곳 고르기</h1>`, `후보를 불러오는 중입니다.`, 404면 `의견 모으기가 끝났거나 잘못된 링크입니다. 초대한 사람에게 새 링크를 받아 주세요.`, 그 밖 `후보를 불러오지 못했습니다.` + `다시 시도`.
- `{제목} · {도시들을 ' · '로} · {시작} ~ {끝}`. 만든 회원이면 `내가 만든 여행입니다.` + `모인 의견 보기`, 아니면 `{별명}님이 함께 갈 곳을 묻고 있어요. 가고 싶으면 찬성, 아니면 반대를 골라 주세요.`
- `관광지 후보 {n}곳` + `VoteForm`(없으면 `아직 고른 후보가 없습니다.`), `의견을 내면 이 링크를 가진 사람에게 내 별명이 보입니다.`

일정 화면(F19)의 AI 상자에 `동행인 의견 모으기` 링크를 둔다.

##### 4. 테스트

`trips/test_votes.py`:

- `test_result_rule`: (2,1) agree, (1,2) disagree, (1,1)·(0,0) tie.
- `test_start_makes_one_link`: 시작 전 GET 404, PUT 201(token 20자 이상, 후보 3, `is_owner`), 다시 PUT은 200이고 같은 token.
- `test_candidates_are_checked`: `[]`, 다른 도시 관광지, 없는 번호, `0`, `'가'`, 31개는 400 `attractions`이고 만들어지지 않는다. 여행지가 없으면 `destination`.
- `test_only_owner_manages`: 49~52를 로그아웃이면 401, 남이면 403. 링크(API 53)도 로그인해야 본다(401).
- `test_link_shows_only_what_companions_need`: 동행인에게 `is_owner` false, `owner` 별명, `cities ['부산']`. 숙소·예산·설문 같은 비밀 값은 응답에 없다. 잘못된 token 404.
- `test_vote_counts_and_order`: 찬성 많은 순, `members`는 만든 회원을 뺀 `['남', '셋째']`.
- `test_vote_replaces_my_opinion`: 다시 내면 내 의견만 바뀐다.
- `test_vote_is_checked`: 후보 아님, 두 번, 이상한 값은 400이고 저장되지 않는다.
- `test_changing_candidates_keeps_opinions`: 남은 후보의 의견은 그대로.
- `test_results_need_a_companion`: 동행인이 없으면 400 `초대 링크`.
- `test_results_go_to_wanted_attractions`: 찬성 많은 곳과 고른 동점이 들어가고, 지운 관광지에서 꺼내며, 반대가 많은 곳은 빠지고 후보가 아니었던 곳은 남는다. 숙소 추천이 지워진다. AI 일정 후보의 맨 앞에 온다.
- `test_unpicked_ties_are_left_out`, `test_only_ties_can_be_picked`(409).
- `test_moving_trip_uses_every_city`: 숙소를 옮기면 모든 도시(`['부산', '경주']`)의 관광지. 묵지 않게 된 도시의 후보는 보여 주지 않는다.
- `test_end_closes_link`: DELETE 204 후 링크 404, 의견 삭제, 다시 시작하면 새 링크.

`frontend/src/views/trips/votes.test.js`: `고르지 않은 곳은 보내지 않는다`, `의견이 갈리거나 동점이면 모두 같은 것이 아니다`, `찬성이 많은 곳과 직접 고른 동점만 들어간다`.

##### 5. 끝났는지 확인

- 테스트 계정 둘로 확인한다. 하나로 후보 3곳을 골라 링크를 복사하고, 다른 계정으로 링크를 열어 찬성·반대를 저장한다. 만든 계정에서 `새 의견 불러오기` → `반영하기`를 누르면 `일정 작성`에서 `고친 내용으로 다시 짜기`로 그곳들이 들어간다.
- 링크 화면에 숙소·예산·설문 답변이 보이지 않는다.

---

### F27 게시글 작성·조회

| 항목 | 내용 |
|---|---|
| 요구사항 | F27 게시글 작성·조회 (우선순위 중간), 순서도 8-1 |
| 먼저 할 프롬프트 | 00(기초 작업, `PageNavigation`), F01·F02(회원, 별명), F14(여행), 00b(`BerryCat`) |
| API | 33 `GET`, 34 `POST /api/v1/posts/`, 35 `GET`, 36 `PATCH`, 37 `DELETE /api/v1/posts/{id}/` |
| 화면 | `/community`(community), `/community/new`(post-new), `/community/:id`(post-detail), `/community/:id/edit`(post-edit) |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

`community` 앱에 여행 이야기 게시판을 만든다. 분류는 `자유`, `후기`, `코스` 세 가지다. 목록과 상세는 로그인 없이 보고, 글쓰기·수정·삭제는 로그인한 작성자만 한다. 작성자는 별명만 보여 준다. 후기(F30)와 코스 글은 내 여행을 연결한다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 (`community/models.py`, migration은 이 앱 담당자만)

`Post` (verbose_name `게시글`):

| 필드 | 내용 |
|---|---|
| user | FK `settings.AUTH_USER_MODEL` '작성자' CASCADE related_name `posts` |
| trip | FK `'trips.Trip'` '여행' null/blank SET_NULL related_name `posts` (여행을 지워도 글은 남는다) |
| category | CharField '분류' 10, choices `자유`, `후기`, `코스` |
| title | CharField '제목' 100 |
| content | TextField '내용' |
| rating | PositiveSmallIntegerField '별점' null/blank, 1~5 (`MinValueValidator(1)`, `MaxValueValidator(5)`, F30) |
| created_at | DateTimeField '작성일' auto_now_add |

`__str__`은 제목. 댓글(`Comment`)은 F28, 좋아요(`PostLike`)는 F29.

##### 2. 직렬화 (`community/serializers.py`)

- `PostListSerializer`: `id, category, title, nickname(user.nickname, 읽기), rating, created_at, like_count, comment_count`(둘 다 읽기, 기본 0).
- `PostDetailSerializer(PostListSerializer)`: + `content, trip, comments(F28), is_author, liked(F29)`.
  - `trip`: `PrimaryKeyRelatedField(queryset=Trip.objects.none(), required=False, allow_null=True, error_messages={'does_not_exist': '본인의 여행을 선택해 주세요.'})`. `get_fields()`에서 로그인했으면 queryset을 `Trip.objects.filter(user=user)`로 바꾼다(남의 여행 번호는 "없음").
  - `is_author`: 요청 회원이 작성자인지.
  - `validate`: 후기 규칙은 F30. 후기가 아닌데 별점이 있으면 `{'rating': '별점은 후기에만 입력할 수 있습니다.'}`. 코스 글은 `trip`이나 `category`를 바꿀 때만 공개한 코스인지 본다 → 아니면 `{'trip': '공개한 코스를 골라 주세요.'}`(제목·내용만 고칠 때는 보지 않는다. 그사이 비공개로 바꿨을 수 있다).

##### 3. API (`community/urls.py`, `app_name = 'community'`, `config/urls.py`에서 `api/v1/`에 include)

```python
path('posts/', views.PostListCreateView.as_view(), name='post-list'),
path('posts/<int:pk>/', views.PostDetailView.as_view(), name='post-detail'),
```

- `AuthorOrReadOnly.message = '작성자만 수정하거나 삭제할 수 있습니다.'`(읽기는 모두, 고치기는 작성자만).
- `posts_with_counts()`: `select_related('user')`, `like_count=Count('likes', distinct=True)`, `comment_count=Count('comments', distinct=True)`.
- **33·34** `PostListCreateView`(`IsAuthenticatedOrReadOnly`, 페이지 20개): GET은 `PostListSerializer`, 최근 순(`-created_at, -pk`). `?category=`로 거르고, `?q=`(앞뒤 공백 제거)는 제목이나 내용에 들어 있으면(`icontains`). POST는 `PostDetailSerializer`, 작성자는 로그인 회원 → 201.
- **35·36·37** `PostDetailView`(`IsAuthenticatedOrReadOnly, AuthorOrReadOnly`, `http_method_names = ['get', 'patch', 'delete', 'head', 'options']`): 댓글을 작성 순으로 `Prefetch`. 로그아웃 401, 남은 403, 없는 글 404, 삭제 204(댓글도 지워진다).

##### 4. 프론트 공통 (`views/community/`)

`travel.js`:

```js
const dateFormat = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Seoul' })
export function koreanDate(value = new Date()) { return dateFormat.format(new Date(value)) }  // 'YYYY-MM-DD', 한국 자정 기준
export function selectableTrips(trips, category, today = koreanDate()) // F30
export function schedulesByDay(schedules) // {날짜: [일정]} 서버 순서 그대로, F31
```

`shared.js` (`import './board.css'`):

- `categories = ['자유', '후기', '코스']`, `koreanDate`를 다시 내보낸다.
- `allPages(url)`: `page=1`부터 `next`가 없을 때까지 모두 모은다.
- `useResource(source, fetchData)` → `{data, loading, error}`: `source`가 바뀌면 다시 읽는다. 늦게 온 앞 결과는 버린다. 404면 `찾을 수 없거나 공개가 중단되었습니다.`, 그 밖 `accountError(e, '불러오지 못했습니다. 잠시 후 다시 시도해 주세요.')`.
- `useList(url, keys)` → `{data, loading, error, params, change}`: 주소 query에서 `keys`와 `page`만 꺼내 요청한다. `change(values)`는 쪽을 지우고 값을 합쳐 빈 값을 뺀 query로 `router.push`.
- `useAction()` → `{pending, message, run}`: 한 번에 하나만. 실패하면 `요청을 처리하지 못했습니다. 다시 시도해 주세요.`(서버 글을 먼저).

`CommunityTop.vue` (props `tab`, 기본 `전체`; 글 목록과 여행 코스 목록이 함께 쓴다):

- `header.journal`: `<small>TRAVEL JOURNAL</small>`, `<h1>커뮤니티</h1>`, 말풍선 SVG(96×64, 하트 픽셀) + `BerryCat curious`, `＋ 글쓰기`(/community/new).
- `nav.tabs aria-label="커뮤니티 분류"`: `전체`, `자유`, `후기`, `여행 코스`(courses). 분류를 바꿀 때 검색어(`q`)는 그대로 둔다. 지금 분류에 `aria-current="page"`. 오른쪽에 `<slot />`(검색이나 도시 고르기).

`ListResults.vue` (props `data, loading, error, page`; emit `page`): `불러오는 중입니다.` / 오류 / 결과가 없으면 `<slot name="empty">` / 있으면 `총 {count}개`(쪽을 바꾸면 여기로 초점) + `<slot />` + `PageNavigation`.

`router/routes/community.js`: `/community`, `/community/new`(requiresAuth), `/community/:id/edit`(requiresAuth), `/community/courses`, `/community/courses/:id`, `/community/:id`. `courses`가 `:id`보다 앞에 와야 한다.

##### 5. 화면

`PostListView.vue` (`useList('/posts/', ['category', 'q'])`):

- `CommunityTop :tab="params.category || '전체'"` 안에 검색 폼: `input type="search"`(aria-label·placeholder `제목 또는 내용`) + `검색`.
- 없으면: 조건이 있으면 `조건에 맞는 글이 없어요.` + `전체 보기`, 없으면 `아직 게시글이 없어요.` + `첫 여행 이야기 쓰기`.
- 글마다 링크 `a.entry.post-link`: 분류 태그(`data-category`), 제목, 후기면 `★ {별점}`, `{별명 || '여행자'} · {koreanDate(작성일)}`, 하트 SVG `좋아요 {n}`, 말풍선 SVG `댓글 {m}`.

`PostDetailView.vue`:

- `← 커뮤니티`, `불러오는 중입니다.`, 오류.
- `article.sheet`: 분류 태그, 작성자면 `글 수정`(/community/{id}/edit)과 `글 삭제`(`window.confirm('게시글과 댓글을 모두 삭제할까요?')` → `/community`로 `replace`). 제목, `{별명 || '여행자'} · {작성일}`, 후기면 ` ★ {n} / 5`, 내용(`prose`, 줄바꿈 유지), 좋아요(F29), 코스 글이고 여행이 있으면 `여행 코스 보기 →`(course-detail).
- 댓글(F28). 오류는 `message`(role alert).

`PostNewView.vue` (새 글과 수정 함께, `:id`가 있으면 수정):

- `← 돌아가기`, `<h1>{글 수정 | 글쓰기}</h1>`.
- 수정할 때 작성자가 아니면 `window.alert('작성자만 수정할 수 있습니다.')` 후 상세로 `replace`.
- 새 글 기본값 `{category: '자유', title: '', content: '', trip: null, rating: null}`.
- `분류` select(수정 중이면 막음, 바꾸면 여행과 별점을 비운다).
- 새 글이고 자유가 아니면 여행 select: 후기는 `다녀온 여행`(필수, 첫 줄 `여행 선택`), 코스는 `공개 코스 (선택)`(첫 줄 `연결하지 않음`). 보기는 `allPages('/trips/')` → `selectableTrips`, `{제목} · {시작일}`. 읽는 중 `여행을 불러오는 중입니다.` 도움말: 후기 `여행이 끝난 다음 날부터 후기를 쓸 수 있어요.`, 코스 `내 여행에서 공개한 코스만 연결할 수 있어요.` + `내 여행`.
- 후기면 `별점` select(`별점 선택`, `★★★★★ (5점)` … `★ (1점)`).
- `제목 <small>{n} / 100</small>`(maxlength 100, placeholder `제목을 입력해 주세요`), `내용` textarea(rows 8, placeholder `여행 이야기를 들려주세요.`).
- 제목이나 내용이 비면 `제목과 내용을 입력해 주세요.` 보낼 때 앞뒤 공백을 지운다. 수정은 `{title, content}`(후기면 `rating`도)만 PATCH, 새 글은 `{…, category, trip}` POST. 성공하면 상세로 `replace`.
- 단추 `등록`/`수정 완료`, `취소`.

##### 6. 테스트

`community/tests.py`:

- `test_public_search_and_category`: 로그인 없이 분류와 검색어로 찾는다. 없는 검색어는 0개.
- `test_pagination_newest_first`: 21개면 둘째 쪽에 가장 오래된 글 하나.
- `test_public_detail_counts_and_comments`: `like_count`, `comment_count`, 댓글 별명 순서, `is_author` false, 없는 글 404.
- `test_anonymous_cannot_write`: 로그아웃 POST·PATCH·DELETE 401.
- `test_only_author_can_change_or_delete`: 남은 403. 작성자는 200(작성자는 바뀌지 않는다), 204.
- `test_create_uses_logged_in_user`: 201, `is_author` true, 별명, 좋아요 0, 댓글 `[]`.
- `test_invalid_input`: 공백 제목 `'  '`, 빈 내용, 없는 분류 `기타`, 자유 글의 별점 `5`는 400.
- `test_course_post_links_only_a_public_course`: 비공개 여행은 400 `['공개한 코스를 골라 주세요.']`, 공개 코스는 201. 나중에 비공개로 돌려도 제목은 고칠 수 있지만 `trip`을 다시 보내면 400.

`frontend/src/views/community/travel.test.js`: `한국 시간 자정부터 다음 날이 된다`, `같은 날짜의 일정은 서버에서 받은 시간 순서대로 묶는다`(나머지 둘은 F30).

##### 7. 끝났는지 확인

- 로그아웃 상태로 `/community`에서 글 목록과 검색, 분류가 된다. `＋ 글쓰기`를 누르면 로그인 화면으로 갔다가 돌아온다.
- 내 글에만 `글 수정`, `글 삭제`가 보인다.

---

### F28 댓글

| 항목 | 내용 |
|---|---|
| 요구사항 | F28 댓글 (우선순위 중간), 순서도 8-1 |
| 먼저 할 프롬프트 | F27(게시글) |
| API | 40 `POST /api/v1/posts/{id}/comments/`, 41 `PATCH`, 42 `DELETE /api/v1/comments/{id}/` |
| 화면 | `/community/:id`의 댓글 칸 |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

게시글에 댓글을 단다. 댓글은 상세에서 누구나 보고, 쓰기·고치기·지우기는 로그인한 회원이 한다. 댓글은 그 댓글 작성자만 고치거나 지운다(글 작성자도 남의 댓글은 못 고친다). 작성자는 별명만 보여 준다. 공개 코스의 댓글(F41)과 같은 모양으로 만든다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 (`community/models.py`)

`Comment` (verbose_name `댓글`): `post` FK Post '게시글' CASCADE related_name `comments`, `user` FK '작성자' CASCADE related_name `comments`, `content` TextField '내용', `created_at` '작성일' auto_now_add. `__str__`은 내용 앞 40자.

##### 2. API

- `CommentSerializer`: `id, nickname(user.nickname, 읽기), content, created_at, is_author`. 빈 내용은 400.
- 게시글 상세(API 35)의 `comments`는 `Prefetch('comments', Comment.objects.select_related('user').order_by('created_at', 'pk'))`. 목록의 `comment_count`는 F27의 `posts_with_counts()`.
- URL: `posts/<int:pk>/comments/`(name `comment-create`), `comments/<int:pk>/`(name `comment-detail`).
- **40** `CommentCreateView`(CreateAPIView, 로그인 필요): 없는 글 404, `save(post=post, user=request.user)` → 201.
- **41·42** `CommentDetailView`(`UpdateAPIView`, `DestroyAPIView`, `IsAuthenticated, AuthorOrReadOnly`, `http_method_names = ['patch', 'delete', 'options']`): 남의 댓글 403(`작성자만 수정하거나 삭제할 수 있습니다.`), 없으면 404, 삭제 204.

##### 3. 화면 (`PostDetailView.vue`의 `section.sheet.replies`)

- `<h2>댓글 {n}</h2>`.
- 로그인했으면 `textarea`(aria-label `새 댓글`, rows 2, placeholder `댓글을 남겨 보세요.`, 필수) + `댓글 등록`(비었거나 보내는 중이면 막음). 앞뒤 공백을 지워 보내고, 성공하면 목록 끝에 붙이고 칸을 비운다.
- 로그인하지 않았으면 `로그인 후 댓글과 좋아요를 남길 수 있어요.`(로그인 링크, `?redirect=` 지금 주소).
- 댓글마다 `div.comment`: `{별명 || '여행자'}`, `koreanDate(작성일)`, 내용(`prose`). `is_author`면 `수정`·`삭제`.
  - 수정: 그 자리 `textarea`(aria-label `댓글 수정`, 필수) + `저장`(비면 막음) + `취소`. 받은 값을 덮어쓴다.
  - 삭제: `window.confirm('댓글을 삭제할까요?')` 후 목록에서 뺀다.
- 모든 요청은 F27의 `useAction` 하나로 한 번에 하나씩, 실패 글은 글 아래 role alert.

##### 4. 테스트 (`community/tests.py`)

- `test_login_required`: 로그아웃이면 좋아요 POST·DELETE, 댓글 POST·PATCH·DELETE가 401.
- `test_comment_create_edit_and_delete`: 201, `nickname '독자'`, `is_author` true. 수정 200, 상세의 `comment_count` 2와 마지막 댓글 `수정한 댓글`. 삭제 204 뒤에는 원래 댓글만 남는다.
- `test_post_author_cannot_change_another_members_comment`: 글 작성자에게 남의 댓글은 `is_author` false, PATCH·DELETE 403, 내용 그대로.
- `test_blank_content`: 빈 댓글 쓰기·고치기 400.
- `test_missing_post_or_comment`: 없는 글의 좋아요·댓글, 없는 댓글 수정·삭제는 404.

##### 5. 끝났는지 확인

- 테스트 계정 둘로 같은 글에 댓글을 달면 내 댓글에만 `수정`·`삭제`가 보인다. 로그아웃하면 댓글은 보이고 입력칸 대신 로그인 안내가 보인다.

---

### F29 좋아요

| 항목 | 내용 |
|---|---|
| 요구사항 | F29 좋아요 (우선순위 낮음), 순서도 8-1 |
| 먼저 할 프롬프트 | F27(게시글) |
| API | 38 `POST`, 39 `DELETE /api/v1/posts/{id}/likes/` |
| 화면 | `/community/:id`의 `♡ 좋아요`, 목록의 `좋아요 {n}` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

게시글에 좋아요를 누른다. 한 회원은 한 글에 한 번만 센다(여러 번 눌러도 1). 다시 누르면 취소한다. 목록과 상세에 좋아요 수를, 상세에는 내가 눌렀는지를 보여 준다. 로그인하지 않았으면 로그인 화면으로 보낸다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 (`community/models.py`)

`PostLike` (verbose_name `좋아요`): `user` FK `settings.AUTH_USER_MODEL` CASCADE related_name `post_likes`, `post` FK Post CASCADE related_name `likes`. `UniqueConstraint(fields=['user', 'post'], name='unique_user_post_like')`.

##### 2. API (`community/views.py`의 `PostLikeView`, URL `posts/<int:pk>/likes/` name `post-like`, 로그인 필요)

- **38 POST**: 없는 글 404. `get_or_create(post, user)`. 처음이면 201, 이미 눌렀으면 200. 응답 `{'liked': True, 'like_count': n}`.
- **39 DELETE**: 내 좋아요를 지우고 204(본문 없음). 누르지 않았어도 204.
- 상세(API 35)의 `liked` = 로그인했고 `obj.likes.filter(user=user).exists()`. 목록·상세의 `like_count`는 F27의 `posts_with_counts()`.

##### 3. 화면

- `PostDetailView.vue`: `button.heart`(`aria-pressed=liked`, 보내는 중이면 막음) `{liked ? '♥' : '♡'} 좋아요 {like_count}`.
  - 로그인하지 않았으면 login(`?redirect=` 지금 주소)으로.
  - 눌렀으면 DELETE 후 `liked = false`, `like_count = max(0, n - 1)`. 아니면 POST 응답 `{liked, like_count}`를 덮어쓴다.
- `PostListView.vue`: 하트 SVG + `좋아요 {n}`.

##### 4. 테스트 (`community/tests.py`)

- `test_repeated_likes_and_cancellations`: 두 번 POST하면 201, 200이고 둘 다 `{'liked': True, 'like_count': 2}`(다른 회원 하나가 이미 눌렀다). 상세 `liked` true. 두 번 DELETE는 둘 다 204, 본문 `b''`. 상세 `liked` false, `like_count` 1, 남은 좋아요는 다른 회원 것.
- `test_login_required`, `test_missing_post_or_comment`(F28): 로그아웃 401, 없는 글 404.

##### 5. 끝났는지 확인

- 글 상세에서 `♡ 좋아요 0`을 누르면 `♥ 좋아요 1`, 다시 누르면 `♡ 좋아요 0`이 된다. 목록에도 같은 수가 보인다.

---

### F30 여행 후기

| 항목 | 내용 |
|---|---|
| 요구사항 | F30 여행 후기 (우선순위 낮음), 순서도 8-1 |
| 먼저 할 프롬프트 | F27(게시글, `Post.rating`, `Post.trip`), F14(여행) |
| API | 34·36(분류 `후기`로 쓰기·고치기) |
| 화면 | `/community/new`에서 분류 `후기`, 상세와 목록의 별점 |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

다녀온 내 여행에 별점(1~5)과 후기를 남긴다. 후기는 내 여행이어야 하고, 여행이 끝난 **다음 날부터** 쓸 수 있다(오늘은 한국 시간 기준). 후기를 공개해도 여행의 설문 답변, 숙소, 일정 같은 개인 정보는 보이지 않는다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 서버 (`community/serializers.py`의 `PostDetailSerializer.validate`)

분류가 `후기`이면(고칠 때는 보내지 않은 값을 원래 값으로 채워 본다):

- 여행이 없거나 내 여행이 아니면 `{'trip': '본인의 여행을 선택해 주세요.'}`. 남의 여행 번호는 F27의 `get_fields()` 때문에 `does_not_exist`가 되어 같은 글이 나온다.
- `trip.end_date >= timezone.localdate()`(아직 끝나지 않았거나 오늘 끝남)이면 `{'trip': '여행이 끝난 다음 날부터 후기를 쓸 수 있습니다.'}`
- 별점이 없으면 `{'rating': '별점을 선택해 주세요.'}`. 1~5 밖이면 모델 검사로 400.

분류가 후기가 아니면 별점은 `{'rating': '별점은 후기에만 입력할 수 있습니다.'}`(F27).

게시글 응답에는 `trip`(번호)만 들어가고, 여행의 다른 값은 넣지 않는다.

##### 2. 화면

`travel.js`의 `selectableTrips(trips, category, today = koreanDate())`:

- `후기`: `trip.end_date < today`(공개 여부와 관계없이 어제까지 끝난 여행).
- `코스`: `trip.is_public`인 여행.
- 그 밖(자유): `[]`.

`PostNewView.vue`(F27):

- 분류 `후기`를 고르면 `다녀온 여행` select(필수, 첫 줄 `여행 선택`), 도움말 `여행이 끝난 다음 날부터 후기를 쓸 수 있어요.` + `내 여행`.
- `별점` select(필수): `별점 선택`, `★★★★★ (5점)`, `★★★★ (4점)`, `★★★ (3점)`, `★★ (2점)`, `★ (1점)`.
- 수정할 때는 분류와 여행을 바꿀 수 없고, 제목·내용·별점만 보낸다.

`PostDetailView.vue`: 후기면 ` ★ {n} / 5`. `PostListView.vue`: 후기면 제목 옆 `★ {n}`.

##### 3. 테스트

`community/tests.py`:

- `test_review_requires_own_finished_trip_and_rating`: 남의 여행 400. 내 여행이어도 `trip: None`, `rating: None`, `0`, `6`은 400. 여행 끝날을 오늘로 바꾼 뒤 후기로 고치려 하면 400.
- `test_review_does_not_expose_private_trip_data`: 후기를 쓰고(201) 별점을 5로 고칠 수 있다(200). 로그아웃한 목록·상세에 `preferences`, `lodging`, 일정 제목(`비공개 일정`), `설문 답변`, `username`이 없다.

`frontend/src/views/community/travel.test.js`:

- `후기는 공개 여부에 관계없이 어제까지 끝난 여행만 선택한다`
- `코스 글은 공개한 여행만 선택하고 자유 글은 여행을 연결하지 않는다`

##### 4. 끝났는지 확인

- 오늘 끝나는 여행은 `다녀온 여행` 목록에 없고, 어제 끝난 여행은 있다.
- 후기를 쓰면 목록에 `★ 4`처럼 보이고, 상세에 `★ 4 / 5`가 보인다.

---

### F31 코스 공개 설정

| 항목 | 내용 |
|---|---|
| 요구사항 | F31 코스 공개 설정 (우선순위 중간), 순서도 8-2 |
| 먼저 할 프롬프트 | F14(여행 API), F20(일정), F22(`TripNameEditor`), F27(커뮤니티 공통 `shared.js`, `CommunityTop`, `ListResults`) |
| API | 20(`is_public` 바꾸기), 18(내 여행 목록의 `is_public`, `schedule_count`), 30 `GET /api/v1/courses/`, 31 `GET /api/v1/courses/{id}/` |
| 화면 | `/trips`(내 여행, `TripListView.vue`), `/community/courses`(courses), `/community/courses/:id`(course-detail) |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

일정을 작성한 여행을 "코스"로 공개하면, 다른 이용자가 로그인 없이 코스 목록과 상세에서 일정 제목·날짜·시간·장소를 본다. 숙소, 설문 답변, 예산, 비용은 공개하지 않는다. 일정이 없는 여행은 공개할 수 없고, 일정을 모두 지우면 비공개로 돌아간다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 서버

- `Trip.is_public`(BooleanField '코스 공개', 기본 False), `Trip.copied_from`(F32)은 F14에서 만든 모델에 있다.
- `TripSerializer._check_public(attrs)`: `is_public`을 켜는데 고치는 여행에 일정이 없으면(새로 만들 때도) `{'is_public': ['일정을 작성한 여행만 공개할 수 있습니다.']}`.
- `unpublish_if_empty(trip)`(F20): API 29로 마지막 일정을 지우거나, API 24·25가 일정을 하나도 남기지 않으면 `is_public=False`.
- 목록 API 18의 줄에 `is_public`과 `schedule_count`(`annotate(Count('schedules'))`)를 넣는다(주석: 일정이 있어야 코스로 공개할 수 있으므로 목록에서 알려 준다).
- `trips/courses.py`:
  - `public_courses()`: `Trip.objects.filter(Exists(ScheduleItem.objects.filter(trip_id=OuterRef('pk'))), is_public=True)`.
  - `courses_with_counts()`: `like_count=Count('course_likes', distinct=True)`, `comment_count=Count('course_comments', distinct=True)`(F41).
  - `CourseStaySerializer`: `destination, name(destination.name), nights`(숙소는 공개하지 않는다).
  - `CourseSerializer`: `id, title, nickname(user.nickname), destination, destination_name(없으면 None), stays, start_date, end_date, like_count, comment_count`.
  - `PublicScheduleSerializer`: `title, date, start_time, end_time('%H:%M'), attraction, attraction_name(없으면 None)`. 비용과 고정은 넣지 않는다.
  - `CourseDetailSerializer`: 목록 필드 + `schedules`, `comments`(F41), `liked`(F41), `posts`(F27, `CourseIntroSerializer`: `id, title, nickname, created_at`).
- URL(`trips/urls.py`): `courses/`(name `course-list`), `courses/<int:pk>/`(name `course-detail`).
- **30** `CourseListView`(`AllowAny`, 페이지 20개): `?destination=` 정수(1 이상, 아니면 400). 그 도시가 여행지이거나 숙소를 옮기며 그 도시에 묵은(`TripStay`) 코스. 정렬 `-like_count, -id`(추천 많은 순, 같으면 최근).
- **31** `CourseDetailView`(`AllowAny`): 공개 코스만(아니면 404). `prefetch_related('schedules__attraction', 'stays__destination', 댓글, 코스 분류 글을 최근 순으로 'intro_posts')`.

##### 2. 내 여행 화면 (`views/trips/TripListView.vue`, `/trips`, `requiresAuth`)

- `header.travel-log`: `<small>MY TRAVEL LOG</small>`, `<h1>내 여행</h1>`, `＋ 새 여행 만들기`(가방 픽셀 SVG). 누르면 `<Teleport to="body">`로 `AdventureJourney fade`(F14 몰입형 설문, 닫으면 사라짐). 아래 `BerryWalk transparent class="landscape"`(00b).
- API 18 `?page=n`. `여행을 불러오는 중입니다.`, 실패 `내 여행을 불러오지 못했습니다.` + `다시 시도`. 없으면 `첫 여행을 계획해 볼까요?`, `새 여행을 만들거나 마음에 드는 코스를 가져와 보세요.`, `여행 코스 둘러보기 →`.
- 여행마다 `li.box`:
  - `{시작} ~ {끝}`, `일정 {n}개`.
  - 제목 링크(trip-schedule) + 연필 단추(aria-label `{제목} 이름 바꾸기`, title `이름 바꾸기`). 누르면 그 자리에 `TripNameEditor`(F22). 한 번에 한 여행만 고친다. 끝나면 `rename-button-{id}`로 초점. 바꾸면 `여행 이름을 "{이름}"(으)로 바꿨습니다.`
  - 도시: 묵는 도시가 여럿이면 `cities.join(' · ')`, 아니면 `destination_name || '여행지 미선택'`.
  - `일정 보기 →`(여행지가 있을 때) 또는 `여행지 추천 보기 →`.
  - 휴지통 단추(aria-label `{제목} 삭제`, 삭제 중 `삭제 중…`): `window.confirm('"{제목}" 여행을 삭제할까요?\n저장된 일정 {n}개가 함께 삭제되며 복구할 수 없습니다.'` + 공개 중이면 `'\n공개 코스 목록에서도 사라집니다.'`). 성공하면 그 쪽을 다시 읽고(빈 쪽이면 앞 쪽) `"{제목}" 여행을 삭제했습니다.`, 실패 `여행을 삭제하지 못했습니다. 다시 시도해 주세요.`
  - `div.course-public`: 체크 `코스 공개`. 일정이 없고 비공개면 막는다. 도움말: 일정이 없으면 `일정을 작성하면 공개할 수 있습니다.`, 공개 중이면 `공개 중입니다. 다른 이용자가 볼 수 있습니다.`, 아니면 `나만 볼 수 있습니다.`
  - 켤 때만 `window.confirm('"{제목}" 일정을 코스로 공개할까요?\n일정 제목, 날짜, 시간, 장소가 다른 이용자에게 보입니다. 숙소와 설문 답변은 보이지 않습니다.')`. 취소하면 체크를 되돌린다. API 20 `{is_public}`. 성공 `공개했습니다. 다른 이용자가 코스 목록에서 보고 복제할 수 있습니다.` / `비공개로 바꿨습니다. 코스 목록에서 사라집니다.`, 실패하면 되돌리고 `공개 설정을 바꾸지 못했습니다.`
  - 지우는 중, 공개 저장 중, 이름 저장 중에는 다른 단추를 막는다.
- `PageNavigation`(00, 쪽 번호).

##### 3. 코스 목록 (`views/courses/CourseListView.vue`, `/community/courses`, 로그인 불필요)

- 예전 주소 `/courses`, `/courses/:id`는 `router/routes/courses.js`에서 새 주소로 넘긴다(query, hash 유지).
- `CommunityTop tab="여행 코스"`(F27)에 select `여행지`(aria-label): `모든 여행지` + `allPages('/destinations/')`의 도시. 바꾸면 `?destination=`(쪽은 1로).
- `마음에 드는 코스를 내 일정으로 가져와 보세요. 추천을 많이 받은 코스부터 보여 줘요.` + `내 여행에서 코스 공개하기 →`(/trips).
- `ListResults`(F27). 없으면 `아직 공개된 코스가 없어요.`(도시를 골랐으면 `모든 여행지 보기`).
- 카드(링크): 태그 `placeText(course)`(F38, 여러 도시면 이어서), `{n}박 {n+1}일` 또는 `당일치기`, 제목, `{시작} ~ {끝}`, `👍 추천 {n} · 댓글 {m}`, 아래 `{별명 || '여행자'}`와 `코스 보기 →`.

##### 4. 코스 상세 (`views/courses/CourseDetailView.vue`)

- `← 여행 코스`. `useResource`(F27)로 API 31. 404면 `찾을 수 없거나 공개가 중단되었습니다.`
- `<h1>{제목}</h1>`, `{별명 || '여행자'} · {구간이 있으면 stayText(stays), 아니면 destination_name || '여행 코스'} · {시작} ~ {끝}`.
- 추천·댓글 줄(F41).
- `div.itinerary`:
  - 일정이 있으면 `div.route-book`: `일정을 선택하면 베리가 그곳으로 이동해요.` 날짜마다(`schedulesByDay`, F27의 `travel.js`) `<h2>{날짜} · {도시}</h2>`. 도시는 구간이 2개 이상일 때만, 옮기는 날은 `{아침 도시} → {밤 도시} (숙소 이동)`(`withDates`, `dayStays`, F38).
  - 일정마다 `div.waypoint`: 단추 `{시작} – {끝}` + 제목(`aria-pressed`), 관광지가 있으면 `{관광지 이름} 보기 ↗`(`/places/{id}`).
  - 베리(`BerryCat :walking`)가 고른 일정의 `offsetTop`으로 `translateY` 이동한다. 처음에는 첫 일정을 고른다. `ResizeObserver`로 위치를 맞춘다. `prefers-reduced-motion: reduce`면 걷지 않는다. 이동이 끝나면(`transitionend`) 걷기를 멈춘다.
  - 없으면 `아직 등록된 일정이 없어요.`
  - 옆 `aside`: 복제(F32).
- 소개 글이 있으면 `이 코스를 소개한 글`: 글 링크(post-detail), `{별명 || '여행자'} · {koreanDate(작성일)}`.
- 댓글(F41).

##### 5. 테스트

- `trips/tests.py`의 `CoursePublicTests`
  - `test_publish_needs_a_schedule`: 일정 없이 켜면 400 `['일정을 작성한 여행만 공개할 수 있습니다.']`, 일정을 넣으면 200 공개, 끌 수 있다.
  - `test_a_new_trip_cannot_start_public`: 만들 때 `is_public: true`는 400이고 만들어지지 않는다. false는 201.
  - `test_removing_the_last_schedule_unpublishes`: 하나 지우면 공개 그대로, 마지막을 지우면 비공개.
  - `test_an_empty_ai_schedule_unpublishes`: AI가 일정을 하나도 남기지 않으면 비공개.
  - `test_list_shows_public_state_and_schedule_count`: 목록은 최근 순, `schedule_count`, `is_public`.
- `trips/test_courses.py`
  - `test_public_list_and_filter`: 공개이고 일정이 있는 코스만, 별명 `여행자`. 도시 걸러 보기, `destination=abc`는 400.
  - `test_only_public_fields_and_ordered_schedules`: 목록·상세에 숙소, 설문 답변, 예산, 비용 같은 개인 값이 없다. 일정은 `['산책', '해변']` 순, 관광지 없는 일정의 `attraction_name`은 None, `start_time '10:00'`.
  - `test_unpublished_after_view_or_missing`: 보던 중 비공개로 바뀌거나 없는 코스는 상세·복제 모두 404.

##### 6. 끝났는지 확인

- 일정이 있는 여행에서 `코스 공개`를 켜면 확인 창이 뜨고, 로그아웃한 창에서 `/community/courses`에 그 코스가 보인다. 상세에 숙소·예산·설문 답변이 없다.
- 일정을 모두 지우면 코스 목록에서 사라진다.

---

### F32 코스 복제·개인화

| 항목 | 내용 |
|---|---|
| 요구사항 | F32 코스 복제·개인화 (우선순위 중간), 순서도 8-2 |
| 먼저 할 프롬프트 | F31(공개 코스 목록·상세), F14(`check_start`, `startDate.js`), F38(숙소 구간) |
| API | 32 `POST /api/v1/courses/{id}/copies/` |
| 화면 | `/community/courses/:id`의 `내 여행으로 가져오기` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

마음에 드는 공개 코스를 새 시작일에 맞춰 내 여행으로 복제한다. 일정은 날짜만 옮기고 시각과 장소는 그대로 가져온다. 원본 회원의 개인 조건(설문 답변, 인원, 예산, 교통, 숙소, 가고 싶은 관광지, 비용, 고정)은 가져오지 않고 새 여행의 기본값을 쓴다. 복제한 여행은 비공개이고 원본은 바뀌지 않는다. 복제 뒤에는 내 일정 화면으로 가서 조건을 고치고(F14) AI로 다시 짤 수 있다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. API 32 (`trips/courses.py`의 `CourseCopyView`, URL `courses/<int:pk>/copies/` name `course-copy`)

- 로그인 필요(기본 권한, 로그아웃이면 401).
- `transaction.atomic`. 목록을 본 뒤 원본이 비공개로 바뀌었을 수 있으므로 복제할 때 `public_courses().select_for_update()`에서 다시 찾는다(없으면 404).
- 요청 `CourseCopySerializer`: `start_date`(DateField). `check_start(start)`(F14의 `trips/dates.py`, 오늘은 `timezone.localdate()`): 지난 날짜면 `{'start_date': ['출발일이 이미 지났습니다. 오늘({오늘})이나 그 뒤의 날짜를 다시 골라 주세요.']}`. 오늘 출발은 된다.
- 기간 `duration = 원본 끝 − 원본 시작`. `start > date.max - duration`이면 `{'start_date': '여행 종료일이 날짜 범위를 벗어납니다.'}`.
- 새 여행: `user=요청 회원, copied_from=원본, title=원본 제목, destination=원본 여행지, purpose=Trip.ANY, people=1, start_date=start, end_date=start + duration, is_public=False`. 나머지(예산 None, 교통 `상관없음`, `preferences {}`, 숙소 None, 중요도 0)는 모델 기본값.
- 일정 `bulk_create`: 일정마다 `attraction, title, date=start + (원래 날짜 − 원본 시작), start_time, end_time`. 비용 0, 고정 False(기본값).
- 숙소 구간 `bulk_create`: `order, destination, nights`만. 숙소는 비워 둔다.
- 201 `{'id': 새 여행, 'copied_from': 원본, 'is_public': False}`.
- 중간에 실패하면 모두 되돌린다(만든 여행이 남지 않는다).

`TripSerializer`의 `copied_from`은 읽기 전용(F14).

##### 2. 화면 (`CourseDetailView.vue`의 `aside`)

- `<h2>내 여행으로 가져오기</h2>`, `새 시작일에 맞춰 일정이 이동해요. 복제한 여행은 비공개로 저장되고 원본은 그대로 유지돼요.`
- 로그인했으면 폼: `여행 시작일` date(기본·최소 오늘 `koreanDate()`, 한국 시각), 지난 날이면 F14의 `startProblem(start, '', today)` 글(role alert). 단추 `내 여행으로 가져오기`(보내는 중 `복제 중…`, 지난 날이면 막음). 성공하면 `router.push({ name: 'trip-schedule', params: { id } })`. 실패하면 `useAction`(F27)의 오류 글.
- 로그인하지 않았으면 `로그인하고 가져오기`(login, `?redirect=` 지금 주소).

##### 3. 테스트 (`trips/test_courses.py`, 오늘을 2026-12-01로 고정)

- `test_login_required_for_copy`: 로그아웃 401.
- `test_unpublished_after_view_or_missing`: 비공개로 바뀌었거나 없는 코스는 404이고 여행이 만들어지지 않는다.
- `test_private_copy_shifts_dates_and_resets_personal_choices`: 201 `{'id', 'copied_from', 'is_public': False}`. 복제본은 원본을 가리키고, 비공개, 같은 여행지, 2028-02-28~2028-03-01(윤년 포함). `(purpose, people, budget) == (Trip.ANY, 1, None)`, `(preferences, lodging, need_water) == ({}, None, 0)`, `transport == Trip.ANY`, 가고 싶은 관광지 없음. 일정 날짜가 옮겨지고 관광지는 그대로, 고정 False, 비용 0. 원본 일정 2개와 고정은 그대로.
- `test_invalid_dates_leave_no_copy`: `{}`, 없는 날 `2027-02-29`, 끝이 범위를 넘는 `9999-12-31`은 400이고 여행이 없다.
- `test_past_start_date_is_refused`: `2026-11-30`은 400 `출발일이 이미 지났습니다. 오늘(2026-12-01)…`, `2026-12-01`은 201.
- `test_schedule_failure_rolls_back_trip`: 일정 저장 중 오류가 나면 여행도 남지 않는다.

##### 4. 끝났는지 확인

- 다른 테스트 계정으로 공개 코스 상세에 들어가 시작일을 고르고 `내 여행으로 가져오기`를 누르면 내 일정 화면으로 가고, 날짜가 새 시작일부터 옮겨진 일정이 보인다. `내 여행` 목록에서 복제본은 비공개다.
- 원본 코스의 일정과 공개 상태는 그대로다.

---

### F41 코스 추천·댓글

| 항목 | 내용 |
|---|---|
| 요구사항 | F41 코스 추천·댓글 (우선순위 낮음) |
| 먼저 할 프롬프트 | F31(공개 코스 목록·상세), F27(`useAction`, `koreanDate`) |
| API | 56 `POST`, 57 `DELETE /api/v1/courses/{id}/likes/`, 58 `POST /api/v1/courses/{id}/comments/`, 59 `PATCH`, 60 `DELETE /api/v1/course-comments/{id}/` |
| 화면 | `/community/courses/:id`의 `👍 추천`과 댓글 |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

공개 코스에 추천(👍)과 댓글을 남긴다. 한 회원은 한 코스에 한 번만 추천하고, 다시 누르면 취소한다. 코스 목록은 추천이 많은 순으로 보여 준다. 댓글은 작성자만 고치거나 지운다(코스 주인도 남의 댓글은 못 고친다). 코스가 비공개로 바뀌면 추천과 댓글은 지우지 않고 숨겼다가, 다시 공개하면 그대로 보인다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 모델 (`trips/models.py`)

| 모델 | 필드 |
|---|---|
| `CourseLike` (공개 코스 추천, API 56·57) | `user` FK '회원' related_name `course_likes`, `trip` FK '코스' related_name `course_likes`, `created_at` '추천한 때' auto_now_add. verbose_name `코스 추천`, `UniqueConstraint(user, trip, name='unique_course_like')`. `__str__` `'{코스} 추천'` |
| `CourseComment` (공개 코스 댓글, API 58~60) | `trip` FK '코스' related_name `course_comments`, `user` FK '작성자' related_name `course_comments`, `content` TextField '내용', `created_at` '작성일' auto_now_add. ordering `['created_at', 'id']`, verbose_name `코스 댓글`. `__str__`은 내용 앞 40자 |

##### 2. API (`trips/courses.py`)

URL: `courses/<int:pk>/likes/`(name `course-like`), `courses/<int:pk>/comments/`(name `course-comment-create`), `course-comments/<int:pk>/`(name `course-comment-detail`). 모두 로그인 필요.

- `CourseLikeView`(APIView):
  - **56 POST**: 공개 코스가 아니면 404. `get_or_create`. 처음이면 201, 이미 눌렀으면 200. `{'liked': True, 'like_count': n}`.
  - **57 DELETE**: 내 추천을 지우고 200 `{'liked': False, 'like_count': n}`.
- `CourseCommentSerializer`: `id, nickname(user.nickname, 읽기), content, created_at, is_author(요청 회원이 작성자인지)`. 빈 내용은 400.
- **58** `CourseCommentCreateView`(CreateAPIView): 공개 코스에만(`get_object_or_404(public_courses(), pk)`), `save(trip=course, user=request.user)` → 201.
- `CommentAuthorOnly.message = '작성자만 수정하거나 삭제할 수 있습니다.'`
- **59 PATCH, 60 DELETE** `CourseCommentDetailView`(`UpdateAPIView`, `DestroyAPIView`, `http_method_names = ['patch', 'delete', 'options']`, `IsAuthenticated, CommentAuthorOnly`): 찾는 범위는 공개 코스의 댓글만(비공개로 바뀐 코스의 댓글은 404). 남의 댓글 403. 삭제 204.
- 목록·상세의 `like_count`, `comment_count`는 F31의 `courses_with_counts()`. 상세의 `comments`는 `Prefetch('course_comments', select_related('user'))`, `liked`는 로그인했고 내가 추천했는지(로그아웃이면 false).

##### 3. 화면 (`CourseDetailView.vue`)

- 제목 아래 `div.row.feedback`:
  - `👍 추천 {like_count}` 단추(`aria-pressed=liked`, title `다시 누르면 추천을 취소해요` / `이 코스를 추천해요`). 로그인하지 않았으면 login(`?redirect=` 지금 주소)으로. 눌렀으면 DELETE, 아니면 POST, 받은 `{liked, like_count}`를 코스에 덮어쓴다.
  - `댓글 {comment_count}`(`#course-comments`로 가는 링크).
- 추천·댓글은 복제(F32)와 따로 기다린다(`useAction` 두 개). 오류는 `feedbackError`(role alert).
- `section#course-comments.replies`: `<h2>댓글 {n}</h2>`.
  - 로그인했으면 `textarea`(aria-label `새 댓글`, rows 2, placeholder `이 코스에 대한 생각을 남겨 보세요.`) + `댓글 등록`(비면 막음). 성공하면 목록 끝에 붙이고 `comment_count + 1`.
  - 아니면 `로그인 후 추천과 댓글을 남길 수 있어요.`(로그인 링크).
  - 없으면 `아직 댓글이 없어요.`
  - 댓글마다 `{별명 || '여행자'}`, `koreanDate(작성일)`, 내용(`prose`). 작성자면 `수정`·`삭제`. 수정은 그 자리 `textarea`(aria-label `댓글 수정`) + `저장`(비면 막음) + `취소`. 삭제는 `window.confirm('댓글을 삭제할까요?')` 후 목록에서 빼고 `comment_count - 1`.
- 코스 목록(F31) 카드의 `👍 추천 {n} · 댓글 {m}`, 정렬 `-like_count, -id`.

##### 4. 테스트 (`trips/test_course_feedback.py`)

- `test_like_counts_once_and_second_press_cancels`: 처음 201 `{'liked': True, 'like_count': 1}`, 다시 눌러도 200이고 1. 취소하면 200 `{'liked': False, 'like_count': 1}`(다른 회원 추천만 남는다).
- `test_most_liked_courses_come_first`: 추천이 같으면 최근 코스가 먼저. 추천 2개인 먼저 만든 코스가 1개인 나중 코스보다 앞. 도시로 걸러도 같다.
- `test_detail_shows_counts_my_like_and_comments`: `(like_count, comment_count, liked) == (1, 2, True)`, 댓글 순서와 별명, `preferences`는 없다. 다른 회원에게는 `liked` false.
- `test_detail_links_posts_that_introduce_the_course`: "코스" 분류 글만 최근 순(`[('나중에 쓴 소개', '이웃'), ('먼저 쓴 소개', '독자')]`), 칸은 `{'id', 'title', 'nickname', 'created_at'}`뿐.
- `test_login_needed_and_private_course_hidden`: 로그아웃 추천·댓글 401, 비공개 코스는 404이고 아무것도 저장되지 않는다.
- `test_only_author_edits_or_deletes_comment`: 201, `nickname '독자'`, `is_author` true. 빈 댓글 400. 코스 주인도 남의 댓글 PATCH·DELETE는 403. 작성자는 200 `고친 댓글`, 204.
- `test_unpublished_course_keeps_feedback_hidden`: 비공개가 되면 댓글 수정과 추천 취소가 404. 다시 공개하면 `(1, 1)` 그대로.

##### 5. 끝났는지 확인

- 공개 코스 상세에서 `👍 추천`을 누르면 숫자가 1 오르고, 다시 누르면 내려간다. 코스 목록에서 추천이 많은 코스가 위로 온다.
- 댓글을 쓰면 `수정`·`삭제`가 내 댓글에만 보인다.

---

### 00c 홈 화면

| 항목 | 내용 |
|---|---|
| 요구사항 | 따로 번호 없음. 모든 기능으로 들어가는 첫 화면 |
| 먼저 할 프롬프트 | 00(기초 작업), 00b(베리), F09(여행지 목록의 `order=popular`), F31(공개 코스 목록) |
| API | 10 `GET /api/v1/destinations/?order=popular`, 30 `GET /api/v1/courses/` |
| 화면 | `/` (`HomeView.vue`), `components/home/HomeHero.vue`, `TravelScene.vue` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

품자의 홈 화면을 만든다. 맨 위는 픽셀 풍경 위에 문구와 베리가 있는 히어로이고, 그 아래에 인기 여행지 3곳과 새로 올라온 공개 코스 3개를 보여 준다. 맨 아래에서 다시 여행을 시작할 수 있다. 로그인하지 않아도 볼 수 있다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 라우트

- `router/index.js`의 `path: '/'`, `name: 'home'`, 로그인 필요 없음. `App.vue`는 홈일 때 `<main class="page">`에 `wide` 클래스를 더한다(00).

##### 2. 히어로 (`HomeHero.vue`)

- `<header ref="hero" class="hero">` 안에 `TravelScene`(배경), 글, 베리 단추.
- 제목 `일상을 벗어나,<br />나만의 모험을 시작해<span>.</span>`, 설명 `베리와 함께 취향에 맞는 여행지를 발견하고,<br />세상에 하나뿐인 여행을 만들어 보세요.`
- 단추 `새로운 모험 시작하기　→`(가운데 전각 공백): `emit('start-adventure', hero 요소)`. 링크 `내 여행 이어하기`(`/trips`).
- 베리 단추(`class="guide"`, aria-label `베리와 놀고 다음 여행 팁 보기`):
  - 말풍선(aria-live polite): 처음에는 `베리의 팁  +`, 누를 때마다 다음 팁(돌아가며): `안녕, 난 베리야! 여행 날짜와 취향을 알려 줘.`, `가고 싶은 도시가 있다면 여행을 시작할 때 직접 골라 봐.`, `어디로 갈지 고민된다면 아래 공개 코스를 둘러봐!`
  - 반응 4가지 `hearts`(하트 ♥ 3개가 떠오름), `wave`(오른발 흔들기), `curious`(`BerryCat curious`), `nap`(`BerryCat sleepy` + `z Z`). 처음 누르면 hearts, 그다음은 아직 안 나온 것 중 바로 앞과 다른 것을 무작위로 고르고, 넷을 다 쓰면 다시 채운다. 반응은 1.8초(nap은 3초) 뒤 사라진다. 반응이 바뀔 때 `:key`로 베리를 새로 그린다.
  - ESC를 누르면 말풍선을 처음으로 되돌린다. 떠날 때 타이머를 지운다.
- 애니메이션은 `prefers-reduced-motion: no-preference`일 때만: 글이 `enter 0.65s`로 들어오고, wave는 `hello 0.4s` 4번. reduce면 하트와 z는 움직이지 않고(첫 하트만 보임), 마우스를 올려도 베리가 움직이지 않는다.

##### 3. 배경 (`TravelScene.vue`)

- `viewBox="0 0 400 180"`, `preserveAspectRatio="none"`, `shape-rendering="crispEdges"`, `aria-hidden="true"`인 SVG 하나.
- 하늘 그라데이션(`#9fd9ed` → 65% `#fff6d5`), 왼쪽 글자 뒤를 밝히는 흰 그라데이션(`#fcfbef`), 해(`#fff0a9`, cx 337 cy 42 r 18), `<defs>`의 구름·전나무 모양을 `<use>`로 여러 번 쓴다. 산, 바다와 배(`g.boat`), 언덕, 오른쪽에 점점 커지는 전나무 4그루(x 340, 355, 377, 397), 왼쪽 앞 전나무.
- 움직임(줄이기 설정이 없을 때만): 구름 `drift 26s`, 배 `drift 18s`(반대 방향). `drift`는 `translateX(15px)`까지 왕복.

##### 4. 홈 화면 (`HomeView.vue`)

- `<HomeHero @start-adventure="startAdventure" />`. `startAdventure(source = document.querySelector('.home .hero'))`가 `<AdventureJourney :source @close>`를 연다(F14). 닫으면 `source`도 비운다.
- 목록 읽기 함수 `useHighlights(url, params)`: `rows`, `loading`, `failed`, `load`를 돌려주고 `onMounted(load)`. 결과는 앞의 3개만 쓴다.
  - 인기 여행지 `('/destinations/', { order: 'popular' })`: 결과가 비면(관심 등록이 없으면) `popular = false`로 두고 `order` 없이 다시 읽는다.
  - 공개 코스 `('/courses/')`.
- 인기 여행지 칸:
  - 제목 `인기 여행지`(popular가 false면 `여행지 둘러보기`), 링크 `관광지 찾기 →`(`/places`).
  - 읽는 중 `인기 여행지를 불러오는 중입니다.`, 실패 `여행지를 불러오지 못했어요.` + `다시 시도`, 없으면 `아직 등록된 여행지가 없어요.`
  - popular일 때 안내 `도시별 관광지 관심 등록 수를 합산한 순서예요.`
  - 카드(링크 `{ name: 'places', query: { destination: city.id } }`): 뒤에 픽셀 엽서 SVG(해의 x가 카드마다 `105 - index * 24`, 바탕색 1번 `#a8d6df`, 2번 `#edb995`(좌우 뒤집기), 3번 `#b9c6e0`), 그 위에 `city.image_url`(있으면, `loading="lazy"`, 읽기 실패하면 숨김), popular일 때 순위 `01`~`03`, 도시 이름, `country_code`.
  - 격자는 `repeat(auto-fit, minmax(min(100%, 255px), 1fr))`.
- 공개 코스 칸:
  - 제목 `새로 올라온 공개 코스`, 링크 `전체 보기 →`(`{ name: 'courses' }`).
  - 읽는 중 `코스를 불러오는 중입니다.`, 실패 `코스를 불러오지 못했어요.` + `다시 시도`, 없으면 `아직 공개한 코스가 없어요.` + `내 여행 보기`(`/trips`).
  - 카드(링크 `{ name: 'course-detail', params: { id } }`): `{placeText(course)} · {nickname 또는 '여행자'}`, 제목, `{start_date} ~ {end_date}`. `placeText`는 F38의 `views/trips/stays.js`에 있다(머무는 도시가 있으면 `' · '`로 잇고, 없으면 `destination_name`).
- 꼬리 `<footer>`: `<h2>당신의 다음 모험은 어디인가요?</h2>`, 단추 `여행 시작하기 →`(`startAdventure()`).

##### 5. 테스트

- 화면 전용 테스트는 없다. 인기 순서는 F09의 `places/tests.py` `test_popular_destinations_count_all_likes_and_skip_empty_cities`가 확인한다.
- `npm run build`가 통과해야 한다.

##### 6. 끝났는지 확인

- 관심 등록이 하나도 없는 DB에서는 `여행지 둘러보기` 제목으로 여행지 3곳이 보이고 순위 숫자가 없다. 관광지 하나에 관심을 누르면 `인기 여행지`와 `01`이 보인다.
- 베리를 네 번 누르면 네 반응이 한 번씩 나오고, 팁이 돌아간다.
- `새로운 모험 시작하기　→`와 맨 아래 `여행 시작하기 →`가 모두 몰입형 설문을 연다.

---

### F42 여행 준비물

| 항목 | 내용 |
|---|---|
| 요구사항 | F42 여행 준비물 (우선순위 낮음) |
| 먼저 할 프롬프트 | F22(일정 화면의 바로가기), 00b(베리 `BerryCat`), F43(`useWardrobe` 업적 새로 고침) |
| 서버 | 없음(브라우저 `localStorage`에만 저장) |
| 만드는 곳 | `frontend/src/views/trips/packing.js`, `PackingQuest.vue` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

일정 화면의 `여행 준비물` 단추를 누르면 "베리의 여행 가방" 창이 열린다. 여행 조건(나라, 박 수, 교통, 목적)에 맞는 준비물을 추천하고, 회원이 체크하거나, 빼거나, 직접 더한다. 체크한 비율로 별(0~3개)과 진행 막대를 보여 주고, 체크하면 물건이 가방으로 날아 들어가는 픽셀 애니메이션을 보여 준다. 기록은 회원과 여행마다 브라우저에만 저장하고 서버나 AI에 보내지 않는다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 규칙 (`packing.js`)

`packingGroups(trip)` → `{필수품, '옷과 생활용품', '여행 맞춤'}`:

- 필수품: `신분증`, `결제 수단`, `휴대폰 충전기`, `보조배터리`. 해외(`country_code`가 있고 `KR`이 아님)면 `여권`, `해외 데이터 준비`, `멀티 어댑터`를 더한다.
- 옷과 생활용품: `편한 신발`, `접이식 우산`. 1박 이상(`nightsOf(trip) > 0`, F38)이면 `갈아입을 옷`, `세면도구`, `잠옷`.
- 여행 맞춤: 렌터카면 `운전면허증`, `렌터카 예약 내역`. 대중교통이면 `교통카드 또는 승차권`. 목적이 자연·활동이면 `물병`, `모자`. 쇼핑이면 `접이식 장바구니`. 문화면 `관람 예약 내역`.

`packingKey(user, trip)` = `'pumja:packing:v1:' + user + ':' + trip`.

`readPacking(raw)`: 비었으면 `{checked: [], hidden: [], custom: []}`. 세 칸이 모두 글자 배열이 아니면 `Error('준비물 기록을 읽지 못했어요.')`.

`packingProgress(items, checked)` → `{count, percent: floor(count × 100 / 개수)(목록이 비면 0), stars: 100%면 3, 60% 이상 2, 25% 이상 1, 아니면 0}`. 빈 목록은 완료가 아니다.

##### 2. 화면 (`PackingQuest.vue`, props `trip`)

- 일정 화면(F22)의 `nav.shortcuts`에 `<PackingQuest :key="trip.id" :trip="trip" />`. 단추 `여행 준비물 {percent}%`(기록을 읽었을 때만 %), `aria-haspopup="dialog"`.
- 화면이 열리면 미리 읽어 단추에 진행률을 보인다. API 4(`/accounts/me/`)로 회원 번호를 받아 키를 만든다. 실패하면 `기록을 불러올 수 없어 이번 화면에서만 체크할 수 있어요.`
- 바뀔 때마다(`watch deep, flush: 'post'`) `localStorage`에 저장한다. 저장에 실패하면 `브라우저에 저장하지 못했어요. 창을 나가면 변경 사항이 사라질 수 있어요.` 100% 완료 여부가 바뀌면 `wardrobe.refresh()`(F43 업적 "준비 끝").
- 목록: 추천 세 묶음 + `직접 추가`(추천에 없는 직접 추가 물건). 뺀(hidden) 것은 숨기고, 빈 묶음은 보이지 않는다.
- 창 `<dialog aria-labelledby="packing-title">`: 열면 `wardrobe.dialog`에 넣고(업적 알림이 창 안에 뜬다), 닫거나 화면을 떠나면 날아가는 그림을 지우고 뺀다.
  - 머리 `<small>PACKING QUEST</small>`, `<h2>베리의 여행 가방</h2>`, `닫기`(aria-label `준비물 닫기`, autofocus).
  - 읽는 중 `가방을 열고 있어요.`
  - `div.quest`(3별이면 `ready`, role status): 가방 픽셀 SVG(32×32, `shape-rendering="crispEdges"`, 채울수록 `--full: 0.85 + percent × 0.002`로 커짐), `{count} / {개수}개`, 별 3개(`aria-label="별 {n}개"`, 딴 별은 `earned`), `{percent}%`, 막대, 별 수에 맞는 말: `가볍게 하나부터 챙겨 봐요.` / `첫 별 획득! 좋은 출발이에요.` / `별이 두 개! 조금만 더 챙겨요.` / `준비 완료! 베리와 떠나요.` 3별이면 `BerryCat curious` + `출발 준비 완료` 도장.
  - 안내 `이 브라우저에만 자동 저장돼요. 여권 번호 등 개인 정보는 적지 마세요.`(경고가 있으면 경고를 role alert로)
  - 직접 추가 폼: 입력칸(maxlength 50, aria-label `새 준비물`, placeholder `직접 추가하기 · 예) 필름 카메라`) + `＋ 추가`(비면 막음). 이미 목록에 있으면 `이미 목록에 있는 준비물이에요.` 뺀 추천 물건 이름을 쓰면 다시 보이게만 한다.
  - 묶음마다 `<h3>{이름} <small>{체크 수} / {개수}</small></h3>`, 물건마다 체크와 `×`(aria-label `{물건} 목록에서 빼기`). 추천 물건은 `hidden`에, 직접 추가 물건은 목록에서 지운다. 체크도 지운다.
  - 뺀 추천이 있으면 `뺀 추천 준비물 복원`.
- 날아가는 그림(`toss`): `prefers-reduced-motion: reduce`면 하지 않는다. 체크한 칸에서 가방까지의 거리를 `--x`, `--y`, `--arc`(x/2 + 46px)로 넘긴다. 이름으로 모양을 고른다: 옷·잠옷은 셔츠, 여권·신분증·승차권·면허·예약은 카드, 물병·세면은 병, 그 밖은 상자(16×16 픽셀 SVG). 최근 6개까지만 두고 애니메이션이 끝나면 지운다. CSS는 `prefers-reduced-motion: no-preference` 안에 `toss 0.58s`, 가방 `catch 0.24s 0.38s`, `pop`, `shine` 키프레임.

##### 3. 테스트 (`frontend/src/views/trips/packing.test.js`)

- `국내 당일 여행과 해외 숙박 여행의 준비물이 다르다`
- `빈 목록은 완료가 아니며 제외한 물건은 별 계산에서 빠진다`
- `회원과 여행별로 기록이 분리되고 직접 추가한 준비물도 복원된다`

##### 4. 끝났는지 확인

- 해외 숙박 여행에서 `여행 준비물`을 누르면 `여권`, `멀티 어댑터`, `갈아입을 옷`이 보인다. 국내 당일 여행에는 없다.
- 체크하면 물건이 가방으로 날아가고 별이 늘어난다. 모두 체크하면 `출발 준비 완료`와 업적 알림(F43)이 뜬다.
- 새로 고쳐도 체크가 남아 있고, 다른 회원으로 로그인하면 따로 시작한다.

---

### F43 여행 업적·캐릭터 꾸미기

| 항목 | 내용 |
|---|---|
| 요구사항 | F43 여행 업적·캐릭터 꾸미기 (우선순위 낮음) |
| 먼저 할 프롬프트 | 00b(베리 `BerryCat`, `BerryGear`), F04(프로필 화면), F12(관심 관광지), F27·F30(게시글·후기), F31(코스 공개), F42(준비물) |
| API | 55 `GET /api/v1/accounts/me/achievements/` |
| 만드는 곳 | `views/accounts/badges.js`, `rewards.js`, `TravelBadges.vue`, `BerryCloset.vue`, `stores/wardrobe.js`, `components/RewardNotice.vue`(`App.vue`에 한 번) |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

회원이 서비스를 쓰며 남긴 기록으로 여행 업적 8개를 계산하고, 업적을 이루면 베리의 옷장 아이템이 열린다. 프로필에서 업적과 "다음 도전"을 보고, 베리를 꾸며 입히면 모든 화면의 베리가 같은 옷을 입는다. 업적을 새로 이루면 화면 구석에 알림이 뜨고 `바로 착용`할 수 있다. 업적은 서버에 저장하지 않고 지금 남아 있는 기록으로 그때그때 계산한다. 착용 정보와 준비물 기록은 이 브라우저에만 저장한다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. API 55 (`accounts/views.py`의 `AchievementView`, URL `me/achievements/` name `achievements`, 로그인 필요)

```python
posts = user.posts.aggregate(posts=Count('id'), reviews=Count('id', filter=Q(category='후기')))
# 브라우저의 준비물 기록과 대조할 최소한의 여행 조건만 내려준다.
trips = user.trips.values('id', 'start_date', 'end_date', 'transport', 'purpose', 'is_public',
                          country_code=F('destination__country_code')).annotate(schedule_count=Count('schedules'))
return Response({**posts, 'user_id': user.id, 'likes': user.attraction_likes.count(), 'trips': list(trips)})
```

설문 답변(`preferences`)과 숙소는 넣지 않는다.

##### 2. 업적 (`badges.js`)

`badgesFor({ trips, likes, posts, reviews }, userId, read = (key) => localStorage.getItem(key))` → `[{id, title, goal, value, target, to, earned}]`. `earned = value !== null && value >= target`.

| id | title | goal | value | target | to |
|---|---|---|---|---|---|
| flag | 첫 발걸음 | 여행 만들기 | 여행 수 | 1 | /trips/new |
| heart | 취향 수집가 | 관심 관광지 5곳 저장 | likes | 5 | /places |
| map | 일정 설계자 | 한 여행에 일정 5개 | 여행별 `schedule_count`의 최댓값 | 5 | /trips |
| bag | 준비 끝 | 한 여행의 짐 100% 챙기기 | 준비물 최고 % | 100 | /trips |
| pen | 여행 작가 | 게시글 쓰기 | posts | 1 | /community/new |
| star | 추억 기록가 | 여행 후기 쓰기 | reviews | 1 | /community/new |
| sign | 길잡이 | 여행 코스 공개하기 | 공개한 여행 수 | 1 | /trips |
| case | 계획의 달인 | 여행 5개 만들기 | 여행 수 | 5 | /trips |

준비물 최고 %(`bestPacking`): 여행마다 F42의 `packingKey(userId, trip.id)`로 읽어, 추천(`packingGroups(trip)`) + 직접 추가에서 뺀 것을 제외한 목록의 `packingProgress` %. 100이면 바로 멈춘다. 읽다가 오류가 나면(망가진 기록) `null`(화면에 `기록 확인 필요`).

##### 3. 옷장 아이템 (`rewards.js`)

`rewards`(37종) = `[id, slot, name, unlock = id]`. `unlock`이 `null`이면 기본 제공, `'all'`이면 아이템을 여는 업적 모두, 그 밖은 그 업적 id.

- 업적 대표 아이템(unlock = 자기 id): `map` 머리 탐험가 모자, `heart` 머리 하트 머리핀, `pen` 얼굴 동그란 안경, `sign` 얼굴 선글라스, `flag` 목 빨간 스카프, `star` 목 카메라, `bag` 가방 등산 백팩, `case` 가방 캐리어. `crown` 머리 황금 왕관(`'all'`).
- 업적으로 함께 열리는 아이템: `sunhat` 밀짚모자(flag), `flower` 꽃 머리장식(heart), `beret` 베레모(pen), `goggles` 스키 고글(map), `monocle` 외눈안경(pen), `star-glasses` 별 선글라스(star), `compass` 나침반(map), `blue-scarf` 눈꽃 목도리(bag), `shell-necklace` 조개 목걸이(heart), `raincoat` 노란 우비(flag), `denim` 데님 재킷(sign), `knit` 겨울 니트(bag), `vest` 탐험 조끼(map), `duffel` 보스턴백(case), `picnic` 피크닉 바구니(heart), `satchel` 크로스백(star).
- 기본 제공(null): `beanie` 겨울 털모자, `blush` 복숭아 볼터치, `bow` 리본 타이, `sailor` 세일러복, `tote` 캔버스 토트백, 크리스마스 `santa-hat` 산타 모자, `reindeer-antlers` 루돌프 뿔, `santa-beard` 산타 수염, `red-nose` 루돌프 빨간 코, `christmas-bell` 크리스마스 방울, `santa-coat` 산타 코트, `gift-sack` 선물 보따리.
- `rewardSlots = ['머리', '얼굴', '목', '옷', '가방']`. 그림은 00b의 `BerryGear.vue`가 아이템 id마다 픽셀 도형으로 그린다.

함수:

- `available(badges, id)`: 없는 id는 false, null은 true, `'all'`은 대표 아이템 업적이 모두 달성, 그 밖은 그 업적 달성.
- `rewardCondition(badges, id)`: `기본 제공`, `업적 {n}개 모두 달성`(n = 대표 아이템 수), 그 업적의 `goal`, 모르면 `업적 달성`.
- `validOutfit(badges, outfit)`: 슬롯마다 맞는 슬롯의 아이템이고 쓸 수 있을 때만 남긴다.
- `updateQueue(queue, previous, current)`: 첫 조회(`previous`가 빔)는 비교 기준으로만 쓰고 알리지 않는다. 쓸 수 없게 된 알림은 뺀다. 대표 아이템(과 왕관)이 새로 열렸고 아직 줄에 없으면 `{...아이템, title: 업적 이름(왕관은 '베리의 단짝'), extraCount: 같은 업적으로 함께 열린 아이템 수}`를 더한다.
- `affectsBadges({ method, url })`: post·put·delete·patch 중에서 `/trips/`, `/trips/{id}/`, `…/schedules/(…)`, `…/ai-schedules/`, `…/reschedules/`, `…/stays/`, `/posts/(…)`, `/courses/{id}/copies/`, `/attractions/{id}/likes/`일 때만 true.

##### 4. 옷장 store (`stores/wardrobe.js`, Pinia `useWardrobe`)

- 상태: `badges`, `outfit`, `loading`, `failed`, `queue`(알림 줄), `dialog`(`shallowRef`, 지금 열린 `<dialog>`, 알림을 그 안에 띄운다).
- `load()`: 로그인하지 않았거나 읽는 중이면 하지 않는다. API 55 → `badgesFor(data, data.user_id)` → `updateQueue` → 착용 키 `'pumja:outfit:v1:' + user_id`에서 읽어(`JSON.parse`가 실패하면 지금 옷) `validOutfit`. 로그인이 바뀐 뒤 늦게 온 답은 버린다(`session`).
- `refresh()`: 읽는 중이면 끝난 뒤 한 번 더 읽는다.
- `save(selected)`: 키가 없거나 저장에 실패하면 false. `validOutfit`만 저장하고 `outfit`을 바꾼다.
- `auth.refreshToken`이 바뀌면(로그인·로그아웃, `flush: 'sync'`) 모두 비우고 로그인했으면 다시 읽는다.

##### 5. 화면

`TravelBadges.vue`(F04 프로필 맨 위, `onMounted(wardrobe.load)`):

- `<h2>여행 업적</h2>` + `{달성} / {8} 달성`. 읽는 중 `여행 기록을 확인하고 있어요.`, 실패 `업적을 불러오지 못했어요.` + `다시 시도`.
- 달성 막대(칸 8개 중 달성한 만큼 `filled`), `BerryCloset`, 업적 도장 목록: 16×16 픽셀 SVG(업적마다 색과 모양), 이름, 목표, `✓ 달성` / `기록 확인 필요` / 준비물은 `{n}%` / `{value} / {target}`. 도장을 누르면 `to`로 간다.
- `다음 도전`: 달성하지 않았고 값이 있는 것 중 `value / target`이 가장 큰 것의 `{goal} →`. 모두 이루면 `★ 베리의 단짝! 모든 여행 업적을 달성했어요.`
- `현재 남아 있는 기록으로 계산해요. 준비물은 이 브라우저에서 저장한 기록만 반영돼요.`

`BerryCloset.vue`:

- 왼쪽 미리보기 `BerryCat :preview="selected" curious` + `BERRY`(잠긴 것을 골랐으면 `미리보기 · {n}종 잠김`).
- `<h3>베리 꾸미기</h3>`, `아이템 {열린 수} / {37}종 보유`. 슬롯 단추 5개(`aria-pressed`).
- 그 슬롯의 보기(열린 것 먼저): `기본`(`장식 해제`) + 아이템마다 작은 베리(`still`), 이름, `기본 제공` / `착용 가능` / `잠김 · {조건}`. 잠긴 것도 골라 미리 볼 수 있다.
- 안내(role status): 잠긴 것을 골랐으면 `{이름} 해금 조건 · {조건}`, 아니면 저장 글이나 `잠긴 아이템도 미리 볼 수 있어요. 착용 정보는 이 브라우저에 저장돼요.`
- `전체 해제`, 잠긴 것이 있으면 `잠긴 아이템 해제`, `착용하기`(잠긴 것이 있으면 막음). 저장되면 `착용 완료! 다른 화면의 베리에게도 적용했어요.`, 실패 `저장할 수 없어요. 브라우저 저장 설정을 확인해 주세요.`

`RewardNotice.vue`(`App.vue`에 한 번):

- axios 응답 인터셉터: `affectsBadges(response.config)`면 `wardrobe.refresh()`. 떠날 때 뗀다. 준비물(F42)은 100% 완료가 바뀔 때 직접 `refresh()`.
- `<Teleport :to="wardrobe.dialog || 'body'">`의 `div.notices`(role status, aria-live polite): 줄의 첫 알림을 `aside.reward`로. 베리는 지금 옷 + 새 아이템을 입혀 보여 준다. `★ {업적} 달성`, `{아이템} 획득!`(착용 후에는 글), 함께 열린 것이 있으면 `옷장에 아이템 {n}종도 함께 열렸어요.`, `바로 착용`(성공 `베리가 착용했어요!`, 실패 `저장하지 못했어요. 다시 시도해 주세요.`), `×`(aria-label `업적 알림 닫기`).
- 9초 뒤(착용했으면 1.8초 뒤) 저절로 닫힌다. 마우스를 올리거나 초점이 있으면 멈춘다. `prefers-reduced-motion: no-preference`일 때만 `arrive 0.32s` 등장 애니메이션.

##### 6. 테스트

- `accounts/test_achievements.py`: `test_requires_login`(401), `test_only_my_records`(내 기록만: `posts 2`, `reviews 1`, `likes 0`, 여행 1개와 `schedule_count 1`, `preferences`·`lodging` 없음. 다른 회원은 `trips []`).
- `frontend/src/views/accounts/badges.test.js`: `빈 프로필은 모두 잠기고 일정은 여행별로 센다`, `준비물은 본인 여행의 직접 추가 및 제외 항목을 반영한다`, `공개 코스와 후기, 여행 다섯 개, 일정 다섯 개 달성`.
- `rewards.test.js`: `모든 업적을 달성해야 왕관을 쓸 수 있다`, `달성한 보상만 맞는 위치에 착용한다`, `처음부터 다섯 꾸미기 위치의 기본 제공 아이템을 착용할 수 있다`, `산타와 루돌프 아이템은 업적 없이 함께 착용할 수 있다`, `하나의 업적을 달성하면 연결된 새 아이템도 맞는 위치에 착용할 수 있다`, `처음 조회하면 알리지 않고 새 보상만 순서대로 표시한다`, `여행과 글 및 관심 등록 변경만 업적을 다시 확인한다`.

##### 7. 끝났는지 확인

- 새 테스트 계정으로 여행을 하나 만들면 `★ 첫 발걸음 달성`, `빨간 스카프 획득!` 알림이 뜨고 `옷장에 아이템 2종도 함께 열렸어요.`가 보인다. `바로 착용`을 누르면 홈과 일정 화면의 베리도 스카프를 한다.
- 프로필의 `베리 꾸미기`에서 잠긴 아이템을 고르면 미리 볼 수 있지만 `착용하기`는 막힌다.

---

### F33 관리자

| 항목 | 내용 |
|---|---|
| 요구사항 | F33 관리자 (우선순위 낮음) |
| 먼저 할 프롬프트 | F01(회원), F06·F07·F35(여행지·관광지·숙소), F27·F28(게시글·댓글), F41(코스 댓글) |
| 주소 | `/admin/` (Django 관리자) |
| 만드는 곳 | `accounts/admin.py`, `places/admin.py`, `community/admin.py`, `trips/admin.py`, 앱마다 `apps.py`의 `verbose_name`, `config/urls.py` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

Django 관리자 페이지로 회원, 여행지 데이터, 게시글·댓글, 코스 댓글을 찾아보고 고친다. 관리자(`is_staff`)만 들어가고 일반 회원은 로그인 화면으로 돌려보낸다. 민감정보(F05), 관심 관광지, 여행 조건(설문 답변, 숙소), 일정, 추천 결과, 좋아요는 관리자 페이지에 넣지 않는다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 이름

- `config/urls.py`: `admin.site.site_header = '품자 관리자'`, `admin.site.site_title = '품자 관리자'`, `path('admin/', admin.site.urls)`.
- 앱 이름(`apps.py`의 `verbose_name`): accounts `회원 관리`, places `여행지 데이터`, community `커뮤니티`.

##### 2. 회원 (`accounts/admin.py`)

`@admin.register(User) class CustomUserAdmin(UserAdmin)`:

- `search_fields = (*UserAdmin.search_fields, 'nickname')`(별명으로도 찾는다).
- `list_display = ('username', 'nickname', 'is_staff', 'date_joined')`.
- `fieldsets = UserAdmin.fieldsets + (('품자 프로필', {'fields': ('nickname', 'has_license', 'smokes', 'drinks')}),)`, `add_fieldsets`에는 `nickname`만 더한다.
- `SensitiveInfo`(알레르기·종교, F05)는 등록하지 않는다.

##### 3. 여행지 데이터 (`places/admin.py`)

모듈 주석: 관심 관광지는 회원의 활동이라 넣지 않는다. 여기서 고친 값은 이 컴퓨터의 DB에만 남고, `places/fixtures/`의 파일은 바뀌지 않으며 `loaddata`를 다시 하면 덮어써진다. 오래 남길 수정은 수집 명령으로 넣는다.

```python
LOCAL_ONLY = ('여기서 고친 값은 이 컴퓨터의 DB에만 남습니다. 팀이 함께 쓰는 데이터 파일은 바뀌지 않고, '
              'loaddata를 다시 하면 원래 값으로 돌아갑니다.')
```

- `PhotoFilter(SimpleListFilter)`: title `사진`, parameter `photo`, `[('yes', '있음'), ('no', '없음')]`(`image_url`이 빈 글인지).
- 공통 `PlaceAdmin(ModelAdmin)`: `list_per_page = 50`. 읽기 전용 `photo`, `map_link`, 고칠 때는 `source_fields`도(출처 번호는 다시 수집할 때 같은 곳을 알아보는 열쇠라 만든 뒤에는 고치지 않는다).
  - `has_photo`(설명 `사진`, boolean).
  - `photo`(설명 `사진 미리 보기`): 없으면 `사진 없음`, 있으면 새 탭 링크 안의 `<img src alt="" style="max-width: 320px; max-height: 240px">`(`format_html`).
  - `map_link`(설명 `지도`): 좌표가 없으면 `좌표 없음`. 국내는 `https://map.naver.com/p?c={경도},{위도},15,0,0,0,dh`, 해외는 `https://www.google.com/maps/search/?api=1&query={위도},{경도}`, 글 `지도에서 보기`(새 탭, `rel="noopener noreferrer"`).
- `DestinationAdmin`: `list_display` `name, country_code, alert_level, daily_cost, attraction_count, lodging_count`, 필터 `country_code, alert_level`, 검색 `name`. 칸 묶음: 첫 묶음(설명 `LOCAL_ONLY`) `name, country_code, (latitude, longitude), map_link, image_url, photo`, `추천에 쓰는 값` `alert_level, daily_cost, best_months, tags, (water, toilet, internet)`. 목록에 `annotate(attraction_total, lodging_total)`, `관광지`·`숙소` 칸은 그 수로 정렬하고, 누르면 그 여행지만 보이는 목록(`?destination__id__exact={id}`)으로 가는 `{n}곳` 링크.
- `AttractionAdmin`: `list_display` `name, destination, category, source, has_photo, has_hours`(설명 `영업시간`, boolean), 필터 `category, source, PhotoFilter, destination__country_code`, 검색 `name, address, source_id`, `autocomplete_fields = ['destination']`, `source_fields = ('source', 'source_id')`. 묶음: 첫 묶음 `destination, name, category, address, (latitude, longitude), map_link, open_hours`, `사진` `image_url, photo`, `출처` `source, source_id`.
- `LodgingAdmin`: `list_display` `name, destination, kind, grade, price, source, has_photo`, 필터 `kind, source, grade, PhotoFilter, destination__country_code`, 검색 `name, address, source_id`. 묶음: 첫 묶음 `destination, name, kind, address, (latitude, longitude), map_link`, `사진`, `등급, 요금, 시설` `grade, (price, capacity), facilities, nearby`, `출처`.

##### 4. 커뮤니티 (`community/admin.py`)

- `CommentInline(TabularInline)`: `fields = readonly_fields = ('user', 'content', 'created_at')`, `extra = 0`, 추가 불가(지우기만).
- `PostAdmin`: `list_display` `title, category, user, created_at, comment_count`(설명 `댓글 수`, `annotate(comment_total=Count('comments'))`로 정렬), 검색 `title, content, user__username`, 필터 `category, created_at`. `fields` `title, category, user, content, rating, created_at, trip_summary`, 읽기 전용 `created_at, trip_summary`(설명 `연결된 여행`, `{여행 번호} · {여행 제목}` 글만, 여행 선택 칸은 두지 않는다). 글을 지우면 댓글도 지워지고 여행은 남는다.
- `CommentAdmin`: `list_display` `content, post, user, created_at`, 검색 `content, post__title, user__username`, 필터 `created_at`, 읽기 전용 `created_at`.
- `PostLike`는 등록하지 않는다.

##### 5. 코스 댓글 (`trips/admin.py`)

- `CourseCommentAdmin`만 등록: `list_display` `content, trip, user, created_at`, 검색 `content, trip__title, user__username`, 필터 `created_at`, 읽기 전용 `created_at`.
- `Trip`, `TripAttraction`, `ScheduleItem`, `Recommendation`, `LodgingRecommendation`은 등록하지 않는다(설문 답변과 숙소 위치를 보이지 않기 위해).

##### 6. 테스트

- `accounts/test_admin.py`
  - `test_member_cannot_enter_admin`: 일반 회원은 `admin:login?next=`로 돌아간다.
  - `test_search_by_nickname`: 첫 화면에 `회원 관리`, 별명으로 찾으면 그 회원만.
  - `test_sensitive_info_is_private`: `SensitiveInfo`는 등록되지 않았다.
- `places/test_admin.py`
  - `test_only_places_data_is_shown`: 여행지·관광지·숙소만 등록. `AttractionLike, SensitiveInfo, Trip, TripAttraction, ScheduleItem, Recommendation, LodgingRecommendation`은 없다. 첫 화면에 `품자 관리자`, `여행지 데이터`, `여행지`, `관광지`, `숙소`가 있고 `민감`은 없다.
  - `test_member_cannot_open`, `test_every_page_opens`(목록·추가·수정, 관광지 수 정렬 `?o=5` 등 모두 200).
  - `test_photo_filter_and_search`: `?photo=no`, `?photo=yes`, 출처 번호 `?q=Q2`로 찾는다.
  - `test_destination_counts_link_to_its_places`: `<a href="…?destination__id__exact=…">2곳</a>`과 그 목록.
  - `test_change_page_shows_photo_and_map`: `<img src=…>`, 네이버 지도 `…p?c=129.16,35.16,15,0,0,0,dh`, `DB에만 남습니다`, 구글 지도 주소, `사진 없음`.
  - `test_source_is_locked_after_creating`: 수정 화면에 `source_id` 입력칸이 없고 추가 화면에는 있다.
  - `test_admin_can_fix_a_place`: 영업시간 `항상 열림`과 사진 주소를 고칠 수 있고 출처 `('Wikidata', 'Q1')`는 그대로다.
- `community/test_admin.py`
  - `test_admin_pages_and_member_access`: `PostLike` 미등록, 첫 화면에 `커뮤니티`, 페이지가 열리고 개인 값이 없다. 일반 회원은 로그인으로.
  - `test_search_and_count`: 글을 찾고 `comment_total` 1.
  - `test_delete_inline_preserves_trip`: 글 수정 화면에 `{여행 번호} · 부산 여행`, `name="trip"` 칸 없음, 댓글 `멋져요`. 댓글 줄을 지우면 댓글만 지워지고 글의 여행은 그대로.
  - `test_delete_post_removes_comments_and_keeps_trip`: 글을 지우면 댓글도 지워지고 여행은 남는다.

##### 7. 끝났는지 확인

- `python manage.py createsuperuser`로 만든 테스트 관리자 계정으로 `/admin/`에 들어가면 머리에 `품자 관리자`, `회원 관리`, `여행지 데이터`, `커뮤니티`가 보이고 민감정보와 여행 조건은 없다.
- 관광지 수정 화면에서 사진 미리 보기와 `지도에서 보기`가 보인다.

---

### F34 커뮤니티 예시 데이터

| 항목 | 내용 |
|---|---|
| 요구사항 | F34 커뮤니티 예시 데이터 (우선순위 낮음) |
| 먼저 할 프롬프트 | F27~F30(게시글·댓글·좋아요·후기), F31(공개 코스), F06·F07(관광지 데이터 `loaddata places`) |
| 만드는 곳 | `backend/community/fixtures/community.json`, `backend/community/management/commands/load_community.py` |
| 명령 | `python manage.py load_community` |

아래 "프롬프트" 아래의 글(다음 기능 제목 전까지)을 모두 AI 코딩 도구에 보냅니다.

#### 프롬프트

시연할 때 커뮤니티와 코스 목록이 비어 보이지 않도록 예시 데이터를 넣는다. 예시 회원은 로그인할 수 없고, 예시 글 제목에는 모두 `[예시]`를 붙인다. 이미 쓰는 DB의 데이터를 덮어쓰지 않도록, 번호나 회원 아이디가 겹치면 저장하기 전에 멈춘다. 실제 회원 정보나 실제 숙소 주소는 넣지 않는다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

##### 1. 예시 데이터 (`community/fixtures/community.json`, Django fixture)

번호는 실제 데이터와 겹치지 않게 9001부터 쓴다.

- `accounts.user` 3명: `pumja_example_1`~`3`, 별명 `예시 회원 1`~`3`, `is_active: false`, 쓸 수 없는 비밀번호(`!`로 시작), 관리자 아님.
- `trips.trip` 3개(모두 공개 코스, 지난 날짜, 1박 2일, `preferences {}`, 숙소 없음):
  - 9001 `[예시] 서울 궁궐과 시장을 잇는 이틀`(여행지 서울)
  - 9002 `[예시] 부산 바다에서 원도심까지`(부산)
  - 9003 `[예시] 도쿄 공원 산책과 두 개의 타워`(도쿄)
- `trips.scheduleitem` 12개: 여행마다 4개. 관광지는 그 여행지의 관광지(번호와 제목이 `places` fixture와 맞아야 한다), 날짜는 여행 기간 안, 시작 < 끝.
- `community.post` 10개: 자유 4개(여행 없음), 후기 3개(별점 1~5, 작성자 본인의 끝난 여행), 코스 3개(공개한 코스). 예: `[예시] 여행 첫날, 일정은 몇 개가 적당할까요?`, `[예시] 부산에서 바다를 먼저 보고 시장으로`(후기 ★4), `[예시] 도쿄 이틀, 우에노에서 시작하는 코스`.
- `community.comment` 15개, `community.postlike` 20개.

##### 2. 넣는 명령 (`load_community.py`)

- `help = '기존 데이터와 번호가 겹치지 않을 때만 커뮤니티 예시를 추가합니다.'`, `@transaction.atomic`.
- fixture를 읽어 모델마다 번호를 모으고, 예시 회원 아이디와 일정의 `{관광지 번호: 제목}`을 모은다.
- 저장하기 전에 확인한다(하나라도 걸리면 `CommandError`, 아무것도 바꾸지 않는다):
  - 어느 모델이든 예시 번호가 이미 있으면 `{모델}에 예시 번호가 이미 있습니다. 덮어쓰지 않고 중단합니다.`
  - 예시 회원 아이디가 이미 있으면 `예시 회원 아이디가 이미 있습니다. 덮어쓰지 않고 중단합니다.`
  - 관광지 번호와 이름이 DB와 다르면 `관광지 번호와 이름을 확인하세요. 빈 DB에는 먼저 loaddata places를 실행하세요.`
- 그다음 `call_command('loaddata', 경로)`.
- README의 실행 순서: `python manage.py loaddata places lodgings` 다음에 시연용 DB에 처음 한 번만 `python manage.py load_community`. 기존 DB에서 `loaddata community`를 직접 실행하면 같은 번호의 데이터가 바뀔 수 있다고 적는다.

##### 3. 테스트 (`community/test_fixtures.py`)

- `test_public_examples`: 회원 3명은 모두 비밀번호를 쓸 수 없고 비활성이며 별명에 `예시`. 글 10, 댓글 15, 좋아요 20, 분류는 `{자유, 후기, 코스}`, 제목마다 `[예시]`. 자유 글은 여행이 없고, 나머지는 작성자의 여행이다. 후기는 끝난 여행이고 별점 1~5, 코스 글은 공개 여행. API 33의 `count` 10, API 30의 `count` 3. 일정 12개, 여행마다 `preferences {}`, 숙소 없음, 일정 4개, 관광지는 그 여행지, 날짜는 기간 안, 시작 < 끝.
- `test_existing_member_is_preserved`: 같은 아이디 회원이 있으면 `CommandError`이고 그 회원은 그대로, 글은 하나도 들어가지 않는다.
- `test_second_load_preserves_changes`: 두 번째 실행은 `CommandError`이고 고친 제목(`수정한 제목`)이 그대로다.

##### 4. 끝났는지 확인

- 빈 점검용 DB에서 `loaddata places lodgings` → `load_community`를 실행하면 `/community`에 예시 글 10개, `/community/courses`에 예시 코스 3개가 보인다.
- 한 번 더 실행하면 멈추고 아무것도 바뀌지 않는다.
- 예시 회원 아이디로는 로그인할 수 없다.
