"""2026-12-15 visual comparison with the public links in map.json.

The XY anchor and azimuth of each *zone* are estimates from the image
relative to the municipal footprint centroid, never a new building outline.
Dimensions are in metres. Positive rotations are CCW from east. A dark
repeated grid denotes the appearance of a panel, not its electrical function.
"""
from typing import NamedTuple


class Zone(NamedTuple):
    kind: str
    x: float
    y: float
    angle: float
    width: float
    depth: float


def core(x,y,a=0,w=6,d=4.2):
    return Zone('core',x,y,a,w,d)


def strip(x,y,a,w,d):
    return Zone('panel',x,y,a,w,d)


def grid(x,y,a,w,d):
    return Zone('lattice',x,y,a,w,d)


def fan(x,y,a,w,d):
    return Zone('fans',x,y,a,w,d)


def deck(x,y,a,w,d):
    return Zone('deck',x,y,a,w,d)


def ring(x,y,a=0,w=9):
    return Zone('circle',x,y,a,w,w)


survey={}


def observed(key,note,*zones,face='Roof2'):
    key=f'B_{key}'
    assert key not in survey and zones
    survey[key]=dict(note=note,zones=list(zones),finish=face)


# 오르투스. The long arm is diagonally NE, not an east-west slab.
for k in (11933,11934):
    observed(k,'남서쪽 꺾임부 양쪽에 짧은 패널과 북동 방향의 긴 패널이 보인다.',
             core(-6,-4,-45,6,5),core(9,10,45,6,5),
             strip(-14,-7,-45,10,4),strip(-4,-17,-45,6,4),strip(8,3,45,18,3.8))
observed(11935,'긴 대각선 패널은 중간에서 끊기고 남서쪽 날개 끝에 짧은 띠가 있다.',
         core(-9,-7,-45),core(9,10,45),strip(-17,-12,-45,10,3),strip(1,-4,45,9,3.5),
         strip(12,7,45,17,3.8))
observed(11936,'일자형 남동 가장자리에 긴 패널 띠와 밝은 양 끝단이 보인다.',
         core(-11,-6,45),core(9,15,45),strip(1,-3,45,31,4.5))

# 리오포레. Double slabs, single slabs and L-shaped towers differ.
for k in (12457,12459):
    observed(k,'남측 가로 패널 띠와 북쪽 중앙의 밝은 돌출부가 보인다.',
             core(0,4,0,7,6),strip(0,-1.5,0,24,6),face='Roof0')
for k in (12461,12463,12460):
    observed(k,'길게 이은 두 지붕에 각각 직사각 패널 띠와 작은 북측 돌출부가 보인다.',
             core(-14,5),core(14,4),strip(-14,-1,0,21,6),strip(14,-2,0,23,5.8),face='Roof0')
for k in (12458,12462):
    rows=3 if k==12462 else 2
    observed(k,'남쪽의 긴 띠와 서쪽 세로 날개를 따라 나뉜 짧은 패널 열이 보인다.',
             core(-2,0,90,6,5),strip(3,-8,0,18,5.7),
             *[strip(-5.7,5+4.6*j,0,6.3,3.4) for j in range(rows)],face='Roof0')

# 라비엔오. Open white frames have visible slots, distinct from dark arrays.
observed(10814,'서쪽 날개 위에 길이가 다른 두 패널 구역, 동단에 밝은 옥탑이 보인다.',
         core(-9,8,-28,8),core(12,0,62),strip(-17,7,-28,8,5),strip(-3,-.5,-28,14,3.5))
observed(10820,'서쪽 날개의 짙은 패널 구역과 꺾임부 안쪽 밝은 옥탑이 보인다.',
         core(-19,14,-28),core(16,-4,62),strip(-22,7,-28,7,5),strip(-5,-2,-28,22,5))
