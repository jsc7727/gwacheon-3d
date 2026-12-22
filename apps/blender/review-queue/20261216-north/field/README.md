# 과천대로12나길·12다길 사진과 후보 자료 · 2026-12-16

실제 화면에서 확인한 지점과 계산한 시선을 나눠 보관했다. 아래 지점의 도로 방위와 벽 이름은 해당 건물 기준이다. 사진과 로드뷰는 모델에 복제하지 않는다. 이번 사진은 공개 전 실물 대조에 사용하며, Blender 검수 및 공개 배포는 별도로 기록한다.

| 건물 | 사진에서 확인한 범위 | 남은 확인 |
| --- | --- | --- |
| B_12071 12다길 3 | [6월 북면](https://map.kakao.com/?panoid=1211808518&pan=143&tilt=-3&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에는 붉은 차양 위 영문 두 줄과 앞단의 메뉴·지점명, 유리 네 칸이 보인다. [6월 동면](https://map.kakao.com/?panoid=1211888047&pan=292&tilt=-11&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에는 3·5·2칸으로 나뉜 격자 유리와 입체 글자가 있다. [9·10·11월 게시물과 해시](daondang-evidence.json)도 대조했다. | [2024년 7월 시점](https://map.kakao.com/?panoid=1182604846&pan=233&tilt=-15&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 보이는 예전 상호와 신규 글자를 구분했다. 현수막의 작은 문구와 남측 설비는 미확인이다. |
| B_13274 12다길 6 | [북면](https://map.kakao.com/?panoid=1211808561&pan=239&tilt=-18&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 회색 벽돌·후퇴·좁은 창·배관과 주차부를 확인했다. | 인접한 다른 건물의 입면과 구분했다. 출입 동선은 정하지 않았다. |
| B_14034 12나길 9 | [북동쪽](https://map.kakao.com/?panoid=1211808516&pan=228&tilt=-20&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 사선은 2층과 3층에만 작은 가로창이 하나씩 있다. 흰 띠와 유리·수직관을 [상부 시점](https://map.kakao.com/?panoid=1211808514&pan=204&tilt=-31&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 구분했다. | 가려진 틈과 지붕 단면은 [위치 후보](panels-rays.json)와 별개로 남겼다. |
| B_14031 12다길 11 | [남면 박공](https://map.kakao.com/?panoid=1211805682&pan=3&tilt=-24&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 위쪽 두 칸과 어두운 띠 안 세 구간, 아래 상가의 두 칸과 다섯 칸을 비교했다. | [층별 근거](panels-evidence.json)와 간판 판독을 구분한다. |
| B_13531 12다길 16 | [미래하우징 The South](https://miraehousing.co.kr/index/view/5299099) 사진에서 우편함, 기둥의 16호 표찰, 난간, 창 분할과 모서리 보호대를 확인했다. [사진 파일별 해시](south-gallery.json) · [관찰 범위](south-evidence.json). | [6월 로드뷰](https://map.kakao.com/?panoid=1211805676&pan=355&tilt=-11&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에 보인 지붕과 패널은 촬영 시점을 구분했다. 북면의 귀속은 추정이며 지붕 단면은 추가 대조한다. |
| B_13431 12다길 19 | [입구](https://map.kakao.com/?panoid=1211808543&pan=151&tilt=-25&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 아치와 돌출부, [남면](https://map.kakao.com/?panoid=1211805664&pan=19&tilt=-20&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)의 루버와 아래로 굽은 창을 대조했다. | 인접 건물이 양옆을 가리고 옥상은 확인하지 못해 형상은 유지한다. |

[후보 해시](candidate.json)는 최초 작업본을 식별한다. 다른 제작 묶음이 쓰는 daondang과 lane12_panels의 공통 함수는 고정한다. 보완한 부분만 daondang_details와 lane12_details로 분리해 두 후보와 좌표·면·재질을 대조했다. 각 제작 사본은 그 안의 queue.json과 sources로 확인한다.
