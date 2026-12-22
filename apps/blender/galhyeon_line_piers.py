"""P1 to P12. Independent, unplaced Galhyeon viaduct study in metres.

The caller supplies the road crown and separate foot elevations. +X runs
right, +Y toward Seongnam. Leave station skew, slopes along the route and
map transforms to the parent assembly. Assumed dimensions are for drawing.
"""
import json
from math import cos, isfinite, pi, sin
import re
import warnings

import galhyeon_piers as r2
import galhyeon_girders as steel
import galhyeon_light_girders as light
from galhyeon_section import Model

FINISH = r2.FINISH
VIEWS = (('1211808938',37,-5), ('1211803979',205,0), *r2.VIEWS)
PHOTOS = 'packages/gis/galhyeon-field-review.json#2046-3'
# June 2026 street observations. Use level views for the numbered crossheads.
# The April city photograph shows P8, P9, P10 and P11 together.
LABEL_VIEWS = {
    'P1': ('1211803841',236,0),
    'P2': ('1211808938',37,0),
    'P3': ('1211803810',277,0),
    'P4': ('1211803979',282,0),
    'P5': ('1211803785',281,0),
    'P6': ('1211729113',304,0),
    'P7': ('1211808434',213,0),
    'P8': ('1211808427',213,0),
    'P10': ('1211808411',213,0),
    'P11': ('1211808405',247,0),
}
PHOTO_LABELS = frozenset(('P8','P9','P10','P11'))
READ_LABELS = frozenset(LABEL_VIEWS) | PHOTO_LABELS
PARAMETERS = dict(r2.PARAMETERS,
                  minShaft=1.28, minCapDepth=1.134, steelStations=(5,8), shallowCentres=light.PARAMETERS['centreX'],
                  shallowSeatWidth=1.20, shallowContactWidth=light.PARAMETERS['bearingWidth'],
                  shallowContactLength=light.PARAMETERS['bearingLength'],
                  shallowGirderDepth=light.PARAMETERS['depth'])


def station_number(label):
    if not isinstance(label,str) or not re.fullmatch(r'P(?:[1-9]|1[0-2])',label):
        raise ValueError('Expected a pier label from P1 to P12')
    return int(label[1:])


def span_girders(number, face):
    """Previous (-Y) starts at P(n-1). Next (+Y) starts at Pn."""
    if face not in (-1,1):
        raise ValueError('Use -1 or 1 for the bearing row direction')
    a,b=PARAMETERS['steelStations']
    start=number-1 if face<0 else number
    return steel if a<=start<b else light


