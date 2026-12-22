import clearance from '../../packages/gis/galhyeon-clearance.json' with {type:'json'}
import city from '../../packages/assets/dist/city.json' with {type:'json'}
import forest from '../../packages/gis/overview-forest.json' with {type:'json'}

// Pack held entries at the tail ONCE, before the first upload. These buffers
// belong only to overview display instances. Keep matrix, tint and every spray
// together. No shader discard: the same count limits the shadow caster.
function partition(mesh,count,held,stride){
  const keep=count-held.size
  let tail=count-1
  for(const id of held){
    if(id>=keep)continue
    while(held.has(tail))tail--
    for(const {array,itemSize} of [mesh.instanceMatrix,mesh.instanceColor]){
      const width=itemSize*stride
      for(let i=0;i<width;i++){
        const a=id*width+i,b=tail*width+i
        const tmp=array[a]
        array[a]=array[b]
        array[b]=tmp
      }
    }
    tail--
  }
  // If the first draw has the extension enabled, don't derive a permanent
  // culling sphere from only the reduced set.
  mesh.computeBoundingSphere()
  return active=>{mesh.count=(active?keep:count)*stride}
}

export function viaductForest(crowns){
  const setCounts=[]
  function register(key,meshes){
    const count=clearance[key+'Count'],ids=clearance[key]
    if(!Array.isArray(ids)||!ids.length)return
    const held=new Set(ids)
    if(held.size!==ids.length||ids.some(i=>!Number.isInteger(i)||i<0||i>=count)||
       meshes.some(([mesh,stride])=>mesh.count!==count*stride))return
    for(const [mesh,stride] of meshes)setCounts.push(partition(mesh,count,held,stride))
  }
  // A new map export or resampling can reorder the IDs. Fall back to the
  // complete forest if the mask was generated against a different snapshot.
  if(crowns&&city.sha256===clearance.packedSHA256){
    register('canopy',[[crowns.centers,1],[crowns.sprays,10]])
  }
  return {
    addOuter(mesh){
      if(forest.sha256===clearance.outerSHA256)register('outer',[[mesh,1]])
    },
    set(active){for(const apply of setCounts)apply(active)}
  }
}
