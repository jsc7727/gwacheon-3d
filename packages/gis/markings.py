"""Road paint for the 3D model. All inputs and widths use EPSG:5186 metres.

TL_SPRD_MANAGE supplies named road axes and ROAD_BT, a corridor width,
not a surveyed number of moving lanes. TL_SPRD_RW and supplemental polygons
limit the usable area. RDL_SWAR_AS, TRL_PDCR_AS, RDL_MDST_AS and fixtures
are exclusions. Lane counts, paint widths, dash lengths, crosswalk setbacks
and the exact station of each stop bar are estimates for rendering. No lane
arrows or turn permissions are inferred. Do not use for traffic guidance.
"""
from dataclasses import dataclass, field
from itertools import combinations
from math import hypot, sqrt

import shapely as sh
from shapely.ops import substring


def _parts(geometry, kind):
    if geometry.is_empty:
        return
    if geometry.geom_type == kind:
        yield geometry
    elif hasattr(geometry, 'geoms'):
        for part in geometry.geoms:
            yield from _parts(part, kind)


def _paint(geometry, min_area):
    """Discard tangent contacts and small chips from clipped end caps."""
    parts = [p for p in _parts(geometry, 'Polygon') if p.area >= min_area]
    if not parts:
        return sh.Polygon()
    return parts[0] if len(parts)==1 else sh.MultiPolygon(parts)


def _runs(size, cuts):
    """Subtract merged station intervals without splitting at every vertex."""
    pos = 0.
    for left,right in sorted(cuts):
        if left-pos>5:
            yield pos, min(left, size)
        pos = max(pos, right)
    if size-pos>5:
        yield pos,size


def _tangent(line, distance):
    a = line.interpolate(max(0.,distance-2.))
    b = line.interpolate(min(line.length,distance+2.))
    length = hypot(b.x-a.x,b.y-a.y)
    if length < .001:
        return None
    return (b.x-a.x)/length,(b.y-a.y)/length


@dataclass
class _Road:
    line: object
    width: float
    name: str
    cuts: list = field(default_factory=list)
    crossings: list = field(default_factory=list)
    stops: list = field(default_factory=list)
    intersections: list = field(default_factory=list)

    @property
    def divided(self):
        return self.name=='과천대로' and self.width>=40

    @property
    def median(self):
        # Leave space for the divider. The mapped northeast islands are
        # ~3 m wide. Their actual outlines are excluded separately below.
        return 1.75 if self.divided else .18 if self.width>=20 else 0.

    @property
    def lanes(self):
        # Conservative graphic estimate, leaving width for sidewalks, lay-bys
        # and shoulders. No extra lanes on narrow streets with uncertain use.
        if self.divided:
            return 4
        return 3 if self.width>=27 else 2 if self.width>=20 else 1

    @property
    def spacing(self):
        return min(3.45, (self.width*.5-self.median-.85)/self.lanes)

    def cross(self, start, end, plus, minus):
        # Treat the complete crosswalk as a single gap, including the spaces
        # between bars. Resume paint only on the far side of the setback.
        self.crossings.append((start,end))
        self.cuts.append((start-2.3,end+2.3))
        if plus:
            self.stops.append((start-1.79,1,True))
        if minus:
            self.stops.append((end+1.79,-1,True))


def _roads(segments,window):
    result=[]
    margin=window.buffer(32)
    for record,shape in segments:
        name,width=record.RN,record.ROAD_BT
        # Grade-separated crossings cannot be resolved in this 2D product.
        # Do not project a motorway's marks or junctions onto surface streets.
        if not width or width<5 or name in {'제2경인고속도로','봉담과천로'}:
            continue
        for line in _parts(shape.intersection(margin),'LineString'):
            if line.length<6:
                continue
            line=sh.remove_repeated_points(line,.035)
            road=_Road(line,float(width),name)
            # Avoid a diagonal paint chord across a tight address-line corner.
            # A shallow bend stays as the original series of measured points.
            coords=list(line.coords)
            pos=0.
            for a,b,c in zip(coords,coords[1:],coords[2:]):
                dx,dy=b[0]-a[0],b[1]-a[1]
                ux,uy=c[0]-b[0],c[1]-b[1]
                pos+=hypot(dx,dy)
                if dx*ux+dy*uy < .76*hypot(dx,dy)*hypot(ux,uy):
                    half=max(3.,width*.53)
                    road.cuts.append((pos-half,pos+half))
            result.append(road)
    return result


