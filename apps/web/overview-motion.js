import {skyFragment} from './overview-sky.js'
import {zoomFrame} from './zoom-frame.js'
import {ambientTurns} from './turns/ambient.js'
import {routeGuide} from './turns/guide.js'
import {localService,serviceInfo} from './transit/operation.js'
import {service as localRoute} from './transit/service.js'
import {residentPicker} from './citizens/picking.js'
import {crossingRoutes,crossingPosition} from './citizens/crossings.js'
import {seatedVisitor} from './citizens/seat.js'
import {laneChanges} from './lane-changes.js'
import {demandClock,motorwayDay} from './day-pattern.js'
import {pedestrianRoutine} from './citizens/routine.js'
import {appearance} from './citizens/appearance.js'
import * as T from 'three'
import {busProgress,nearestStop} from './overview-bus-stop.js'
import {FullScreenQuad} from 'three/addons/postprocessing/Pass.js'
import viaduct from './galhyeon-car-paths.json' with {type:'json'}
import {createActors} from './overview-actors.js'
import {busPicker} from './bus-picking.js'
import {vehicleSchedule,busState} from './traffic-vehicles.js'
import {signalState} from './traffic-cycle.js'
import signals from './traffic-signals.json' with {type:'json'}
import commutes from './commute-paths.json' with {type:'json'}
import carPaths from './overview-car-paths.json' with {type:'json'}
import personPaths from './overview-person-paths.json' with {type:'json'}

// Source paths are open, in district metres. Keep interpolation on the
// inspected line even at bends. Traffic is illustrative, not a timetable.
const pedestrianLayers={garden:'GardenGround',stream:'Water',sidewalk:'Road',apron:'Garden'}
function track(path,index,car){
  const nodes=path.points
  const distance=new Float64Array(nodes.length)
  for(let j=1;j<nodes.length;j++){
    const [x,y]=nodes[j-1]
    distance[j]=distance[j-1]+Math.hypot(nodes[j][0]-x,nodes[j][1]-y)
  }
  const margin=path.viaduct?4:car?(path.bus?5.5:2.5):.55
  const span=distance.at(-1)-2*margin
  const count=Math.max(1,Math.round(span/(path.viaduct?58:car?76:33)))
  const gap=span/count
  const seed=((index+1)*.61803398875)%1
  const lane={path,index,car,nodes,distance,margin,span,count,gap,offset:gap*seed,
    speed:path.viaduct?20.8-1.7*path.lane+seed:car?(path.width?5.8:7.1)+seed*2.9:1.07+.42*seed,
    layer:path.viaduct?'ViaductTraffic':car?'Road':pedestrianLayers[path.kind]}
  lane.stop=nearestStop(lane)
  return lane
}
export function routes(){
  return [...carPaths.paths.map((p,i)=>track(p,i,true)),...personPaths.paths.map((p,i)=>track(p,i,false))]
}

export function bridgeRoutes(){
  return viaduct.paths.map((path,i)=>track(path,carPaths.paths.length+i,true))
}

export function pose(route,time,slot,out,stop=route.stop,illuminated=false){
  const {margin,span,gap,offset,speed,car}=route
  const travelled=(time*speed+offset+gap*slot)%span
  const d=margin+(slot===0?busProgress(travelled,stop,speed):travelled)
  out.fade=T.MathUtils.smoothstep(Math.min(travelled,span-travelled),0,car?9:1.4)
  return positionAt(route,d,out,illuminated,route.path.bus&&slot===0)
}

