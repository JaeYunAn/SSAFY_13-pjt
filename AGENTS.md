# 품자 작업 규칙

AI 코딩 도구(Codex 등)가 이 저장소에서 작업할 때 따르는 규칙입니다. 사람용 설명은 `README.md`와 `docs/team-guide.md`에 있습니다.

- 답변, 문서, 주석, 커밋 메시지는 쉬운 한국어로 씁니다.
- 확인하지 못한 것은 지어내지 말고 "확인 필요"라고 말합니다.
- 아래 명령은 이 파일이 있는 폴더(프로젝트 맨 위)에서 한 줄씩 실행합니다.

## 1. 시작할 때: 진행 상황 점검

사람이 "진행 상황을 점검해 줘"라고 하거나 새 작업을 시작할 때 실행합니다.

```
git status -sb
git fetch origin
git log --oneline -10 origin/develop
powershell -ExecutionPolicy Bypass -File tools/gantt.ps1
```

커밋하지 않은 변경이 없으면 `git switch develop`과 `git pull`로 최신 코드를 받습니다. 변경이 있으면 브랜치를 바꾸지 말고 사람에게 알립니다.

그다음 아래 내용을 짧게 보고합니다.

1. 최근에 바뀐 내용
2. 완료한 작업, 지금 하는 작업, 늦은 작업
3. 다음에 할 작업과 담당자
4. 새로 할 일: `requirements.txt`, `migrations`, `package-lock.json`, `.env.example`이 바뀌었는지

## 2. 작업할 때

- `develop`에서 `feature/기능이름` 브랜치를 만듭니다.
- 먼저 `docs/flowchart.md`에서 기능의 흐름을, `docs/spec.md`에서 모델·설문·API·점수 규칙을 확인하고 그대로 씁니다. 설계와 다르게 해야 하면 먼저 묻습니다.
- 기획서(`*품자.docx`)의 내용을 고치면 `docs/spec.md`와 `docs/flowchart.md`도 함께 맞춥니다.
- 다른 사람이 맡은 앱이나 함께 쓰는 파일(`settings.py`, `config/urls.py`, `App.vue`, `router/index.js`)을 고쳐야 하면 먼저 알립니다. 담당은 `docs/flowchart.md`의 "2인 작업 분담"에 있습니다.
- 패키지는 사람에게 묻고 설치합니다. 설치하면 `requirements.txt`나 `package.json`에도 적습니다.

### 백엔드

- API 주소는 앱마다 있는 `urls.py`에 적습니다. 모두 `/api/v1/`로 시작합니다.
- 모든 API는 로그인이 기본입니다. 로그인 없이 쓰는 API에만 `AllowAny`를 적습니다.
- 다른 앱에서 회원을 연결할 때는 `settings.AUTH_USER_MODEL`을 씁니다.
- migration은 그 모델을 맡은 사람만 만듭니다. 이미 올라간 migration 파일은 고치지 않습니다.
- 외부 API는 Key가 없거나 실패해도 서비스가 멈추지 않게 만듭니다.
- 알레르기·종교와 개인을 알 수 있는 정보는 AI에 보내지 않습니다.
- 설문 답변(`preferences`)과 숙소 위치는 본인 여행에서만 보여 줍니다. 공개 코스, 게시글, 코스 복제에는 넣지 않습니다.
- 기능마다 테스트를 작성합니다.

### 프론트엔드

- 페이지 주소는 `frontend/src/router/routes/`의 기능별 파일에 적습니다. 로그인이 필요하면 `meta: { requiresAuth: true }`를 적습니다.
- API는 `frontend/src/api/client.js`로 호출합니다. 로그인 토큰을 자동으로 보냅니다.
- "준비 중" 화면은 `PagePlaceholder`를 지우고 실제 화면으로 바꿉니다.

## 3. 끝낼 때

### 검사

```
cd backend
venv/Scripts/python.exe -X utf8 manage.py test
venv/Scripts/python.exe -X utf8 manage.py makemigrations --check --dry-run
cd ../frontend
npm run build
cd ..
```

실패하면 올리지 말고 고치거나 사람에게 알립니다.

### 합치고 올리기

앱 코드는 사람에게 허락을 받은 뒤 올립니다. 간트차트 엑셀과 기획서의 간트차트 그림만 고쳤다면 묻지 않고 바로 올립니다.

```
git fetch origin
git switch develop
git merge --ff-only origin/develop
git merge origin/master
git merge feature/기능이름
```

여기서 검사를 다시 하고, 간트차트를 고쳐 커밋한 뒤(4번) 올립니다.

```
git push --atomic origin develop develop:master
```

`develop`과 `master`는 항상 같은 커밋으로 유지합니다. 푸시가 거절되면 `docs/team-guide.md`의 "develop과 master에 올리기"를 따릅니다.

마지막으로 바뀐 내용, 검사 결과, 간트차트 변경, 커밋 번호를 사람에게 보고합니다.

## 4. 간트차트: 항상 최신으로

작업을 한 단계 끝낼 때마다 간트차트를 점검하고, 바뀐 것이 있으면 고쳐서 커밋하고 올립니다.

```
powershell -ExecutionPolicy Bypass -File tools/gantt.ps1 -Wbs 2.2 -Progress 50
git add "*간트차트.xlsx" "*품자.docx"
git commit -m "docs: 간트차트 갱신"
```

- 간트차트와 기획서는 `산출물/기획설계/`에 있습니다. `tools/gantt.ps1`이 이 폴더에서 찾습니다.
- 고치기 직전에 최신 코드를 받습니다. 엑셀 파일은 Git이 합치지 못하기 때문입니다.
- 진행률 100(완료)은 `master`에 올리는 작업에만 적습니다.
- 계획보다 빨리 끝나거나 늦어지면 날짜도 실제에 맞게 고칩니다.
- 간트차트에 없는 작업을 했다면 사람에게 묻고 추가합니다.
- 날짜 바꾸기, 작업 추가, 그림만 맞추기는 `tools/gantt.ps1` 맨 위의 설명을 봅니다.
- 다른 방법(openpyxl 등)으로 엑셀을 저장하지 않습니다. 서식이 깨질 수 있습니다.
- "파일이 열려 있습니다" 오류가 나면 사람에게 엑셀과 워드를 닫아 달라고 합니다.

## 5. 하지 말 것

- `.env`의 값과 API Key를 화면에 출력하거나 커밋하지 않습니다.
- 명세서 PDF는 대외비입니다. 커밋하지 않고, 원문을 문서나 코드에 옮기지 않습니다. 요구사항 번호(예: F1207)만 적습니다.
- `git push --force`와 `git reset --hard`를 쓰지 않습니다.
- `db.sqlite3`, `venv`, `node_modules`를 커밋하지 않습니다.
- `git add .` 대신 고친 파일만 골라서 추가합니다.