observed(10819,'동쪽 날개에 나뉜 짙은 패널, 서쪽은 밝은 바닥이다.',
         core(-11,8,-28),core(6,1,63),strip(14,0,63,16,4),strip(17,10,63,5,4))
observed(10818,'밝은 지붕과 안쪽 두 돌출부가 보인다. 뚜렷한 패널은 판독되지 않았다.',
         core(-9,7,-29,8),core(8,0,63))
for k in (10817,10821,10822):
    observed(k,'흰색 격자 프레임이 ㄴ자 지붕의 남쪽과 북서쪽 끝에 따로 있다.',
             core(-2,1,22,7,6),grid(1,-6,22,24,5),grid(-7,9,22,12,6),face='Roof0')

# 르센토
observed(11691,'남북으로 긴 밝은 동측 날개와 그 안쪽의 옥탑이 보인다.',
         core(10,12,60),core(-6,-7,-30))
observed(11692,'동쪽 날개 바깥을 따라 가늘고 긴 패널 띠가 있다.',
         core(2,0,60),strip(8,1,61,23,3.5))
observed(11693,'밝은 지붕과 중앙 접합부 돌출 구조가 보인다.',core(2,1,61,8,5))
observed(11694,'서쪽의 긴 패널 띠, 북측 돌출부 두 곳이 보인다.',
         core(-10,8,-28),core(9,0,61),strip(-8,1,-28,20,4))
observed(11695,'꺾임부 남동 가장자리에 짧은 패널 구간만 보인다.',
         core(-10,8,-28),core(9,0,61),strip(9,-8,-28,11,3.5))
observed(11696,'남서쪽 긴 날개에 옥탑 두 곳과 동단의 짧은 날개가 보인다.',
         core(-14,9,-28,9,5),core(12,-4,-28,7,4))

# 벨라르테
observed(11452,'판상형 지붕의 북동 측에 간격을 둔 두 옥탑이 보인다.',
         core(-10,13,-39,8,6),core(13,-7,-39,8,6))
observed(11453,'북서쪽 긴 패널 띠와 남쪽 꺾임부 안쪽 옥탑이 보인다.',
         core(-6,10,-39),core(11,-8,-63),strip(-8,5,-39,26,5))
observed(11454,'동남 가장자리에 두 패널 구역, 북서쪽 밝은 돌출부가 보인다.',
         core(-15,11,-28,8,5),core(11,-2,-37),strip(1,-4,-39,14,5),strip(13,-14,-39,9,5))
observed(11455,'북서와 북동 날개에 각각 밝은 옥탑이 있고 지붕은 대부분 비어 있다.',
         core(-12,9,-28,8,5),core(10,-3,-39,7,5))
observed(11456,'작은 ㄴ자형 지붕의 안쪽에 밝은 돌출부가 보인다.',core(1,1,53))

# 그랑레브
for k in (11959,11960):
    observed(k,'긴 남서쪽 가장자리에 떨어진 패널 네 묶음이 보인다.',
             core(-12,12,-45),core(9,-8,-45),
             *[strip(x,x*-1-7,-45,5.7,3.7) for x in (-18,-11,-4,3)])
for k in (11955,11957,11958):
    observed(k,'흰 사각 테두리 안에 패널 두 묶음과 북동 방향 옥탑이 있다.',
             core(5,4,45,7,5),strip(-7,0,-45,5,4),strip(-2,-5,-45,5,4))
observed(11956,'짧은 대각선 패널 한 줄과 안쪽 돌출부가 보인다.',
         core(1,2,-45),strip(-1,-4,-45,14,2.6))
observed(11954,'남동측 판상동의 두 돌출부와 짧은 패널 구역이 보인다.',
         core(-9,12,-45),core(11,-8,-45),strip(-4,0,-45,7,3),strip(9,-13,-45,7,3))

# 린파밀리에
for k in (12675,12676):
    observed(k,'북동으로 뻗은 긴 지붕에 패널이 한 줄로 놓여 있다.',
             core(-13,6,-45),core(10,6,45),strip(9,-2,45,26,5))
