"""Generate the detached outer approach meshes in district ENU metres.

No Blender, project or website writes. Supply --output with a new JSON file;
--check replays the numeric build without replacing an existing study.
"""
from __future__ import annotations
import argparse
import gzip
import hashlib
import json
from math import dist, hypot, isfinite, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INFRA = ROOT/'apps/blender/review-queue/infrastructure'
GIS = ROOT/'packages/gis'
SECTIONS = GIS/'galhyeon-extensions.json'
TIE = INFRA/'galhyeon-approach/r1/geometry.json'
REVIEW = GIS/'galhyeon-approach-review.json'
OUTPUT = INFRA/'galhyeon-extensions/r1/geometry.json'
ENDS = ('A1', 'A2')
SIDES = ((-1, 'Left'), (1, 'Right'))
MATERIALS = {
    'Asphalt':'Asphalt', 'Slab':'Slab', 'Pale':'Pale', 'White':'White',
    'Ochre':'Ochre', 'Zinc':'Zinc', 'Steel':'Steel', 'Tint':'Tint',
    'TunnelPanel':'Roof', 'TunnelGlass':'Glass', 'TunnelFrame':'Frame',
    'TunnelBlue':'Blue', 'TunnelSky':'Sky', 'TunnelZinc':'Zinc', 'TunnelPearl':'Pipe',
}
BAY = 2.5
SECTORS = 10


def check(ok, what):
    if not ok:
        raise ValueError(what)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def colour(linear):
    def srgb(v):
        return round(255*(12.92*v if v <= .0031308 else 1.055*v**(1/2.4)-.055))
    return '#'+''.join(f'{srgb(v):02x}' for v in linear[:3])


