// Match FWalkGrid::Visible in Unreal. Visit every cell under the centre
// line and integrate terrain cost over the length inside each one.
// Exact corner hits require two unblocked neighbours, even though the
// length in each of them is zero.
export function visibleSegment(a,b,grid,[west,south,east],peak=255,budget=Infinity){
  const width=east-west
  const dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy)
  const nx=Math.abs(dx),ny=Math.abs(dy),sx=Math.sign(dx),sy=Math.sign(dy)*width
  let cell=Math.floor(a[1]-south)*width+Math.floor(a[0]-west)
  let t=0,weight=0
  if(!grid[cell]||grid[cell]>peak)return false
  for(let i=0,j=0;i<nx||j<ny;){
    const decision=(2*i+1)*ny-(2*j+1)*nx
    const next=decision<=0?(i+.5)/nx:(j+.5)/ny
    weight+=(next-t)*len*grid[cell]
    if(weight>budget+1e-6)return false
    if(!decision&&(!grid[cell+sx]||!grid[cell+sy]))return false
    if(decision<=0){cell+=sx;i++}
    if(decision>=0){cell+=sy;j++}
    if(!grid[cell]||grid[cell]>peak)return false
    t=next
  }
  return weight+(1-t)*len*grid[cell]<=budget+1e-6
}

// Input is the uncompressed shortest path, one point per cell centre.
export function smoothRoute(path,grid,bounds){
  if(path.length<3)return path
  const [west,south,east]=bounds
  const cost=([x,y])=>grid[Math.floor(y-south)*(east-west)+Math.floor(x-west)]
  const result=[path[0]]
  for(let i=0;i<path.length-1;){
    let best=i+1,budget=0,peak=cost(path[i])
    for(let j=i+1;j<path.length&&j<=i+48;j++){
      const a=path[j-1],b=path[j],diagonal=a[0]!==b[0]&&a[1]!==b[1]
      budget+=(cost(a)+cost(b))*.5*(diagonal?Math.SQRT2:1)
      peak=Math.max(peak,cost(b))
      if(j>i+1&&visibleSegment(path[i],b,grid,bounds,peak,budget))best=j
    }
    const a=result.at(-2),b=result.at(-1),c=path[best]
    if(a){
      const u=b[0]-a[0],v=b[1]-a[1],x=c[0]-b[0],y=c[1]-b[1]
      if(u*y===v*x&&u*x+v*y>0)result.pop()
    }
    result.push(c)
    i=best
  }
  return result
}