for k in (12672,12673):
    observed(k,'북동쪽 날개 끝 부분에 짧은 패널이 있고 남서쪽은 비어 있다.',
             core(-9,1,-45),core(8,3,45),strip(14,3,45,9,5))
observed(12674,'기울어진 서쪽 날개에 간격을 둔 패널 두 묶음과 옥탑이 보인다.',
         core(-7,10,-45),core(7,-5,-45),strip(-6,3,-45,7,5),strip(2,-5,-45,7,5))

# 제이드자이. No regular solar grid identifiable in either image.
for k in (10872,10877):
    observed(k,'긴 날개 두 곳에 밝은 코어가 보인다. 어두운 띠의 용도는 미확인이다.',
             core(-12,6,-45,6,5),core(9,2,45,7,5) if k==10872 else core(14,0,45,7,5))
for k in (10873,10878):
    observed(k,'긴 북서쪽 날개 상단과 동쪽 날개에 밝은 옥탑이 있다.',
             core(-10,9,-45),core(7,-4,45))
for k in (10874,10875,10876):
    observed(k,'짧은 두 날개의 안쪽 꺾임부와 밝은 옥탑이 보인다.',
             core(4,2,45,6,5))

# 포레드림
for k in (12361,12362):
    observed(k,'남측의 긴 패널 띠와 북측 중앙 밝은 옥탑이 있다.',
             core(0,2,-10,6,6),strip(0,-7,-10,22,4))
observed(12363,'중앙 옥탑의 동남쪽에만 짧은 패널 띠가 있다.',
         core(0,2,-10),strip(6,-6,-10,13,4))
for k in (12364,12365,12366):
    observed(k,'서쪽에 짙은 패널과 작은 옥탑이 모이고 동쪽은 비어 있다.',
             core(-13,1,-10,4,5),strip(-5,0,-10,11,5))

# 펜타원, from north to south. The west residences have two diagonal
# strips with a raised spine. The east towers differ in plant placement.
for k in (12398,12399,12400,12401):
    east=k in (12398,12400)
    observed(k,'중앙의 긴 옥탑과 '+('북동·남서에 나뉜 패널' if east else '남서쪽 패널과 남동 가장자리의 짧은 띠')+'이 보인다.',
             core(0,0,-60,12,5),strip(-6,-3,-60,10,5),
             strip(7,6,-60,10,5) if east else strip(4,-10,30,10,4),face='Roof0')
observed(12396,'E동 북서쪽 두 설비군, 동쪽 패널 띠와 밝은 남동 덮개.',
         fan(-9,11,0,6,7),fan(0,11,0,6,7),core(-4,-3,90,6,4),
         strip(10,8,0,10,16),strip(-5,-11,0,16,6),core(10,-8,0,8,12),face='Roof1')
observed(12395,'D동 패널은 북쪽과 남쪽으로 나뉜다. 서쪽 팬 두 곳과 동쪽 어두운 구역이 있다.',
         fan(-13,10,0,5,6),fan(-13,-10,0,5,6),core(-3,3),
         strip(3,11,0,23,6),strip(0,-7,0,16,13),deck(12,-2,0,6,12),face='Roof0')
observed(12394,'C동 북쪽을 넓게 덮는 격자와 남서쪽의 설비가 보인다.',
         fan(-5,-10,0,10,4),core(-3,1,0,5,4),strip(0,8,0,23,8),
         strip(7,-2,0,8,10),strip(-10,-1,0,4,9),deck(7,-10,0,7,5),face='Roof1')
observed(12393,'B동 남쪽의 팬 열과 모서리 사각부, 서쪽의 작은 돌출부가 보인다.',
         fan(-4,-13,0,12,5),deck(8,-13,0,8,5),core(-9,3,90,8,4),
         strip(3,4,0,17,23),strip(-7,12,0,7,5),face='Roof0')