def _nodes(roads):
    """True line crossings plus T-shaped ends which stop short of an axis."""
    nodes=[]
    for a,b in combinations(roads,2):
        slack=max(a.width,b.width)*.5+1.2
        if a.line.distance(b.line)>slack:
            continue
        hits=[(p,None,0.) for p in _parts(a.line.intersection(b.line),'Point')]
        for src,dst in ((a,b),(b,a)):
            for end,vertex in enumerate((src.line.coords[0],src.line.coords[-1])):
                p=sh.Point(vertex)
                dist=p.distance(dst.line)
                if dist>dst.width*.5+1.2 or any(p.distance(q)<=slack for q,_,_ in hits):
                    continue
                q=dst.line.interpolate(dst.line.project(p))
                along=_tangent(src.line,src.line.length if end else 0.)
                if not along:
                    continue
                # A near miss at the back of a terminal does not create a T.
                towards=(q.x-p.x)*along[0]+(q.y-p.y)*along[1]
                if dist>3. and (towards if end else -towards)<dist*.55:
                    continue
                hits.append((q,src,dist))
        for p,terminal,residual in hits:
            u,v=a.line.project(p),b.line.project(p)
            da,db=_tangent(a.line,u),_tangent(b.line,v)
            if not da or not db:
                continue
            sine=abs(da[0]*db[1]-da[1]*db[0])
            if sine<.25:
                continue
            cosine=sqrt(max(0.,1.-sine*sine))
            # Account for skewed junctions at the outermost moving lane.
            for own,other,station in ((a,b,u),(b,a,v)):
                gap=residual if terminal is own else 0.
                extent=((other.width+own.width*cosine)*.5-gap)/max(sine,.5)
                half=min(other.width+.28*own.width,extent)+1.2
                half=max(2.5,half)
                own.cuts.append((station-half,station+half))
                nodes.append((p,own,station,half))
    return nodes


def _signals(roads,nodes,junctions):
    """Only a supplied, observed junction can add bars without a crosswalk."""
    for point in junctions:
        p=point if isinstance(point,sh.Point) else sh.Point(point)
        if not roads:
            return
        nearby=[n for n in nodes if n[0].distance(p) <= 9.]
        if nearby:
            entries=[(road,s,half) for _,road,s,half in nearby]
        else:
            nearest=min(roads,key=lambda r:r.line.distance(p))
            if nearest.line.distance(p)>min(9.,nearest.width*.5+2.):
                continue
            entries=[(nearest,nearest.line.project(p),max(4.,nearest.width*.26))]
        for road,s,half in entries:
            road.cuts.append((s-half,s+half))
            for side in (1,-1):
                station=s-side*(half+.58)
                # Do not duplicate an approach already controlled by a
                # mapped crosswalk or put a bar on its outgoing carriageway.
                if not any(l-9. <= station <= r+9. for l,r in road.crossings):
                    road.stops.append((station,side,False))


def _crossings(roads,cross):
    for polygon in _parts(cross,'Polygon'):
        centre=polygon.centroid
        outline=list(polygon.minimum_rotated_rectangle.exterior.coords)
        a,b=max(zip(outline,outline[1:]),key=lambda e:hypot(e[1][0]-e[0][0],e[1][1]-e[0][1]))
        length=hypot(b[0]-a[0],b[1]-a[1])
        if length<2.:
            continue
        near=[]
        for road in roads:
            d=centre.distance(road.line)
            # A crosswalk over a side road may touch a larger parallel road.
            # Require a centre-line match and compare the crossing axis.
            if d>min(length*.51,road.width*.5+.55):
                continue
            s=road.line.project(centre)
            tangent=_tangent(road.line,s)
            if not tangent:
                continue
            dx,dy=tangent
            cosine=abs(dx*(b[0]-a[0])+dy*(b[1]-a[1]))/length
            if cosine>.62:
                continue
            q=road.line.interpolate(s)
            along=[s+(x-q.x)*dx+(y-q.y)*dy for x,y in polygon.exterior.coords]
            right=[(x-q.x)*dy-(y-q.y)*dx for x,y in polygon.exterior.coords]
            if min(right)>1.5 or max(right)<-1.5:
                continue
            near.append((d/road.width+cosine,road,min(along),max(along),max(right),-min(right)))
        if near:
            _,road,start,end,r,l=min(near,key=lambda v:v[0])
            margin=road.median+1.65
            road.cross(start,end,r>=margin,l>=margin)


def _stop_bars(road,allowed):
    used=[]
    for s,sign,at_cross in sorted(road.stops,key=lambda v:not v[2]):
        if not at_cross and road.width<7:
            continue
        if min(s,road.line.length-s)<1.3:
            continue
        if any(sign==old and abs(s-t)<10. for t,old in used):
            continue
        # At an intersection never paint an outgoing half of a crosswalk
        # inside the crossing road. The approach side remains eligible.
        if any(l+.10 < s < r-.10 for l,r in road.intersections):
            continue
        axis=_tangent(road.line,s)
        if not axis:
            continue
        dx,dy=axis
        p=road.line.interpolate(s)
        inner=road.median+.25
        outer=road.median+road.spacing*road.lanes-.10
        points=[(p.x+t*dx+sign*dy*u,p.y+t*dy-sign*dx*u) for u,t in
                ((inner,-.225),(outer,-.225),(outer,.225),(inner,.225))]
        rect=sh.Polygon(points)
        visible=rect if allowed.covers(rect) else rect.intersection(allowed)
        portions=list(_parts(visible,'Polygon'))
        if not portions:
            continue
        piece=max(portions,key=lambda p:p.area)
        if piece.area<max(.65,rect.area*.58):
            continue
        used.append((s,sign))
        road.cuts.append((s-.51,s+.51))
        yield piece


