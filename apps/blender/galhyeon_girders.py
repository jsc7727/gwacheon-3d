"""Underside of one Galhyeon viaduct span, in the isolated r2 frame.

+Y is towards Seongnam, +X to the traveller's right. Both y limits are
pier axes, top_z is the asphalt crown. Bridge, bearings and terrain are
placed by the caller. This is an editable visual fit, not a structural plan.
"""
from math import ceil, cos, hypot, isfinite, pi, sin
import json

from galhyeon_section import HALF, REF, Model

VIEWS = (
    ('1211729113',124,-8,'양쪽 각 세 줄의 평행한 강상자와 가운데 틈'),
    ('1211729113',304,-3,'연회색과 옅은 연녹색 하부 강판·이음'),
    ('1211729108',350,-9,'가로보와 브래킷·하부 리브·강판 가장자리 원형 볼트 열'),
)
# All values in this dictionary are modelling assumptions in metres. r2
# supplies the crossfall, crown width, pavement and concrete thickness.
PARAMETERS = dict(
    centreX=(2.65,7.85,13.05), depth=2., upperWidth=2.82, lowerWidth=2.42,
    upperThickness=.047, lowerThickness=.045, webThickness=.032,
    webTopHalf=1.288, webFootHalf=1.106, endInset=.06,
    endFrameInset=.94, maxFramePitch=7.45, webStiffenerProjection=.113,
    diaphragmTop=1.077, diaphragmBottom=.302, diaphragmWeb=.026,
    ribSpacing=.298, ribDepth=.098, centreSeamHalf=.172,
    spliceLength=.758, splicePlate=.024, maxPanelLength=15.,
    fastenerRadius=.026, washerDepth=.008, nutHeight=.017,
    drainX=15.12, drainDrop=1.795, drainOuterDiameter=.208,
    drainInset=.08, maxHangerPitch=3.25, maxInletPitch=15.,
    jointTroughDrop=.153, jointLiner=.013,
)
# Linear RGB, metallic and roughness. Dedicated material names avoid edits
# to the shared r2 materials or to the paint on a separately authored pier.
FINISH = {
    'Celadon': (.382,.533,.465,.29,.49),
    'Mist': (.484,.578,.546,.31,.46),
    'Flange': (.339,.474,.427,.38,.49),
    'Plate': (.298,.413,.386,.42,.45),
    'Rib': (.119,.157,.174,.39,.59),
    'DeckGrey': (.198,.228,.235,.25,.72),
    'Gasket': (.045,.065,.071,.07,.78),
    'Washer': (.171,.223,.223,.61,.41),
    'Nickel': (.555,.602,.605,.71,.32),
    'Drain': (.422,.448,.451,.36,.46),
}


def _road(x,top_z):
    return top_z-REF['fall']*max(0.,abs(x)-REF['flatCrown'])


def _deck(x,top_z):
    return _road(x,top_z)-REF['surfacing']-REF['slab']


def girder_bottom(x,top_z):
    """Horizontal bearing contact plane at an individual girder centre."""
    return _road(x,top_z)-PARAMETERS['depth']


def _round(m,part,mat,a,b,r,n=12):
    """A capped circular or hexagonal solid on an arbitrary axis."""
    dx,dy,dz=(v-u for u,v in zip(a,b))
    length=hypot(dx,dy,dz)
    xy=hypot(dx,dy)
    u,v=(-dy/xy,dx/xy) if xy else (1.,0.)
    offsets=[]
    for k in range(n):
        c,s=r*cos(2*pi*k/n),r*sin(2*pi*k/n)/length
        offsets.append((u*c-v*dz*s,v*c+u*dz*s,(dx*v-dy*u)*s))
    def ring(p):
        return [(p[0]+x,p[1]+y,p[2]+z) for x,y,z in offsets]
    m.prism(part,mat,ring(a),ring(b))


