import data from './overview-buses.json' with {type:'json'}

// A stop label is never used as a route or snapped into the road. A sample
// bus can pause on its existing, clearance-checked line only when the door
// side passes within four metres. The GBIS sequence has no lane geometry.
export function nearestStop(track,stops=data.stops){
  if(!track.path.bus)return null
  let best=null
  const {nodes,distance,span,margin}=track
  for(const s of stops){
    for(let i=1;i<nodes.length;i++){
      const [x,y,z]=nodes[i-1],b=nodes[i]
      const dx=b[0]-x,dy=b[1]-y,d=distance[i]-distance[i-1]
      const along=((s.x-x)*dx+(s.y-y)*dy)/d
      const right=((s.x-x)*dy-(s.y-y)*dx)/d
      if(along<0||along>d||right<1.3||right>4||best&&right>=best.gap)continue
      if(Math.abs(s.z-(z+(b[2]-z)*along/d))>1.2)continue
      const centre=distance[i-1]+along-3.8-margin
      if(centre>60&&centre<span-60)best={stop:s.id,centre,gap:right}
    }
  }
  return best
}

// Compress neither endpoints nor lane spacing into a teleport. At the
// centre the first door holds for 2.5 example seconds. A cubic ramp gives
// zero speed there and matches the original speed at the ends of the span.
export function busProgress(d,stop,speed){
  if(!stop)return d
  const delta=d-stop.centre
  const reach=56,hold=speed*1.25
  if(Math.abs(delta)>=reach)return d
  const t=Math.max(0,(Math.abs(delta)-hold)/(reach-hold))
  return stop.centre+Math.sign(delta)*t*t*((2*reach+hold)-(reach+hold)*t)
}