observed(12392,'A동은 남동쪽에 길게 모인 팬과 중앙의 작은 돌출부가 보인다.',
         fan(8,-7,90,12,5),core(-6,0,0,6,4),strip(-6,10,0,11,7),
         strip(-4,-10,0,13,6),strip(7,5,0,6,6),deck(7,12,0,8,5),face='Roof1')
observed(12397,'G동은 중앙 밝은 ㄴ자 옥탑과 동쪽 두 팬 묶음, 서쪽 격자가 보인다.',
         core(-6,2,90,10,5),core(0,-2,0,6,4),fan(13,6,90,13,6),fan(5,-10,0,6,5),
         strip(-16,0,0,9,27),strip(0,11,0,18,6),strip(-5,-10,0,12,6),face='Roof0')
observed(12307,'RFHIC 동쪽 지붕에 세 가로 띠, 북서 모서리에 쌍팬 두 세트. 서쪽 날개 패널은 남쪽에 치우친다.',
         fan(1,18,0,13,6),core(1,7,0,14,10),strip(22,17,0,16,5),
         strip(22,6,0,24,8),strip(22,-6,0,24,8),strip(-27,-18,0,16,6),
         strip(-32,-8,0,7,12),core(-27,16,0,9,5),face='Roof0')

# Northwest offices. Use the visible gathering of fans and cabinets rather
# than extrapolating the covered podium across adjoining privately owned lots.
observed(12292,'어반허브는 중앙의 긴 안뜰을 두고 북쪽에 두 줄, 남쪽 양 끝에 두 패널 구역이 있다.',
         strip(-34,39,15,49,10),strip(15,52,15,46,10),
         strip(-20,-49,15,30,10),strip(24,-38,15,28,10),
         core(-33,12,105,27,8),core(21,33,15,23,10),
         deck(-46,6,105,35,8),deck(37,17,105,18,10),
         core(-7,-31,15,24,6),face='Roof0')
observed(12971,'휴온스는 북서쪽 두 팬 묶음, 동쪽 통로, 서쪽 옥탑과 남쪽에서 중앙을 감싸는 패널이 보인다.',
         fan(-13,10,15,17,6),core(-11,0,15,11,10),strip(-7,-10,15,29,7),
         strip(1,4,15,9,22),deck(13,5,15,8,25),core(21,-3,15,5,7),face='Roof0')
observed(12732,'E타워에 짙은 패널 세 구역과 가운데 두 사각 구조, 남동 설비군이 보인다.',
         core(-6,1,-17,6,7),core(4,-2,-17,7,7),strip(-14,3,73,19,6),
         strip(12,-3,73,15,9),strip(0,-12,-17,11,7),fan(10,-15,-17,7,4),face='Roof0')
observed(12651,'디엠은 남쪽 중앙 정사각형에 가까운 패널, 동측 설비 열과 서쪽의 긴 빈 구역.',
         strip(0,-9,-17,16,14),deck(-11,4,73,24,7),core(13,-1,-17,5,7),
         fan(10,-13,73,8,5),face='Roof2')
observed(13454,'GF는 남서쪽 쌍팬과 남쪽에 분리된 패널 두 열, 중앙에 밝은 장방형 설비가 보인다.',
         fan(-14,-8,-17,7,6),strip(-3,-12,-17,12,8),strip(8,-14,73,12,6),
         core(-3,2,-17,23,7),deck(-10,11,73,6,4),face='Roof0')
observed(12151,'케이사인 동쪽은 구획한 테라스, 서측 중앙에 패널과 양끝 설비가 보인다.',
         core(-9,12,-17,6,7),strip(-7,0,73,12,6),core(-11,-10,-17,6,6),
         deck(5,1,73,29,10),face='Roof2')