def _bolt(m,part,centre,normal):
    # The washer and hexagonal head sit on the outside of the splice plate.
    p=PARAMETERS
    def at(height):
        return tuple(x+height*d for x,d in zip(centre,normal))
    radius,depth=p['fastenerRadius'],p['washerDepth']
    _round(m,part,'Washer',at(-.002),at(depth),radius,10)
    _round(m,part,'Nickel',at(depth),at(depth+p['nutHeight']),radius*.694,6)


def _strip(m,part,mat,x0,x1,y,length,top,height):
    a,b=top(x0),top(x1)
    m.section(part,mat,[(x0,a),(x1,b),(x1,b-height),(x0,a-height)],y,length)


class _Box:
    def __init__(self,m,x,top_z,start,end,name):
        p=PARAMETERS
        self.m,self.x,self.name=m,x,name
        self.z=girder_bottom(x,top_z)
        self.foot=self.z+p['lowerThickness']
        self.slope={}
        y=(start+end)/2
        length=end-start-2*p['endInset']
        upper,lower=p['upperWidth']/2,p['lowerWidth']/2
        if self.foot>=_deck(x,top_z)-p['upperThickness']:
            raise ValueError('Insufficient space below the r2 slab')
        # Follow the deck on top. Leave a level soffit for each bearing.
        _strip(m,name,'Mist',x-upper,x+upper,y,length,lambda u:_deck(u,top_z),p['upperThickness'])
        m.box(name,'Flange',x,y,self.z+p['lowerThickness']/2,2*lower,length,p['lowerThickness'])
        for d in (-1,1):
            xt=x+d*p['webTopHalf']
            xb=x+d*p['webFootHalf']
            top=_deck(xt,top_z)-p['upperThickness']
            self.slope[d]=(xt-xb)/(top-self.foot)
            w=d*p['webThickness']
            m.section(name,'Celadon',[(xb,self.foot),(xt,top),
                      (xt-w,_deck(xt-w,top_z)-p['upperThickness']),(xb-w,self.foot)],y,length)
        # The ends stop short of their pier axes. The adjacent span makes
        # the other half of the movement gap and has its own end diaphragm.
        left=_deck(x-p['webTopHalf'],top_z)-p['upperThickness']-.003
        right=_deck(x+p['webTopHalf'],top_z)-p['upperThickness']-.003
        ztop=min(left,right)
        for axis,d in ((start,1),(end,-1)):
            m.section(name+'_End','Plate',
                      [(self.web(-1,self.foot)+.021,self.foot),
                       (self.web(1,self.foot)-.021,self.foot),
                       (self.web(1,right)-.021,right),
                       (self.web(-1,left)+.021,left)],axis+d*(p['endInset']+.027),.044)
            for offset in (-.73,0.,.73):
                m.box(name+'_End','Flange',x+offset,axis+d*(p['endInset']+.015),
                      (ztop+self.foot)/2,.091,.03,ztop-self.foot-.022)

    def web(self,d,z):
        return self.x+d*PARAMETERS['webFootHalf']+self.slope[d]*(z-self.foot)

    def plate(self,part,mat,d,y,l,b,t,depth,offset=0.):
        a,c=self.web(d,b)+d*offset,self.web(d,t)+d*offset
        self.m.section(part,mat,[(a,b),(a+d*depth,b),(c+d*depth,t),(c,t)],y,l)

    def stiffener(self,y):
        name=self.name+'_Stiffeners'
        for d in (-1,1):
            depth=PARAMETERS['webStiffenerProjection']
            self.plate(name,'Mist',d,y,.024,self.foot+.022,self.z+1.275,depth)
            self.plate(name,'Flange',d,y,.101,self.foot+.031,self.z+1.264,.018,depth-.008)

    def splice(self,y):
        p=PARAMETERS
        m=self.m
        plate=self.name+'_Splice'
        heads=self.name+'_Bolts'
        width=p['spliceLength']
        thick=p['splicePlate']
        for d in (-1,1):
            b,t=self.foot+.054,self.z+1.251
            self.plate(plate,'Plate',d,y,width,b,t,thick)
            self.plate(plate,'Gasket',d,y,.014,b+.004,t-.004,.004,thick)
            # The normal includes the batter of this web.
            s=self.slope[d]
            normal=(d/hypot(1,s),0.,-d*s/hypot(1,s))
            for dy in (-.397,-.191,.191,.397):
                for j in range(7):
                    z=b+.083+j*(t-b-.166)/6
                    _bolt(m,heads,(self.web(d,z)+d*thick,y+dy*width,z),normal)
        # Separate cover plate below the lower flange. Its fasteners do
        # not alter the flat bearing plane near either end of the span.
        m.box(plate,'Plate',self.x,y,self.z-thick/2,2.294,width,thick)
        m.box(plate,'Gasket',self.x,y,self.z-thick-.002,2.287,.013,.004)
        for dy in (-.285,-.134,.134,.285):
            for j in range(10):
                _bolt(m,heads,(self.x-1.026+.228*j,y+dy,self.z-thick),(0,0,-1))


