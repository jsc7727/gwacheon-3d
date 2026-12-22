# 갈현고가교의 과천대로 횡단부

[교량만 3D로 보기](r2/J104-view.html) · [과천대로 위에 놓은 Blender 사본](r2/J104-packed.blend) · [교량 GLB](r2/J104-span.glb) · [충돌·투영 검사](r2/intersections.json)

**검토 단계다.** 2026년 12월 16일 현재 P6에서 P7까지 한 경간만 만들었다. [공개 지도](https://gwacheon-3d.gabialeo523.chatgpt.site/)는 기존 평면 표시를 사용한다. 새 교각·상판이 들어간 사본은 다른 경간과 연결되지 않으며 길 안내에 사용할 수 없다.

![과천대로와 두 방향 방음터널](r2/renders/overlook.png)

## 사본에서 확인한 부분

- [남쪽에서 본 하부](r2/renders/south.png) · [북쪽에서 본 하부](r2/renders/north.png) · [P6 표찰 방향](r2/renders/p6.png) · [P7 표찰 방향](r2/renders/beneath.png) · [차도 내부](r2/renders/lane.png)
- [카카오 2026년 6월 북서 방향](https://map.kakao.com/?panoid=1211729113&pan=304&tilt=0&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 P6, [반대쪽](https://map.kakao.com/?panoid=1211729113&pan=124&tilt=0&zoom=0&map_type=TYPE_MAP&map_attribute=ROADVIEW)에서 P7 글자를 읽었다. 양 끝의 원형 기둥 두 개씩과 나뉜 가로보, 양방향 강재 거더 여섯 줄, 가로보와 배수관을 비교했다. 방음판은 [과천시 복구 현장](https://www.gccity.go.kr/portal/newsList/view.do?idx=1179&mId=0301140000)과 [독립 단면](../galhyeon-section/README.md)을 바탕으로 바깥 면의 청색 띠와 투명한 윗부분을 나눴다.
- [촬영점 목록](r2/sources/galhyeon-viewpoints.json)과 [위치 추정값](r2/sources/galhyeon-span-fit.json)을 분리했다. 남·북 두 촬영점의 파노라마에서 동일한 기둥 중심을 가리키는 방위선을 교차했다. 같은 위치에서 회전한 화면은 시야 보정에만 썼다. 별도 촬영점에서 수평 방위각 오차가 최대 약 3°여서 위치가 확정된 것은 아니다.
- [도로 교량 조서](r2/sources/galhyeon-viaduct-sources.json)의 시설물 715366은 전장 530m, 13경간, 폭 31.8m다. 두 교각 열 사이의 추정치 65.64m를 조서의 최대 경간 65m로 제한했다. 해당 경간 길이는 미확인이다. 설계의 31.38m는 바깥 기둥의 축간 거리다. [기존 도로 도형](r2/sources/galhyeon-widths.json)의 50m를 상판 폭에 적용하지 않았다.
- [도시 사본 재열기](r2/reopen.json)에서 기존 435개 도형과 공용 표면 자료 31개를 확인했다. 교량 528개 부품의 삼각형 572,896개, 기둥 4개, 거더 받침 12곳을 검사했다. [제작값](r2/metadata.json)과 [파일별 해시](r2/bundle.json)를 기록했다.

## 공개 전 해결할 문제

1. 조서의 교고 7m와 사진에서 추정한 높이가 충돌한다. 모형에서 차도와 거더 사이 607개 표본의 최저 간격은 약 11.88m다. 이 값은 현장 형하공간이나 통과 가능 높이를 뜻하지 않는다. 해당 구간의 교면 종단고와 하부 도로 높이, 교각 치수를 확인해야 한다.
2. P6 왼쪽 기둥은 기존 조경 보행면과 약 2.37㎡ 겹치고 보도까지 여유가 약 8cm다. r2에서는 기둥 안쪽 보행면 약 2.38㎡를 잘라 2,560개 표본을 확인했다. 상부·하부 보행 경로는 아직 연결하지 않았다. [r1 화면](r1/renders/south.png)에서 도로 한가운데 보이던 나무를 포함해 교차부 가로수 33그루는 이 사본에서만 표시를 보류했다. 번호와 원래 위치는 metadata.json에 있다.
3. 삼현로의 사면·다른 교각과 과천대로2길 아치 통로는 구조가 서로 다르다. [하부 공사 기록](r2/sources/galhyeon-undercroft-review.json)은 교각 번호별 좌표가 아니다. 각 경간의 높이와 교대 경계, 옆면 연결, 진출입로, 실제 연결된 보행로부터 대조한다.
