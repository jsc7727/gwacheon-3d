"""Closely spaced light-grey soffit members of the Galhyeon viaduct study.

The caller supplies pier stations and the pavement crown in local metres.
+X right, +Y towards Seongnam. Apply station skew and georeferencing once,
in the parent assembly. These are assumed visual fits, not engineering data.
"""
import json
from math import ceil, isfinite

from galhyeon_section import HALF, Model, REF
from galhyeon_girders import PARAMETERS as BOX, FINISH as BOX_FINISH
from galhyeon_girders import _road, _deck, _joint, _pipe, _strip

VIEWS = (
    ('1211808938',37,0,'2026-06 P2–P3 하부의 밝은 평행 부재와 좁은 간격'),
    ('1211808938',85,0,'2026-06 밝은 회색 하부의 반복과 외측 가장자리'),
    ('1211803979',205,0,'2026-06 P5에서 보이는 저면 형상과 색의 전환'),
    ('1211803810',277,-27,'2026-06 왼쪽 네 열 사이의 밝은 가로 연결대'),
)
SCREEN_VIEWS = (
    ('1211808427',213,0,'2026-06 P8–P11 사이의 녹색 중앙 띠'),
    ('1211808411',213,0,'2026-06 P8–P11 사이의 녹색 중앙 띠'),
)
# Review metadata for the two city photographs is also available in
# packages/gis/galhyeon-field-review.json. No image is used as a texture.
PHOTOS = (
    ('2046-3','2026-04-20','5676cba3fdacdeecd3fc3739a439740dea5e3d90150695a691d2d37392f7d4be'),
    ('2066-1','2026-04-24','80a8edfb90ddb10356c3bbcd8881966a06b359c79845bc9564e9343cb27f5544'),
)

# Flat bearing seats match the paired supports of the transition piers.
# Keep terminal gaps and the collector compatible with the steel-box spans.
PARAMETERS = dict(
    centreX=(1.37,3.53,5.69,7.85,10.01,12.17,14.33),
    depth=1.55,lowerWidth=.94,upperWidth=1.22,webWidth=.236,
    lowerThickness=.177,upperThickness=.099,endBlockLength=1.13,endBlockWidth=.83,
    bearingOffsetY=.583,bearingLength=.964,bearingWidth=.84,
    frameInset=1.55,maxFramePitch=8.9,diaphragmDepth=.356,
    flangeBevel=.023,webHaunch=.101,formJointPitch=3.7,
    screenHalfWidth=.955,screenSag=.088,screenEndInset=1.34,screenTiePitch=1.625,
    **{k:BOX[k] for k in ('centreSeamHalf','endInset','drainX','drainInset',
                          'drainDrop','drainOuterDiameter','maxHangerPitch','maxInletPitch')},
)


def girder_bottom(x,top_z):
    """Contact Z at each girder axis, accounting for the shared 2% crossfall."""
    return _road(x,top_z)-PARAMETERS['depth']


# Linear RGB, metallic, roughness. These light surfaces do not recolour
# the deeper steel boxes. Keep matching finishes on common collector parts.
FINISH = {
    'Soffit':(.367,.393,.406,.02,.84),
    'Web':(.542,.553,.552,.01,.81),
    'Base':(.589,.587,.566,.02,.77),
    'Lip':(.636,.644,.637,.04,.72),
    'Joint':(.314,.321,.312,.03,.86),
    'Screen':(.052,.242,.132,0,.87),
    'Binding':(.136,.302,.203,.08,.72),
    **{k:BOX_FINISH[k] for k in ('Rib','Gasket','Nickel','Washer','Drain')},
}


def _pan(m,name,left,right,y,length,top_z):
    """Exposed underside only. Fit both breaks of the original crown."""
    crown=REF['flatCrown']
    cuts=[left]+[x for x in (-crown,crown) if left<x<right]+[right]
    for a,b in zip(cuts,cuts[1:]):
        _strip(m,name,'Soffit',a,b,y,length,lambda x:_deck(x,top_z),.013)


