// A simulated sweep to the next inner lane and back. Cross one of the
// dashed 1/2 and 2/3 dividers over the original spans, well clear of the portals.
// Each car keeps its original longitudinal slot reserved through the return.
const start=578, lead=26, clearance=15
function corridor(source,target){
  const {nodes,distance}=source
  // Slower traffic in the outer lane takes a shorter longitudinal
  // distance for the same steering duration. The vacant slot on lane 2
  // remains reserved even when its driver is moving into lane 1.
  const outside=source.path.lane===3
  const ramp=outside?64:72,finish=outside?740:768
  if(!target||target.nodes.length!==nodes.length||distance.at(-1)<finish)return null
  if(source.path.roadID!==1591||target.path.roadID!==1591||source.path.bus||target.path.bus)return null
  // Both paths are sampled on the same skewed deck sections. Enclose the
  // relative station of the other lane's moving slots for the whole sweep.
  // It is piecewise linear, so including both ends of every segment suffices.
  let lo=Infinity,hi=-Infinity
  for(let i=0;i<nodes.length;i++){
    if(distance[i+1]<start||distance[i-1]>finish)continue
    const a=nodes[i],b=target.nodes[i]
    if(Math.abs(Math.hypot(a[0]-b[0],a[1]-b[1])-3.6)>.12||Math.abs(b[2]-a[2]-.072)>.004)return null
    const q=target.distance[i]-target.margin-target.offset-(distance[i]-start)*target.speed/source.speed
    lo=Math.min(lo,q)
    hi=Math.max(hi,q)
  }
  return {source,target,lo,hi,ramp,finish}
}

export function laneChanges(routes){
  const pairs=new Map()
  for(const source of routes){
    if(!source.path.viaduct||![2,3].includes(source.path.lane))continue
    const adjacent=routes.find(r=>r.path.viaduct&&r.path.lane===source.path.lane-1&&r.path.direction===source.path.direction)
    const pair=corridor(source,adjacent)
    if(pair)pairs.set(source,pair)
  }
  function advance(time){
    // Both speeds integrate the same motorway clock even during a time-of-day change.
    for(const p of pairs.values())p.clock=p.source.clock??time
  }
  function adjust(route,j,out){
    out.indicator=0
    const pair=pairs.get(route),d=out.travel
    if(!pair||d<start-lead||d>=pair.finish)return out
    const {target,lo,hi,clock,ramp,finish}=pair
    const {gap,offset,span,margin,speed,distance}=route
    const lap=Math.floor((clock*speed+offset+gap*j)/span)
    const entry=(lap*span+start-margin-offset-gap*j)/speed
    // Include hidden slots in case traffic grows mid-change. No wraparound
    // of the predicted gap is allowed, even with both endpoint gaps clear.
    const phase=lo-entry*target.speed
    const behind=phase-Math.floor(phase/target.gap)*target.gap
    if(!(behind>=clearance&&behind+hi-lo<=target.gap-clearance))return out
    // Enter later if the car ahead is close, return earlier if a faster
    // car is closing from the rear. Both ramps stay inside the reserved
    // corridor, with the same steering rate and a settled middle section.
    const ahead=target.gap-behind-hi+lo
    const slack=finish-start-2*ramp-22
    const delay=slack*Math.max(0,1-(ahead-clearance)/12)
    const early=(slack-delay)*Math.max(0,1-(behind-clearance)/13)
    const enter=start+delay,back=finish-early
    if(d<enter-lead||d>=back)return out
    const warn=Math.min(lead,back-enter-2*ramp-3)
    out.indicator=d<enter+ramp?-1:d>=back-ramp-warn?1:0
    if(d<=enter)return out
    const u=Math.min(1,(d-enter)/ramp,(back-d)/ramp)
    const k=u*u*u*(10+u*(-15+6*u))
    const dk=30*u*u*(1-u)**2/ramp*(d<enter+ramp?1:-1)
    let i=0,end=distance.length-1
    while(end-i>1){
      const mid=(i+end)>>1
      if(distance[mid]<=d)i=mid
      else end=mid
    }
    const length=distance[end]-distance[i],t=(d-distance[i])/length
    const a=target.nodes[i],b=target.nodes[end]
    const dx=a[0]+t*(b[0]-a[0])-out.x
    const dz=-a[1]-t*(b[1]-a[1])-out.z
    const dy=a[2]+t*(b[2]-a[2])+.014-out.y
    // Differentiate the blended path for steering and axle inclination.
    const vx=(1-k)*Math.sin(out.yaw)+k*(b[0]-a[0])/length+dk*dx
    const vz=(1-k)*Math.cos(out.yaw)+k*(a[1]-b[1])/length+dk*dz
    out.x+=k*dx
    out.z+=k*dz
    out.y+=k*dy
    out.yaw=Math.atan2(vx,vz)
    out.grade=((1-k)*out.grade+k*(b[2]-a[2])/length+dk*dy)/Math.hypot(vx,vz)
    return out
  }
  return {advance,adjust}
}