def _cross(m,left,right,y,part):
    """One transverse I-section and paired bolted attachment plates."""
    p=PARAMETERS
    low,high=p['diaphragmBottom'],p['diaphragmTop']
    def span(h):
        a,b=left.z+h,right.z+h
        return (left.web(1,a)+.026,a),(right.web(-1,b)-.026,b)
    for mat,a,b,w in (('Mist',low,low+.037,.302),('Mist',high-.037,high,.302),
                      ('Celadon',low+.037,high-.037,p['diaphragmWeb'])):
        u,v=span(a)
        s,t=span(b)
        m.section(part,mat,[u,v,t,s],y,w)
    for girder,d in ((left,1),(right,-1)):
        z=girder.z
        x=girder.web(d,z+(low+high)/2)+d*.228
        girder.plate(part,'Flange',d,y,.342,z+low-.068,z+high+.069,.035)
        for sign in (-1,1):
            m.box(part,'Plate',x,y+sign*.026,z+(low+high)/2,.269,.025,high-low-.093)
            for dz in (.511,.689,.867):
                for u in (-.071,.071):
                    _bolt(m,part+'_Fixings',(x+u,y+sign*.038,z+dz),(0,sign,0))
            # Triangular haunch under a horizontal end flange.
            x0=girder.web(d,z+low)+d*.042
            m.section(part,'Mist',[(x0,z+low),(x0+d*.462,z+low),
                      (x0+d*.036,z+low-.186)],y+sign*.092,.023)


def _pan(m,side,d,a,b,start,end,top_z):
    """Exposed deck between two top flanges, split at the crown if needed."""
    if a<REF['flatCrown']<b:
        mid=REF['flatCrown']
        _pan(m,side,d,a,mid,start,end,top_z)
        _pan(m,side,d,mid,b,start,end,top_z)
        return
    y,length=(start+end)/2,end-start
    ceiling=lambda x:_deck(x,top_z)
    _strip(m,side+'_Soffit','DeckGrey',d*a,d*b,y,length,ceiling,.014)
    p=PARAMETERS
    n=max(1,round((b-a)/p['ribSpacing']))
    for i in range(n):
        x=d*(a+(b-a)*(i+.5)/n)
        if abs(abs(x)-p['drainX'])<.15:continue
        h=ceiling(x)-.014
        m.section(side+'_Ribs','Rib',[(x-.059,ceiling(x-.059)-.014),
                  (x+.059,ceiling(x+.059)-.014),(x+.034,h-p['ribDepth']),
                  (x-.034,h-p['ribDepth'])],y,length)
    # Dark recess and bright edge treatment at each half of the movement
    # joint. No duplicated surface teeth, road paint or pavement from r2.
    for axis,s in ((start,1),(end,-1)):
        for offset,depth,drop,mat in ((.197,.058,.106,'Rib'),(.108,.032,.123,'Nickel')):
            _strip(m,side+'_JointSeat',mat,d*a,d*b,axis+s*offset,depth,
                   lambda x:ceiling(x)-.014,drop)


