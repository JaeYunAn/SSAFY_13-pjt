# 데이터 출처와 이용 조건

이 폴더의 `places.json`과 `lodgings.json`은 공개 자료를 모아 만든 데이터입니다. 이 데이터를 가져다 쓸 때는 아래 출처별 조건을 따라야 합니다. 각 페이지의 조건은 2026-12-29에 확인했습니다.

관광지와 숙소는 줄마다 `source`에 출처가, `source_id`에 그 출처의 번호가 적혀 있습니다.

## OpenStreetMap (해외 숙소)

`lodgings.json`에서 `source`가 `OpenStreetMap`인 1,100곳은 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)의 자료로 만든 데이터베이스이며, [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/)으로 제공합니다.

> Contains information from OpenStreetMap, which is made available here under the Open Database License (ODbL).

- 받은 날: 2026-12-11, 12-20, 12-21 (Overpass API)
- 바꾼 것: 도시마다 15곳까지 골랐고, 숙소 종류와 시설 이름을 품자의 분류로 바꿨습니다. 모르는 값은 비워 두었습니다.
- 가져다 쓸 때: 출처와 ODbL을 표시하고, 고친 데이터베이스를 공개하면 그것도 ODbL로 제공해야 합니다.
- 국내 숙소에는 OpenStreetMap 자료가 들어 있지 않습니다.

## 출처별 정리

| 자료 | 들어 있는 곳 | 출처 | 이용 조건 |
|---|---|---|---|
| 해외 숙소 1,100곳 | `lodgings.json` | [OpenStreetMap](https://www.openstreetmap.org/copyright) | ODbL 1.0. 위 설명을 따름 |
| 국내 숙소 455곳 | `lodgings.json` | [한국관광공사 TourAPI](https://www.data.go.kr/data/15101578/openapi.do) | 이용허락범위 제한 없음. 사진은 아래 "사진"을 따름 |
| 국내 관광지 786곳, 국내 관광지의 영업시간 | `places.json` | [한국관광공사 TourAPI](https://www.data.go.kr/data/15101578/openapi.do) | 이용허락범위 제한 없음. 사진은 아래 "사진"을 따름 |
| 여행지 107곳, 관광지 1,412곳 | `places.json` | [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) | CC0 |
| 여행경보 단계 (`alert_level`) | `places.json` | [외교부 국가·지역별 여행경보](https://www.data.go.kr/data/15076237/openapi.do) | 이용허락범위 제한 없음 |
| 물·화장실·인터넷 (`water`, `toilet`, `internet`) | `places.json` | [World Bank](https://data.worldbank.org) (SH.H2O.SMDW.ZS, SH.STA.SMSS.ZS, IT.NET.USER.ZS) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). 나라별 값을 정수로 저장함 |
| 하루 경비 (`daily_cost`) | `places.json` | [공무원 여비 규정](https://www.law.go.kr/법령/공무원여비규정), World Bank 환율(PA.NUS.FCRF, 2025년) | 환율은 CC BY 4.0. 규정의 금액을 원으로 바꿔 계산함 |
| 여행하기 좋은 달 (`best_months`) | `places.json` | [NASA POWER](https://power.larc.nasa.gov) | 아래 문구로 출처 표시. 날씨 값으로 달을 골라 저장함 |

NASA POWER 출처 문구:

> The data was obtained from the National Aeronautics and Space Administration (NASA) Langley Research Center's Prediction Of Worldwide Energy Resources (POWER) project funded through the NASA Earth Science Division. The data was obtained from the POWER Project's Daily 2.10.5 version on 2026/12/11 and Daily 2.10.6 version on 2026/12/20 and 2026/12/21.

## 사진

이 폴더에는 사진 파일이 없고 사진의 인터넷 주소(`image_url`)만 있습니다. 사진의 이용 조건은 위 데이터와 다릅니다.

| 사진 | 이용 조건 |
|---|---|
| Wikimedia Commons (`commons.wikimedia.org`) | 사진마다 다름. 사진 설명 페이지에서 라이선스를 확인하고 작가를 표시함 |
| 한국관광공사 (`tong.visitkorea.or.kr`) | 공공누리 1유형 또는 3유형. 둘 다 출처를 표시해야 하고, [3유형은 변경할 수 없음](https://www.kogl.or.kr/info/license.do). 인격권을 해치는 이용과 기업 CI·BI로의 이용은 금지 |

**확인 필요**: 한국관광공사 사진이 1유형인지 3유형인지는 저장해 두지 않았습니다. 사진을 고쳐 쓰려면 TourAPI에서 사진별 유형을 먼저 확인해야 합니다.

## 다시 모으는 방법

수집 명령은 [팀원용 작업 안내](../../../docs/team-guide.md#여행지-데이터-다시-모으기-필요할-때만)에, 고르는 기준은 [구현 명세 8번](../../../docs/spec.md#8-데이터-수집)에 있습니다.
