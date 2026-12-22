"""Screen the actual GLB for low glass versus the rendered walking surface.

Use after export. This measures a model gap, not a surveyed street level.
Non-door windows, retaining walls, planting beds, basement courts, and stairs
also contribute. Flagged samples require a visual check, never a blanket move.
"""
from pathlib import Path
import argparse,hashlib,json

import numpy as np
import shapely as sh
from test_studies import scene,load,ROOT

FLOOR={'Ground','Roads','RoadWidths','Forest','Park','Water'}
GROUND_LAYERS={'Road','Width','Highway','Garden','River','GardenGround'}
PANE={'Smoked','Pane0','Pane1','Pane2','Pane3','Pearl','Teal','Wave'}


class Surface:
    def __init__(self,glb):
        layers=[t for k,n in glb.nodes.items() if k in FLOOR or n.get('extras',{}).get('layer') in GROUND_LAYERS
                for _,t in glb.triangles(n,0)]
        triangles=np.concatenate(layers)
        p=sh.polygons(triangles[:,:,:2])
        keep=sh.area(p)>1.e-8
        self.tri=triangles[keep]
        self.index=sh.STRtree(p[keep])

    def heights(self,points):
        result=np.full(len(points),-np.inf)
        q,ix=self.index.query(sh.points(points),predicate='intersects')
        t=self.tri[ix]
        vectors=t[:,1:]-t[:,:1]
        w=np.linalg.solve(vectors[:,:,:2].transpose(0,2,1),(points[q]-t[:,0,:2])[...,None])[...,0]
        np.maximum.at(result,q,t[:,0,2]+np.sum(w*vectors[:,:,2],axis=1))
        return result


def low_glass(glb,key,grade):
    # Match bottom edges with an adjacent tall triangle. Include lower
    # openings that have already been extended down to a sloped frontage.
    for node in glb.parts[key]:
        layer=node['extras']['layer']
        if layer not in ('Glazing','Facade','Detail','Trim'):continue
        for mat,t in glb.triangles(node,0):
            if mat not in PANE:continue
            lo=t[:,:,2].min(axis=1)
            hi=t[:,:,2].max(axis=1)
            t=t[(lo<grade+.40)&(lo>grade-6)&(hi-lo>1.65)&(hi-lo<14)]
            for j in range(3):
                a,b,c=t[:,j],t[:,(j+1)%3],t[:,(j+2)%3]
                lengths=np.linalg.norm((b-a)[:,:2],axis=1)
                keep=(lengths>.45)&(lengths<14)&(np.abs(a[:,2]-b[:,2])<.37*lengths)&(c[:,2]>np.maximum(a[:,2],b[:,2])+1.50)
                for pair in np.stack((a[keep],b[keep]),axis=1):
                    yield pair


def audit(directory):
    city=load(directory/'map.json')
    records={}
    with scene(directory) as glb:
        surface=Surface(glb)
        for key,b in city['buildings'].items():
            if not b['height']:continue
            grade=b['groundM']-city['terrain']['datumM']
            glass=list(low_glass(glb,key,grade))
            info={'address':b['address'],'glassEdges':len(glass)}
            records[key]=info
            if not glass:continue
            a,c=np.array(glass).transpose(1,0,2)
            samples=np.stack([a+.1*(c-a),.5*(a+c),a+.9*(c-a)],axis=1).reshape(-1,3)
            z=surface.heights(samples[:,:2])
            ok=np.isfinite(z)
            info['outsideSurface']=int((~ok).sum())
            if not ok.any():continue
            v=samples[ok,2]-z[ok]
            i=np.argmax(v)
            info.update(peakM=round(float(v[i]),3),p90M=round(float(np.quantile(v,.9)),3),
                overHalfM=int((v>.5).sum()),samples=len(v),xy=samples[ok,:2][i].round(3).tolist())
    peaks=sorted(((row['peakM'],k) for k,row in records.items() if 'peakM' in row),reverse=True)
    summary=dict(bodies=len(records),withLowGlass=len(peaks),overHalfM=sum(d>.5 for d,_ in peaks))
    with (directory/'Gwacheon.glb').open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    print(summary,'highest',peaks[:8])
    return dict(scope='실제 GLB의 낮은 유리면과 보행면의 높이 차이. 지면에 가까운 창이나 계단도 포함되므로 출입문 결함 개수로 해석하지 않는다.',
                reference='EPSG:5186 ENU, local metres',origin=city['origin'],sha256=sha,summary=summary,buildings=records)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--assets',type=Path,default=ROOT.parent/'assets')
    p.add_argument('--output',type=Path,default=ROOT/'contact-review.json')
    args=p.parse_args()
    report=audit(args.assets)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