// Geometry sampling does not depend on whether a station came from a
// commuter queue, a pedestrian cycle or a through vehicle on the viaduct.
export function positionAt(route,d,out,illuminated=false,coach=false){
  const {nodes,distance,car}=route
  let i=0,end=nodes.length-1
  while(end-i>1){
    const mid=(end+i)>>1
    if(distance[mid]<=d)i=mid
    else end=mid
  }
  const a=nodes[i],b=nodes[end],t=(d-distance[i])/(distance[end]-distance[i])
  out.x=a[0]+(b[0]-a[0])*t
  out.z=-(a[1]+(b[1]-a[1])*t)
  out.y=a[2]+(b[2]-a[2])*t+.014
  out.yaw=Math.atan2(b[0]-a[0],a[1]-b[1])
  out.phase=d*Math.PI/.63
  out.travel=d
  out.grade=0
  if(route.path.viaduct){
    // Positions on either axle of the chassis follow the profile, even on
    // the unlit side. The two adjoining grades meet smoothly at the seam.
    const secant=k=>(nodes[k+1][2]-nodes[k][2])/(distance[k+1]-distance[k])
    const slope=secant(i)
    const from=i>0?(secant(i-1)+slope)*.5:slope
    const to=end<nodes.length-1?(slope+secant(end))*.5:slope
    const half=Math.min(1.35,(distance[end]-distance[i])*.5)
    out.grade=slope+(from-slope)*Math.max(0,1-(d-distance[i])/half)
                   +(to-slope)*Math.max(0,1-(distance[end]-d)/half)
  }else if(car&&illuminated){
    // Let the small footprint of light follow the road at the front of the
    // vehicle. Interpolate along these same samples, never past a route end.
    const ahead=Math.min(d+(coach?7.8:4.8),distance.at(-1))
    let k=end
    while(k<nodes.length-1&&distance[k]<ahead)k++
    const z0=nodes[k-1][2],z1=nodes[k][2]
    const ground=z0+(z1-z0)*(ahead-distance[k-1])/(distance[k]-distance[k-1])
    out.grade=(ground-(out.y-.014))/(ahead-d)
  }
  return out
}

function enabledRoute(route,layers){
  return layers?.has('Detail')&&(!layers.has('ViaductOnly')||route.path.viaduct)&&
    layers.has(route.layer)&&(!route.path.width||layers.has('Width'))&&
    layers.has(route.car?'Vehicles':'People')
}

