const cell=a=>Math.floor(a/12)
const key=(i,j)=>i*1024+j
const targets=new Set(['Ground','Roads','RoadWidths','Forest','Park','Water'])
const layers=new Set(['Road','Width','Highway','Garden','River','GardenGround'])

// The bridge can replace geometry or write into its index during a pause.
// Snapshot every selected mesh before yielding, including ones scanned last.
function sources(objects,copy){
  const result=[]
  for(const [name,obj] of objects){
    if(!targets.has(name)&&!layers.has(obj.userData.layer))continue
    const mesh=obj.geometry
    const pos=mesh.getAttribute('position'),ix=mesh.index
    const tx=obj.position.x,ty=obj.position.y,tz=obj.position.z
    result.push({pos:copy?pos.clone():pos,ix:copy?ix.clone():ix,tx,ty,tz})
  }
  return result
}

// Share all arithmetic and insertion order. Count both scanned triangles
// and bin writes so a broad triangle or a run of vertical faces can yield.
function* build(meshes,bins,cooperative){
  let work=0
  for(const {pos,ix,tx,ty,tz} of meshes){
    for(let p=0;p<ix.count;p+=3){
      if(cooperative&&++work===256){work=0;yield}
      const a=ix.getX(p),b=ix.getX(p+1),c=ix.getX(p+2)
      const x=pos.getX(a)+tx,y=-pos.getZ(a)-tz,z=pos.getY(a)+ty
      const u=pos.getX(b)+tx-x,v=-pos.getZ(b)-tz-y
      const r=pos.getX(c)+tx-x,s=-pos.getZ(c)-tz-y
      const det=u*s-v*r
      if(Math.abs(det)<1e-10)continue
      const tri=[x,y,z,s/det,-r/det,-v/det,u/det,pos.getY(b)+ty-z,pos.getY(c)+ty-z]
      const maxX=cell(x+Math.max(0,u,r)),maxY=cell(y+Math.max(0,v,s))
      for(let i=cell(x+Math.min(0,u,r));i<=maxX;i++){
        for(let j=cell(y+Math.min(0,v,s));j<=maxY;j++){
          if(cooperative&&++work===256){work=0;yield}
          const k=key(i,j)
          if(!bins.has(k))bins.set(k,[])
          bins.get(k).push(tri)
        }
      }
    }
  }
}

// Retain just the completed bins and fallback, never the source buffers.
function sampler(bins,fallback){
  return (x,y)=>{
    let height=-Infinity
    for(const t of bins.get(key(cell(x),cell(y)))||[]){
      const dx=x-t[0],dy=y-t[1]
      const a=t[3]*dx+t[4]*dy,b=t[5]*dx+t[6]*dy
      if(a>=-1e-5 && b>=-1e-5 && a+b<=1.00001)height=Math.max(height,t[2]+a*t[7]+b*t[8])
    }
    return height===-Infinity?fallback(x,y):height
  }
}

export function footfall(objects,fallback){
  const bins=new Map()
  build(sources(objects,false),bins,false).next()
  return sampler(bins,fallback)
}

export async function prepareFootfall(objects,fallback,pause){
  const bins=new Map()
  let start=performance.now()
  const meshes=sources(objects,true)
  const scan=build(meshes,bins,true)
  for(;;){
    if(performance.now()-start>=4){
      await pause()
      start=performance.now()
    }
    if(scan.next().done)return sampler(bins,fallback)
  }
}
