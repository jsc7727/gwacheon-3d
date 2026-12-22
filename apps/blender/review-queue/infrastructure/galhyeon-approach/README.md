# 갈현고가교 양쪽 접속부 · r1

[교량만 둘러보기](https://gwacheon-3d.gabialeo523.chatgpt.site/galhyeon) · [도시 지도에서 보기](https://gwacheon-3d.gabialeo523.chatgpt.site/?bridge=galhyeon) · [과천대로 서쪽 보도에서 걷기](https://gwacheon-3d.gabialeo523.chatgpt.site/?walk=bridge)

**v21 웹에서 공개한 범위는 갈현고가교 13경간과 양쪽 교대 바깥의 접속도로 각 25m다.** 북서쪽 안양 방면이 A1, 남동쪽 성남 방면이 A2다. 이 문서의 왼쪽과 오른쪽은 성남을 바라볼 때 기준이다. A2 오른쪽 사면과 양끝 25m 이후 도로는 미확인 구간으로 남겼다.

![과천대로와 하천, 갈현고가교 양쪽 접속부의 위치를 함께 보는 Blender 재질 검토 사본](r1/shaded/renders/both-banks.png)

## 웹 지도와 편집 사본

| 용도 | 파일과 확인 범위 |
| --- | --- |
| 웹 지도·보행 | 공용 도시에 교량을 같은 좌표로 겹쳐 표시한다. 3D 지도에서 교량이 보이는 동안만 겹치는 평면 도로 덮개를 잘라 보인다. 보행은 기존 지상 노면과 충돌 정보를 사용한다. 관찰 시작점은 J104 쪽을 보는 지상 보도이며 상판으로 올라가는 길 안내는 없다. |
| 교량 단독 보기 | [오프라인 HTML](r1/Galhyeon-approaches.html)에 [기존 교량](../galhyeon-whole/README.md) 27개 그룹과 A1·A2의 도로와 사면 4개 그룹을 담았다. [구성 기록](r1/preview-build.json) 기준 총 3,937,615개 삼각형이다. 주변 도시와 지형을 보려면 도시 사본을 연다. |
| 도시 안에서 형상 편집 | [기본 Blender 사본](r1/city/Galhyeon-city.blend)은 [v19 도시](../../../studies/real/local-v19/README.md)를 바탕으로 한 교량 사본에 접속부를 추가했다. 원본 435개 도형과 기존 교량의 보존 기록은 [도시 대조표](r1/city/context.json)에 있다. |
| 접속부만 가져오기 | [접속부 GLB](r1/city/Galhyeon-approach.glb)에는 새 부품 112개와 삼각형 125,219개가 있다. [기존 교량 GLB](../galhyeon-whole/r1/Galhyeon-A1-A2.glb)와 원점을 공유한다. 두 파일을 함께 쓰면 교량과 접속부가 이어진다. |
| 표면 재질 편집 | [재질 보완 Blender 사본](r1/shaded/Galhyeon-city.blend)에서 사면·회색 피복·옹벽 블록·식생·아스팔트의 재질 30개를 조정했다. [재질 대조표](r1/shaded/context.json)에 기록한 텍스처 15장과 절차적 표현은 이 사본에서 확인한다. 이 셰이더는 위 GLB와 웹에 내보내지 않았다. |

공개 화면과 원본의 검수 상태는 따로 관리한다. 원본에는 `estimate: true`, `approved: false`, `applied: false`, `verifiedElevation: false`가 유지된다. 공용 도시 편집본에 합치거나 실측·준공 검수를 마쳤다는 뜻으로 공개 상태를 사용하지 않는다. 공개 경로와 배포 검증 결과는 [v21 공개 기록](../../../studies/real/bridge-v21/README.md)에서 확인한다.

## 같은 구도에서 재질 비교

왼쪽은 기본 사본, 오른쪽은 재질 보완 사본이다. [기본 카메라 기록](r1/city/renders/cameras.json)과 [재질 카메라 기록](r1/shaded/renders/cameras.json)에서 시선과 조명이 같은 여덟 구도를 골랐다. 이미지는 Blender 렌더다.

| 구도 | 기본 | 재질 보완 |
| --- | --- | --- |
| A1 교대와 비탈 | ![A1 기본 비탈](r1/city/renders/north-bank.png) | ![A1 재질 보완 비탈](r1/shaded/renders/north-bank.png) |
| A2 계단식 옹벽 | ![A2 기본 블록](r1/city/renders/a2-blocks.png) | ![A2 재질 보완 블록](r1/shaded/renders/a2-blocks.png) |
| A1 빗살형 보강재 | [기본](r1/city/renders/a1-ramp.png) | [재질 보완](r1/shaded/renders/a1-ramp.png) |
| A2 사면과 옹벽의 가림 | [기본](r1/city/renders/south-bank.png) | [재질 보완](r1/shaded/renders/south-bank.png) |
| A1 상공 | [기본](r1/city/renders/north-above.png) | [재질 보완](r1/shaded/renders/north-above.png) |
| A2 상공 | [기본](r1/city/renders/south-above.png) | [재질 보완](r1/shaded/renders/south-above.png) |
| A1 차선과 방음 골조 | [기본](r1/city/renders/north-lanes.png) | [재질 보완](r1/shaded/renders/north-lanes.png) |
| A2 차선과 중앙분리대 | [기본](r1/city/renders/south-lanes.png) | [재질 보완](r1/shaded/renders/south-lanes.png) |

기본 사본에는 [전체 선형](r1/city/renders/full-line.png), [A1 반대편](r1/city/renders/north-return.png), [A2 끝단](r1/city/renders/south-limit.png)도 있다. 재질 보완 사본에서는 위의 전경 외에 [A2 옹벽 정면](r1/shaded/renders/east-facing.png)과 [사면 주변을 포함한 구도](r1/shaded/renders/east-wide.png)를 비교할 수 있다. 적갈색 띠와 마름모가 비스듬한 구도에서 잘 보이지 않는 이유는 [옹벽 가림 분석](r1/sources/galhyeon-bank-visibility.json)에 정리했다.

## 위치와 형상을 정한 근거

- **평면과 폭**은 2024년 3월 카카오 로드뷰에서 확인한 이음·방호벽·차선, 양방향 촬영점 궤적, 도로명 구간 1591과 실폭도로 581, 과천시 도로시설물과 지적도를 대조했다. [선형 기록](r1/sources/galhyeon-approach-review.json)에는 좌표를 확인한 65곳 중 실제 화면을 판독한 31곳과 축 계산에 사용한 53곳이 구분돼 있다. 차로 간격 3.6m는 2024년 4월 설계도를 참고한 가정이다. 복구 후 실제 경계와 프레임 간격은 재확인이 필요하다.
- **A1**은 2026년 4월·6월 삼현로 영상에서 본 [회색 비탈과 보강재](r1/sources/galhyeon-west-bank-review.json)를 참고했다. 양쪽 사면을 기존 지표 삼각형에 맞췄다. 컨테이너와 자재에 가려진 하단, 배수로와 내부 성토는 확인하지 못했다.
- **A2**는 [과천시의 2026년 4월 사진](https://www.gccity.go.kr/portal/newsList/view.do?idx=2046&mId=0301140000)과 6월 거리 영상에서 계단식 두겁, 회색 블록, 적갈색 무늬를 대조했다. [왼쪽 사면](r1/sources/galhyeon-east-bank-review.json)은 지표에 맞춰 연결했다. 기존 9단 아래에 보완한 11단의 수와 높이는 추정이다. 오른쪽 사면과 교대 내부는 보류했다.
- **표고**는 EPSG:5186의 동쪽 198450m, 북쪽 534750m를 원점으로 하고 기준 표고 55m를 뺀 높이를 사용한다. [종단 검토](r1/sources/galhyeon-grade-review.json)에서 두 교대의 모형 높이를 유지하고 약 0.96% 경사를 연장했다. 추정 교면과 지면의 차이를 실제 통과 높이나 안전 판단에 사용할 수 없다.
- **재질**은 [Poly Haven](https://polyhaven.com/license)의 잔디·돌·회색 미장·콘크리트 포장·아스팔트 자료를 썼다. [텍스처 해시](r1/sources/pbr.sha256)와 [셰이더 구성](r1/sources/galhyeon_bank_materials.py)을 보존했다. 풀과 흙의 경계, 마모와 색 분포는 시각적 추정이다.

## 수치 검사와 남은 대조

[입력 형상](r1/geometry.json)의 각 끝 0~25m를 5m 간격으로 대조했다. [수치 검사](r1/audit.json)에서 포장면과 기존 교량의 이음, 차선, 골조, 사면 접지를 확인했다. 포장면은 581 안에 있고 사면을 포함한 전체 투영 중 A1 약 196.55㎡와 A2 약 219.63㎡는 581 밖에 있다. [저장 후 GLB 검사](r1/city/export-audit.json)는 추가 부품의 위치·면·재질·UV를 비교한 기록이다.

접속부의 수치 검사가 통과해도 기존 교량 아래 다섯 위치는 계속 확인해야 한다. P3·P12 오른쪽은 하천길, P6 왼쪽은 조경 보행면과 보행선, P5 양쪽은 과천시 차도면 자료와 겹친다. 양끝 25m의 절단면은 검토 범위의 끝이다. 이 50m를 교량 조서의 교장 530m에 더하지 않는다.

이 폴더에서 `python3 -B check.py --inspect`를 실행하면 [검사기](check.py)가 파일을 쓰지 않고 원본 해시, 접속부 자료, 렌더 기록과 단독 뷰어의 31개 그룹을 대조한다.