observed(12832,'금강공업 북쪽 긴 띠와 중앙·남서의 두 패널 면, 남동쪽 사각 구역이 보인다.',
         strip(1,12,-17,25,4),strip(5,1,-17,19,10),strip(-12,-7,73,15,7),
         fan(-12,8,73,9,5),deck(6,-11,-17,10,7),face='Roof0')
observed(12811,'광동과천타워는 북측 패널과 동쪽 팬 열, 남쪽의 밝은 돌출부 두 곳이 보인다.',
         strip(0,9,-17,17,6),fan(13,3,73,11,4),core(-11,-9,-17,4,6),
         core(-5,-9,-17,5,5),deck(-2,0,-17,17,4),face='Roof1')
observed(12551,'크리에이션타워는 안쪽 녹지와 길게 꺾이는 서쪽 날개의 격자, 남쪽 끝의 두 팬이 보인다.',
         strip(-20,15,-64,18,9),strip(-10,-2,-64,15,9),strip(1,-18,-56,15,10),
         fan(9,-28,-57,7,9),deck(8,2,-16,10,10),strip(-3,15,-60,14,7),face='Roof0')
observed(12851,'DX타워 중앙 패널, 북쪽 개방 격자, 남쪽 팬 열과 동쪽 흰색 테두리를 참고했다.',
         strip(0,0,-16,20,8),grid(-5,12,-16,32,7),fan(-1,-11,-16,25,7),
         grid(-21,0,74,25,7),core(20,-5,74,22,6),face='Roof0')
observed(13591,'렉서 지붕의 양측 긴 패널 두 줄과 그 사이의 짧은 면, 남쪽 돌출부가 보인다.',
         strip(-11,4,65,22,5),strip(10,0,65,25,5),strip(0,1,-24,10,6),
         core(0,-8,-24,10,4),deck(0,10,-24,10,5),face='Roof2')
observed(12211,'어반프라자는 짧은 패널 띠 두 곳과 밝은 옥탑, 남동 모서리 네모난 구역이 보인다.',
         strip(0,7,-27,11,5),strip(1,-3,-27,8,5),core(-5,1,-27,4,5),
         deck(3,-9,-27,5,4),face='Roof0')
observed(13171,'아이플렉스 동측 세로 패널 묶음과 북서쪽 설비 구역을 참고했다.',
         strip(11,6,-20,8,6),strip(8,-2,-20,8,6),strip(5,-10,-20,8,6),
         strip(-6,-7,-20,8,5),core(-11,8,-20,10,7),fan(1,13,-20,7,5),face='Roof0')
observed(11671,'테라스 원은 서쪽의 긴 패널과 중앙 남쪽 두 밝은 구조, 동쪽 식재 구역이 보인다.',
         strip(-10,2,-11,16,6),core(-3,-7,-11,8,3),core(9,-7,-11,5,4),
         deck(11,3,-11,7,9),face='Roof1')
observed(11831,'M타워의 남쪽 식재 구역과 내부를 나누는 밝은 포장, 양측 구조를 참고했다.',
         core(-16,2,-11,5,8),deck(-1,-1,-11,23,8),core(12,2,-11,5,6),face='Roof1')

# Sites with apparent construction or a difficult registration in the current imagery.
held={
    'B_14011':'촬영 당시 공사 중으로 보이며 완성 지붕을 확인할 수 없다.',
    'B_14092':'지붕 대신 골조와 공사 장비가 보인다.',
    'B_14091':'공사 중으로 보이는 지붕이라 확정하지 않았다.',
    'B_14351':'어두운 방수면과 크레인이 보이지만 준공 후 설비는 불명확하다.',
    'B_13072':'사진에서 다른 저층 건물과 경계를 확실히 나누기 어렵다.'
}

