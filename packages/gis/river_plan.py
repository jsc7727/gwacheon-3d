"""District streams. Geometry is a reconstruction, not an as-built survey.

Geometry enters/leaves prepare.py in EPSG:5186. The terrain and the common
web/UE walk mesh use metres relative to the same city origin as the buildings.
Section dimensions and low seasonal flow are estimates from the city photographs.
"""
import json
from pathlib import Path
from collections import defaultdict
import numpy as np
import shapely as sh
from shapely import affinity
from shapely.ops import substring

ROOT=Path(__file__).resolve().parent
PLAN=json.loads((ROOT/'waterways.json').read_text())
ORIGIN=PLAN['origin']
KEYS=('galhyeon','jebiul')

def smooth(points):
    a=np.asarray(points,dtype=float)
    for k in (6.,3.,1.5):
        v=a[1:]-a[:-1]
        shift=v*np.minimum(.25,k/np.linalg.norm(v,axis=1))[:,None]
        a=np.stack([a[:-1]+shift,a[1:]-shift],axis=1).reshape(-1,2)
        a=np.vstack([points[0],a,points[-1]])
    return sh.LineString(a).simplify(.22)

LINES={k:smooth(PLAN[k]['guide']) for k in KEYS}

def world(g):
    return affinity.translate(g,*ORIGIN)

def local(g):
    return affinity.translate(g,-ORIGIN[0],-ORIGIN[1])

def strip(line,d):
    return line.buffer(d,quad_segs=4,single_sided=True,cap_style='flat')

def bands(window,buildings):
    """Separate bed, toe, walk and upper slope, keeping the original road
    decks above the channel and the dry-weather water ribbons narrow."""
    bounds=local(window)
    keep=local(buildings).buffer(1.15,quad_segs=3)
    zones=defaultdict(list)
    for key,line in LINES.items():
        radius=PLAN[key]['bankRadius']
        edge=line.buffer(radius,cap_style='flat',quad_segs=5).intersection(bounds).difference(keep)
        assert edge.contains(line.intersection(bounds.buffer(-.5)).difference(
            sh.union_all([sh.Point(line.coords[0]).buffer(.5),sh.Point(line.coords[-1]).buffer(.5)])))
        active=sh.Polygon()
        for side in (1,-1):
            def band(w):
                return strip(line,w*side).intersection(edge)
            # Both banks have a lower footway near the apartments. On the
            # wider Galhyeon reach retain the block revetment opposite it.
            path=side>0 or key=='jebiul'
            for mat,dist in [('Stone',1.47),('Curb',3.75 if path else 4.4),
                             ('Sand' if path else 'Concrete',6.35 if path else 7.3),
                             ('Lawn',radius+.1)]:
                part=band(dist).difference(active)
                zones[mat].append(part)
                active=active.union(part)
        zones['Lawn'].append(edge.difference(active))
        # Not every patch of riverbed is wet. Do not use parcel boundaries
        # as open water. These lengths indicate a visual low-flow state.
        fracs=[(.015,.23),(.255,.51),(.53,.745),(.767,.982)] if key=='galhyeon' else [(.032,.14),(.165,.345),(.38,.67),(.697,.94)]
        for i,(a,b) in enumerate(fracs):
            stream=substring(line,a,b,normalized=True)
            d=np.linspace(0,stream.length,max(5,int(stream.length/6)))
            p=sh.get_coordinates(sh.line_interpolate_point(stream,d))
            tangent=np.gradient(p,axis=0)
            n=tangent[:,::-1]*[-1,1]/np.linalg.norm(tangent,axis=1)[:,None]
            phase=d*.084+i
            q=p+n*(.41*np.sin(phase))[:,None]
            width=(.48 if key=='galhyeon' else .27)*(.9+.25*np.cos(phase*1.9))
            side=n*width[:,None]
            water=sh.make_valid(sh.Polygon(np.vstack([q+side,(q-side)[::-1]])))
            zones['Water'].append(water.intersection(edge))
    # Keep shared boundary coordinates equal on every part; never simplify
    # adjacent features independently, which would create cracks.
    water=sh.union_all(zones.pop('Water'))
    result={k:sh.union_all(v) for k,v in zones.items()}
    edge=sh.union_all(list(result.values()))
    assert water.difference(result['Stone']).area<.01
    return world(water),world(edge),{k:world(g) for k,g in result.items()}

