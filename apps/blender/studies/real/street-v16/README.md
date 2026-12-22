# 거리 입면 5개 동과 보행 안내 · 공개판 v16

2026년 12월 16일에 [공개 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/)를 갱신했다. [10동의 첫 검수와 렌더 53장](../street-review/README.md) 가운데 아래 5동의 렌더 25장이 이관 근거다. 이 기록은 사진에 보이는 면과 GIS 도형에 한정한다. 실내·출입 가능 여부·실제 통행을 보장하지 않는다.

| 공개 지도 | 이번에 대조한 부분 | 남은 차이와 한계 |
| --- | --- | --- |
| [삼현로 온실](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_9110&view=front) | 유리벽 세 단과 미닫이 창, 지붕 환기창 세 곳과 레일 | 후면의 낮은 지붕과 창 분할은 추정 |
| [과천대로7라길 25](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13231&view=front) | 곡면과 U자 벽돌 띠, 난간·조명·STRUCT 표지 | 사진보다 벽돌이 갈색으로 보임 |
| [찬우물로 6-12](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_13471&view=front) | 표찰, 낙수관, 수평 차양과 검은 유리 | 실제보다 중앙 유리 폭이 좁음. 차량 뒤는 미확인 |
| [과천대로6나길 176](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_12872&view=front) | 석판, 박공, 상호와 176 표찰, 낮은 볼라드 | 다른 자료의 172번지와 일치하지 않아 영업 여부 보류 |
| [구리안로 149](https://gwacheon-3d.gabialeo523.chatgpt.site/?building=B_6359&view=front) | 출입부, 격자창, 실외기 두 대, 관목 줄 | 동물 표식과 작은 글자·후면·테라스 내부는 미확인 |

[176번지에서 7라길 25까지 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=B_12872&to=B_13231)에서 로컬 첫 화면은 694m, 그중 일반 차도 약 26m를 안내했다. 지도 모형의 계산값이다.

## 이관과 검사

- [지도 전용 내보내기](../../../generated/20261216-street-r1-map/manifest.json)와 [공개 검증 기록](verification.json)에 검수 결정, 사본, 웹 다운로드와 도시 모델 해시를 연결했다. [이전 기준본](../../../review-queue/20261216-street/baseline/sha256.json)은 별도 보관한다.
- [이관 비교](checks/compare.log)에서 도형 435개와 비대상 노드 10,026개, 삼각형 5,944,612개를 대조했다. 5개 동에서 접지 모서리 1,154개와 새 보행 장애물 7개를 확인했다. [개별 편집 파일 371개](checks/individual.log)는 Blender에서 다시 열었다.
- [도로와 교차로](checks/roads.log), [표면 접점](checks/contact.log), [하천과 교량](checks/rivers.log), [길 안내](checks/routes.log)를 확인했다. 435개 목적지, 왕복 경로 870개, 참조 대조 16,900건을 통과했다. 두 교량의 하부 연결과 삼현로 등 네 구간의 도로 공백은 남아 있다.
- [로컬 Workers 검사](checks/map-check.log)와 [공개 다운로드 검사](checks/public.log)를 구분했다. 정적 파일 432개 중 호스팅 설정용 _headers를 제외한 431개를 익명으로 확인했다. 분할 모델 13개를 복원한 결과와 [로컬 빌드 기록](checks/tested.json)을 대조했다. 공개 상세 보기에서 7라길의 표지와 벽돌 재질을 확인했다.

## 별도 수정 사본

아래 여섯 장은 수정 후 부분 확인용이다. 정식 승인과 공개판에는 반영하지 않았다. 각 화면에서 놓친 면과 지붕·접지·보행 조건을 다음 정식 사본에서 순차적으로 대조해야 한다.

| 보류 대상과 편집 사본 | 시험 렌더 | 재검 사항 |
| --- | --- | --- |
| [삼현로 식당](../../../review-queue/20261216-street/refinements/trial-01/copies/B_3552.blend) | [두 박공](../../../review-queue/20261216-street/refinements/trial-01/renders/B_3552/B_3552-4.png) | 아치창 둘과 앞 글자 위치, 뒤 박공의 측면 연결 |
| [가일1로 24](../../../review-queue/20261216-street/refinements/trial-01/copies/B_418.blend) | [서측 박공](../../../review-queue/20261216-street/refinements/trial-01/renders/B_418/B_418-1.png) | 박공 뒤 돌출벽 제거와 저층 창, 지붕의 나머지 면 |
| [투이빌딩](../../../review-queue/20261216-street/refinements/trial-01/copies/B_12411.blend) | [마당 쪽 벽](../../../review-queue/20261216-street/refinements/trial-01/renders/B_12411/tui-court.png) | 큰 창과 좁은 창, 붉은 벽돌, 도로 쪽 모서리 접합 |
| [6나길 178](../../../review-queue/20261216-street/refinements/trial-01/copies/B_14196.blend) | [서쪽 발코니](../../../review-queue/20261216-street/refinements/trial-01/renders/B_14196/lane178-west.png) | 난간과 벽 깊이, 진녹색 간판과 차양의 간섭 |
| [만보성](../../../review-queue/20261216-street/refinements/trial-01/copies/B_3114.blend) | [전경](../../../review-queue/20261216-street/refinements/trial-01/renders/B_3114/B_3114-1.png) · [입구](../../../review-queue/20261216-street/refinements/trial-01/renders/B_3114/B_3114-3.png) | 실제와 같이 우측 돌출벽에 옮긴 간판, 계단·난간 위치와 보행 충돌 |

[수정 근거와 변환값](../../../review-queue/20261216-street/refinements/trial-01/trial.json)과 [도시·개별 사본의 정점 비교](../../../review-queue/20261216-street/refinements/trial-01/geometry.json)를 보존했다. 부품 164개에서 건물 기준의 정점 좌표 차이가 최대 0.031mm 이내였다. 현장 측량 오차는 알 수 없다.