# Rechecked both aerial providers against the municipal perimeter. Central
# equipment slots on the schools interrupt what looked like a single panel.
observed(12454,'서측 두 줄과 동쪽 분절된 짙은 패널, 중앙의 두 큰 배열과 사이의 밝은 설비열, 남측 흰 프레임이 보인다.',
         strip(-47,20,-12,25,8.4),strip(-48,-.6,-12,28,8.2),
         strip(-14,4.4,-12,13,16),fan(-4,2.4,-12,3.5,16),
         strip(12,-1,-12,24,16),grid(.5,-11.5,-12,47,8),
         strip(43,-6.5,-12,18,8.2),core(55,-8,-12,4.3,7.7),strip(62,-10,-12,6,7),
         strip(49,-20,-12,29,8),face='Roof0')
observed(11411,'북서쪽 큰 패널 면, 북동쪽 두 단의 사각 배열과 남쪽 두 줄, 가운데 연결부의 작은 직사각형 설비군을 구분했다.',
         strip(-15,25,-27.4,21,24),
         strip(14,16,-27.4,17,3.6),strip(10,8,-27.4,17,6.2),
         strip(31,1.2,-27.4,12,5.2),strip(32,-7.3,-27.4,21,7.2),
         core(11,-3,-27,7.4,4.3),fan(5,-10,-27,6,6),
         strip(-17,-16,-27.4,27,4.6),strip(-20,-23,-27.4,45,7.5),
         strip(15,-32,-27.4,24,8.4),face='Roof0')
observed(11751,'흰 지붕 남측에 길이가 다른 세 줄의 패널, 북서쪽 분리된 직사각 배열과 북동쪽 작은 옥탑이 보인다.',
         strip(-1,15,-27,18,12),core(17,6,-27,7.2,4.4),
         strip(3,-8.6,-27,20,3.4),strip(-3.6,-11,-27,29,3.4),
         strip(-6,-16,-27,28,3.4),face='Roof0')
observed(3114,'밝은 지붕 북동 끝의 짙은 사각 단차와 안쪽의 작은 흰 돌출부가 보인다. 안테나 세부 형상은 판독하지 않았다.',
         core(8.6,3,-32,6.2,4.7),face='Roof0')

# Second pass over the nine large sites with a previous schematic Aerial
# layer. Replaces that layer completely, including any broad panel strip
# where an updated comparison shows a light equipment row instead.
def garden(x,y,a,w,d):
    return Zone('garden',x,y,a,w,d)


def vent(x,y,a,w,d):
    return Zone('vent',x,y,a,w,d)


# Prism Square. Both providers now show the complete pair of roof plates
# on each property. These estimates fit the upper polygons of prism.TOWERS,
# avoiding the lower links and, on Square 2, the projecting rear deck.
observed(12251,'두 옥탑과 각 동의 짙은 패널 두 줄, 남동쪽 ㄱ자 모양의 녹지를 비교했다. 저층 연결부는 비워 두었다. 패널 수와 폭은 근사치다.',
         core(-21,9,62.2,24,12),core(13,-7,62.2,24,12),
         strip(-42.6,6.1,-27.8,17,5.6),strip(-36.2,18.2,-27.8,17,5.6),
         strip(28.7,-16.6,-27.8,17,5.6),strip(35.6,-3.4,-27.8,17,5.6),
         deck(-31.6,5.6,62.2,12,2.2),deck(23.4,-4.9,62.2,19,2.3),
         garden(19.8,-35.6,-27.8,22.8,6.7),garden(33.3,-30.7,62.2,13.3,4.4),face='Roof1')