def mix(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def normal(a,b,c):
    u,v,w = (y-x for x,y in zip(a,b))
    x,y,z = (y-x for x,y in zip(a,c))
    return v*z-w*y, w*x-u*z, u*y-v*x


def fall(t):
    return -.02*max(t-.95,0.)


class Row:
    """Outer chainage increases at both ends. Offsets here are unsigned."""
    def __init__(self,end,section,d,side):
        self.end,self.sign = end,d
        self.s = section['s']
        self.c,self.v = section['center'],section['across']
        self.outer = section[side.lower()+'M']
        self.median = section['median'+side+'M']
        self.inner = self.median-.43 if end=='A1' and self.s>25 else 0.
        self.edge = self.outer-.16
        self.h = section[side.lower()+'GroundZ']
        self.mh = section[side.lower()+'InnerGroundZ']
        check(abs(hypot(*self.v)-1)<.002 and self.outer-self.median>=12.8, (end,side,self.s,'width'))
        check(dist(self.road(self.outer),section[side.lower()])<.001, (end,side,self.s,'outer'))
        check(self.medial>=.95, 'Invalid driving surface')

    @property
    def medial(self):
        return max(.95,self.inner)

    def xyz(self,t,h):
        return (self.c[0]+self.sign*self.v[0]*t,
                self.c[1]+self.sign*self.v[1]*t,self.c[2]+h)

    def road(self,t,dz=0):
        return self.xyz(t,fall(t)+dz)

    def arch(self,u):
        # Same twin-arc valley in A1 and shared apex in A2 as tie-in r1.
        # The A1 portals follow separate carriageways as the centre opens.
        start=self.median-.43
        if self.end=='A1':
            t=start+.055+(self.edge-start-.055)*u
            f=(.055+(15.69-.055)*u)/15.69
            z=5.84+2.05*(1-(2*f-1)**2)+fall(self.edge)*f
        else:
            t=start+(self.edge-start)*u
            z=5.84+2.05*(1-u*u)+fall(self.edge)*u
        return self.xyz(t,z)


class Mesh:
    """Indexed strips. Preserve the diagonal even when reversing the winding."""
    def __init__(self,end,side,d):
        self.end,self.side = end,side
        self.reverse = (end=='A1') != (d<0)
        self.groups,self.lookup = {},{}
        self.min_area = float('inf')

    def tri(self,label,material,a,b,c,flip=False):
        n=normal(a,b,c)
        area=.5*sqrt(sum(x*x for x in n))
        check(area>1e-9 and isfinite(area),(self.end,self.side,label,'collapsed triangle'))
        self.min_area=min(self.min_area,area)
        if self.reverse != flip:
            b,c=c,b
            n=tuple(-x for x in n)
        if material in ('Asphalt','White','Ochre','TunnelPanel'):
            check(n[2]>0, (self.end,self.side,label,'underside',n))
        key=(label,material)
        if key not in self.groups:
            self.groups[key]=dict(name=f'{self.end}_Ext_{self.side}_{label}_{material}',
                end=self.end,side=self.side,material=material,vertices=[],faces=[],
                category='canopy' if material.startswith('Tunnel') else 'surface')
            self.lookup[key]={}
        part=self.groups[key]
        table=self.lookup[key]
        face=[]
        for p in (a,b,c):
            if p not in table:
                table[p]=len(table)
                part['vertices'].append(p)
            face.append(table[p])
        part['faces'].append(face)

    def ribbon(self,name,mat,left,right,flip=False):
        a,b=left
        c,d=right
        self.tri(name,mat,a,b,d,flip)
        self.tri(name,mat,a,d,c,flip)

    def band(self,name,mat,p,q,profile,flip=False):
        a,b=profile(p),profile(q)
        for i in range(len(a)-1):
            self.ribbon(name,mat,a[i:i+2],b[i:i+2],flip)


def interval(p,q,f):
    if f==0:return p
    if f==1:return q
    r=object.__new__(Row)
    r.sign,r.end=p.sign,p.end
    r.c,r.v=mix(p.c,q.c,f),mix(p.v,q.v,f)
    for k in ('s','outer','median','inner','edge','h','mh'):
        a,b=getattr(p,k),getattr(q,k)
        setattr(r,k,a+(b-a)*f)
    return r


def pavement(g,p,q,opening):
    # At s=25 preserve all five exact points from the 25 m study. For A1
    # the median then separates: never pave the gap between the barriers.
    for label,mat,dz,flip in [('Pavement','Asphalt',0,False),('Soffit','Slab',-.635,True)]:
        def profile(r):
            return r.road(r.medial,dz),r.road(r.outer,dz)
        g.band(label,mat,p,q,profile,flip)
        a,b=p.road(p.inner,dz),p.road(p.medial,dz)
        c,d=q.road(q.inner,dz),q.road(q.medial,dz)
        if a!=b:g.tri(label,mat,a,b,d,flip)
        if c!=d:g.tri(label,mat,a,d,c,flip)
    for internal in (False,True):
        if internal and p.end=='A2':continue
        label='Inside' if internal else 'Outside'
        def fascia(r):
            t=r.inner if internal else r.outer
            return r.road(t),r.road(t,-.635)
        g.band(label+'Fascia','Slab',p,q,fascia,internal)
        if opening:continue
        # A vertical return ends at the drawn terrain. Never generate a
        # sloping embankment, pier or wall through an undercrossing.
        def return_edge(r):
            top=fascia(r)[1]
            ground=r.mh if internal else r.h
            return top,(*top[:2],min(top[2]-.015,ground-.09))
        g.band(label+'Return','Slab',p,q,return_edge,internal)
        # Where the model ground rises above the asphalt, finish the visible
        # cut on the inside of the 0.2 m clearance raster's boundary band.
        # Clip against the carriageway only. No outside bank is created.
        def level(r):
            x=r.inner if internal else r.outer
            return (r.mh if internal else r.h)-r.road(x)[2]
        if max(level(p),level(q))>-.10:
            def cut(r):
                edge=r.inner if internal else r.outer
                inside=edge+(.35 if internal else -.35)
                h=max(r.road(inside)[2]+.04,(r.mh if internal else r.h)+.12)
                return [r.road(inside),r.xyz(inside,h-r.c[2]),r.xyz(edge,h-r.c[2])]
            g.band(label+'Cut','Slab',p,q,cut,internal)


def markings(g,p,q):
    # Driveway centres use the same 3.60 m pitch as LCS-003. Dash phasing
    # comes from the inner 25 m, independent of any new sampling stations.
    for lane in range(4):
        style='Ochre' if lane==0 else 'White'
        name=('Inner','Divider1','Divider2','Shoulder')[lane]
        def paint(r):
            t=r.median+1.07+3.60*lane
            return r.road(t-.075,.006),r.road(t+.075,.006)
        a,b=paint(p),paint(q)
        if lane in (0,3):
            g.ribbon(name,style,a,b)
            continue
        for i in range(int(p.s//5),int(q.s//5)+1):
            left=max(p.s,i*5+1.225)
            right=min(q.s,i*5+3.775)
            if right-left<.002:continue
            def at(s):
                return [mix(x,y,(s-p.s)/(q.s-p.s)) for x,y in zip(a,b)]
            g.ribbon(name,style,at(left),at(right))


def barriers(g,p,q,covered):
    # Left and right median profiles join exactly at the A2 road crown.
    def median(r):
        lo,hi=r.inner,r.median
        z=fall(hi) if r.s>25 and r.end=='A1' else 0.
        return [r.road(hi),r.xyz(hi-.21,z+1.14),r.xyz(hi-.205,z+1.19),
                r.xyz(lo,z+1.19),r.road(lo)]
    g.band('Median','Pale',p,q,lambda r:median(r)[:3],True)
    g.band('MedianCap','Steel',p,q,lambda r:median(r)[2:4],True)
    if p.end=='A1':
        g.band('MedianBack','Pale',p,q,lambda r:median(r)[3:],True)
    if p.end=='A2':
        g.band('MedianStripe','Tint',p,q,lambda r:[
            r.xyz(r.median-.21*z/1.14+.004,z) for z in (.743,.923)],True)
    if covered:
        def barrier(r):
            x=r.edge
            z=fall(x)
            return [r.road(x-.61),r.xyz(x-.27,z+.41),r.xyz(x-.19,z+1.14),
                    r.xyz(x-.16,z+1.19),r.xyz(x+.16,z+1.19),
                    r.xyz(x+.14,z+1.14),r.road(x+.14)]
        for label,mat,a,b in [('Barrier','Pale',0,3),('BarrierCap','Zinc',3,5),('Outboard','Pale',5,7)]:
            g.band(label,mat,p,q,lambda r:barrier(r)[a:b])
        return
    # Open road. A folded steel profile on discrete posts, not a fictitious
    # continuation of the glazed enclosure beyond the last inside sample.
    g.band('Kerb','Pale',p,q,lambda r:[r.road(r.edge+t,z) for t,z in
        ((-.33,0),(-.30,.16),(.14,.16),(.14,0))])
    g.band('Rail','Zinc',p,q,lambda r:[r.road(r.edge+t,z) for t,z in
        ((-.13,.54),(-.233,.61),(-.166,.703),(-.233,.795),(-.13,.865))])
    for k in range(int(p.s//4)+1,int(q.s//4)+1):
        post(g,p,q,k*4,False,False)


def post(g,p,q,s,canopy,inner):
    # A short square-section upright. Centreline and base derive from these
    # two adjacent sections, including the cross-fall at the shoulder.
    half=.087 if canopy else .061
    def profile(r):
        x=r.median-.325 if inner else r.edge-(0 if canopy else .08)
        low=(0. if inner else fall(x))+(1.19 if canopy else .16)
        if canopy:
            high=r.arch(0 if inner else 1)[2]-r.c[2]-.02
            if inner:low+=fall(r.median) if r.s>25 else 0
        else:high=fall(x)+.878
        return [r.xyz(x+a,h) for a,h in ((-half,low),(-half,high),(half,high),(half,low),(-half,low))]
    a=interval(p,q,(s-p.s-half)/(q.s-p.s))
    b=interval(p,q,(s-p.s+half)/(q.s-p.s))
    label='InnerColumn' if inner else ('Column' if canopy else 'RailPost')
    g.band(label,'TunnelFrame' if canopy else 'Steel',a,b,profile)


def tunnel(g,p,q,last):
    # Shape inherited from the terminal r1 frame. Sample the envelope at
    # ten of the original forty subdivisions. All translucent sheets are
    # single skins, so no back-to-back coplanar optical layers are needed.
    def canopy(r):
        return [r.arch(i/SECTORS) for i in range(SECTORS+1)]
    g.band('Crown','TunnelPanel',p,q,canopy)
    for j in (2,5,8):
        def stringer(r):
            a=r.arch(j/SECTORS)
            return [(*a[:2],a[2]+offset) for offset in (-.02,-.158)]
        g.band('Stringer','TunnelFrame',p,q,stringer)
    def wall(r,h):
        lo=fall(r.edge)
        return r.xyz(r.edge,lo+1.19+(5.785-1.19)*h)
    single=p.end=='A1' and g.side=='Right' and p.s>157.8
    courses=('TunnelGlass',) if single else ('TunnelBlue','TunnelSky','TunnelGlass')
    for i,mat in enumerate(courses):
        u,v=(0.,1.) if single else (0,.25,.5,1)[i:i+2]
        g.band('Wall',mat,p,q,lambda r:[wall(r,v),wall(r,u)])
    for i in ((.2,.4,.6,.8,1) if single else (.25,.5,.75,1)):
        def seam(r):
            a=wall(r,i)
            return [r.xyz(r.edge+.031,a[2]-r.c[2]+dz) for dz in (.04,-.04)]
        g.band('Mullion','TunnelZinc',p,q,seam)
    g.band('Eave','TunnelZinc',p,q,lambda r:[wall(r,1),r.arch(1)],True)

    # The incoming 25 m already has a joint frame and column. Stop the last
    # frame inside the observation cut, never extrapolate another full bay.
    stations=[k*BAY for k in range(int(p.s//BAY)+1,int(q.s//BAY)+1)
              if k*BAY<last-.23]
    if q.s==last:stations.append(last-.105)
    for s in stations:
        if s<=25.18:continue
        a=interval(p,q,(s-.094-p.s)/(q.s-p.s))
        b=interval(p,q,(s+.094-p.s)/(q.s-p.s))
        g.band('Arch','TunnelFrame',a,b,lambda r:[
            (*v[:2],v[2]+.023) for v in canopy(r)])
        post(g,p,q,s,True,False)
        if p.end=='A1':post(g,p,q,s,True,True)


# Road 1591 offsets of the checked 2024-03 views, not inferred portal
# locations. Retain the exterior panels only inside checked ranges.
NOISE={
    'Left':(261.137395171,301.295760115,'1180280527','1180280500'),
    'Right':(288.413984329,373.411026346,'1180282407','1180270124'),
}


def acoustic(g,p,q,offsets):
    for centre in ([False,True] if g.side=='Right' else [False]):
        lo,hi,*_=NOISE[g.side]
        s,t=offsets
        if t<=lo or s>=hi:continue
        a=interval(p,q,max(0.,(lo-s)/(t-s)))
        b=interval(p,q,min(1.,(hi-s)/(t-s)))
        if b.s-a.s<.002:continue
        name='CentralScreen' if centre else 'OuterScreen'
        clear=g.side=='Left'
        def position(r,z,x=0.):
            if centre:return r.xyz(x,1.19+z)
            bend=0. if clear else .64*max(0.,(z-2.6)/1.95)**2
            return r.road(r.edge-.021-bend+x,z+.16)
        courses=([(0.,.48,'TunnelPearl'),(.48,1.25,'TunnelSky'),(1.25,2.10,'TunnelPearl'),
                  (2.10,4.55,'TunnelGlass')] if clear else
                 [(0.,2.15,'TunnelPearl'),(2.15,2.6,'TunnelBlue'),(2.6,3.3,'TunnelPearl'),
                  (3.3,3.96,'TunnelPearl'),(3.96,4.55,'TunnelPearl')])
        for z0,z1,mat in courses:
            g.band(name,mat,a,b,lambda r:[position(r,z0),position(r,z1)],centre)
        for z in ((2.9,3.75,4.55) if clear else (1.08,3.3,4.55)):
            g.band(name+'Seam','TunnelZinc',a,b,lambda r:[position(r,h,-.021) for h in (z-.045,z)],centre)
        heights=(0.,2.6,3.3,3.96,4.55)
        def rib(r):
            return [position(r,h,-.05) for h in heights]
        if b.s-a.s>.14:
            g.band(name+'Post','TunnelFrame',a,interval(a,b,.13/(b.s-a.s)),rib,centre)


def inspect_joint(g,row,original):
    check(row.s==25,'Incorrect joint')
    old=next(p for p in original['parts'] if p['name']==f'{row.end}_Pavement_{g.side}')
    match=[row.road(t) for t in (0.,.95,row.outer)]
    pavement=g.groups['Pavement','Asphalt']
    check(all(p in pavement['vertices'] for p in match),'Missing shoulder or break at 25m')
    errors=[min(dist(p,q) for q in old['vertices']) for p in match]
    check(max(errors)<1.e-9,(g.end,g.side,'wrong inherited pavement boundary',errors))
    return max(errors)


def align(section,ref):
    # Seven to nine decimals in the GIS review versus the original r1
    # coordinates on the first strip. Copy the actual seam without rounding.
    s=section.copy()
    for name,expected in [('center',ref['centre']+[ref['crownZ']]),('across',ref['across'])]:
        check(dist(s[name],expected)<.0001,(name,'tie-in'))
        s[name]=expected
    for name in ('leftM','rightM','medianLeftM','medianRightM'):
        check(abs(s[name]-ref[name])<.0001,(name,'sides'))
        s[name]=ref[name]
    return s


def make_side(end,d,side,sections,original):
    rows=[Row(end,s,d,side) for s in sections]
    check(all(a.s<b.s and dist(a.c,b.c)<10 for a,b in zip(rows,rows[1:])),(end,side,'ordering'))
    portals=[s['s'] for s in sections if side.lower() in s.get('portal',[])]
    check(len(portals)==1,(end,side,'one observation limit expected',portals))
    last=portals[0]
    g=Mesh(end,side,d)
    openings=[]
    for section,next_section,p,q in zip(sections,sections[1:],rows,rows[1:]):
        skip=section['crossing']
        if skip:openings.append([p.s,q.s])
        pavement(g,p,q,skip)
        markings(g,p,q)
        barriers(g,p,q,q.s<=last)
        if q.s<=last:tunnel(g,p,q,last)
        if end=='A2':
            reference=original['rows'][end][0]['roadStationM']
            acoustic(g,p,q,(section['roadStationM']-reference,next_section['roadStationM']-reference))
    # Close the exposed slab at the GIS cut, not the traffic continuation.
    # The open ends are not physical stops and receive no road paint or gate.
    last_row=rows[-1]
    section=sorted({last_row.inner,last_row.medial,last_row.outer})
    for a,b in zip(section,section[1:]):
        g.ribbon('Terminal','Slab', [last_row.road(t,-.635) for t in (a,b)],
                 [last_row.road(t) for t in (a,b)],True)
    seam=inspect_joint(g,rows[0],original)
    # Independent full-width checks at each station, including both ends.
    surface=g.groups['Pavement','Asphalt']
    contact=set(surface['vertices'])
    for r in rows:
        check(r.road(r.outer) in contact and r.road(r.inner) in contact,(end,side,r.s,'gap'))
    return list(g.groups.values()),dict(
        end=end,side=side,direction='Anyang' if d<0 else 'Seongnam',
        fromM=25,toM=rows[-1].s,canopyThroughM=last,
        laneCount=3,widthRangeM=[f(r.outer-r.median for r in rows) for f in (min,max)],
        minimumTriangleAreaM2=g.min_area,omittedReturnsM=openings,maximumSeamErrorM=seam)


def generate(source):
    document=json.loads(source.read_bytes())
    original=json.loads(TIE.read_bytes())
    check(sha(TIE)=='9b967f9afb3582fd99362d1cf88cc6229473b595ab811794a4941cd5f9a793b2',
          'Recheck the original 25 m study')
    for study in (document,original):
        check(study['crs']=='EPSG:5186' and study['origin']==[198450,534750]
              and study['datumM']==55,'Wrong datum')
        check(study['estimate'] and not study.get('approved') and not study.get('applied'),'Review flags changed')
    parts=[]
    summary=[]
    for end in ENDS:
        sections=document['ends'][end]['sections'][:]
        sections[0]=align(sections[0],original['rows'][end][-1])
        for d,side in SIDES:
            meshes,info=make_side(end,d,side,sections,original)
            parts+=meshes
            summary.append(info)
    check(len({p['name'] for p in parts})==len(parts),'Duplicate part names')
    materials={k:original['materials'][v] for k,v in MATERIALS.items()}
    for part in parts:
        check(part['material'] in materials,part['name'])
        # Retain full precision on every drivable triangle, including all
        # inherited contact points. Finish details to 0.01 mm in the JSON.
        if part['material']!='Asphalt':
            part['vertices']=[tuple(round(n,5) for n in v) for v in part['vertices']]
        seen=set()
        for face in part['faces']:
            key=tuple(sorted(face))
            n=normal(*(part['vertices'][i] for i in face))
            check(sum(v*v for v in n)>1.e-15 and key not in seen,(part['name'],'invalid face'))
            seen.add(key)
    return dict(estimate=True,approved=False,applied=False,navigable=False,
        verifiedElevation=False,verifiedRoadEdges=False,crs='EPSG:5186',origin=[198450,534750],
        datumM=55,axes='east,north,up',units='m',sections=summary,
        sources={p.name:sha(p) for p in (source,TIE,REVIEW,Path(__file__))},
        colors={k:colour(v) for k,v in materials.items()},materials=materials,
        sideScreenRoadOffsetsM=NOISE,
        materialSpace='colors sRGB hex, materials linear [r,g,b,metallic,roughness,opacity]',
        limitations=[
          '13경간과 양쪽 25m의 바깥쪽 연결 사본이다. 교량 길이와 별개이며 지상 경로와 합치지 않는다.',
          '카카오 2024년 3월 영상 및 설계 자료를 참고한 재현이다. 현재 통행, 복구 후 재료 및 실제 포털 위치는 미확인이다.',
          '방음 구조물은 마지막 내부 관찰 단면까지만 표시했다. 개방된 단면은 실제 터널 입구를 뜻하지 않는다.',
          '차선 3개, 중심 간격 3.60m, 포장 횡단경사 2%와 경계부 방호벽·가드레일·골조는 기존 25m의 단면을 참고한 추정이다.',
          '분리된 두 주행면 사이와 요금소·합류부의 미확인 차로를 포장으로 채우지 않는다. 임의 출구·부스·교각과 A2 우측 사면은 제외했다.',
          '측면 수직면은 모형 절단면이다. 지상도로·보도·하천을 지나는 구간의 지표 연결은 제외했다.',
          'A1 성남행 1178003335까지 투광 지붕, A2 양측의 청백색 방음판은 별도 2024년 3월 촬영점으로 대조했다. 실제 높이와 분절 간격은 미확인이다.'
        ],
        triangles=sum(len(p['faces']) for p in parts),parts=parts)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=SECTIONS)
    parser.add_argument('--output',type=Path,default=OUTPUT)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    model=generate(args.source)
    payload=(json.dumps(model,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()
    if args.check:
        check(args.output.read_bytes()==payload,'Geometry differs from the verified inputs')
    else:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open('xb') as f:f.write(payload)
    for row in model['sections']:
        print(row['end'],row['side'],row['toM'],row['canopyThroughM'],
              row['maximumSeamErrorM'],row['minimumTriangleAreaM2'])
    print(len(model['parts']),'parts,',model['triangles'],'triangles,',
          sum(len(p['vertices']) for p in model['parts']),'vertices,',
          len(payload),'JSON bytes,',len(gzip.compress(payload)),'gzip bytes')