def _line(m,name,x,start,end,top_z,frames):
    p=PARAMETERS
    y=(start+end)*.5
    length=end-start-2*p['endInset']
    inner=length-2*p['endBlockLength']
    z=girder_bottom(x,top_z)
    half=p['lowerWidth']/2
    upper=p['upperWidth']/2
    web=p['webWidth']/2
    bevel=p['flangeBevel']
    # The flat contact width is 894 mm, wider than the 840 mm bearing.
    # Only the upper lip follows the crossfall.
    heel=z+p['lowerThickness']
    m.section(name,'Base',[(x-half,z+bevel),(x-half+bevel,z),
                            (x+half-bevel,z),(x+half,z+bevel),
                            (x+half,heel),(x-half,heel)],y,length)
    low=heel+p['webHaunch']
    high=_deck(x,top_z)-p['upperThickness']-p['webHaunch']
    if high<=low:
        raise ValueError('Incompatible slab depth')
    m.section(name,'Web',[(x-half,heel),(x+half,heel),(x+web,low),(x-web,low)],y,inner)
    m.box(name,'Web',x,y,(low+high)*.5,2*web,inner,high-low)
    def ceiling(t):
        return _deck(t,top_z)-p['upperThickness']
    m.section(name,'Web',[(x-web,high),(x+web,high),
                           (x+.38,ceiling(x+.38)),(x-.38,ceiling(x-.38))],y,inner)
    crown=REF['flatCrown']
    a,b=x-upper,x+upper
    cuts=[a]+[t for t in (-crown,crown) if a<t<b]+[b]
    for l,r in zip(cuts,cuts[1:]):
        _strip(m,name,'Lip',l,r,y,length,lambda t:_deck(t,top_z),p['upperThickness'])
    # Thick end blocks stop short of the pier axis. Their limits never
    # intrude into the gap shared with another span, even at a skew joint.
    block=p['endBlockWidth']/2
    for station,sign in ((start,1),(end,-1)):
        axis=station+sign*(p['endInset']+.5*p['endBlockLength'])
        m.section(name+'_Ends','Web',[(x-block,heel),(x+block,heel),
                  (x+block,ceiling(x+block)),(x-block,ceiling(x-block))],axis,p['endBlockLength'])
    # Small paired edge lines and form seams, with no geometry below the
    # pad contact face. They are relief fits, not a claim about construction.
    joints=max(1,round(inner/p['formJointPitch']))
    for d in (-1,1):
        m.box(name,'Lip',x+d*(half+.003),y,z+.052,.008,length,.025)
        for i in range(1,joints):
            station=y+inner*(i/joints-.5)
            if any(abs(t-station)<.14 for t in frames):continue
            m.box(name+'_Lines','Joint',x+d*(web+.002),station,
                  (low+high)/2,.005,.013,high-low-.006)


def _cross(m,name,a,b,y,top_z):
    """Pale transverse links with a slight slope between adjacent webs."""
    half=PARAMETERS['webWidth']/2
    left,right=a+half,b-half
    h=PARAMETERS['diaphragmDepth']
    z1,z2=(girder_bottom(x,top_z)+.316 for x in (a,b))
    m.section(name,'Web',[(left,z1),(right,z2),(right,z2+h),(left,z1+h)],y,.118)
    m.section(name,'Lip',[(left,z1-.024),(right,z2-.024),
                          (right,z2),(left,z1)],y,.168)
    for x,z in ((left,z1),(right,z2)):
        m.box(name,'Base',x+(.026 if x==left else -.026),y,z+h/2,.052,.203,h+.025)


def _screen(m,start,end,top_z):
    """Only opt in at the P8–P11 observations. No function is assumed."""
    p=PARAMETERS
    half=p['screenHalfWidth']
    z=girder_bottom(p['centreX'][0],top_z)-.023
    sag=p['screenSag']
    length=end-start-2*p['screenEndInset']
    y=(start+end)*.5
    name='GH_Light_MedianScreen'
    count=max(1,ceil(length/p['screenTiePitch']))
    for d in (-1,1):
        x=half*d
        # Two folded sheets and a central seam stand in for the fine mesh
        # in the photos. End ties stay clear of the bearing and cap volumes.
        m.section(name,'Screen',[(0,z-sag),(x,z),(x,z-.012),(0,z-sag-.012)],y,length)
        m.box(name,'Binding',x,y,z+.001,.036,length,.048)
        for i in range(count+1):
            t=y+(length-.032)*(i/count-.5)
            m.beam(name,'Binding',(0,z-sag-.019),(x,z-.019),t,.016,.027)
    m.box(name,'Binding',0,y,z-sag-.009,.028,length,.036)


