"""Isolated J104 span study. One pair of columns and crossheads per pier.

Inputs are the local +X right, +Y toward Seongnam and +Z up frame. Geometry
is absolute in that frame. The caller applies the common skew exactly once.
Kakao 1211729113, 124/-8 and 304/0, supplies the visible form and labels.
All member dimensions, internal bearings and pipe runs are visual estimates.
"""
import json
from math import atan2, ceil, cos, hypot, isfinite, pi, sin

from galhyeon_section import Model, REF


VIEWS = (('1211729113',124,-8),('1211729113',304,0))
PARAMETERS = dict(columnRadius=1.01, formPitch=1.18, shaftSides=64,
                  capTopDrop=2.88, capDepth=1.98, capLengthY=2.54,
                  capOuterX=15.286, capMedianGap=.144, capEndDepth=.664,
                  bearingOffsetY=.583, girderCentres=(2.65,7.85,13.05),
                  girderDepth=2., drainRadius=.104, drainX=15.12,
                  drainInset=.08, drainDrop=1.795, drainOutset=.38,
                  plateWidth=.984, plateHeight=.604)
FINISH = {
    # Linear RGB, metallic, roughness. Materials are private to this study.
    'Cast':(.482,.476,.454,0,.86),
    'Cap':(.465,.472,.469,0,.82),
    'Edge':(.553,.555,.538,0,.83),
    'Pour':(.342,.349,.341,0,.91),
    'Seat':(.441,.455,.454,0,.83),
    'Pad':(.041,.052,.061,.03,.75),
    'Steel':(.189,.236,.256,.54,.48),
    'Bolt':(.486,.512,.548,.64,.37),
    'Drain':(.422,.448,.451,.36,.46),
    'Collar':(.293,.326,.345,.49,.43),
    'Plaque':(.884,.888,.854,.045,.43),
    'Ink':(.011,.014,.018,.005,.66),
}


def bearing_level(x,top_z):
    """Match the corresponding horizontal bottom flange on either side."""
    crown=top_z-REF['fall']*max(0.,abs(x)-REF['flatCrown'])
    return crown-PARAMETERS['girderDepth']


def _vertical(m,part,mat,x,y,lo,hi,r,upper=None,n=24):
    def ring(z,radius):
        return [(x+radius*cos(i*2*pi/n),y+radius*sin(i*2*pi/n),z) for i in range(n)]
    m.prism(part,mat,ring(lo,r),ring(hi,r if upper is None else upper))


def _column(m,part,x,y,ground,soffit):
    p=PARAMETERS
    r,n=p['columnRadius'],p['shaftSides']
    # Each shaft meets its own ground elevation. The thin darker bands
    # represent concrete construction joints on a continuous round pier.
    _vertical(m,part,'Cast',x,y,ground,soffit,r,n=n)
    _vertical(m,part,'Pour',x,y,ground,ground+.063,r+.014,n=n)
    _vertical(m,part,'Edge',x,y,soffit-.126,soffit,r+.006,r+.098,n)
    z=soffit-.265
    while z>ground+.128:
        _vertical(m,part,'Pour',x,y,z-.008,z+.005,r+.005,n=n)
        _vertical(m,part,'Edge',x,y,z+.005,z+.011,r+.005,r+.002,n)
        z-=p['formPitch']


def _cap(m,part,x,y,side,top,depth):
    p=PARAMETERS
    a,b=sorted((side*p['capMedianGap']/2,side*p['capOuterX']))
    t=p['capLengthY']
    bottom=top-depth
    end=top-p['capEndDepth']
    # Wide tapered concrete wings. Leave the split over the median visible.
    outline=[(a,top-.049),(a+.049,top),(b-.049,top),(b,top-.049),
             (b,end+.044),(b-.044,end),(x+1.219,bottom),
             (x-1.219,bottom),(a+.044,end),(a,end+.044)]
    m.section(part,'Cap',outline,y,t)
    for face in (-1,1):
        yp=y+face*(t/2+.001)
        m.box(part,'Pour',(a+b)/2,yp,top-.389,b-a-.106,.009,.012)
        m.box(part,'Edge',(a+b)/2,yp,top-.083,b-a-.131,.012,.032)
        # The narrow drip below each sloped face ends before the column.
        for tip,heel in ((a+.088,x-1.232),(b-.088,x+1.232)):
            m.beam(part,'Pour',(tip,end+.053),(heel,bottom+.063),yp,.014,.011)
    m.box(part,'Pour',x,y,bottom+.013,2.41,t+.005,.018)