export function fleet(night,hour=null,report=null){
  const clock=hour?demandClock(hour.value):null
  const demand=clock?.current
  const stats={people:0,vehicles:0,braking:0,waiting:0}
  let published=-Infinity,seatOpacity=null,seatTime=0
  const all=routes().concat(bridgeRoutes())
  const walkers=clock?pedestrianRoutine(all,demand):null
  if(clock)all.push(...crossingRoutes(all.filter(r=>!r.car).length))
  const capacity=car=>all.reduce((n,r)=>n+(r.car===car?r.count:0),!car&&clock?1:0)
  const changing=clock?laneChanges(all.filter(r=>r.path.viaduct)):null
  const actors=createActors(capacity(true)+2,capacity(false)+5,night)
  const busMesh=actors.group.getObjectByName('Bus')
  const size=busMesh.geometry.boundingBox.getSize(new T.Vector3())
  const schedule=vehicleSchedule(all,commutes,signals,signalState,demand,walkers?.platformLoad)
  const motorway=clock?motorwayDay(all,demand):null
  const serviceAt=clock?localService():null
  const ambient=clock?ambientTurns(schedule):null
  let arrival=null,passing=null
  function advance(time){
    clock?.advance(time,hour.value)
    if(serviceAt)arrival=serviceAt(time,demand.hour)
    schedule.advance(time)
    passing=ambient?.advance(time)
    motorway?.(time)
    changing?.advance(time)
    if(walkers){
      const stops=[]
      for(const b of schedule.buses.values())if(b.wait==='busStop')stops.push(busState(b,time,true,positionAt))
      walkers.advance(time,stops)
    }
  }
  const looping=all.filter(r=>!r.car||r.path.viaduct)
  const busRoutes=schedule.buses
  const busIds=[]
  const residents=new Map()
  // Fixed observation points (one modelled seat and five platform slots)
  // have stable identities even when a camera crops part of the queue.
  const stationary=[]
  function pinned(index,pose,destination){
    if(!stationary[index]){
      const route={car:false,index:184+index,count:1,path:{kind:'apron'}}
      const record={id:'p-'+route.index+'-0',route,slot:0,destination}
      residents.set(record.id,record)
      stationary[index]=record
    }
    return Object.assign(stationary[index],pose)
  }
  let feature=null
  const pedestrians=Array.from({length:capacity(false)+5},()=>({}))
  const nearby=[]
  let crowd
  for(const route of looping)if(!route.car){
    route.looks=Array.from({length:route.count},(_,j)=>appearance(route.index,j))
    route.citizens=route.looks.map((look,slot)=>{
      const id='p-'+route.index+'-'+slot
      const record={id,route,slot,look}
      residents.set(id,record)
      return record
    })
  }
  const frustum=new T.Frustum(),volume=new T.Sphere()
  function bus(id,time,enabled,playing){
    if(id===localRoute.id){
      if(!enabled?.has('Vehicles')||!enabled.has('Detail')||enabled.has('ViaductOnly')||!enabled.has('Road')||feature)return null
      const info=serviceInfo(arrival?.bus,playing)
      return info?{...info,onScreen:busIds.includes(id),width:size.x,height:size.y,length:size.z}:null
    }
    const actor=busRoutes.get(id)
    if(!actor||!enabledRoute(actor.lane.route,enabled))return null
    return {...busState(actor,time,playing,positionAt),onScreen:busIds.includes(id),
      width:size.x,height:size.y,length:size.z}
  }
  const scene=new T.Scene()
  const sun=new T.DirectionalLight(0xfff3dc,3.3)
  sun.position.set(-1190,1310,300)
  const sky=new T.HemisphereLight(0xeaf4ff,0xb4b09c,1.53)
  const day=sun.color.clone(),moon=new T.Color(0xacc8ff)
  scene.add(sun,sky,actors.group)
  const guide=routeGuide(scene)
  const clip=new T.Matrix4(),p=new T.Vector3(),now={}
  function place(camera,time,enabled,followDistance,weather){
    // Update even in reduced-motion mode when time stays frozen.
    const amount=night.value
    sun.color.lerpColors(day,moon,amount)
    sun.intensity=T.MathUtils.lerp(3.3,.48,amount)
    sky.intensity=T.MathUtils.lerp(1.53,.62,amount)
    clip.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse)
    frustum.setFromProjectionMatrix(clip)
    const street=camera.isPerspectiveCamera
    // The flight uses a perspective object with a blended orthographic
    // projection. Keep distant traffic until the eye reaches street level.
    const landed=street&&camera.projectionMatrix.elements[15]===0
    const span=street?0:(camera.right-camera.left)/camera.zoom
    const mapWeight=1-T.MathUtils.smoothstep(span,64,123)
    let cars=0,people=0
    stats.people=stats.vehicles=stats.braking=stats.waiting=0
    for(const record of stationary)if(record){record.onScreen=false;record.fade=0}
    nearby.length=0
    crowd?.begin(weather?.x>.3)
    busIds.length=0
    function draw(slot,type,colour,id,j,actor=null){
      const {x,y,z,yaw,phase,fade,grade}=now
      if(fade<=0)return
      const coach=type===2
      volume.center.set(x,y+(coach?1.6:.9),z)
      volume.radius=coach?5.8:slot.car?2.7:1.05
      if(street){
        const limit=slot.car?380:160
        if((landed&&volume.center.distanceToSquared(camera.position)>limit*limit)||!frustum.intersectsSphere(volume))return
      }else{
        p.copy(volume.center).applyMatrix4(clip)
        if(Math.abs(p.x)>1.1+12*camera.zoom/(camera.right-camera.left)||
           Math.abs(p.y)>1.1+12*camera.zoom/(camera.top-camera.bottom))return
      }
      if(coach)busIds.push(id)
      if(slot.car){
        const near=street?volume.center.distanceToSquared(camera.position)<128**2:
          (camera.right-camera.left)/camera.zoom<360
        actors.car(cars++,x,y,z,yaw,type,colour,fade,grade,slot.path.crossfall,near?now.travel:null,now.braking,now.indicator)
      }
      else {
        // In first person, only fade at the lens. In third person keep
        // the narrow line of sight to the player clear, including on turns.
        const distance=street?volume.center.distanceTo(camera.position):0
        let visibility=1
        if(street&&distance<5){
          const groundDistance=Math.hypot(x-camera.position.x,z-camera.position.z)
          visibility=T.MathUtils.smoothstep(groundDistance,.43,.84)
          if(followDistance>1){
            p.copy(volume.center).applyMatrix4(camera.matrixWorldInverse)
            if(p.z<0&&-p.z<followDistance){
              const lateral=T.MathUtils.smoothstep(Math.abs(p.x),.24,.49)
              const behind=T.MathUtils.smoothstep(-p.z,followDistance-.7,followDistance)
              visibility*=Math.max(lateral,behind)
            }
          }
        }
        if(!visibility)return
        if(actor)actor.onScreen=true
        const a=pedestrians[people++]
        a.x=x;a.y=y;a.z=z;a.yaw=yaw;a.phase=phase;a.colour=colour
        a.fade=fade*visibility;a.look=slot.looks[j]
        a.walkWeight=now.walkWeight
        a.activity=now.activity
        a.clock=slot.citizens?time:undefined
        a.companion=slot.citizens&&!slot.path.crossing?now.companion:0
        a.detail=0
        const weight=street?1-T.MathUtils.smoothstep(distance,32,52):mapWeight
        if(crowd&&weight>0){
          a.weight=weight
          a.rank=actor?street?distance:p.x*p.x+p.y*p.y:-1
          nearby.push(a)
        }
      }
    }
    // Only one featured itinerary is drawn. In a timed GBIS sequence the
    // moving layer uses its own recorded phase. Do not mix clocks around
    // its stop line with a second set of simulated vehicles and crossings.
    if(arrival&&!feature&&enabled.has('Detail')&&!enabled.has('ViaductOnly')&&enabled.has('Road')){
      const b=arrival.bus
      if(b&&b.fade>0&&enabled.has('Vehicles')){
        Object.assign(now,b,{indicator:0})
        draw({car:true,path:{}},2,1,b.id,0)
        if(b.fade>=.5)stats.vehicles++
      }
      if(enabled.has('People'))for(const visitor of arrival.queue){
        const actor=pinned(1+visitor.visitorIndex,visitor,visitor.visitorIndex<3?'6번 · 과천지식정보타운 방면':'과천지식정보타운 하차')
        if(actor.activity==='wait')actor.activity='bus'
        Object.assign(now,visitor)
        draw({car:false,looks:[visitor.look]},0,0,null,0,actor)
        if(visitor.fade>=.5)stats.people++
      }
    }
    const service=feature?.bus,turn=feature?.turn
    // Illustration clocks own the entire conflict area. Never blend a
    // turning car, the kerbside R199-58 bus or a crossing with live lanes.
    const isolated=!!(service||feature?.protectedCrossing||turn)
    const car=turn??(!isolated?passing:null)
    const showTurn=car&&enabled.has('Road')&&enabled.has('Detail')&&enabled.has('Vehicles')&&!enabled.has('ViaductOnly')
    const showingGuide=guide(showTurn&&turn?turn.id:feature?.protectedCrossing?feature.junction:null)
    if(showTurn&&car.fade>0){
      actors.car(cars++,car.x,car.y,car.z,car.yaw,0,8,car.fade,car.grade,car.crossfall,
        car.travel,car.braking,car.indicator,true)
      if(!turn&&car.fade>=.5)stats.vehicles++
    }
    if(feature&&!turn&&enabled.has('People')&&enabled.has('Detail')&&!enabled.has('ViaductOnly')){
      const visitor={car:false,looks:[feature.look]}
      for(const q of [feature,...feature.queue]){
        if(q.fade<=0)continue
        Object.assign(now,q)
        visitor.looks[0]=q.look
        draw(visitor,0,0,null,0)
      }
      if(service&&enabled.has('Vehicles')){
        Object.assign(now,service,{indicator:0,fade:1})
        draw({car:true,path:{}},2,1,null,0)
      }
    }
    for(const vehicle of schedule.vehicles){
      const route=vehicle.lane.route
      if(vehicle.fade<=0)continue
      if(vehicle.fade>=.5)stats.vehicles++
      if(vehicle.braking>.1)stats.braking++
      if(isolated||!enabledRoute(route,enabled))continue
      positionAt(route,vehicle.d,now,amount>0,vehicle.coach)
      now.fade=vehicle.fade
      now.braking=vehicle.braking
      now.indicator=0
      draw(route,vehicle.type,vehicle.colour,vehicle.id)
    }
    for(const route of looping){
      const shown=!isolated&&enabledRoute(route,enabled)
      for(let j=0;j<route.count;j++){
        now.indicator=now.braking=0
        now.walkWeight=1
        now.activity='walk'
        if(route.car){
          pose(route,route.clock??time,j,now,route.stop,amount>0)
          changing?.adjust(route,j,now)
          // Lane-change sign is in road space, whereas a car's +X is left.
          if(now.indicator)now.indicator=time%1<.52?-now.indicator:0
          now.fade*=route.flow?.[j].alpha??1
          if(now.fade>=.5)stats.vehicles++
        }else{
          if(walkers){
            const d=route.path.crossing?crossingPosition(route,time,schedule,now,demand):walkers.sample(route,j,now)
            positionAt(route,d,now)
            if(now.reverse){now.yaw+=Math.PI;now.phase=-now.phase}
          }else pose(route,time,j,now,route.stop,amount>0)
          if(now.fade>=.5){
            stats.people++
            if(now.walkWeight<.05)stats.waiting++
          }
        }
        const citizen=route.citizens?.[j]
        if(citizen){
          citizen.onScreen=false
          citizen.x=now.x;citizen.y=now.y;citizen.z=now.z
          citizen.yaw=now.yaw;citizen.fade=shown?now.fade:0
          citizen.activity=now.activity;citizen.landmark=now.landmark
          citizen.travel=now.travel;citizen.reverse=now.reverse
        }
        if(!shown||citizen&&feature?.sourceId===citizen.id)continue
        const colour=route.index*17+j*7
        draw(route,colour%3===0?1:0,colour,null,j,citizen)
      }
    }
    // The wooden seat is part of B_13192's facade detail. Never put a
    // standing low-LOD proxy in the middle of a bench.
    if(clock){
      const visitor=seatedVisitor(time,demand)
      const step=Math.max(0,time-seatTime)/1.5
      seatTime=time
      if(seatOpacity===null)seatOpacity=visitor.fade
      else seatOpacity+=T.MathUtils.clamp(visitor.fade-seatOpacity,-step,step)
      visitor.fade=seatOpacity
      if(seatOpacity>=.5)stats.people++
      if(!isolated&&visitor.fade>0&&crowd&&enabled.has('Detail')&&enabled.has('People')&&enabled.has('Building')&&!enabled.has('ViaductOnly')){
        volume.center.set(visitor.x,visitor.y+.76,visitor.z)
        volume.radius=1.15
        const gap=street?volume.center.distanceTo(camera.position):0
        const weight=street?1-T.MathUtils.smoothstep(gap,28,46):mapWeight
        if(weight>0&&frustum.intersectsSphere(volume)){
          visitor.fade*=weight
          const actor=pinned(0,visitor,'이노스피어 앞 벤치')
          if(feature?.sourceId!==actor.id)actor.onScreen=crowd.add(visitor,1)>0
        }
      }
    }
    if(report&&(time-published>=.45||time<published)){
      report(stats)
      published=time
    }
    if(nearby.length){
      nearby.sort((a,b)=>a.rank-b.rank)
      for(const a of nearby)a.detail=crowd.add(a,a.weight)
    }
    crowd?.end()
    let distant=0
    for(let i=0;i<people;i++){
      const a=pedestrians[i]
      actors.person(distant,a.x,a.y,a.z,a.yaw,a.phase,a.colour,a.fade,a.look,a.detail,i,a.walkWeight)
      if(a.detail<1)distant++
    }
    actors.finish(cars,distant,people)
    return cars+people||Number(showingGuide)
  }
  return {scene,place,busMesh,busIds,busRoutes,bus,advance,stats,demand,probe:actors.probe,
    residents,feature(value){feature=value},
    get ambientLeft(){return passing?.id==='J06-L'&&!feature?.bus&&!feature?.protectedCrossing&&!feature?.turn},
    mount(citizens){crowd=citizens}}
}

