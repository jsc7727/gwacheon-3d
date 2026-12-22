"""Drape the GIS surfaces and anchor rigid buildings at the estimated grade."""
import numpy as np
import bpy

def conform(terrain,meta,batches,add):
    field=np.array(terrain['grid'])
    dx,dy=terrain['origin']
    step=terrain['step']
    meta['terrain']=terrain['meta']
    def z(x,y):
        u=(x-dx)/step
        v=(y-dy)/step
        i=u.astype(int).clip(0,field.shape[1]-2)
        j=v.astype(int).clip(0,field.shape[0]-2)
        a,b=np.clip(u-i,0,1),np.clip(v-j,0,1)
        return ((1-np.maximum(a,b))*field[j,i]+np.minimum(a,b)*field[j+1,i+1]+
                np.maximum(a-b,0)*field[j,i+1]+np.maximum(b-a,0)*field[j+1,i])

    for name,(verts,faces) in terrain['layers'].items():
        if '_' in name:
            group,mat=name.split('_')
            assert ('',group,mat) in batches
            batches['',group,mat]=(verts,faces)
        else:
            mesh=bpy.data.objects[name].data
            mesh.clear_geometry()
            mesh.from_pydata(verts,[],faces)
            mesh.update()
    for (owner,group,mat),(verts,_) in batches.items():
        if group not in ('Canopy','Lamps','Trees'):continue
        size=12 if mat.startswith('Leaf') or mat=='Light' else 10
        coords=np.array(verts).reshape(-1,size,3)
        coords[:,:,2]+=z(coords[:,0,0],coords[:,0,1])[:,None]
        verts[:]=coords.reshape(-1,3).tolist()

    for key,b in meta['buildings'].items():
        ob=bpy.data.objects[key]
        points=np.array([tuple(v.co+ob.location) for v in ob.data.vertices])
        bottom=points[points[:,2]<.01]
        if not b['height']:
            # Footprints without register height stay flat in their local frame.
            base=float(z(*bottom.mean(axis=0)[:2]))
        else:
            # Split each foundation at the original GIS wall corners. Include
            # pitched roofs (already triangulated) and the stepped podium.
            boundary={tuple(sorted(e)) for f in ob.data.polygons if abs(f.normal.z)<.02
                      for e in f.edge_keys if all(points[i,2]<.01 for i in e)}
            assert boundary,key
            samples=np.linspace(*np.array([(points[i,:2],points[j,:2]) for i,j in boundary]).transpose(1,0,2),31).reshape(-1,2)
            elevations=z(*samples.T)
            base=float(elevations.max())
            low=float(elevations.min()-base-.35)
            for i,j in boundary:
                a,c=points[i],points[j]
                add('Foundation','Stone',[(a[0],a[1],low),(c[0],c[1],low),(c[0],c[1],.015),(a[0],a[1],.015)],owner=key)
        ob.location.z=base
        b['groundM']=round(base+meta['terrain']['datumM'],4)
        ob['estimated_grade_m']=b['groundM']