class Riverbed:
    """Lower the bed without moving the existing terrain outside its outline."""
    def __init__(self,ground,edge,deck):
        self.ground,self.edge,self.deck=ground,edge,deck
        self.levels={}
        for key,line in LINES.items():
            stations=np.linspace(0,line.length,int(line.length/2)+1)
            xs=sh.get_coordinates(sh.line_interpolate_point(line,stations))
            raw=ground(*xs.T)
            # The DSM still contains earthworks. Smooth locally and avoid
            # running water uphill over a bridge or across a patch of trees.
            smoothed=np.convolve(np.pad(raw,12,mode='edge'),np.hanning(25)/12,mode='valid')
            bottom=smoothed-PLAN[key]['depth']
            if key=='jebiul':bottom=np.minimum.accumulate(bottom[::-1])[::-1]
            else:bottom=np.minimum.accumulate(bottom)
            self.levels[key]=(stations,bottom)

    def elevation(self,xy,wet=False):
        points=sh.points(xy)
        surface=self.ground(*xy.T)-.15
        z=surface.copy()
        for key,line in LINES.items():
            x0,y0,x1,y1=line.bounds
            mask=(xy[:,0]>x0-14)&(xy[:,0]<x1+14)&(xy[:,1]>y0-14)&(xy[:,1]<y1+14)
            q=points[mask]
            if not len(q):continue
            d=sh.distance(q,line)
            pos=sh.line_locate_point(line,q)
            base=np.interp(pos,*self.levels[key])
            ramp=np.clip((d-6.35)/(PLAN[key]['bankRadius']-6.35),0.,1.)
            floor=base+np.interp(d,[0,1.47,3.75,6.35],[0,.018,.89,.91])
            if wet:floor=base+.043
            rim=surface[mask]
            target=np.minimum(rim-.04,floor)*(1-ramp)+rim*ramp
            # Blend only clipped banks and termini back to ground level.
            fade=np.clip(sh.distance(self.edge.boundary,q)/1.2,0,1)
            fade*=np.clip(np.minimum(pos,line.length-pos)/10,0.,1.)
            z[mask]=np.minimum(z[mask],rim+(target-rim)*fade)
        return z

    def details(self):
        strips=[]
        # Do not carry railing or rocks through a bridge, onto a road or
        # into a building. Leave a gap for entry at the ends of the paths.
        open_area=self.edge.buffer(-.28).difference(self.deck.buffer(.85))
        sh.prepare(open_area)
        for key,line in LINES.items():
            distances=np.linspace(1.5,line.length-1.5,round(line.length/1.43))
            xy=sh.get_coordinates(sh.line_interpolate_point(line,distances))
            tangent=np.gradient(xy,axis=0)
            n=tangent[:,::-1]*[-1,1]/np.linalg.norm(tangent,axis=1)[:,None]
            for s in (-1.,1.):
                path=key=='jebiul' or s==1
                lanes=[('riprap',.62,3.52),('grass',7.65,9.2)]
                if key=='galhyeon':lanes.append(('blocks',7.1 if path else 3.9,9.25 if path else 7.1))
                if path:lanes.append(('rail',3.85,4.06))
                for kind,a,b in lanes:
                    if key=='galhyeon' and kind=='grass': continue
                    l,r=xy+n*(s*a),xy+n*(s*b)
                    valid=sh.contains_xy(open_area,*l.T)&sh.contains_xy(open_area,*r.T)
                    valid&=sh.contains_xy(open_area,*((l+r)/2).T)
                    if kind=='rail':valid&=sh.contains_xy(self.edge.difference(self.deck.buffer(3.5)),*l.T)
                    left=np.column_stack([l,self.elevation(l)])
                    right=np.column_stack([r,self.elevation(r)])
                    for group in np.split(np.where(valid)[0],np.where(np.diff(np.where(valid)[0])>1)[0]+1):
                        if len(group)<4:continue
                        length=distances[group[-1]]-distances[group[0]]
                        strips.append(dict(key=key,kind=kind,lengthM=round(length,3),
                                           left=left[group].round(5).tolist(),right=right[group].round(5).tolist()))
        return strips