// The city colour and the original orthographic depth are immutable between
// camera changes. Restore both to the canvas, then draw only the moving layer.
// No second city traversal, shadow update, or AO pass on animation frames.
export function createMotion(renderer,camera,depth,compact,climate,panels,signalLights,redraw,weather,atmosphere){
  const cache=new T.WebGLRenderTarget(1,1,{depthBuffer:false,colorSpace:T.SRGBColorSpace})
  const crop=new T.Vector4(0,0,1,0)
  const copy=new FullScreenQuad(new T.ShaderMaterial({
    uniforms:{...atmosphere?.uniforms,crop:{value:crop},baseFrame:{value:cache.texture},cityZ:{value:depth}},
    vertexShader:'varying vec2 tc;void main(){tc=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader:`
      varying vec2 tc;
      uniform sampler2D baseFrame, cityZ;
      uniform vec4 crop;
      ${atmosphere?skyFragment:''}
      void main(){
        vec2 at=crop.xy+tc*crop.z;
        float z=texture2D(cityZ,at).r;
        gl_FragDepth=z>=1.?1.:clamp(z+crop.w,0.,1.);
        gl_FragColor=texture2D(baseFrame,at);
        ${atmosphere?'if(z>=.99999)gl_FragColor.rgb=gcOverviewSky(tc,gl_FragColor.rgb);':''}
        #include <colorspace_fragment>
      }`,depthFunc:T.AlwaysDepth
  }))
  let traffic,enabled,active=false,time=0,frame=0,previous=0
  let following=null,callback=null,shownCamera=null,followTrip=0
  const picker=busPicker(renderer,depth)
  const pickPerson=residentPicker(renderer,depth)
  let watching=false,featured=null
  function watch(on,example=null){
    watching=on
    featured=example
    traffic?.feature(example)
    // The turn replay uses a stationary camera and the normal cached
    // composite. Redraw a paused city once for scrubbing or reduced motion.
    if(example?.turn&&(!active||!playing))redraw?.()
  }
  function pickCitizen(x,y,canvas,verify=true,occluded){
    if(document.hidden||!enabled?.has('People')||!enabled.has('Detail'))return null
    return pickPerson(traffic?.residents,shownCamera,x,y,canvas,verify,occluded)
  }
  const bus=id=>traffic?.bus(id,time,enabled,playing)??null
  function buses(){
    return traffic&&enabled?[...traffic.busRoutes.keys(),localRoute.id].map(bus).filter(Boolean):[]
  }
  function pickBus(x,y,canvas,verify=true){
    if(!shownCamera||!traffic||document.hidden)return null
    const id=picker(traffic.busMesh,traffic.busIds,shownCamera,x,y,canvas,verify)
    return id&&bus(id)?id:null
  }
  function endFollow(){
    const finish=callback
    following=callback=null
    finish?.(null)
  }
  function follow(id,onFrame){
    if(id==null){
      following=callback=null
      return true
    }
    const state=bus(id)
    if(!state||typeof onFrame!=='function')return false
    followTrip=state.trip
    following=id
    callback=onFrame
    callback(state)
    return true
  }
  function advanceFollow(){
    if(!following)return
    const state=bus(following)
    // A paired bus retains its ID during a virtual terminal handover.
    // Never snap a camera to the origin of an unpaired replacement.
    if(!state||(!state.paired&&state.trip!==followTrip))endFollow()
    else callback(state)
  }
  const reduced=matchMedia('(prefers-reduced-motion: reduce)')
  let playing=!reduced.matches
  function stop(){
    cancelAnimationFrame(frame)
    frame=0
    previous=0
  }
  function animate(stamp){
    if(!active||!playing||document.hidden)return
    frame=0
    const elapsed=stamp-previous
    if(elapsed>=1000/(compact?24:30)-1){
      if(previous)time+=Math.min(elapsed,120)*.001
      previous=stamp
      traffic.advance(time)
      advanceFollow()
      // A follow callback may have moved the camera and queued draw().
      // Don't composite that new view over a stale colour/depth pair.
      if(active&&shownCamera&&shownCamera.position.equals(camera.position)&&
         shownCamera.quaternion.equals(camera.quaternion)&&
         shownCamera.projectionMatrix.equals(camera.projectionMatrix))composite()
    }
    // Schedule after the owner, so the next static pass will consume
    // precisely the pose we just sent. present() never advances the clock.
    if(!frame&&active&&playing&&!document.hidden)frame=requestAnimationFrame(animate)
  }
  function resume(){
    stop()
    if(active&&playing&&!document.hidden)frame=requestAnimationFrame(animate)
  }
  document.addEventListener('visibilitychange',resume)
  let preparing=false,retryAt=0
  function prepareCitizens(){
    if(!renderer.isWebGLRenderer||!traffic||preparing||performance.now()<retryAt)return
    preparing=true
    // Keep the wide map independent of the street rig. A slow connection
    // can keep the lightweight crowd moving while the close models load.
    import('./citizens/load.js').then(m=>m.loadCrowd(traffic.scene,compact)).then(crowd=>{
      traffic.mount(crowd)
      if(active)redraw?.()
    }).catch(err=>{
      console.warn('근거리 시민 모델을 준비하지 못했습니다.',err)
      retryAt=performance.now()+15000
      preparing=false
    })
  }
  function submit(view,followDistance=0){
    if(enabled.has('People')&&enabled.has('Detail')&&!enabled.has('ViaductOnly')&&
       (view.isPerspectiveCamera||(view.right-view.left)/view.zoom<210))prepareCitizens()
    const override=featured?.turn??(featured?.protectedCrossing?{
      junction:featured.junction,walk:featured.crossingLight,flashOn:featured.progress*36%1<.5
    }:null)
    signalLights?.render(renderer,view,featured?.bus?.signalTime??time,enabled,climate?.night?.value??0,override,traffic.ambientLeft&&enabled.has('Vehicles')&&enabled.has('Road'))
    if(!view.isPerspectiveCamera)traffic.probe.value=null
    const count=traffic.place(view,time,enabled,followDistance,climate?.weather?.value)
    if(!count)return 0
    const auto=renderer.autoClear
    try{
      renderer.autoClear=false
      renderer.render(traffic.scene,view)
    }finally{renderer.autoClear=auto}
    return count
  }
  function previewZoom(){
    if(!active||following||watching||!zoomFrame(shownCamera,camera,crop))return false
    try{composite()}finally{crop.set(0,0,1,0)}
    return true
  }
  function composite(){
    atmosphere?.tick(camera,time)
    copy.render(renderer)
    submit(camera)
    panels?.render(renderer,camera)
    weather?.render(renderer,camera,time)
  }
  function street(view,layers,dt,probe=null,followDistance=0){
    if(active){
      active=false
      stop()
      cache.setSize(1,1)
    }
    enabled=layers
    if(!shownCamera?.isPerspectiveCamera)shownCamera=new T.PerspectiveCamera()
    shownCamera.copy(view,false)
    traffic??=fleet(climate?.night??{value:0},climate?.hour,climate?.report)
    traffic.probe.value=probe
    if(playing&&!document.hidden&&Number.isFinite(dt))time+=T.MathUtils.clamp(dt,0,.12)
    traffic.advance(time)
    if(following&&(playing||!bus(following)))advanceFollow()
    const count=submit(view,followDistance)
    weather?.render(renderer,view,time)
    return count
  }
  function present(quad,layers,w,h){
    enabled=layers
    if(following&&!bus(following))endFollow()
    active=atmosphere?.visible||weather?.moving()||signalLights?.enabled(layers)||layers.has('Detail')&&(layers.has('Vehicles')&&(!layers.has('ViaductOnly')&&layers.has('Road')||layers.has('ViaductTraffic'))||
      !layers.has('ViaductOnly')&&layers.has('People')&&Object.values(pedestrianLayers).some(layer=>layers.has(layer)))
    if(!active){
      release()
      // With traffic off, the transparent sheets still need the opaque
      // depth buffer. The ordinary finish pass writes only colour.
      if(!panels||!layers.has('ViaductTraffic')){
        quad.render(renderer)
        return
      }
      cache.setSize(w,h)
      renderer.setRenderTarget(cache)
      try{quad.render(renderer)}finally{renderer.setRenderTarget(null)}
      copy.render(renderer)
      panels.render(renderer,camera)
      return
    }
    traffic??=fleet(climate?.night??{value:0},climate?.hour,climate?.report)
    traffic.advance(time)
    if(!shownCamera?.isOrthographicCamera)shownCamera=new T.OrthographicCamera()
    shownCamera.copy(camera,false)
    cache.setSize(w,h)
    renderer.setRenderTarget(cache)
    try{quad.render(renderer)}finally{renderer.setRenderTarget(null)}
    composite()
    if(!frame)resume()
  }
  function release(){
    active=false
    enabled=shownCamera=null
    stop()
    cache.setSize(1,1)
    endFollow()
  }
  function play(on){playing=on;resume()}
  return {present,previewZoom,street,release,play,prepareCitizens,bus,buses,pickBus,follow,watch,pickCitizen,
    get subject(){
      if(!following)return featured
      const coach=bus(following)
      return coach&&!coach.transfer?{bus:coach}:null
    },
    citizen:id=>traffic?.residents.get(id),get following(){return following||watching||null},get playing(){return playing}}
}