def make_girders(start_y,end_y,top_z,*,median_screen=False):
    """Build just the underside as a numerical Model. All dimensions in m."""
    if not all(isfinite(x) for x in (start_y,end_y,top_z)):
        raise ValueError('Non-finite span coordinates')
    start,end=sorted((start_y,end_y))
    length=end-start
    p=PARAMETERS
    if length<=2*p['frameInset']+.5:
        raise ValueError('Span too short for two end frames')
    n=max(1,ceil((length-2*p['frameInset'])/p['maxFramePitch']))
    frames=[start+p['frameInset']+i*(length-2*p['frameInset'])/n for i in range(n+1)]
    m=Model()
    for d,side in ((1,'Seongnam'),(-1,'Anyang')):
        run='GH_Light_'+side
        previous=p['centreSeamHalf']
        upper=p['upperWidth']/2
        y=(start+end)/2
        for i,x in enumerate(p['centreX'],1):
            _line(m,run+str(i),d*x,start,end,top_z,frames)
            a,b=sorted((previous*d,(x-upper)*d))
            _pan(m,run+'_Slab',a,b,y,length,top_z)
            previous=x+upper
        a,b=sorted((previous*d,(HALF+.16)*d))
        _pan(m,run+'_Slab',a,b,y,length,top_z)
        lines=sorted(d*x for x in p['centreX'])
        for station in frames:
            for a,b in zip(lines,lines[1:]):
                _cross(m,run+'_Links',a,b,station,top_z)
        m.box(run+'_MedianEdge','Gasket',d*(p['centreSeamHalf']+.024),
              y,_deck(0,top_z)-.081,.048,length,.135)
        _pipe(m,run,d,start,end,top_z)
        _joint(m,run,d,start,1,top_z)
        _joint(m,run,d,end,-1,top_z)
    if median_screen:
        _screen(m,start,end,top_z)
    return m


def _material(bpy,key):
    name='GH_Light_'+key
    mat=bpy.data.materials.get(name)
    if mat is not None and mat.get('ghLightFinish')==key:
        return mat
    red,green,blue,metal,rough=FINISH[key]
    mat=bpy.data.materials.new(name)
    mat['ghLightFinish']=key
    mat.use_nodes=True
    node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    mat.diffuse_color=(red,green,blue,1.)
    node.inputs['Base Color'].default_value=mat.diffuse_color
    node.inputs['Metallic'].default_value=metal
    node.inputs['Roughness'].default_value=rough
    return mat


def build_girders(start_y,end_y,top_z,*,median_screen=False):
    """Link the new pieces only, returning the same flat list as the boxes."""
    import bpy
    m=make_girders(start_y,end_y,top_z,median_screen=median_screen)
    start,end=sorted((start_y,end_y))
    group=bpy.data.collections.new(f'GH_LightGirders_{start:.3f}_{end:.3f}')
    bpy.context.scene.collection.children.link(group)
    views=VIEWS+(SCREEN_VIEWS if median_screen else ())
    group['assumedDimensions']=json.dumps(PARAMETERS,separators=(',',':'))
    group['observations']=json.dumps(views,ensure_ascii=False)
    group['photoReferences']=json.dumps(PHOTOS)
    group['r2Interface']=json.dumps({k:REF[k] for k in ('slab','surfacing','fall','flatCrown')})
    group['medianScreen']=bool(median_screen)
    mats={}
    result=[]
    for (part,key),(vertices,faces) in m.parts.items():
        if key not in mats:
            mats[key]=_material(bpy,key)
        mesh=bpy.data.meshes.new(part+'_'+key)
        mesh.from_pydata(vertices,[],faces)
        mesh.update()
        if mesh.validate() or len(mesh.polygons)!=len(faces):
            raise ValueError('Invalid light girder mesh '+mesh.name)
        mesh.materials.append(mats[key])
        obj=bpy.data.objects.new(mesh.name,mesh)
        obj['scope']='Galhyeon light-grey underside, estimated spacing, count and depth'
        obj['source']=('Kakao 1211808427 and 1211808411 213, city 2046-3 / 2066-1'
                       if part.endswith('_MedianScreen') else
                       'Kakao 1211808938 37/0, 85/0; 1211803979 205/0; 1211803810 277/-27')
        obj['part']=part
        obj['startY']=start
        obj['endY']=end
        obj['deckCrownZ']=top_z
        obj['assumedDepth']=PARAMETERS['depth']
        obj['finish']=key
        obj['estimate']=True
        group.objects.link(obj)
        result.append(obj)
    return result
