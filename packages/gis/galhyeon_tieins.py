"""Detached Galhyeon approach study. Input and output use district ENU metres.

The two outer limits are explicit inspection cuts. Projection offsets, slopes
and structural details are visual estimates. Never write to the routed city.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
import galhyeon_grade as grade
import galhyeon_east_bank as east
import galhyeon_west_bank as west

GIS=Path(__file__).resolve().parent
BASE=GIS.parents[1]/'apps/blender/review-queue/infrastructure/galhyeon-whole/r1'
AXIS=GIS/'galhyeon-approach-review.json'
EXTENT=25
SIDES=((-1,'Left'),(1,'Right'))
MATERIALS={
    'Asphalt':(.25,.238,.223,0,.91,1), 'Slab':(.37,.39,.40,0,.85,1),
    'Pale':(.51,.50,.47,0,.87,1), 'White':(.86,.86,.79,0,.68,1),
    'Ochre':(.96,.57,.06,0,.59,1), 'Steel':(.18,.23,.27,.53,.43,1),
    'Zinc':(.47,.52,.56,.57,.38,1), 'Frame':(.063,.078,.097,.48,.43,1),
    'Glass':(.40,.64,.69,.08,.22,.26),'Roof':(.865,.891,.91,.015,.26,.60),
    'Sky':(.332,.463,.625,.23,.49,1),'Blue':(.072,.155,.327,.17,.54,1),
    'Pipe':(.53,.53,.515,.55,.46,1),'Seam':(.034,.043,.052,.11,.78,1),
    'Tint':(.076,.31,.53,.16,.6,1),
}
for name,rgb in west.PALETTE.items(): MATERIALS[name]=(*rgb,0,.92,1)
for name,finish in east.FINISH.items(): MATERIALS[name]=(*finish,1)


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def vector(a,b):
    return tuple(y-x for x,y in zip(a,b))


def interpolate(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def slope(t):
    return -.02*max(0,abs(t)-.95)


class Station:
    """Linear interpolation only between adjacent observed-axis samples."""
    def __init__(self,r):
        self.c=r['centre']
        self.v=r['across']
        self.z=r['crownZ']
        self.outer={d:r[side.lower()+'M'] for d,side in SIDES}
        self.inner={d:r['median'+side+'M'] for d,side in SIDES}

    def p(self,t,z):
        return self.c[0]+self.v[0]*t,self.c[1]+self.v[1]*t,self.z+z

    def road(self,t,dz=0.):
        return self.p(t,slope(t)+dz)

    def rail(self,d):
        return d*(self.outer[d]-.16)

    def crown(self,d,u):
        # Original twin arches are referenced to the abutment section. In
        # the first 25 m, allow the two frames to follow the measured fan.
        side=self.outer[d]-.16
        inner=self.inner[d]-.43
        t=d*(inner+.055+(side-inner-.055)*u)
        fract=(.055+(15.69-.055)*u)/15.69
        return t,5.84+2.05*(1-(2*fract-1)**2)+slope(side)*fract


class Parts:
    def __init__(self,key):
        self.key=key
        self.parts={}
        self.direction=-1 if key=='A1' else 1

    def quad(self,name,mat,points,flip=False):
        label=self.key+'_'+name
        group=self.parts.setdefault((label,mat),dict(name=label,material=mat,vertices=[],faces=[]))
        i=len(group['vertices'])
        group['vertices'].extend([points[0],points[3],points[2],points[1]] if flip else points)
        group['faces'].extend(((i,i+1,i+2),(i,i+2,i+3)))

    def strip(self,name,mat,a,b,d=1):
        self.quad(name,mat,[a[0],a[1],b[1],b[0]],self.direction*d<0)

    def loft(self,name,mat,start,end):
        # Convex sections swept on the changing cross-fall, all faces outward.
        assert len(start)==len(end)==4
        centre=tuple(sum(a)/8 for a in zip(*(start+end)))
        def face(points):
            a,b,c,_=points
            u,v,w=vector(a,b),vector(a,c),vector(centre,a)
            dot=sum((u[(i+1)%3]*v[(i+2)%3]-u[(i+2)%3]*v[(i+1)%3])*w[i] for i in range(3))
            if abs(dot)<1e-13: raise ValueError('Collapsed '+name)
            self.quad(name,mat,points,dot<0)
        face(start)
        face(end)
        for j in range(4):
            k=(j+1)%4
            face([start[j],start[k],end[k],end[j]])

    def panel(self,name,mat,p,q,section):
        self.loft(name,mat,*[[s.p(x,z) for x,z in section(s)] for s in (p,q)])


def surface(g,p,q):
    for d,label in SIDES:
        for a,b in ((lambda s:0,lambda s:.95),(lambda s:.95,lambda s:s.outer[d])):
            for title,mat,delta,orientation in (('Pavement','Asphalt',0,d),('Subgrade','Slab',-.635,-d)):
                g.strip(title+'_'+label,mat,*[(s.road(d*a(s),delta),s.road(d*b(s),delta)) for s in (p,q)],orientation)
        def outer(s):
            t=d*s.outer[d]
            return s.road(t),s.road(t,-.635)
        g.strip('Edge_'+label,'Slab',outer(p),outer(q),d)
        # Two-stage outer barrier matches the observed bridge section.
        for profile in (((-.61,0),(.14,0),(.14,.41),(-.27,.41)),
                        ((-.27,.41),(.14,.41),(.14,1.14),(-.19,1.14))):
            g.panel('Barrier_'+label,'Pale',p,q,lambda s: [
                (s.rail(d)+d*x,slope(s.rail(d) if h else s.rail(d)+d*x)+h) for x,h in profile])
        def cap(s):
            x=s.rail(d)
            h=slope(x)+1.14
            return [(x-.16,h),(x+.16,h),(x+.16,h+.05),(x-.16,h+.05)]
        g.panel('BarrierCap_'+label,'Zinc',p,q,cap)

    def median(s):
        return [(-s.inner[-1],slope(s.inner[-1])),(s.inner[1],slope(s.inner[1])),
                (s.inner[1]-.21,1.14),(-s.inner[-1]+.21,1.14)]
    g.panel('Median','Pale',p,q,median)
    g.panel('MedianTop','Steel',p,q,lambda s: [(x,z) for x,z in (
        (-s.inner[-1]+.205,1.14),(s.inner[1]-.205,1.14),
        (s.inner[1]-.205,1.19),(-s.inner[-1]+.205,1.19))])


def paint(g,p,q,j):
    for d,label in SIDES:
        for i in range(4):
            def ends(s):
                x=d*(s.inner[d]-.43+1.50+3.60*i)
                return s.road(x-.075,.006),s.road(x+.075,.006)
            a,b=ends(p),ends(q)
            if i in (1,2):
                # A single dash centred on each 5 m sampling interval.
                a,b=([interpolate(u,v,f) for u,v in zip(a,b)] for f in (.245,.755))
            g.strip('Lane_'+label,'Ochre' if i==0 else 'White',a,b)
        if g.key=='A2':
            # The barrier leans inwards, so copy the cross section at both heights.
            def band(s):
                return [s.p(d*(s.inner[d]-.21*z/1.14+.004),z) for z in (.743,.923)]
            g.strip('MedianBand_'+label,'Tint',band(p),band(q),-d)


def endpoints(rows,m):
    r=rows[m//2]
    if not m%2:
        return Station(r)
    b=rows[m//2+1]
    mid={k:interpolate(r[k],b[k],.5) for k in ('centre','across')}
    for k in ('crownZ','leftM','rightM','medianLeftM','medianRightM'):
        mid[k]=(r[k]+b[k])*.5
    return Station(mid)


def between(a,b,f):
    mid=object.__new__(Station)
    mid.c=interpolate(a.c,b.c,f)
    mid.v=interpolate(a.v,b.v,f)
    mid.z=a.z+(b.z-a.z)*f
    for attr in ('outer','inner'):
        x,y=getattr(a,attr),getattr(b,attr)
        setattr(mid,attr,{d:v+(y[d]-v)*f for d,v in x.items()})
    return mid


def rectangle(x,z,w,h):
    return [(x-w/2,z-h/2),(x+w/2,z-h/2),(x+w/2,z+h/2),(x-w/2,z+h/2)]


def glazing(g,p,q,d,label):
    """Slotted lower panels, visible upper windows, channels and weather seals."""
    a,b=between(p,q,.046),between(p,q,.954)
    def ht(s,k):
        return slope(s.rail(d))+1.19+k*(5.785-1.19)/8
    for k in range(8):
        mat='Glass' if k>=4 else ('Blue' if k<2 else 'Sky')
        g.panel('Noise_'+label,mat,a,b,lambda s:
            rectangle(s.rail(d),(ht(s,k)+ht(s,k+1))/2,
                      .044 if k>=4 else .09,ht(s,k+1)-ht(s,k)-.008))
        g.panel('Gasket_'+label,'Zinc',a,b,lambda s:
            rectangle(s.rail(d),ht(s,k),.12,.033))
        if k<4:
            for j in range(4):
                g.panel('Louvre_'+label,'Steel',a,b,lambda s:
                    rectangle(s.rail(d)-d*.051,ht(s,k)+(j+.5)*(ht(s,k+1)-ht(s,k))/4,.017,.019))
    g.panel('Eave_'+label,'Zinc',p,q,lambda s:
        rectangle(s.rail(d),ht(s,8),.29,.128))
    for z in (3.90,4.09,4.25):
        g.panel('SideRail_'+label,'Steel',p,q,lambda s:
            rectangle(s.rail(d)-d*.195,slope(s.rail(d))+z,.063,.056))


def arch(g,p,q,d,label,j):
    """Meet the twin arcs at zero and follow the observed canopy on either side."""
    def point(s,u,fraction):
        t,z=s.crown(d,u)
        if g.key=='A2':
            # The 2024 view beyond the rebuilt structure has no intermediate
            # uprights. Treat the closure across the valley as a trial loft.
            # Its position and radius cannot be read from the photograph.
            mix=min(1.,(j+fraction)/3)
            t-=d*.055*(1-u)*mix
            exterior=slope(s.outer[d]-.16)
            z+=(5.84+2.05*(1-u*u)+exterior*u-z)*mix
        return t,z
    def cross(s,u,v,f,gap,depth):
        a,b=point(s,u,f),point(s,v,f)
        return [(a[0],a[1]-gap),(b[0],b[1]-gap),
                (b[0],b[1]-gap-depth),(a[0],a[1]-gap-depth)]
    def taper(name,material,u,v,low,high,gap,depth):
        g.loft(name+'_'+label,material,*[[
                s.p(x,z) for x,z in cross(s,u,v,t,gap,depth)]
                for t in (low,high) for s in [between(p,q,t)]])
    for i in range(40):
        u,v=i/40,(i+1)/40
        taper('GlazedRoof','Roof',u,v,.047,.953,0,.036)
        for width,gap,depth in ((.239,0,.034),(.091,.034,.164),(.239,.198,.032)):
            taper('Rafter','Frame',u,v,1-width/5,1+width/5,gap,depth)
        if i%2==0:
            taper('Purlin','Steel',u,u+.005,0,1,.008,.132)
    for u in (.13,.79):
        taper('ServiceRail','Steel',u,u+.014,0,1,.27,.051)
    # The joint frame in the original GLB already serves the incoming bay.
    def post(s,inner):
        x=d*(s.inner[d]-.325) if inner else s.rail(d)
        floor=1.19+(0 if inner else slope(x))
        top=point(s,0 if inner else 1,1)[1]-.067
        return x,floor,top
    for near in ([False,True] if g.key=='A1' else [False]):
        for mat,width,depth,offset in (('Frame',.154,.077,0),('Zinc',.022,.105,-.08),
                                         ('Zinc',.022,.105,.08)):
            def section(s):
                x,bottom,t=post(s,near)
                return rectangle(x+offset,(bottom+t)/2,width,t-bottom)
            g.panel('Post_'+label,mat,between(p,q,1-depth/2.5),between(p,q,1+depth/2.5),section)
        def foot(s):
            x,z,_=post(s,near)
            return rectangle(x,z+.057,.205,.114)
        g.panel('Foot_'+label,'Steel',between(p,q,.935),between(p,q,1.065),foot)
        def brace(s):
            x,_,top=post(s,near)
            a,z=point(s,.105 if near else .89,1)
            return [(x,top-1.66),(a,z-.25),(a,z-.067),(x,top-1.477)]
        g.panel('Brace_'+label,'Frame',between(p,q,.973),between(p,q,1.027),brace)


def assemble(key,rows):
    g=Parts(key)
    samples=[Station(r) for r in rows]
    for j,(a,b) in enumerate(zip(samples,samples[1:])):
        surface(g,a,b)
        paint(g,a,b,j)
    frames=[endpoints(rows,j) for j in range(2*len(rows)-1)]
    for j,(a,b) in enumerate(zip(frames,frames[1:])):
        for d,which in SIDES:
            glazing(g,a,b,d,which)
            arch(g,a,b,d,which,j)
    return list(g.parts.values())


def generate():
    axis=read(AXIS)
    baseline=read(BASE/'metadata.json')
    assert not baseline['approved'] and baseline['estimate']
    segments={}
    groups=[]
    for end,bank in (('A1',west),('A2',east)):
        sections=[{**r,'crownZ':grade.crown_z(end,r['distanceM'])} for r in axis['axes'][end]
                  if 0<=r['distanceM']<=EXTENT]
        assert [r['distanceM'] for r in sections]==list(range(0,EXTENT+1,5))
        assert all(r['crownZ'] is not None for r in sections)
        segments[end]=sections
        groups.extend(assemble(end,sections))
        groups.extend(bank.build(sections))
    assert len(set((part['name'],part['material']) for part in groups))==len(groups)
    for part in groups:
        assert part['material'] in MATERIALS
        tris=np.asarray(part['vertices'])[part['faces']]
        normal=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        assert np.linalg.norm(normal,axis=1).min()>1e-10, part['name']
    archive=[Path(__file__),AXIS,GIS/'galhyeon_approach.py',Path(grade.__file__),grade.REPORT,
             Path(west.__file__),Path(east.__file__),GIS/'galhyeon-east-bank-review.json',
             GIS/'galhyeon-west-bank-review.json']
    return dict(estimate=True,verifiedElevation=False,applied=False,approved=False,
                navigable=False,crs='EPSG:5186',origin=[198450,534750],datumM=55,
                parentSHA256=sha(BASE/'city/Galhyeon-city.blend'),rows=segments,
                bridgeLengthM=baseline['fit']['spanM'],materials=MATERIALS,
                sources={file.name:sha(file) for file in archive},parts=groups,
                limitations=[
                    '교대 바깥 두 방향 25m는 새로 검토한 접속부다. 교량의 조사 길이에 더하지 않는다.',
                    '상부는 2024년 3월 거리 영상과 기존 교대 단면에 맞춘 추정이다. 실제 시공 이음과 전환부 아치 반경, 차선 길이·간격은 확인하지 못했다.',
                    'A1은 두 아치 사이가 벌어지고 A2는 중앙 기둥이 보이지 않는 구간으로 바뀐다. 전환 길이는 근사다.',
                    '지표는 원래 삼각면을 유지한다. A2 우측과 교대 뒤 사면 내부, 25m 이후 토목 단면, 상·하부 통행은 보류한다.',
                ]),archive


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    if not __debug__:parser.error('Assertions required')
    data,sources=generate()
    dest=args.folder.resolve()
    dest.mkdir(parents=True,exist_ok=False)
    (dest/'sources').mkdir()
    for f in sources:
        p=dest/'sources'/f.name
        shutil.copyfile(f,p)
        assert sha(p)==data['sources'][p.name]
    with (dest/'geometry.json').open('x',encoding='utf-8') as stream:
        json.dump(data,stream,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    print('Parts',len(data['parts']),'triangles',sum(len(p['faces']) for p in data['parts']))
