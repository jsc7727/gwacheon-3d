// Reverse A* from a fixed destination. A player who leaves the route can reuse
// the settled cells and resume the search without starting from scratch.
export function createRouter(grid,[west,south,east,north]){
  const width=east-west,height=north-south,size=width*height
  if(grid.length!==size)throw new Error('Wrong walking grid size')
  // A zero border from the GIS generator prevents row wrapping.
  let maxWeight=0
  for(let i=0;i<size;i++)if(grid[i]>maxWeight)maxWeight=grid[i]
  for(let x=0;x<width;x++)if(grid[x]||grid[size-width+x])throw new Error('Open navigation border')
  for(let y=0;y<size;y+=width)if(grid[y]||grid[y+width-1])throw new Error('Open navigation border')

  const nextStep=new Int32Array(size),cost=new Uint32Array(size)
  const settled=new Uint8Array(size)
  const offsets=[1,-1,width,-width,width+1,width-1,-width+1,-width-1]
  function nearest([x,y]){
    if(!Number.isFinite(x)||!Number.isFinite(y))return -1
    const i=Math.floor(x-west),j=Math.floor(y-south)
    if(i<0||j<0||i>=width||j>=height)return -1
    if(grid[j*width+i])return j*width+i
    let best=-1,dist=Infinity
    for(let r=1;r<=24;r++){
      for(let a=i-r;a<=i+r;a++)for(let b=j-r;b<=j+r;b++){
        if(a<1||b<1||a>=width-1||b>=height-1||Math.max(Math.abs(a-i),Math.abs(b-j))!==r)continue
        const d=(a+.5+west-x)**2+(b+.5+south-y)**2
        if(grid[b*width+a]&&d<dist){dist=d;best=b*width+a}
      }
      if(dist<=r*r)break
    }
    return best
  }

  // Cardinal and diagonal costs 5 and 7 give the same 10:14 ratio as the
  // native navigator. A priority increases by at most one weighted diagonal
  // plus the seven-unit change in octile distance. Thus circular buckets
  // suffice, even for near-equal competing routes across the whole district.
  const buckets=Array.from({length:7*(maxWeight+1)+1},()=>[])
  let goal=-1,anchorX,anchorY,priority,pending
  function estimate(i){
    const dx=Math.abs(anchorX-i%width),dy=Math.abs(anchorY-Math.floor(i/width))
    return 5*Math.max(dx,dy)+2*Math.min(dx,dy)
  }
  function search(first,last){
    if(goal!==last){
      goal=last
      // Keep this potential fixed on reroutes. Every popped cell is still
      // optimal for the goal, even when the new origin is elsewhere.
      anchorX=first%width
      anchorY=Math.floor(first/width)
      for(const bucket of buckets)bucket.length=0
      settled.fill(0)
      cost.fill(0xffffffff)
      cost[last]=0
      priority=estimate(last)
      buckets[priority%buckets.length].push(last)
      pending=1
    }
    while(!settled[first]&&pending){
      while(!buckets[priority%buckets.length].length)priority++
      const cell=buckets[priority%buckets.length].pop()
      pending--
      if(settled[cell])continue
      settled[cell]=1
      for(let j=0;j<8;j++){
        const previous=cell+offsets[j]
        if(!grid[previous]||settled[previous])continue
        // Both cardinal neighbours must be clear for a diagonal step.
        if(j>=4&&(!grid[cell+(j%2===0?1:-1)]||!grid[cell+(j<6?width:-width)]))continue
        // The original, forward traversal pays for the cell being entered.
        const candidate=cost[cell]+(j<4?5:7)*grid[cell]
        if(candidate>=cost[previous])continue
        cost[previous]=candidate
        nextStep[previous]=cell
        buckets[(candidate+estimate(previous))%buckets.length].push(previous)
        pending++
      }
    }
  }

  return function route(start,destination,{allCells=false}={}){
    const first=nearest(start),last=nearest(destination)
    if(first<0||last<0)return []
    if(first!==last)search(first,last)
    if(first!==last&&!settled[first])return []
    const result=[]
    let direction=0
    for(let i=first;;i=nextStep[i]){
      const step=nextStep[i]-i
      if(allCells||i===last||step!==direction)result.push([i%width+west+.5,Math.floor(i/width)+south+.5])
      if(i===last)break
      direction=step
    }
    return result
  }
}
