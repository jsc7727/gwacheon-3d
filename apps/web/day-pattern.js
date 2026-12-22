// Illustrative daily demand for the existing route slots. Values are
// fractions of this model's capacity, never observed volumes or a timetable.
// hour, pedestrian, private vehicle, morning, lunch, evening, night
const samples=[
  [0,.08,.13,0,0,0,1], [2,.045,.09,0,0,0,1], [5,.10,.19,0,0,0,.82],
  [6,.29,.44,.24,0,0,.25], [7,.61,.8,.66,0,0,0], [8,.91,1,1,0,0,0],
  [9,.82,.92,.86,0,0,0], [10,.47,.58,.10,0,0,0], [11,.52,.56,0,.13,0,0],
  [12,1,.66,0,1,0,0], [13,.83,.68,0,.72,0,0], [14,.50,.58,0,.04,0,0],
  [16,.56,.66,0,0,.17,0], [17,.74,.86,0,0,.58,0], [18,.95,.97,0,0,1,0],
  [19,.78,.86,0,0,.85,0], [20,.59,.66,0,0,.34,.09], [22,.29,.35,0,0,0,.56],
  [23,.13,.19,0,0,0,.94], [24,.08,.13,0,0,0,1]
]
const fields=['people','vehicles','morning','lunch','evening','night']

export function dayPattern(hour,out={}){
  const h=((hour%24)+24)%24
  let n=1
  while(samples[n][0]<h)n++
  const a=samples[n-1],b=samples[n],f=(h-a[0])/(b[0]-a[0])
  const t=f*f*(3-2*f)
  out.hour=h
  for(let i=0;i<fields.length;i++)out[fields[i]]=a[i+1]+(b[i+1]-a[i+1])*t
  return out
}

export function demandClock(hour){
  const current=dayPattern(hour),goal={...current}
  let last=0
  function advance(now,h){
    if(h!==goal.hour)dayPattern(h,goal)
    const dt=now-last
    if(dt<=0)return
    last=now
    current.hour=goal.hour
    const t=1-Math.exp(-dt/.78)
    for(const k of fields)current[k]+=(goal[k]-current[k])*t
  }
  return {current,advance}
}

// The motorway continues across the extraction boundary. Preserve lane
// direction and integrate metres rather than multiplying time by a new speed.
export function motorwayDay(tracks,demand){
  const lanes=tracks.filter(r=>r.path.viaduct)
  let previous=0
  for(const r of lanes){
    r.clock=0
    r.flow=Array.from({length:r.count},(_,i)=>{
      const id=((r.index*47+i*83)%167+.5)/167
      return {id,alpha:id<=demand.vehicles?1:0}
    })
  }
  return now=>{
    const dt=now-previous
    if(dt<=0)return
    previous=now
    for(const r of lanes){
      const peak=Math.max(demand.morning,demand.evening)
      r.clock+=dt*(1-.31*peak+.06*demand.night)
      for(const slot of r.flow){
        const target=slot.id<=demand.vehicles?1:0
        slot.alpha+=Math.max(-dt*.46,Math.min(dt*.46,target-slot.alpha))
      }
    }
  }
}
