import * as T from 'three'

// Blender daylight.crown emits 20 triangles with its lowest vertex on the
// trunk axis. Woodland is a sampled surface within the mapped forest lots.
// Swap only complete batches. The master geometry is never modified.
export function woodland(objects,ground){
  const originals=[],sites=[]
  for(const obj of objects.values()){
    if(obj.userData.layer!=='Canopy')continue
    const geometry=obj.geometry,original=geometry.index,pos=geometry.attributes.position
    if(!original||original.count%60)continue
    const crowns=[]
    for(let start=0;start<original.count;start+=60){
      let bottom=Infinity,top=-Infinity,root
      for(let i=start;i<start+60;i++){
        const index=original.getX(i),h=pos.getY(index)
        if(h<bottom){root=index;bottom=h}
        top=Math.max(top,h)
      }
      const x=pos.getX(root),z=pos.getZ(root)
      let r2=0
      for(let i=start;i<start+60;i++){
        const index=original.getX(i)
        r2=Math.max(r2,(pos.getX(index)-x)**2+(pos.getZ(index)-z)**2)
      }
      // A changed export order must never replace unrelated triangles.
      if(r2<10||r2>85||top-bottom>21)break
      const east=x+obj.position.x,north=-z-obj.position.z
      crowns.push({x:east,y:north,z:ground(east,north)-.09,
        scale:T.MathUtils.clamp(Math.sqrt(r2)*.246,1.2,1.92)})
    }
    if(crowns.length!==original.count/60)continue
    originals.push(obj)
    sites.push(...crowns)
  }
  return {sites,originals}
}