observed(12252,'완공 후 항공영상에서 두 타워의 긴 밝은 옥탑과 양 끝의 짙은 패널 띠, 북쪽 설비 두 묶음씩을 확인했다. 북서쪽 타워의 넓은 녹지와 남동쪽 타워의 작은 녹지는 각각 두 구역으로 구분했다. 통풍구와 팬의 세부 형태는 추정이다.',
         core(-22.3,8,62.63,23,10),strip(-31.7,-10.3,-27.37,19,3.6),strip(-12.1,27.5,-27.37,18.7,3.6),
         vent(-18.9,24,-27.37,6.8,4.5),fan(-11,20.1,-27.37,6.6,4.2),
         garden(-28.9,13.6,62.63,16.8,4.6),garden(-13.8,5.8,62.63,16.8,4.6),
         core(16.4,-12.1,62.63,23,10),strip(6.9,-30.3,-27.37,19,3.6),strip(26.5,7.5,-27.37,18.7,3.6),
         vent(19.7,4,-27.37,6.8,4.5),fan(27.6,.1,-27.37,6.6,4.2),
         garden(11.3,-3.6,62.63,10.2,3.5),garden(26.3,-11.3,62.63,10.2,3.5),face='Roof0')


# Sangsang Xi drawings A31-008, A31-021 and 022. Upper roof levels
# are defined in the shared envelope model in apps/blender/sangsang.py.
observed(11853,'A동과 B동의 옥탑 및 패널 배열, B동 북동쪽 H 표식, 중간 3층 정원의 유리 채광부를 지붕 평면과 준공 사진에 맞춰 나눴다.',
         strip(11.297,-49.318,-16.45,48.2,5.9),
         strip(13.421,-42.125,-16.45,48.2,5.9),
         strip(-4.849,-28.076,-16.45,5.8,5.3),
         core(2.897,-27.444,-16.45,7.0,9.8),
         strip(33.034,-39.262,-16.45,12.6,5.3),
         ring(36.591,26.107,-16.45,9.8),
         grid(12.958,33.293,-16.45,36.7,6.0),
         strip(3.188,15.742,-16.45,28.0,5.55),
         strip(3.298,23.529,-16.45,23.7,5.6),
         strip(32.689,7.031,-16.45,6.6,5.6),
         strip(34.813,14.224,-16.45,6.6,5.6),
         strip(-52.749,12.395,13.55,23.6,4.65),
         strip(-56.125,18.97,13.55,26.0,4.65),
         core(-34.114,18.654,13.55,6.8,11.0),
         strip(-19.835,20.402,13.55,11.25,4.75),
         strip(-22.113,26.809,13.55,11.25,4.75),
         grid(-46.268,31.168,13.55,49.0,6.5),
         grid(14.354,-7.888,-16.45,33.4,15.45),face='Roof1')
observed(12412,'남쪽 긴 패널과 위쪽 두 짧은 구역, 북동쪽 ㄴ자 팬 배열과 패널 두 묶음, 서측 세로 녹지색 면을 구분했다.',
         strip(-13,-46,-17,72,6),strip(-29,-34,-17,17,4.2),strip(11,-46,-17,18,4.2),
         strip(-27,33,-17,12,7),strip(-16,23,-17,8,6),core(-14,32,-17,8,5),
         strip(27,23,0,7,7),strip(37,23,0,7,7),
         fan(34,13,0,15,5.3),fan(50,24,-17,5.6,15),
         Zone('turf',-21,-3,73,34,10),deck(3,24,-15,14,8),face='Roof1')
observed(12091,'서측의 긴 짙은 배열과 북·동쪽 장비열, 꺾인 외곽 정원을 구분했다. 스퀘어가든의 안쪽 벽은 영상상 추정이며 모형 지표면 아래의 지하층은 생략했다.',
         strip(-34,-9,105,56,16.6),core(-18,11,15,9,8),
         vent(1,16,15,22,9),core(24,18,-10,4.5,8),
         vent(16,-14,80,24,8),core(21,5,-10,7,4),
         garden(21,-35,-13,14,9),garden(32,28,-10,9,13),garden(-14,26,15,24,5),face='Roof1')
