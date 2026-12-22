# 과천지식정보타운 전체 지도 v30

[공개 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [v29와 비교](compare.html) · [갈현고가교 주변](bridge.png) · [세로 화면](portrait.png)

전체 3D 지도에만 적용하는 웹 표현이다. v29의 도시 GLB, 435개 건물 도형, 대장 높이, 도로·하천·교량 위치와 보행 데이터는 그대로 쓴다. 높이가 확인된 371개 건물과 평면으로 남겨 둔 64개 도형을 구분한다. 2D, 건물 단독 보기, 보행은 기존 장면과 재질로 돌아간다.

- [지도 조명과 지면](../../../../web/overview.js)은 직교 카메라의 깊이 차이로 모서리와 지면 접점의 밝기를 조절한다. 잎의 무늬는 지구 좌표를 따라가며 기존 나무 위치나 크기를 바꾸지 않는다. 지형의 경사면은 55m 기준 모형의 5m 표고 간격을 표시한다.
- [지면 색상 자료](../../../../../packages/gis/overview-land.json)는 EPSG:5186의 동쪽 198450m, 북쪽 534750m를 기준으로 2m 간격이다. 과천시 지적도의 지목과 LH 계획을 색상에만 사용했다. 실제 식생·포장·시설 개장 여부를 확인한 범위와 구분한다. 화면에서 지목 경계는 부드럽게 섞이고 확대할수록 색상 보정을 줄인다. 레이어 메뉴에서 공원·임야를 끄면 지목색도 해제된다.
- [측면](../../../../web/overview-base.js)은 추출 범위의 외곽선에 붙인 전시용 단면이다. 지구 지정 경계, 지하 구조, 실제 지층을 의미하지 않는다. [지형 검사](checks/map.log)에서 외곽선 666개와 측면 삼각형 1,332개 연결을 확인했다. 선택과 보행 판정에서 제외했다.
- 화면 크기에 따라 중간 렌더 버퍼에 상한을 둔다. PC 크롬에서 1600×1000, 390×844 화면을 확인했다. 휴대전화 실기 성능과 FPS는 측정하지 않았다.

## 재검증

루트에서 `packages/gis/.venv/bin/python -B packages/gis/overview_land.py --check`로 지목 원본과 색상표 해시를 확인한다. 지적도·지형·제외 레이어를 교체했다면 같은 도구의 --check 옵션을 빼고 별도 변경으로 재생성한다. 웹 소스 변경은 `pnpm --filter @gc/web build`, `node apps/web/bridge-ground-check.mjs`, `pnpm map:check`, `pnpm --filter @gc/web exec node walk/route-check.mjs --all`로 검사한다.

[지면 색상](checks/land.log) · [이전 공개판](checks/before.log) · [교량](checks/bridge.log) · [경로](checks/routes.log) · [용량](checks/expanded.log) · [배포 기록](checks/site.json) · [비로그인 다운로드](checks/public.log)

## 공개판 확인

로그인 없이 공개 주소에서 요청한 488개 파일과 건물별 371개 다운로드가 검사를 통과했다. 15조각을 복원한 도시 모델의 SHA-256이 v29와 같다. 같은 PC와 브라우저 크기에서 로컬 결과와 공개판의 [전체 화면](v30.png) PNG 해시도 같았다. [화면별 해시](checks/screens.sha256)에서 v29와 v30은 공개판이고 세로 화면과 확대 화면은 로컬 검증본이다.

공개판에서 키보드 도움말, 2D 전환, 회전·기울기, 녹지·고가교 레이어, 가비아 앳 검색과 단독 보기, 갈현고가교 아래 진입·점프·복귀를 확인했다. [배포 후 지도 검사](checks/check-after.log)와 [전체 경로 검사](checks/routes-after.log)에서 435개 목적지, 870개 경로, 비교 조합 16,900개를 확인했다.
