# 갈현고가교 접속부 고도 대조 재현

2026년 12월 16일 [높이 대조 기록](../../galhyeon-grade-review.json)의 공개 관측자료다. [계산기](../../galhyeon_grade.py)의 A1·A2 중심 높이와 바깥 200m의 경사는 검토용 추정치다. 지붕·수관·차량에서 돌아온 레이저도 포함될 수 있다. 공개 반사점으로 실제 노면·기초·지반 높이나 통행 여유를 확정할 수 없다. 사본·지도·보행면·공개 웹에 이 자료를 자동 적용하지 않는다.

## 저장 범위

[목록과 SHA-256](manifest.json)은 각 보관 파일과 별도 자료의 출처·크기·지문을 기록한다. 자료의 무결성 비교와 관측값의 정확도 검증은 구분한다.

- [원조회 32건](responses.json)은 [NASA CMR](https://cmr.earthdata.nasa.gov/)이 반환한 ATL03 v007 관측 목록 기준이다. [추가 조회 21건](extra.json)은 궤도 1291을 북쪽 도시기준점 주변까지 넓힌 대조다. 각 항목의 URL은 [OpenAltimetry](https://nsidc.org/openaltimetry)에 날짜와 공간 범위를 지정한 무인증 공개 요청이다. SHA-256은 응답 본문 기준이다. NASA 원본 HDF5를 저장하지 않았다.
- [public.zip](public.zip)은 위 JSON 응답 53건과 당시 CMR 응답, OpenAltimetry 공개 API 명세, 지오이드 격자 두 구간만 담았다. 데이터를 반환하지 않은 요청도 그대로 남겼다. 요청 헤더·계정·쿠키·세션·작업 로그와 무관한 파일은 제외했다.
- 측정 자료는 NASA NSIDC DAAC의 [ATLAS/ICESat-2 L2A Global Geolocated Photon Data, Version 7](https://doi.org/10.5067/ATLAS/ATL03.007) 중 과천 일대 발췌다. [ATL03 설명](https://nsidc.org/data/atl03/versions/7)에 따른 WGS84 타원체고에서 [NGA EGM2008](https://github.com/OSGeo/PROJ-data/blob/master/us_nga/us_nga_README.txt)의 지오이드고를 빼 EPSG:3855에 근사했다. 국내 측량 수직기준과의 오프셋은 미검증이다. [PROJ 공개 격자](https://cdn.proj.org/us_nga_egm08_25.tif)의 첫 262,144바이트와 22,319,529번째 오프셋부터 161,417바이트만 보존했다. 바이트 범위는 0부터 세며 양끝을 포함한다.
- 조립 중에만 격자 색인과 블록 164를 원래 위치에 넣는다. 생성된 geoid.tif의 논리 길이는 80,585,622바이트다. 다른 블록은 비어 있으므로 다른 지역 표고 조회에 사용하면 안 된다.

## 실행

저장소 루트에서 실행한다. 자료 조회나 외부 다운로드를 하지 않는다. 수치 재현에는 Python 3.12 또는 3.13, 기존 GIS 패키지와 SciPy·Rasterio 캐시, 원래의 GIS 자료와 갈현고가교 전체 r1 GLB·메타데이터가 필요하다.

```sh
python3 -B packages/gis/source/galhyeon-grade/replay.py --check
uv run --offline packages/gis/source/galhyeon-grade/replay.py --public
```

첫 명령은 원본 기록·ZIP·개별 파일·공개 조회목록·외부 자료 지문 간의 일치를 검사한다. 두 번째 명령은 공개 응답과 지오이드에서 광자 집단, 주변 측량점과의 높이차, 교량 지붕 대조, 82개 측점의 지오이드고와 지형 격자·교차 지점을 다시 계산한다. 위성 자세 추정 오류 구간의 판독 결과는 기존 기록을 사용한다. 이 명령은 외부 자료 4건을 확인하지 않는다.

`python3 -B packages/gis/source/galhyeon-grade/replay.py --assemble /tmp/galhyeon-public`은 공개 입력만 새 폴더에 조립한다. 이미 존재하는 경로는 덮어쓰지 않는다. 외부 파일을 직접 합쳐 검사하려면 그 폴더에서 아래 네 항목의 파일명과 SHA-256을 모두 맞춘 뒤 `uv run --offline packages/gis/galhyeon_grade.py --raw-dir /tmp/galhyeon-public --check`를 실행한다.

## 별도 원본으로 전체 재현

사용이 허용된 원본 네 개가 별도의 비공개 폴더에 있을 때에만 다음 명령의 경로를 해당 폴더로 지정한다. 입력이 기록 당시의 SHA-256과 같아야 한다. 파일의 임시 참조만 만들고 기존 계산기의 `--raw-dir … --check`를 실행한 후 임시 조립본을 지운다.

```sh
uv run --offline packages/gis/source/galhyeon-grade/replay.py --external /path/to/local-originals
```

| 파일 | 출처와 용도 |
|---|---|
| notice.html | [NSIDC 2025-08-25 공지](https://nsidc.org/data/user-resources/data-announcements/user-notice-isolated-portions-icesat-2-release-7-data-contain-errors-photon-geolocation-and-heights)의 당시 본문이다. 동적 세션 관련 코드가 있어 저장하지 않았다. 재조회해도 본문 해시가 바뀔 수 있다. |
| gaps.xlsx | [Gibbons 외, ICESat-2 Technical References Table v4](https://doi.org/10.5281/zenodo.16944242)의 Rel007 Pointing Data Gaps 시트다. 185개 오류 시간대와 대조한다. 공지 발행일 이후의 관측에 대한 보증은 없다. |
| fab.tif | [University of Bristol FABDEM V1.2](https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/)의 N30E120–N40E130 ZIP 중 N37E126_FABDEM_V1-2.tif다. 사용 조건을 확인한 사본에서 해당 타일만 발췌한다. 당시 무압축 타일 범위는 356342028–370750826이며 SHA와 CRC32는 ZIP 내부 타일 기준이다. |
| gcuc.pdf | [과천도시공사 공개 LH 도면](https://www.gcuc.or.kr/File/Download/ad8b23ca3785298f54a4afb29e29e62d)의 2쪽과 대조했다. 별도 측점의 계획고를 교량 노면의 실제 높이로 사용하지 않았다. |

공지와 설계도는 전체 재현에서 당시 파일 지문을 대조하는 용도다. 동적 공지의 당시 원본을 확보하지 못하면 공개 자료 재계산까지만 검증한다. 해시가 다른 자료를 옛 결과와 합치지 않는다.