observed(11551,'북쪽 타워는 녹지 테두리와 중앙 두 패널, 서측 H와 두 줄 팬, 남서쪽 두 긴 배열로 보인다. 동쪽 테라스는 2층 높이로 추정했다.',
         strip(-29,-28,-38,39,8),strip(-23,-19,-38,39,8),
         strip(-23,-3,-38,9,12),strip(-5,20,-38,10,9),
         strip(-4,-9,-38,9,8),strip(2,0,-38,9,8),
         core(-12,9,-38,10,7),ring(-23,17,-38,9),
         fan(-31,8,-38,10,4),fan(-36,0,-38,10,5),
         garden(-3,35,-38,21,6),garden(19,16,52,30,5),
         garden(45,-9,-38,20,10),face='Roof1')
observed(11552,'남쪽 타워의 남서 면을 따른 패널열, 서쪽 H 표식과 설비군, 동쪽 코너 배열, 북동편 녹지를 분리했다. 수변 날개 옥상은 2층 높이로 추정했다.',
         strip(-24,17,-38,17,10),ring(-34,8,-38,9),
         fan(-41,0,-38,7,6),fan(-32,-9,-38,15,5),
         strip(-24,-1,-38,12,8),core(-10,-8,-38,9,7),
         strip(3,-17,-38,11,9),fan(16,-23,-38,8,5),
         strip(-4,-30,-38,54,10),strip(21,-34,-38,16,9),
         strip(30,-22,52,12,8),garden(-1,6,-38,24,4.5),garden(23,34,83,40,11),face='Roof1')
# A Tower. The underlying typical floor plate is inset from the retail wing.
observed(11272,'실제 고층부 폭에 맞춰 가운데 긴 패널열과 북측 별도 배열, 양 끝 옥탑, 동쪽 ㄱ자형 설비군과 남동쪽 원형 표식을 나눴다.',
         strip(-9.783,-0.312,-31.105,53,9),
         strip(3.215,6.327,-31.105,34,10),
         core(-37.146,17.248,-31.105,7,6),
         core(17.911,-15.387,-31.105,6,6),
         fan(23.762,-7.238,-31.105,11,5.1),
         fan(29.416,-16.255,58.895,11,5),
         ring(18.827,-26.451,-31.105,10),
         garden(-33.966,4.129,-31.105,16,5),face='Roof0')
observed(12092,'기존 추정 패널을 제거했다. 서쪽 긴 밝은 설비열과 중앙의 나뉜 돌출부, 동쪽 외곽의 어두운 녹지색 띠를 구분했다.',
         core(-16,20,-54,11,8),vent(-6,8,-54,9,5),
         vent(3,-3,-54,13,7),core(16,-21,-54,9,8),
         vent(-7,-13,-54,21,7.4),garden(8,11,-54,24,7),
         garden(23,-8,-54,17,7),face='Roof0')
observed(11711,'남서측 패널의 꺾인 끝과 북서측에 나란한 두 팬 열, 동쪽 밝은 작은 설비와 테라스가 보인다.',
         strip(-10,1,-31,39.2,13),strip(-13,-9,-31,23,4),
         fan(-18,20,-31,9,6.2),fan(-6,13,-31,14,6),
         vent(10,5,-31,13,5.7),deck(20,-9,-31,9,15),garden(22.25,-26.91,-31,9,6),face='Roof1')


# Small sites remain marked held in street-review when the street walls
# are obscured, even if both maps show an unambiguous roof.
observed(466,'녹청색 평지붕의 북동쪽 작은 패널 격자와 흰색 남서쪽 직사각 돌출부만 식별했다. 거리에서 보이는 앞 건물의 상호는 제외했다.',
         strip(2.12,3.85,-12,3.75,3.39),core(-1.42,-2.45,-12,4.24,2.68),face='Roof2')
observed(8144,'북서쪽에 길게 놓인 짙은 패널과 가운데 사각 돌출부, 남동쪽의 열린 구역을 구분했다. 도로에서 개별 벽은 식별되지 않았다.',
         strip(-5.2,7.67,-40,14.1,4.52),core(2.95,2.02,-40,4.16,5.32),
         deck(7.6,-7.83,-40,9.52,5.62),face='Roof0')
