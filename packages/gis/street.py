"""Daylight overlays. Geometry remains separate from the authoritative base mesh."""
from math import atan2, degrees
from shapely import affinity
import shapely as sh


def landscape(records, mesh, polygons, origin, window, buildings, roads, supplemental, segments, lots, shapes, channel,previous_surface):
    surface = sh.union_all([roads, supplemental])
    # Work in the source CRS until the final translation to the Blender origin.
    def local(p):
        return [round(p.x-origin[0],3),round(p.y-origin[1],3)]

    def points(layer):
        return [dict(id=r.FTR_IDN, xy=local(p)) for r,p in records(15129912,layer)
                if not buildings.intersects(p) and previous_surface.distance(p)<8]

    trees = points('RDL_TREE_PS')
    lamps = points('RDL_STLT_PS')
    walks = sh.union_all([p for _,p in records(15129912,'RDL_SWAR_AS')])
    walks = walks.intersection(window).difference(buildings)
    walks = sh.union_all([p for p in polygons(walks) if p.distance(surface)<2])
    from signal_plan import build
    from markings import design
    # Traffic symbols are added only after their support polygon is known.
    fixtures=sh.union_all([sh.Point(x+origin[0],y+origin[1]).buffer(radius,quad_segs=8)
                           for records_,radius in ((trees,.22),(lamps,.165))
                           for x,y in (t['xy'] for t in records_)])
    traffic=build(surface,walks,buildings,fixtures)
    signals=traffic['sites']
    fixtures=fixtures.union(sh.union_all([sh.Point(p['x']+origin[0],p['y']+origin[1]).buffer(.33)
                                        for p in signals]))
    # Static, illustrative indications. Green is only assigned to one
    # main axis at a time. Pedestrians see red in this still scene.
    axes={}
    for site in signals:
        for head in site['heads']:
            head['state']='red'
            if head['type']=='vehicle':
                angle=head['facing']
                ref=axes.setdefault(site['junction'],angle)
                if abs((angle-ref+90)%180-90)<23:head['state']='green'
    bars={'white':[],'yellow':[]}
    full=[]
    crossings=[]
    def stripe(g,colour):
        box=g.minimum_rotated_rectangle
        a,b,c=list(box.exterior.coords)[:3]
        if sh.Point(a).distance(sh.Point(b))<sh.Point(b).distance(sh.Point(c)):
            a,b=b,c
        angle=degrees(atan2(b[1]-a[1],b[0]-a[0]))
        center=box.centroid
        flat=affinity.rotate(g,-angle,origin=center)
        x,y,x2,y2=flat.bounds
        n=max(1,round((x2-x)/.96))
        step=(x2-x)/n
        for i in range(n):
            strip=sh.box(x+(i+.18)*step,y+.12,x+(i+.71)*step,y2-.12)
            bars[colour].append(affinity.rotate(strip.intersection(flat),angle,origin=center))
        full.append(g)
    for r,g in records(15129910,'TRL_PDCR_AS'):
        if g.intersection(surface).area < .55*g.area:continue
        stripe(g,'white')
        crossings.append(r.FTR_IDN)
    registered=sh.union_all(full)
    for entry in traffic['crossings']:
        g=affinity.translate(sh.Polygon(entry['loop']),*origin)
        assert registered.intersection(g).area<.001
        stripe(g,entry['color'])
    points=[(origin[0]+x,origin[1]+y) for x,y in traffic['centers']]
    medians=sh.union_all([g for _,g in records(15129912,'RDL_MDST_AS')]).intersection(surface)
    paint=design(surface,walks,sh.union_all(full),segments,window,fixtures,points,medians=medians)
    walkable=surface.difference(fixtures)
    road_edges=surface.difference(surface.buffer(-.32,quad_segs=2)).difference(sh.union_all(full))
    # Keep stop bars separate from pedestrian priority zones. Each material
    # is a separate layer in the GIS data and in the shared Blender file.
    # Asphalt is at -30 mm. Keep 3-5 mm of render bias on paint only.
    layers=[('Curb',road_edges,-.009),('Paving',walks,-.004),
            ('Cross',sh.union_all(bars['white']).intersection(walkable),-.025),
            ('Yellow',sh.union_all(bars['yellow']).intersection(walkable),-.025),
            ('Frame',paint['Stop'],-.026),('Stripe',paint['Stripe'],-.027),('Dash',paint['Dash'],-.027),
            ('Concrete',medians.difference(sh.union_all(full)).difference(fixtures),.045)]
    for label,geometry,z in layers:
        for key,mask in [('Road',roads),('Width',supplemental)]:
            if label=='Paving' and key=='Width':continue
            shape=geometry.intersection(mask) if label!='Paving' else geometry
            if shape.area>.01:mesh(key+'_'+label,label,shape.simplify(.008),level=z)
    print('Traffic',len(signals),'masts',len(traffic['crossings']),'additional crossings')
    # Edge paving and tree cover follow the cadastral polygons, without inventing a street layout.
    open_space = window.difference(surface).difference(buildings).difference(walks).difference(channel)
    # Surface tints distinguish paved forecourts and residential garden margins.
    surrounds = buildings.buffer(3.5,quad_segs=2).intersection(open_space)
    mesh('Garden_Plaza','Plaza',surrounds.simplify(.08),level=-.062)
    outskirts = buildings.buffer(15,quad_segs=3).intersection(open_space).difference(surrounds)
    mesh('Garden_Lawn','Lawn',outskirts.simplify(.12),level=-.099)
    apron = surface.buffer(2.2,quad_segs=2).intersection(open_space).difference(surrounds)
    mesh('Garden_Walk','Walk',apron.simplify(.06),level=-.052)
    # Keep the procedural seed distribution independent of road patches.
    old_walks=sh.union_all([p for _,p in records(15129912,'RDL_SWAR_AS')]).intersection(window).difference(buildings)
    old_walks=sh.union_all([p for p in polygons(old_walks) if p.distance(previous_surface)<2])
    baseline=window.difference(previous_surface).difference(buildings).difference(old_walks)
    plantable = []
    for k,parts in sorted(lots.items()):
        if k not in ('Forest','Park'):
            continue
        plot = sh.union_all(parts).intersection(baseline).buffer(-3,quad_segs=2)
        for p in polygons(plot):
            if p.area>180:
                plantable.append(sh.to_geojson(affinity.translate(p.simplify(.3),-origin[0],-origin[1])))
    # Locate small roof details by testing complete rectangles against the inward
    # offset footprint. Their arrangement is illustrative, not an equipment survey.
    roof_sites={}
    for color,group in enumerate(shapes):
        for key,p,h in group:
            inner=p.buffer(-.72,join_style='mitre',mitre_limit=2)
            if inner.area>8:
                mesh('Roof_'+key,'Roof'+str(color),inner,level=h+.065)
            sites=[]
            if p.area<110: continue
            for part in polygons(inner):
                if part.area<90: continue
                a,b,c=list(part.minimum_rotated_rectangle.exterior.coords)[:3]
                if sh.Point(a).distance(sh.Point(b))<sh.Point(b).distance(sh.Point(c)):
                    a,b=b,c
                angle=degrees(atan2(b[1]-a[1],b[0]-a[0]))%180
                flat=affinity.rotate(part,-angle,origin=part.centroid)
                x0,y0,x1,y1=flat.bounds
                sh.prepare(flat)
                cells=[]
                for i in range(int((x1-x0)/5.6)):
                    for j in range(int((y1-y0)/3.8)):
                        x,y=x0+3+i*5.6,y0+2.3+j*3.8
                        if flat.contains(sh.box(x-2.35,y-1.45,x+2.35,y+1.45)):
                            cells.append((x,y))
                if not cells: continue
                cx,cy=flat.centroid.coords[0]
                cells.sort(key=lambda a:(a[0]-cx)**2+(a[1]-cy)**2)
                for i,(x,y) in enumerate(cells[:max(1,min(16,len(cells)//4))]):
                    pos=affinity.rotate(sh.Point(x,y),angle,origin=part.centroid)
                    sites.append([*local(pos),angle,'service' if not i else 'panel'])
            if sites: roof_sites[key]=sites
    return dict(trees=trees,lamps=lamps,crossings=crossings,traffic=traffic,canopy=plantable,roof_sites=roof_sites)