def _bearing(m,part,x,y,base,contact):
    """One visually layered bearing under one box, on the active span side."""
    z=contact-.307
    if z<=base+.065:
        raise ValueError('Bearing contact below the proposed concrete seat')
    def pad(w,l,h):
        return [(x+a*w/2,y+b*l/2,h) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
    m.prism(part,'Seat',pad(1.589,1.01,base),pad(1.47,.951,z))
    m.box(part,'Edge',x,y,z+.017,1.421,.923,.034)
    m.box(part,'Steel',x,y,z+.061,1.389,.886,.054)
    m.box(part,'Pad',x,y,z+.171,.934,.623,.166)
    for dz in (.124,.168,.212):
        m.box(part,'Steel',x,y,z+dz,.95,.636,.009)
    m.box(part,'Steel',x,y,contact-.0265,1.411,.964,.053)
    for dx in (-.576,.576):
        for dy in (-.309,.309):
            _vertical(m,part,'Bolt',x+dx,y+dy,z+.088,z+.103,.063,n=12)
            _vertical(m,part,'Steel',x+dx,y+dy,z+.103,z+.143,.05,n=6)


def _plaque(m,label,x,y,face,z):
    """Raised, font-independent P6/P7 glyphs face the span, never mirrored."""
    part=label+'_Number'
    right=-face
    width,height=PARAMETERS['plateWidth'],PARAMETERS['plateHeight']
    front=y+face*(PARAMETERS['capLengthY']/2+.029)
    for mat,w,h,d,l in (('Steel',width+.021,height+.022,-.011,.029),
                        ('Plaque',width,height,.002,.012)):
        a,b=w/2,h/2
        m.section(part,mat,[(x+i,z+j) for i,j in (
            (-a+.029,-b),(a-.029,-b),(a,-b+.029),(a,b-.029),
            (a-.029,b),(-a+.029,b),(-a,b-.029),(-a,-b+.029))],front+face*d,l)
    for i in (-1,1):
        for j in (-1,1):
            u,v=x+.438*i,z+.247*j
            m.section(part,'Bolt',[(u+.016*cos(k*pi/6),v+.016*sin(k*pi/6)) for k in range(12)],
                      front+face*.012,.009)
    def stroke(points):
        for (a,b),(c,d) in zip(points,points[1:]):
            m.beam(part,'Ink',(x+right*a,z+b),(x+right*c,z+d),
                   front+face*.013,.062,.011)
    def arc(cx,cz,r,start,stop,n):
        def edge(a,q):
            return (x+right*(cx+q*cos(a)),z+q*sin(a))
        for i in range(n):
            a=start+(stop-start)*i/n
            b=start+(stop-start)*(i+1)/n
            m.section(part,'Ink',[edge(a,r-.031),edge(a,r+.031),
                                  edge(b,r+.031),edge(b,r-.031)],front+face*.013,.011)
    stroke([(-.297,-.207),(-.297,.204)])
    stroke([(-.327,.177),(-.176,.177)])
    arc(-.176,.081,.096,pi/2,-pi/2,14)
    stroke([(-.176,-.015),(-.296,-.015)])
    if label=='P7':
        stroke([(.031,.177),(.324,.177)])
        stroke([(.297,.19),(.116,-.201)])
    else:
        arc(.184,-.072,.114,0,2*pi,24)
        arc(.213,.036,.143,pi,.252*pi,14)
        stroke([(.07,-.071),(.07,.036)])


def _drain(m,part,x,y,side,face,top_z,cap,depth,ground):
    """The first ring coincides with the span collector on its exact axis."""
    p=PARAMETERS
    start_y=y+face*p['drainInset']
    x0,z0=p['drainX'],top_z-p['drainDrop']
    r=p['drainRadius']
    turn=p['drainOutset']/2
    pipe_y=start_y-face*turn
    outside=x0+p['drainOutset']
    inside=abs(x)+p['columnRadius']+.226
    rings=[]

    def ring(a,b,z,u,v):
        points=[]
        for j in range(20):
            t=pi*j/10
            c,s=r*cos(t),r*sin(t)
            points.append((side*(a+c*u[0]+s*v[0]),b+c*u[1]+s*v[1],z+c*u[2]+s*v[2]))
        rings.append(points)

    # Two swept elbows: point outward, then down beyond the cap end.
    for i in range(9):
        t=i*pi/16
        ring(x0+turn*(1-cos(t)),start_y-face*turn*sin(t),z0,
             (cos(t),face*sin(t),0),(0,0,1))
    for i in range(1,9):
        t=i*pi/16
        ring(x0+turn+turn*sin(t),pipe_y,z0-turn*(1-cos(t)),
             (0,face,0),(sin(t),0,cos(t)))

    def inclined(a,z,t):
        ring(a,pipe_y,z,(0,face,0),(cos(t),0,-sin(t)))
    # The fall along the tapered soffit is visually estimated. A second
    # pair of rounded bends joins the vertical leg beside the shaft.
    z=cap-p['capEndDepth']-.216
    theta=atan2(outside-inside,depth-p['capEndDepth'])
    reach=turn*(1-cos(theta))
    for i in range(9):
        t=theta*i/8
        inclined(outside-turn*(1-cos(t)),z-turn*sin(t),t)
    horizontal=outside-inside-2*reach
    z-=2*turn*sin(theta)+horizontal*cos(theta)/sin(theta)
    for i in range(9):
        t=theta*(8-i)/8
        inclined(inside+turn*(1-cos(t)),z+turn*sin(t),t)
    bottom=ground+.063
    if z<=bottom+.124:
        raise ValueError('Insufficient estimated column height for the downpipe')
    inclined(inside,bottom,0)
    for a,b in zip(rings,rings[1:]):
        m.prism(part,'Drain',a,b)

    # Visible clamp hoops with a short stand-off. The outlet does not
    # assume a connection to any particular ground utility.
    for elevation in (cap-.223,cap-.524):
        _vertical(m,part,'Collar',side*outside,pipe_y,elevation-.025,elevation+.025,r+.014)
        m.box(part,'Steel',side*(outside-.139),pipe_y,elevation,.177,.126,.061)
    count=max(1,ceil((z-bottom)/1.79))
    for i in range(count):
        level=bottom+(z-bottom)*(i+.5)/count
        _vertical(m,part,'Collar',side*inside,pipe_y,level-.024,level+.024,r+.015)
        m.box(part,'Steel',side*(inside-.18),pipe_y,level,.196,.147,.054)
        m.box(part,'Bolt',side*(inside-.237),pipe_y,level,.054,.205,.181)
    _vertical(m,part,'Collar',side*inside,pipe_y,bottom,bottom+.093,r+.012)


def make_pier(label,y,top_z,xs,ground_zs):
    """Build indexed solids without linking a scene. xs and bases are paired."""
    if label not in ('P6','P7'):
        raise ValueError('Expected the P6 or P7 axis of the J104 study')
    if len(xs)!=2 or len(ground_zs)!=2:
        raise ValueError('One column and ground Z are required per carriageway')
    if not all(isfinite(v) for v in (y,top_z,*xs,*ground_zs)):
        raise ValueError('Non-finite pier coordinates')
    pairs=sorted(zip(map(float,xs),map(float,ground_zs)))
    p=PARAMETERS
    if not (-10.4<pairs[0][0]<-5.3 and 5.3<pairs[1][0]<10.4):
        raise ValueError('Column centres must lie under opposite carriageways')
    cap=top_z-p['capTopDrop']
    depth=min(p['capDepth'],cap-max(ground_zs)-1.28)
    if depth<1.134:
        raise ValueError('Check deck and ground levels for '+label)
    face=1 if label=='P6' else -1
    m=Model()
    for x,ground in pairs:
        side=1 if x>0 else -1
        half=label+('_Right' if side==1 else '_Left')
        _column(m,half+'_Column',x,y,ground,cap-depth)
        _cap(m,half+'_Cap',x,y,side,cap,depth)
        for i,u in enumerate(p['girderCentres'],1):
            _bearing(m,half+'_Bearing'+str(i),side*u,y+face*p['bearingOffsetY'],
                     cap,bearing_level(side*u,top_z))
        _drain(m,half+'_Drain',x,y,side,face,top_z,cap,depth,ground)
        # The sign is on the viewer's right when looking from mid-span.
        if side==-face:
            _plaque(m,label,x,y,face,cap-.797)
    # Recessed dark joint line between the two separate cap ends.
    m.box(label+'_Split','Pad',0,y,cap-.337,p['capMedianGap']-.008,
          p['capLengthY']-.236,.536)
    return m


def _material(bpy,key):
    name='GH_Pier_'+key
    mat=bpy.data.materials.get(name)
    if mat is not None and mat.get('ghPierFinish')==key:
        return mat
    r,g,b,metal,rough=FINISH[key]
    mat=bpy.data.materials.new(name)
    mat['ghPierFinish']=key
    mat.use_nodes=True
    node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    mat.diffuse_color=(r,g,b,1.)
    node.inputs['Base Color'].default_value=(r,g,b,1.)
    node.inputs['Metallic'].default_value=metal
    node.inputs['Roughness'].default_value=rough
    return mat


def build_pier(label,y,top_z,xs,ground_zs):
    """Link absolute-coordinate objects for one estimated pier and return them."""
    import bpy
    m=make_pier(label,y,top_z,xs,ground_zs)
    group=bpy.data.collections.new('GH_Pier_'+label)
    bpy.context.scene.collection.children.link(group)
    group['estimate']=True
    group['observations']=json.dumps(VIEWS,ensure_ascii=False)
    group['assumedDimensions']=json.dumps(PARAMETERS,separators=(',',':'))
    group['axisAndBases']=json.dumps([[float(x),float(z)] for x,z in zip(xs,ground_zs)])
    group['actualModelCapDepth']=min(PARAMETERS['capDepth'],
                                   top_z-PARAMETERS['capTopDrop']-max(ground_zs)-1.28)
    mats={key:_material(bpy,key) for key in FINISH}
    result=[]
    for (part,key),(verts,triangles) in m.parts.items():
        mesh=bpy.data.meshes.new('GH_Pier_'+part+'_'+key)
        mesh.from_pydata(verts,[],triangles)
        mesh.update()
        if mesh.validate() or len(mesh.polygons)!=len(triangles):
            raise ValueError('Invalid pier mesh '+mesh.name)
        if '_Column' in part:
            for face in mesh.polygons:
                face.use_smooth=abs(face.normal.z)<.85
        mesh.materials.append(mats[key])
        obj=bpy.data.objects.new(mesh.name,mesh)
        obj['estimate']=True
        obj['scope']='J104 trial geometry in metres, dimensions and placement estimated'
        obj['source']='Kakao 1211729113 124/-8, 304/0'
        obj['pierLabel']=label
        obj['axisY']=float(y)
        obj['deckCrownZ']=float(top_z)
        obj['part']=part
        obj['finish']=key
        group.objects.link(obj)
        result.append(obj)
    return result