def _light_bearing(m,part,x,y,base,contact):
    """Narrow concrete pedestal, shim, bearing pad and upper plate.

    The three-box span uses the existing wider units. Do not scale the whole
    crosshead: its ends and both column centres stay in the same places.
    """
    p=light.PARAMETERS
    width=p['bearingWidth']
    length=p['bearingLength']
    z=contact-.307
    if z<=base+.065 or width>p['lowerWidth'] or length/2+p['endInset']>p['bearingOffsetY']:
        raise ValueError('Incompatible shallow contact at '+part)

    def rectangle(w,l,h):
        return [(x+i*w/2,y+j*l/2,h) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    m.prism(part,'Seat',rectangle(PARAMETERS['shallowSeatWidth'],1.010,base),
            rectangle(1.089,.951,z))
    m.box(part,'Edge',x,y,z+.017,1.057,.923,.034)
    m.box(part,'Steel',x,y,z+.061,1.018,.886,.054)
    m.box(part,'Pad',x,y,z+.171,.568,.623,.166)
    for h in (.124,.168,.212):
        m.box(part,'Steel',x,y,z+h,.582,.636,.009)
    m.box(part,'Steel',x,y,contact-.0265,width,length,.053)
    for dx in (-.379,.379):
        for dy in (-.309,.309):
            r2._vertical(m,part,'Bolt',x+dx,y+dy,z+.088,z+.103,.058,n=12)
            r2._vertical(m,part,'Steel',x+dx,y+dy,z+.103,z+.143,.046,n=6)


def _rows(m,half,number,side,y,top_z,cap):
    for face,suffix in ((-1,'Prev'),(1,'Next')):
        module=span_girders(number,face)
        support=r2._bearing if module is steel else _light_bearing
        offset=module.PARAMETERS.get('bearingOffsetY',PARAMETERS['bearingOffsetY'])
        for i,axis in enumerate(module.PARAMETERS['centreX'],1):
            x=side*axis
            part=half+'_Bearing'+suffix+str(i)
            support(m,part,x,y+face*offset,cap,module.girder_bottom(x,top_z))


# Local pen coordinates on the observed white plaques, 1 unit = half a digit.
# The capital and rounded digit loops are swept as closed solids. Keep plate
# glyphs independent from the building font and the shared lettering atlas.
def _arc(x,z,r,first,last,steps=12):
    return tuple((x+r*cos(first+(last-first)*i/steps),z+r*sin(first+(last-first)*i/steps))
                 for i in range(steps+1))


GLYPHS={
    'P': (((-.56,-1),(-.56,1),(.045,1)), _arc(.045,.5,.5,pi/2,-pi/2), ((.045,0),(-.56,0))),
    '0': (_arc(0,.45,.55,0,pi),((-.55,.45),(-.55,-.45)),_arc(0,-.45,.55,pi,2*pi),
          ((.55,-.45),(.55,.45))),
    '1': (((-.41,.601),(.07,1),(.07,-1)),((-.34,-1),(.47,-1))),
    '2': (_arc(0,.45,.55,pi,-pi/4),((.389,.061),(-.55,-1),(.55,-1))),
    '3': (_arc(-.025,.497,.503,pi*.904,-pi/2),_arc(-.025,-.502,.5,pi/2,-pi*.924)),
    '4': (((.304,-1),(.304,1),(-.586,-.313),(.594,-.313)),),
    '5': (((.51,1),(-.442,1),(-.533,.14),(-.15,.205)),
          _arc(-.05,-.397,.603,pi*.553,-pi*.868,16)),
    '6': (_arc(0,-.45,.55,0,2*pi,20),((-.55,-.45),(-.55,.45)),_arc(0,.45,.55,pi,.207*pi)),
    '7': (((-.582,1),(.544,1),(-.249,-1)),),
    '8': (_arc(0,.5,.5,0,2*pi,18),_arc(0,-.5,.5,0,2*pi,18)),
    '9': (_arc(0,.45,.55,0,2*pi,20),((.55,.45),(.55,-.45)),_arc(0,-.45,.55,0,-.793*pi)),
}


def _plaque(m,label,x,y,face,z):
    if label in ('P6','P7'):
        r2._plaque(m,label,x,y,face,z)
        return
    part=label+'_Number'
    front=y+face*(PARAMETERS['capLengthY']/2+.029)
    for material,extra,offset,length in (('Steel',.011,-.011,.029),('Plaque',0.,.002,.012)):
        a=PARAMETERS['plateWidth']/2+extra
        b=PARAMETERS['plateHeight']/2+extra
        m.section(part,material,[(x+u,z+v) for u,v in (
            (-a+.029,-b),(a-.029,-b),(a,-b+.029),(a,b-.029),
            (a-.029,b),(-a+.029,b),(-a,b-.029),(-a,-b+.029))],front+offset*face,length)
    for dx in (-.438,.438):
        for dz in (-.247,.247):
            m.section(part,'Bolt',[(x+dx+.016*cos(i*pi/6),z+dz+.016*sin(i*pi/6))
                                   for i in range(12)],front+face*.012,.009)
    spacing=.364 if len(label)==2 else .269
    scale=.178 if len(label)==2 else .163
    thickness=.056 if len(label)==2 else .045
    for index,char in enumerate(label):
        center=(index-(len(label)-1)/2)*spacing
        def point(u,v):
            return x-face*(center+scale*u),z+scale*v
        for stroke in GLYPHS[char]:
            for a,b in zip(stroke,stroke[1:]):
                m.beam(part,'Ink',point(*a),point(*b),front+face*.013,thickness,.011)


def _levels(label,top_z,highest):
    p=PARAMETERS
    cap=top_z-p['capTopDrop']
    exposed=cap-p['capDepth']-highest
    if exposed>=p['minShaft']:
        return cap,p['capDepth'],None
    depth=cap-highest-p['minShaft']
    minimum=p['capTopDrop']+p['minShaft']+p['minCapDepth']
    note=(f'{label}: crown Z {top_z:.4f} m, higher column base Z {highest:.4f} m, '
          f'difference {top_z-highest:.4f} m, visible shaft {exposed:.4f} m '
          f'with nominal cap {p["capDepth"]:.3f} m.')
    if depth<p['minCapDepth']-1.e-9:
        raise ValueError(note+f' Need at least {minimum:.3f} m total including '
                         f'{p["minCapDepth"]:.3f} m cap and {p["minShaft"]:.3f} m shaft. '
                         'Check grade and pier placement. No adjustment applied.')
    note+=f' Shortening both visual caps to {depth:.4f} m to leave a {p["minShaft"]:.3f} m shaft. '
    note+='No change to bases, pier axes, deck or bearing elevations.'
    return cap,depth,note


def make_pier(label,y,top_z,xs,ground_zs):
    """Return an r2 Model in absolute section coordinates without scene access."""
    number=station_number(label)
    if len(xs)!=2 or len(ground_zs)!=2:
        raise ValueError(label+': need two paired X and base Z coordinates')
    if not all(isfinite(v) for v in (y,top_z,*xs,*ground_zs)):
        raise ValueError(label+': non-finite pier input')
    pairs=sorted(zip(map(float,xs),map(float,ground_zs)))
    if not (-10.4<pairs[0][0]<-5.3 and 5.3<pairs[1][0]<10.4):
        raise ValueError(f'{label}: column centres {xs!r} outside the two r2 cap seats')
    p=PARAMETERS
    cap,depth,note=_levels(label,top_z,max(ground_zs))
    if note:
        warnings.warn(note,RuntimeWarning,stacklevel=2)
    m=Model()
    m.capDepth=depth
    m.shortShaftWarning=note
    # One branch serves both longitudinal collectors at each outer edge.
    # At the J104 crossing retain the P6/P7 orientation of the earlier study.
    face=1 if number<=6 else -1
    for x,ground in pairs:
        side=1 if x>0 else -1
        half=label+('_Right' if side==1 else '_Left')
        r2._column(m,half+'_Column',x,y,ground,cap-depth)
        r2._cap(m,half+'_Cap',x,y,side,cap,depth)
        _rows(m,half,number,side,y,top_z,cap)
        branch=half+'_Drain'
        r2._drain(m,branch,x,y,side,face,top_z,cap,depth,ground)
        # Ends of adjacent pipes stop 80 mm either side of the pier axis.
        # The coupling joins their ends and masks the elbow intersection.
        u=side*p['drainX']
        z=top_z-p['drainDrop']
        steel._round(m,branch,'Collar',(u,y-p['drainInset']-.034,z),
                     (u,y+p['drainInset']+.034,z),p['drainRadius']+.013,20)
        # Right side as viewed from the approach. Each face is on its own
        # carriageway cap, so the plate cannot be read in reverse.
        _plaque(m,label,x,y,-side,cap-.797)
    m.box(label+'_Split','Pad',0,y,cap-.337,p['capMedianGap']-.008,
          p['capLengthY']-.236,.536)
    return m


def _source(label):
    sources=[]
    if label in LABEL_VIEWS:
        pid,pan,tilt=LABEL_VIEWS[label]
        angle=str(pan) if tilt is None else f'{pan}/{tilt}'
        sources.append(f'Kakao 2026-06 {pid} {angle}')
    if label in PHOTO_LABELS:
        sources.append('Gwacheon 2026-04-20 '+PHOTOS)
    return ' | '.join(sources) or 'Estimated sequence only. No confirmed image of this label.'


def build_pier(label,y,top_z,xs,ground_zs):
    """Link r2-style material groups, returning the objects to the caller."""
    import bpy
    m=make_pier(label,y,top_z,xs,ground_zs)
    group=bpy.data.collections.new('GH_Pier_'+label)
    bpy.context.scene.collection.children.link(group)
    group['estimate']=True
    group['observations']=json.dumps(VIEWS,ensure_ascii=False)
    group['assumedDimensions']=json.dumps(PARAMETERS,separators=(',',':'))
    group['axisAndBases']=json.dumps([[float(x),float(z)] for x,z in zip(xs,ground_zs)])
    group['actualModelCapDepth']=float(m.capDepth)
    group['labelSource']=_source(label)
    if m.shortShaftWarning:
        group['shortShaftWarning']=m.shortShaftWarning
    mats={key:r2._material(bpy,key) for key in FINISH}
    result=[]
    for (part,key),(verts,triangles) in m.parts.items():
        mesh=bpy.data.meshes.new('GH_Pier_'+part+'_'+key)
        mesh.from_pydata(verts,[],triangles)
        mesh.update()
        if mesh.validate() or len(mesh.polygons)!=len(triangles):
            raise ValueError('Invalid pier mesh '+mesh.name)
        if '_Column' in part:
            for poly in mesh.polygons:
                poly.use_smooth=abs(poly.normal.z)<.85
        mesh.materials.append(mats[key])
        obj=bpy.data.objects.new(mesh.name,mesh)
        obj['estimate']=True
        obj['scope']='P1-P12 local visual estimate; positions and dimensions not surveyed'
        obj['source']=_source(label)
        obj['labelObserved']=label in READ_LABELS
        obj['pierLabel']=label
        obj['axisY']=float(y)
        obj['deckCrownZ']=float(top_z)
        obj['part']=part
        obj['finish']=key
        group.objects.link(obj)
        result.append(obj)
    return result
