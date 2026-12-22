// Beyond the detailed neighbourhood, retain the actual pane and wall faces.
// This uses the existing indexed materials, so there are no additional draw
// calls, fabricated windows, network assets or overlapping near/far meshes.
const envelope=new Set(['Facade','Glazing','Elevation','Roof','Foundation'])
export function skylineFaces(obj,entries){
  if(!envelope.has(obj.userData.layer))return null
  const geometry=obj.geometry
  const pos=geometry.attributes.position,src=geometry.index.array
  const far=new Map()
  // At 350 m a 0.45 m feature subtends roughly one pixel on a 1080p
  // viewport. Keep broad faces; drop thin trim and most box returns.
  const minArea=.18,threshold=4*minArea*minArea
  // Thin high-rise frame returns can easily meet the area test while
  // projecting to less than a quarter pixel in the distant view. Use
  // squared minimum altitude so rotated facades behave identically.
  const trim=obj.userData.layer==='Facade'||obj.userData.layer==='Elevation'
  const minWidthSq=.10*.10
  const indices=new Uint32Array(src.length)
  let end=0
  const ranges=[]
  for(const [key,[start,count]] of entries){
    const first=end
    for(let i=start;i<start+count;i+=3){
      const a=src[i],b=src[i+1],c=src[i+2]
      const x=pos.getX(a),y=pos.getY(a),z=pos.getZ(a)
      const u=pos.getX(b)-x,v=pos.getY(b)-y,w=pos.getZ(b)-z
      const r=pos.getX(c)-x,s=pos.getY(c)-y,t=pos.getZ(c)-z
      const nx=v*t-w*s,ny=w*r-u*t,nz=u*s-v*r
      const twiceAreaSq=nx*nx+ny*ny+nz*nz
      if(twiceAreaSq<threshold)continue
      if(trim && twiceAreaSq<4){
        const longestSq=Math.max(u*u+v*v+w*w,r*r+s*s+t*t,(u-r)**2+(v-s)**2+(w-t)**2)
        if(twiceAreaSq<minWidthSq*longestSq)continue
      }
      indices[end++]=a;indices[end++]=b;indices[end++]=c
    }
    if(end>first)ranges.push([key,first,end])
  }
  const packed=indices.slice(0,end)
  for(const [key,start,stop] of ranges)far.set(key,packed.subarray(start,stop))
  return far
}

export function visibility(limits,x,y,ultra){
  const near=new Set(),far=new Set()
  for(const [id,[a,b,r]] of limits){
    const d=Math.hypot(a-x,b-y)-r
    if(d<265)near.add(id)
    else if(ultra&&d<990)far.add(id)
  }
  return {near,far}
}
