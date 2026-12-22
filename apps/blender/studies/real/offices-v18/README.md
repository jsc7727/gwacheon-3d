# 공개 지도 v18 · 업무시설 7동

2026년 12월 16일 공개한 [과천지식정보타운 3D](https://gwacheon-3d.gabialeo523.chatgpt.site/)의 검증 기록이다. 아래 지도 링크는 최신 공개판으로 연결된다. v18 당시 화면은 이 폴더에 저장했다. [갈현고가교 P2–P12](../../../review-queue/infrastructure/galhyeon-line/README.md)는 별도 검토 사본에만 있다.

[렌더 54장과 판정 근거](../offices-review/README.md) · [통합 자료](../../../generated/20261216-offices-r2-map-02/manifest.json) · [공개 버전과 파일 해시](verification.json)

## 지도에서 확인하기

| 외관 | 주소 | 대장 높이 | 이번에 대조한 부분 |
| --- | --- | ---: | --- |
| [디테크타워 북측](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11551&view=front) | 과천대로7길 33 | 68.89m | 중정 로비, 저층 유리와 수평띠, 상부 표지 |
| [디테크타워 남측](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_11552&view=front) | 과천대로7길 33 | 68.89m | 수변 저층, 로비 양문과 상층 난간 |
| [KOTITI 오로라 스퀘어](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12091&view=front) | 과천대로7나길 48 | 31.00m | 흰 루버의 방향 전환, 남·북측 기둥 |
| [가비아 앳](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12873&view=front) | 과천대로7나길 34 | 32.43m | 로비 유리문, 상층 수직 핀과 간판 |
| [디엠](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12651&view=front) | 과천대로7나길 37 | 74.90m | 북측 현관, 수직창 배열과 저층 상가 |
| [DX타워](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12851&view=front) | 과천대로7나길 9 | 67.34m | 표찰, 지주와 차양, 북측 상가 |
| [RFHIC 과천사옥](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12307&view=front) | 과천대로12길 110 | 60.95m | 본관 유리와 수직 핀, 별관 점포 |

주소와 높이는 지도 도형과 연결한 대장 기준이다. 지반 표고는 추정값이다. 가려진 면과 옥상 설비 치수, 상호의 현재 영업 여부, 실내 출입은 확인 범위에서 제외했다. 각 건물의 관찰 범위와 추정 세부는 [검토 기록](../offices-review/inspections.json)을 따른다.

## 지형과 보행 경로

1. [통합 전후 비교](checks/final-comparison.log)에서 435개 도형과 변경 대상 밖의 노드 9,922개, 삼각형 5,680,739개를 대조했다. 7동 주변의 장애물 56개를 확인했다.
2. [첫 통합 검사](checks/walk-first.log)에서 B_12211 옆의 기존 차단 칸 2개가 열린 것을 발견했다. v17의 장애물 경계를 먼저 고정한 뒤 새 장애물을 합쳤다. [회귀검사](checks/regression.log)에서 2,635,000칸을 다시 계산했다. 장애물과 겹친 186칸과 그로 인해 고립된 3칸만 닫혔다. 새로 열린 칸과 통행 비용 변화는 없었다.
3. [경로 검사](checks/routes.log)에서 연결된 2,232,620칸, 목적지 435곳의 왕복 870경로, 비교용 16,900쌍을 확인했다. [하천](checks/rivers.log)과 [도로](checks/roads.log)도 대조했다. 이 수치는 모형에서의 검증 범위다.

## 공개판과 브라우저 확인

도시 GLB 214,913,424바이트를 Zstandard로 압축한 13개 파일은 합계 92,161,077바이트다. [배포 파일 목록](checks/tested.json)은 정적 파일 434개, 총 259,382,171바이트다. [비로그인 요청](checks/public.log)은 개별 Blender 파일 371개를 포함해 433개를 검사했다. [공개 모델 복원](browser/glb.log) 결과가 원본 SHA-256과 일치했다. [조각 손상과 재시도](checks/compression.log), [지도 및 로컬 Workers 검사](checks/map-check.log)도 통과했다. 공개 대상은 Sites다.

[가비아 정면 화면](browser/gabia-front.png)에서 대장 높이 32.43m와 A동 6층·B동 4층을 확인했다. [디테크타워 북측에서 남측으로](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_11551&to=B_11552) 진입해 [출발 시 278m 안내](browser/walk-route.png), [경로 지도](browser/walk-map.png), Space와 화면 버튼의 [점프](browser/walk-air.png)·[착지](browser/walk-landed.png)를 확인했다. 전 구간을 직접 걷는 검사는 하지 않았다. 최초 건물 화면에서 브라우저 탭 아이콘 요청이 HTTP 404를 반환했다. [브라우저 기록](browser/summary.log)과 [화면 해시](browser/evidence.json)를 보존했다.

## 재검

v17 기준 자료, 첫 실패본 및 v18 통합본을 유지한 상태에서 실행한다. 다음 공개판이 올라가면 맨 마지막 명령은 최신 배포본을 검사한다.

```sh
(cd packages/gis && uv run --locked test_walk_invariants.py --after ../../apps/blender/generated/20261216-offices-r2-map-02/packages/assets)
pnpm map:build
pnpm map:check
pnpm --filter @gc/web exec node walk/route-check.mjs --all
node --use-system-ca apps/web/verify-public.mjs --all
```
