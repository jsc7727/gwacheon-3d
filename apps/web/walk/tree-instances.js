import {DynamicDrawUsage,InstancedBufferAttribute} from 'three'

// Only the two geometry levels compete for a limited number of slots.
// Far cutouts remain opaque alpha-tested cards; input order is sufficient.
export function treeInstances(sites,near,far,cards){
  const batches=[near,far,cards]
  const residents=batches.map(mesh=>{
    mesh.instanceColor=new InstancedBufferAttribute(new Float32Array(mesh.instanceMatrix.count*3),3)
      .setUsage(DynamicDrawUsage)
    return new Int32Array(mesh.instanceMatrix.count).fill(-1)
  })
  const entries=sites.map(({x,y,z,scale},i)=>({
    x,y,z,scale,i,variation:.12*Math.sin(x*.34+y),width:scale*(1.05+.17*Math.sin(y+x)),
    sin:Math.sin(x+y),cos:Math.cos(x+y),d2:0,lod:2
  }))
  const close=[]
  function upload(attr,count){
    if(!count)return
    attr.clearUpdateRanges()
    attr.addUpdateRange(0,count*attr.itemSize)
    attr.needsUpdate=true
  }
  return function update(x,y){
    close.length=0
    for(const p of entries){
      const dx=x-p.x,dz=p.y-y
      p.d2=dx*dx+dz*dz
      p.lod=2
      if(p.d2<132*132)close.push(p)
    }
    close.sort((a,b)=>a.d2-b.d2)
    let first=0,second=0
    for(const p of close){
      if(p.d2<52*52&&first<near.instanceMatrix.count){p.lod=0;first++}
      else if(second<far.instanceMatrix.count){p.lod=1;second++}
      else break
    }

    // A given site keeps its exact radial selection, tint, ENU pivot and
    // scale. Only the billboard angle changes while it occupies the same slot.
    const changed=[first!==near.count,second!==far.count,false]
    near.count=far.count=cards.count=0
    for(const p of entries){
      if(p.d2>=850*850)continue
      const k=p.lod,mesh=batches[k],i=mesh.count++,card=k===2
      const m=mesh.instanceMatrix.array,j=i*16
      if(residents[k][i]!==p.i){
        changed[k]=true
        residents[k][i]=p.i
        const gain=card?1.48+p.variation*1.4:1
        mesh.instanceColor.setXYZ(i,(1+p.variation)*gain,(.96+p.variation*.28)*gain,(.86-p.variation)*gain)
        m[j+5]=p.scale
        m[j+12]=p.x
        m[j+13]=p.z
        m[j+14]=-p.y
      }else if(!card)continue
      const inv=card&&p.d2?1/Math.sqrt(p.d2):0
      const c=card?(inv?(p.y-y)*inv:1):p.cos,s=card?(x-p.x)*inv:p.sin
      const width=card?p.width:p.scale
      m[j]=c*width
      m[j+2]=-s*width
      m[j+8]=s*p.scale
      m[j+10]=c*p.scale
    }
    for(const [k,mesh] of batches.entries()){
      if(changed[k])upload(mesh.instanceColor,mesh.count)
      if(changed[k]||mesh===cards)upload(mesh.instanceMatrix,mesh.count)
    }
    return changed[0]||changed[1]
  }
}