def _joint(m,side,d,axis,sign,top_z):
    """Half-trough up to the pier axis. Leave a separation at the mirror."""
    p=PARAMETERS
    edge=p['endInset']-.006
    for a,b in ((p['centreSeamHalf'],REF['flatCrown']),(REF['flatCrown'],HALF+.134)):
        def profile(t):
            z=_deck(d*t,top_z)
            # Folded elastomer draped below the seam, with a narrow metal
            # lip beneath the free slab edge. The adjoining span mirrors it.
            return [(d*t,axis+sign*dy,z-drop) for dy,drop in
                    ((.002,p['jointTroughDrop']),(edge,.039),
                     (edge,.039+p['jointLiner']),(.002,p['jointTroughDrop']+p['jointLiner']))]
        m.prism(side+'_JointSeal','Gasket',profile(a),profile(b))
        _strip(m,side+'_JointLip','Nickel',d*a,d*b,axis+sign*(edge-.01),.02,
               lambda x:_deck(x,top_z)-.013,.029)


def _pipe(m,side,d,start,end,top_z):
    """Longitudinal collector only. Pier-side elbows belong to the cap model."""
    p=PARAMETERS
    x=d*p['drainX']
    z=top_z-p['drainDrop']
    r=p['drainOuterDiameter']/2
    mbr=side+'_Drain'
    _round(m,mbr,'Drain',(x,start+p['drainInset'],z),(x,end-p['drainInset'],z),r,20)
    h=_deck(x,top_z)
    a,b=start+.74,end-.74
    n=max(1,ceil((b-a)/p['maxHangerPitch']))
    for i in range(n+1):
        y=a+i*(b-a)/n
        _round(m,mbr,'Rib',(x,y-.033,z),(x,y+.033,z),r+.013,16)
        m.box(mbr,'Nickel',x,y,h-.035,.331,.166,.042)
        for sign in (-1,1):
            xx=x+sign*(r+.022)
            m.box(mbr,'Washer',xx,y,(z+h-.049)/2,.026,.047,h-.049-z)
            m.box(mbr,'Nickel',xx,y,z,.036,.078,.07)
    n=max(1,ceil((end-start)/p['maxInletPitch']))
    for i in range(n):
        y=start+(end-start)*(i+.5)/n
        _round(m,mbr,'Drain',(x,y,z+.034),(x,y,h-.019),r*.82,16)
        _round(m,mbr,'Washer',(x,y,h-.127),(x,y,h-.026),r*1.07,16)
        _round(m,mbr,'Drain',(x,y-.133,z),(x,y+.133,z),r+.009,16)


