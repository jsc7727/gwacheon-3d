# 과천지식정보타운 3D 지도

[전체 지도 열기](https://gwacheon-3d.gabialeo523.chatgpt.site/) · [거리뷰와 길 찾기](https://gwacheon-3d.gabialeo523.chatgpt.site/guide) · [4K 사계절 영상](https://gwacheon-3d.gabialeo523.chatgpt.site/seasons) · [v51 원본 파일](https://github.com/jsc7727/gwacheon-3d/releases/tag/map-v51)

![과천지식정보타운 3D 지도 전경](apps/web/public/gwacheon-3d.jpg)

과천시 건물 도형 435개 중 371개에 건축물대장 높이를 연결했습니다. 높이가 확인되지 않은 64개는 평면으로 표시합니다. 지도에서 보도를 계속 확대하면 같은 위치를 거리에서 걸어볼 수 있습니다. 차량과 버스, 신호 주기, 시민과 날씨는 모의 장면입니다.

## Blender 원본 열기

- [도시 전체 편집본](https://github.com/jsc7727/gwacheon-3d/releases/download/map-v51/Gwacheon-Real.blend)과 [건물 371개 개별 편집본 ZIP](https://github.com/jsc7727/gwacheon-3d/releases/download/map-v51/Gwacheon-buildings.zip)을 바로 받을 수 있습니다. 전체 도시의 외부 재질까지 연결하려면 아래 복원 명령을 사용하세요.
- [기초 GIS 모형](apps/blender/Gwacheon.blend), [기존 낮 모형](apps/blender/Gwacheon-Day.blend), [사람](apps/blender/Walker.blend), [느티나무](apps/blender/Zelkova.blend)와 [갈현고가교](apps/blender/review-queue/infrastructure/galhyeon-whole/r1/Galhyeon-A1-A2.blend)는 이 저장소에 있습니다.
- [교량과 도시](https://github.com/jsc7727/gwacheon-3d/releases/download/map-v51/Galhyeon-whole-city.blend), [양끝 접속부](https://github.com/jsc7727/gwacheon-3d/releases/download/map-v51/Galhyeon-approach-city.blend), [사면 재질 시험](https://github.com/jsc7727/gwacheon-3d/releases/download/map-v51/Galhyeon-material-study.blend)은 독립된 작업 사본입니다. 교량 접속부와 사면은 일부 추정한 형상입니다.
- 편집 기준은 Blender 5.2, 1단위 1m입니다. EPSG:5186 원점은 동쪽 198450m, 북쪽 534750m이며 +X는 동쪽, +Y는 북쪽, +Z는 위입니다. 작업 전에 편집본을 다른 이름으로 저장하세요.

## 로컬에서 실행하기

Node.js 22.19.0과 pnpm 10.33.4에서 확인했습니다. 아래 순서로 실행하면 Blender 없이도 기존 도시와 건물을 불러옵니다.

```sh
git clone https://github.com/jsc7727/gwacheon-3d.git
cd gwacheon-3d
pnpm install --frozen-lockfile
pnpm map:restore
pnpm map:build
pnpm map:dev
```

기본 복원은 지도 빌드에 필요한 도시 GLB, 교량 GLB와 건물 ZIP을 받습니다. 빌드가 압축한 모델과 다운로드용 파일을 준비하므로 처음에는 빌드까지 마친 뒤 개발 서버를 여세요. 웹 지도 실행에는 별도 API 키가 필요하지 않습니다.

| 명령 | 추가로 복원할 항목 |
| --- | --- |
| `pnpm map:restore --blender` | 전체 도시 편집본, 교량 도시 사본과 건물별 편집 전·후 자료 |
| `pnpm map:restore --studies` | 지도와 Blender 검수 화면·자료 |
| `pnpm map:restore --video` | 4K 보관용 MP4 |
| `pnpm map:restore --all` | 전체 공개 릴리스 |
| `pnpm map:restore --all --check` | 현재 파일의 크기와 SHA-256만 검사 |
| `pnpm map:restore --all --from /path/to/files` | 미리 내려받은 릴리스 파일을 사용 |

GitHub의 소스 ZIP은 큰 원본을 별도로 받습니다. [복원 도구](packages/assets/restore-map.mjs)는 [릴리스 목록](packages/assets/release-v51.json)에 적힌 크기와 SHA-256을 확인하고 편집된 기존 파일을 덮어쓰지 않습니다. 충돌이 있으면 작업 중인 파일을 보존한 뒤 별도 폴더에서 복원하세요. 압축 풀기에 사용한 ZIP은 `.release-cache/`에 남습니다.

## 폴더와 검증

| 경로 | 내용 |
| --- | --- |
| [apps/web](apps/web) | Three.js 지도, 거리뷰, 보행과 길 찾기, 차량·신호·시민·계절, 검색 안내 |
| [apps/blender](apps/blender) | 도시 편집 원본, 제작 스크립트, 글꼴, 건물·교량 검수 도구 |
| [packages/gis](packages/gis) | 도시 도형, 지형·도로·보행 자료, 출처 및 대조 코드 |
| [packages/assets](packages/assets) | 지도·보행 자료, 공용 3D 모델과 PBR 재질 |
| [영상](영상) | 확대·의상·사계절 영상 작업물 |

```sh
pnpm map:check
node apps/web/bridge-ground-check.mjs
pnpm --filter @gc/web exec node walk/route-check.mjs --all
node apps/web/blend-zip-check.mjs
```

건물·도로·버스의 자료 시점과 확인하지 못한 부분은 [이용 안내](https://gwacheon-3d.gabialeo523.chatgpt.site/guide), [건물 대조표](https://gwacheon-3d.gabialeo523.chatgpt.site/survey), [교차로 검토](https://gwacheon-3d.gabialeo523.chatgpt.site/road-review)에 기록했습니다. 실제 보행과 주행에는 현장 안내를 따르세요.

[지도 제작 이력과 원자료](MAP_HISTORY.md)는 작업 당시의 기록입니다. 언리얼 프로젝트와 운영 설정은 이번 지도 소스 범위에서 제외했습니다. 이전 검수 사본·보류 자료·로컬 로그를 가리키는 과거 링크는 공개 체크아웃에서 열리지 않을 수 있습니다. GitHub Pages는 [영상 전용 브랜치](https://github.com/jsc7727/gwacheon-3d/tree/codex/pages-video)를 사용합니다.

## 자료 출처

- [과천시 새주소건물](https://www.data.go.kr/data/15146680/fileData.do), [새주소실폭도로](https://www.data.go.kr/data/15145195/fileData.do), [새주소도로구간](https://www.data.go.kr/data/15145144/fileData.do), [국토교통부 건축HUB](https://www.hub.go.kr/portal/opn/lps/idx-lgcpt-pvsn-srvc-list.do), [경기버스정보](https://www.gbis.go.kr/)
- [Noto Sans KR와 OFL](apps/blender/fonts/OFL.txt), [Poly Haven CC0](https://polyhaven.com/license), [재질 파일 해시](packages/assets/pbr.sha256)
- © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021, 2026). [출처와 변경 범위](packages/gis/overview-forest.json) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.