def _dashes(path):
    # Substring follows every surveyed bend. A straight chord between two
    # sampled points can leave the lane on a short offset curve.
    pos=1.0
    while pos+2.5<path.length:
        line=substring(path,pos,min(pos+4.,path.length))
        if line.length>=2.5:
            yield line.buffer(.086,cap_style='flat',quad_segs=2)
        pos+=9.


def _dividers(roads, medians):
    """Pick only the long, centrally aligned islands, not kerbside islands."""
    if medians is None or medians.is_empty:
        return sh.Polygon()
    main=sh.union_all([r.line for r in roads if r.divided])
    if main.is_empty:
        return sh.Polygon()
    return sh.union_all([p for p in _parts(medians,'Polygon')
                         if p.length>62 and p.centroid.distance(main)<4.5
                         and p.area>p.length*.82])


def design(surface,walks,cross,segments,window,fixtures,junctions,medians=None):
    """Return disjoint yellow, white, stop and unassigned turn polygons."""
    roads=_roads(segments,window)
    nodes=_nodes(roads)
    for road in roads:
        road.intersections=list(road.cuts)
    full=sh.union_all(cross) if isinstance(cross,(list,tuple)) else cross
    _crossings(roads,full)
    _signals(roads,nodes,junctions)
    blockers=[walks.buffer(.14,quad_segs=2),full.buffer(.47,quad_segs=3),
              fixtures.buffer(.11,quad_segs=2)]
    if medians is not None and not medians.is_empty:
        blockers.append(medians.buffer(.15,quad_segs=2))
    free=surface.intersection(window).buffer(-.74,quad_segs=2).difference(sh.union_all(blockers))
    # The survey still includes old local axes beside some new arteries.
    # Prevent a second yellow centre from running down a through lane.
    major=sh.union_all([r.line.buffer(r.width*.49,quad_segs=3,cap_style='flat')
                        for r in roads if r.width>=17])
    local=free.difference(major)
    sh.prepare(free)
    sh.prepare(local)
    bars=sh.union_all([bar for road in roads
                     for bar in _stop_bars(road,local if road.width<17 else free)])
    lane_area=free.difference(bars.buffer(.22,quad_segs=2))
    # Suppress short fragments of obsolete local alignment which fall
    # just inside a much newer kerb. A true centre needs a lane on each side.
    branch_support=surface.buffer(-2.7,quad_segs=3).difference(
        sh.union_all([major.buffer(1.,quad_segs=3),walks.buffer(2.3,quad_segs=3)]))
    islands=_dividers(roads,medians)
    if not islands.is_empty:
        measured_edges=islands.buffer(.41,quad_segs=4).difference(
            islands.buffer(.223,quad_segs=4))
        replace=islands.buffer(1.95,quad_segs=4)
    centre,branches,white=[],[],[]
    for road in roads:
        if road.width<9:
            continue
        for a,b in _runs(road.line.length,road.cuts):
            stretch=substring(road.line,a,b)
            if stretch.length<5:
                continue
            median=road.median
            measured=road.divided and not islands.is_empty and stretch.distance(islands)<5.
            if measured:
                corridor=stretch.buffer(6.5,cap_style='flat',quad_segs=4)
                centre.append(measured_edges.intersection(corridor))
            for shift in ([-median,median] if median else [0.]):
                track=stretch.offset_curve(shift,quad_segs=4) if shift else stretch
                for axis in _parts(track,'LineString'):
                    target=branches if road.width<17 else centre
                    stripe=axis.buffer(.091,cap_style='flat',quad_segs=3)
                    target.append(stripe.difference(replace) if measured else stripe)
            for j in range(1,road.lanes):
                offset=median+j*road.spacing
                for d in (offset,-offset):
                    for chord in _parts(stretch.offset_curve(d,quad_segs=4),'LineString'):
                        white.extend(_dashes(chord))
    centre.append(sh.union_all(branches).intersection(branch_support))
    yellow=_paint(sh.union_all(centre).intersection(lane_area),.38)
    white_area=lane_area.difference(yellow.buffer(.14,quad_segs=2))
    return {'Stripe':yellow,'Dash':_paint(sh.union_all(white).intersection(white_area),.24),
            'Stop':_paint(bars,.65),'Turn':sh.Polygon()}
