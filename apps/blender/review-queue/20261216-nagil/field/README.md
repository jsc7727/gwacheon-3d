# 과천대로6나길 두 묶음 · 제작 전 소스 점검

2026년 12월 17일, 20261216-nagil 10동과 20261216-nagil-east 6동을 대조했다. [검사기](check_sources.py)는 파일과 수치만 읽는다. 제작·폰트 생성·판정·공개 이관은 수행하지 않는다. 최초 실행에서 r1 보관본과 두 묶음의 후보를 확인했다. 당시에는 두 묶음 모두 r2 사본을 만들기 전이었다.

## 두 묶음에 걸친 입력 한 곳

**기존 [nagil_parkview.py](../../../nagil_parkview.py)를 그대로 둔다.** 이 파일은 [동쪽 r1](../../20261216-nagil-east/r1/queue.json)에 저장된 입력이다. 새 [nagil_summit.py](../../20261216-nagil-east/field/summit/nagil_summit.py)도 흰 박공 건물의 `glass_guard`를 이 이름에서 가져온다. 고정 SHA-256은 `89aeb0442436db4964c62d33e64ba7b3a3cf86915a0423acc6d5a1fed5c902d2`다.

[갈현파크뷰 후보](park/nagil_parkview.py)는 설치할 때 `apps/blender/nagil_parkview_details.py`로 분리한다. nagil의 sources에서 이 한 행만 `["nagil_parkview_details","nagil-parkview",["B_12096","B_12734"]]`로 바꾼다. GIS 근거표 파일명은 그대로다. 동쪽의 sources와 양쪽 keep을 변경하지 않는다. 이 방법으로 최초 42개 queue.json을 대조했을 때 다른 묶음이 고정한 경로와 교체 대상의 중복이 사라졌다. 두 묶음을 어느 순서로 점검해도 원래 함수를 먼저 확인한다.

## 후보 16동

아래 값은 각 팀이 분리해 둔 후속 소스 기준이다. 시점은 근거표의 제안 구도 수다. SHA-256은 제작 Python과 근거 JSON 순서로 앞 12자리만 표시했다. 전체 값은 검사기의 PINS에 있다.

| 묶음과 후보 | ID · 주소 | 시점 | keep | 장애물 | Python / JSON |
|---|---|---:|---:|---:|---|
| [nagil · ten](ten/README.md) | B_446 가일로 10-1, B_5698 가일로 12 | 10 | 0 | 1 | e755e3e0823f / 06cb3ae9c399 |
| [nagil · park](park/README.md) | B_12096 과천대로6나길 80, B_12734 78-7 | 13 | 4 | 1 | 21276aaeb767 / 7d8ffff15290 |
| [nagil · gables](gables/README.md) | B_13391 129, B_14234 131 | 12 | 0 | 0 | 2e7517cc8148 / 484565f193eb |
| [nagil · mokha](mokha/README.md) | B_12473 149, B_13151 150 | 8 | 2 | 0 | cd276cbf284a / d6bb5828e585 |
| [nagil · may](may/README.md) | B_12254 162, B_12057 161 | 11 | 0 | 0 | 31cad2308a0d / 6efc965e9e99 |
| [nagil-east · grid](../../20261216-nagil-east/field/grid/README.md) | B_13332 151, B_13871 152 | 13 | 0 | 0 | ac6b92836c67 / a5c26e65c4e2 |
| [nagil-east · daon](../../20261216-nagil-east/field/daon/README.md) | B_13311 154, B_12678 156 | 10 | 0 | 2 | e600833a47f2 / 3753d8094888 |
| [nagil-east · summit](../../20261216-nagil-east/field/summit/README.md) | B_13271 169, B_12914 171 | 11 | 0 | 1 | 8dd40f0826c1 / 7ebb14afdc40 |
| 합계 | 16동 | 88 | 6 | 5 | |