def make_girders(start_y,end_y,top_z):
    """Return the r2 numerical model without starting or modifying Blender."""
    if not all(isfinite(v) for v in (start_y,end_y,top_z)):
        raise ValueError('Non-finite span coordinates')
    start,end=sorted((start_y,end_y))
    length=end-start
    p=PARAMETERS
    edge=p['endFrameInset']
    if length<=2*edge+.5:
        raise ValueError('Span too short for two end frames')
    n=max(1,ceil((length-2*edge)/p['maxFramePitch']))
    pitch=(length-2*edge)/n
    frames=[start+edge+i*pitch for i in range(n+1)]
    # Offset splices from the diaphragms, then omit any interfering ribs.
    count=ceil(length/p['maxPanelLength'])
    seams=[]
    for j in range(1,count):
        y=start+length*j/count
        support=min(frames,key=lambda v:abs(v-y))
        if abs(y-support)<.78:y=support+(-.78 if y<support else .78)
        seams.append(y)
    m=Model()
    for d,side in ((1,'Seongnam'),(-1,'Anyang')):
        run='GH_Box_'+side
        lines=[_Box(m,d*x,top_z,start,end,run+str(i+1))
               for i,x in enumerate(p['centreX'])]
        previous=p['centreSeamHalf']
        for line in lines:
            x=abs(line.x)
            _pan(m,run,d,previous,x-p['upperWidth']/2,start,end,top_z)
            previous=x+p['upperWidth']/2
            for y in seams:line.splice(y)
            for y in (start+.293,end-.293):line.stiffener(y)
            for i in range(1,n*3):
                if i%3==0:continue
                y=frames[0]+pitch*i/3
                if all(abs(y-j)>.478 for j in seams):
                    line.stiffener(y)
        _pan(m,run,d,previous,HALF+.16,start,end,top_z)
        transverse=sorted(lines,key=lambda s:s.x)
        for y in frames:
            for left,right in zip(transverse,transverse[1:]):
                _cross(m,left,right,y,run+'_Crossbeam')
            # The two inner webs stay separate at the median.
            for line,sign in ((lines[0],-d),(lines[-1],d)):
                line.plate(run+'_EdgeBracket','Mist',sign,y,.051,
                           line.foot+.063,line.z+1.263,.168)
        _pipe(m,run,d,start,end,top_z)
        _joint(m,run,d,start,1,top_z)
        _joint(m,run,d,end,-1,top_z)
        # Narrow shadow edges only. The original continuous r2 deck and
        # median are left intact, with no transverse beam across the slot.
        m.box(run+'_MedianEdge','Gasket',d*(p['centreSeamHalf']+.024),
              (start+end)/2,_deck(0,top_z)-.081,.048,length,.135)
    return m


def _material(bpy,key):
    name='GH_Box_'+key
    mat=bpy.data.materials.get(name)
    if mat is not None and mat.get('ghGirderFinish')==key:
        return mat
    red,green,blue,metal,rough=FINISH[key]
    mat=bpy.data.materials.new(name)
    mat['ghGirderFinish']=key
    mat.use_nodes=True
    node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    mat.diffuse_color=(red,green,blue,1.)
    node.inputs['Base Color'].default_value=(red,green,blue,1.)
    node.inputs['Metallic'].default_value=metal
    node.inputs['Roughness'].default_value=rough
    return mat


def build_girders(start_y,end_y,top_z):
    """Link only the new underside parts, returning a flat list of objects."""
    import bpy
    model=make_girders(start_y,end_y,top_z)
    start,end=sorted((start_y,end_y))
    group=bpy.data.collections.new(f'GH_Girders_{start:.3f}_{end:.3f}')
    bpy.context.scene.collection.children.link(group)
    group['assumedDimensions']=json.dumps(PARAMETERS,separators=(',',':'))
    group['observations']=json.dumps(VIEWS,ensure_ascii=False)
    group['r2Interface']=json.dumps({k:REF[k] for k in ('slab','surfacing','fall','flatCrown')})
    mats={k:_material(bpy,k) for k in FINISH}
    result=[]
    for (part,key),(vertices,faces) in model.parts.items():
        mesh=bpy.data.meshes.new(part+'_'+key)
        mesh.from_pydata(vertices,[],faces)
        mesh.update()
        if mesh.validate() or len(mesh.polygons)!=len(faces):
            raise ValueError('Invalid girder mesh '+mesh.name)
        mesh.materials.append(mats[key])
        obj=bpy.data.objects.new(mesh.name,mesh)
        obj['scope']='Galhyeon r2 underside study, dimensions estimated'
        obj['source']='Kakao 1211729113 124/-8, 304/-3 and 1211729108 350/-9'
        obj['part']=part
        obj['startY']=start
        obj['endY']=end
        obj['deckCrownZ']=top_z
        obj['assumedDepth']=PARAMETERS['depth']
        obj['finish']=key
        group.objects.link(obj)
        result.append(obj)
    return result
