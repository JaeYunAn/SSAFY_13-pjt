# 품자 산출물

SSAFY 과정 제출물을 모은 폴더입니다. 개발은 SSAFY GitLab에서 했고, 2026-12-29에 커밋 기록 그대로 GitHub로 옮겼습니다.

## 들어 있는 것

| 제출할 것 | 위치 | 상태 |
|---|---|---|
| 기획서: 서비스 소개, 팀 구성, 요구사항(F01~F43, NF01~NF08), AI 기능 설계, 데이터, 추천 설계, ERD, Use Case, 화면 설계, API 60개 | [기획설계/부울경1반_강안리조_품자.docx](기획설계/부울경1반_강안리조_품자.docx) | 코드에 맞춰 고침 (2026-12-23) |
| WBS와 간트차트: 작업 56개 | [기획설계/부울경1반_강안리조_간트차트.xlsx](기획설계/부울경1반_강안리조_간트차트.xlsx) | 모두 완료 |
| ERD와 Use Case 그림 | [기획설계/ERD.png](기획설계/ERD.png), [기획설계/UseCase.png](기획설계/UseCase.png) | 코드의 모델 20개에 맞춰 다시 그림. 기획서에도 넣음 (2026-12-23) |
| 구현 명세: 모델, 설문, 추천 점수, AI 규칙, API | [docs/spec.md](../docs/spec.md) | 코드와 같음 |
| 플로우차트: 기능별 흐름 | [docs/flowchart.md](../docs/flowchart.md) | 코드와 같음 |
| 소스 코드 | [backend/](../backend/), [frontend/](../frontend/) | 완료 |
| 결과 보고서: 단계별 학습 기록, 팀원과 역할, 목표 서비스와 구현 정도, ERD, 추천 알고리즘, 핵심 기능, 생성형 AI를 활용한 부분 | [docs/project-report.md](../docs/project-report.md) | 완료 (2026-12-23). 제출할 때는 README에 있었음 |
| 실행 화면 캡처 | [실행화면/](실행화면/README.md) | 기능별 32장(국내 27장, 해외 5장)과 게임형 설문 GIF 1개 (2026-12-23, API Key를 모두 켜고 찍음) |
| Git 커밋 기록 | [Git/](Git/) | GitLab 커밋 화면 캡처와 브랜치 그래프 (2026-12-24) |
| 발표 자료 | 저장소에 없음 | edu.ssafy.com에 제출함 |

- 서비스 배포는 선택 항목이라 하지 않았습니다. 그래서 서비스 URL은 없습니다.
- ERD와 Use Case 그림은 코드의 모델 20개와 지금 기능에 맞춰 다시 그렸습니다.
- 기획서의 화면 그림(5.3 주요 화면) 6장은 2026-12-23에 찍은 실제 화면으로 바꿨습니다. 기능별 화면 전체는 `실행화면/`에 있습니다.

## 간트차트와 기획서 고치기

간트차트는 엑셀 서식이 깨지지 않게 `tools/gantt.ps1`로만 고칩니다. 진행률을 바꾸면 기획서의 간트차트 그림도 함께 바뀝니다.

```bash
powershell -ExecutionPolicy Bypass -File tools/gantt.ps1                        # 진행 상황 보기
powershell -ExecutionPolicy Bypass -File tools/gantt.ps1 -Wbs 2.2 -Progress 50  # 진행률 바꾸기
```

기획서를 고치면 `docs/spec.md`와 `docs/flowchart.md`도 함께 맞춥니다.