- r1 제안 구도는 48개와 32개였다. 후속 후보는 54개와 34개다. 지도 ID, 주소, 대장 연결, 층수·높이·추정 표고, 기존 장애물 좌표와 별도 보행 시작점 기록을 대조한다.
- 갈현파크뷰 B_12096은 Sign_Brass와 Trim의 Frame·Crimson·Brass를 보존한다. 목하 B_12473은 Sign_Frame, Detail_Violet를 보존한다. v27 개별 파일과 r1의 여섯 메시에서 원점 보정 뒤 정점 위치와 면 인덱스가 일치했다. r2가 저장되면 r1과 r2 사이 여섯 배열의 바이트를 재검한다.
- 기존 충돌 외곽은 B_5698 담장 1개, B_12096 황동 문틀 주변 1개, B_12678 주차 멈춤턱 2개, B_13271 실외기 1개다. 새 계단 외곽은 없다. 가일로 12의 설계상 마당과 외부계단은 현재 지적도와 정합이 확인되지 않았다. 151의 계단 모양 장식은 보행 계단으로 등록하지 않았다. 미이관 r1 후보와 동일한 장애물도 공용 지도에 처음 옮기면 경로가 바뀔 수 있다.
- B_12096 표지에 한글과 bhc CHICKEN, B_12057에 d.YOFFI가 추가된다. [제작 글꼴 규칙](../../../draft_font.py)을 대입한 결과 nagil은 252자, nagil-east는 255자로 기존 묶음 글꼴과 동일하다. 각자 r1 글꼴을 유지한다. 기존 글리프 윤곽과 굵기 700 원본을 확인했다.
- 162번 B_12254의 두 용마루와 처마 치수는 추정이다. 다른 동의 본체·지붕이 r1에서 바뀌지 않는지 확인하고, 이 동은 지상 8개 꼭짓점을 고정한다. 171번 B_12914의 표찰은 기존 문구와 크기를 유지한 채 현관 오른쪽으로 옮기는 후보로, keep 부품과 구분한다. 169번 B_13271 저층부는 기존 차도와 수평으로 약 39mm 겹친다는 수치 기록이 있어 시야와 보행을 재검한다.

## 루트에서 재실행

```sh
uv run --offline --no-project --with fonttools python -B apps/blender/review-queue/20261216-nagil/field/check_sources.py --revision r1
uv run --offline --no-project --with fonttools python -B apps/blender/review-queue/20261216-nagil/field/check_sources.py
```

- 기본값은 두 묶음의 r2 후보 검사다. 후보·설치본·사본을 구분하며 r1 경로 상태에서도 후보 검사를 할 수 있다. 한 묶음만 진행할 때는 `--batch nagil` 또는 `--batch nagil-east`를 붙인다.
- `--require-ready`는 해당 묶음의 실제 설치본·배치 행·글꼴이 일치할 때만 통과한다. 최초 검사에서 설치되지 않은 r1 상태를 차단했다. `--require-copies`는 여기에 r2 제작 완료와 입력 및 개별 파일·도시 사본 해시, keep·기단·본체·지붕·171 표찰 비교까지 요구한다. r2/queue.json이 존재하면 기본 검사도 해당 사본을 검증한다.
- [v27 자료 보존본](../../20261216-avenue/baseline/)을 초기 GIS·도시 자료와 팀별 조사 해시 대조에 사용한다. 두 묶음의 r1 및 차후 r2 제작 기준 도시는 각각의 queue.json에 적힌 별도 해시로 확인한다. `--compare-assets packages/assets`는 현재 공용 지도와 v27의 해당 16동 행과 GLB 노드를 추가 대조한다. 최초 확인한 대상은 360개 노드다. 16동의 지도 이관 뒤에는 이 옵션이 변경을 검출하므로 이관 후 승인 자료 대조와 구분한다.
- ten·park·gables·grid·daon·summit의 개별 check.py를 갱신 옵션 없이 실행해 종료 코드 0을 확인했다. mokha와 may는 각 폴더의 evidence.json에 수치와 해시 기록이 있다. 이 검사는 렌더 비교, 승인 또는 경로 이관을 대신하지 않는다.
