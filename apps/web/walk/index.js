import {umbrellas} from '../weather/umbrella.js'
import {prepareStreetCamera} from './camera.js'
import {preparation} from './preparation.js'
import {sharedTask} from '../street-preload.js'
import {prepareLook} from './prepare-look.js'
import {streetTimePicker} from './time-picker.js'
import {buildingLabel} from '@gc/assets/building-label.mjs'
import * as T from 'three'
import sharedPlaces from '../../../packages/gis/walk-places.json'
import {bridgeStart} from './bridge-start.js'
import {columnSource} from './bridge-columns.js'
import {bounds,origin,step,zMM,walls,streets,channels,paving,poles,starts,datumM,gardenTrees} from '@gc/assets/walk.json'
import { simulation,terrainHeight } from './simulation.js'
import {outfitPicker} from './outfits/picker.js'
import { loadActors } from './actor.js'
import {prepareFootfall} from './surface.js'
import {directions} from './navigation.js'
import {prepareStreetTrees} from './trees.js'
import {skylineFaces,visibility} from './skyline.js'
import {prepareGroundShade} from './daylight.js'
import {createLanding} from './landing.js'
import {flightCamera} from '../street-flight.js'
import {streetAudio} from './ambience.js'
import './walk.css'

// Keep the large triangulated source tables out of the street JS chunk.
const map={bounds,origin,step,zMM,walls,streets,channels,paving,poles,starts,datumM,gardenTrees}
const $=selector=>document.querySelector(selector)
const places={...sharedPlaces,bridge:bridgeStart}
const defaultSites=['B_13192','B_12307','B_12873','B_11211','B_12651','B_12091','B_12095','B_10879','B_12851','B_12463','B_3171','B_13673','B_11551','B_11552','B_3114','B_12454','B_11411','B_11751','B_11853','B_11272','B_445','B_3550','B_10651','B_11251','B_11252','B_14091','B_14092','B_13591','B_12811','B_12832','B_11696','B_11960','B_11956','B_11959',
  'B_12392','B_12396','B_12398','B_11452','B_11454','B_12971','B_14011',
  'B_14351','B_3074','B_14332','B_14272']
const clamp=T.MathUtils.clamp
const pointer=(el,onMove,onEnd)=>{
  let id=null
  el.addEventListener('pointerdown',e=>{
    if(id!==null || e.button!==0)return
    id=e.pointerId
    el.setPointerCapture(id)
    onMove(e,true)
  })
  el.addEventListener('pointermove',e=>{if(e.pointerId===id)onMove(e,false)})
  el.addEventListener('lostpointercapture',e=>{
    if(e.pointerId===id){id=null;onEnd()}
  })
}
function path(rings){
  const p=new Path2D()
  for(const line of rings){
    p.moveTo(line[0],line[1])
    for(let i=2;i<line.length;i+=2)p.lineTo(line[i],line[i+1])
    p.closePath()
  }
  return p
}

function compass(){
  const canvas=$('#mini'),ctx=canvas.getContext('2d')
  const channels=path(map.channels)
  const walls=path(map.walls.slice(0,-1)), streets=path(map.streets),paving=path(map.paving)
  const radar=$('#radar'),expand=$('#expandRadar')
  expand.onclick=()=>{
    const on=radar.classList.toggle('expanded')
    expand.setAttribute('aria-expanded',String(on))
    expand.setAttribute('aria-label',on?'미니맵으로 돌아가기':'전체 경로 보기')
    expand.title=on?'미니맵으로 돌아가기 (M)':'전체 경로 보기 (M)'
    canvas.width=canvas.height=on?880:320
  }
  return (state,guide)=>{
    const expanded=radar.classList.contains('expanded')
    const {x,y,heading}=state
    ctx.setTransform(1,0,0,1,0,0)
    ctx.fillStyle='#d8e4d9'
    const dim=canvas.width
    ctx.fillRect(0,0,dim,dim)
    let px=x,py=y,scale=2.18
    if(expanded){
      let l=x,r=x,t=y,b=y
      for(const [a,c] of guide.route){l=Math.min(a,l);r=Math.max(a,r);t=Math.max(c,t);b=Math.min(c,b)}
      px=(l+r)/2;py=(t+b)/2
      scale=dim/(1.2*Math.max(250,r-l,t-b))
    }
    ctx.save()
    ctx.translate(dim/2,dim/2)
    ctx.scale(scale,-scale)
    ctx.translate(-px,-py)
    for(const [p,color] of [[streets,'#faf9f2'],[paving,'#f3ecde'],[walls,'#8798a5'],[channels,'#609dab']]){
      ctx.fillStyle=color
      ctx.fill(p,'evenodd')
    }
    guide.drawMap(ctx,scale)
    ctx.restore()
    ctx.translate(dim/2+(x-px)*scale,dim/2-(y-py)*scale)
    ctx.rotate(heading)
    ctx.fillStyle='#4047ea'
    ctx.strokeStyle='#fff'
    ctx.lineJoin='round'
    ctx.lineWidth=6
    ctx.beginPath()
    ctx.moveTo(0,-23)
    ctx.lineTo(15,16)
    ctx.lineTo(0,10)
    ctx.lineTo(-15,16)
    ctx.closePath()
    ctx.stroke()
    ctx.fill()
  }
}

// The city shares one indexed batch per layer/material. Restrict the index
// lists once per neighbourhood rather than drawing every remote window.
async function neighbourhood(objects,buildings,pause){
  let deadline=performance.now()+4
  const batches=[]
  const limits=new Map()
  for(const [id,b] of Object.entries(buildings)){
    limits.set(id,[b.centroid[0]-198450,b.centroid[1]-534750,Math.max(75,2*Math.sqrt(b.area))])
  }
  for(const obj of objects.values()){
    if(!obj.userData.ranges)continue
    if(performance.now()>=deadline){await pause();deadline=performance.now()+4}
    const g=obj.geometry
    const original=g.index
    const stream=new T.BufferAttribute(new Uint32Array(original.count),1).setUsage(T.DynamicDrawUsage)
    const entries=Object.entries(obj.userData.ranges)
    batches.push({obj,g,original,stream,entries,skyline:skylineFaces(obj,entries)})
  }
  return trees=>(x,y,ultra)=>{
    if(x===null){
      for(const {g,original} of batches){g.setIndex(original);g.setDrawRange(0,Infinity)}
      return
    }
    const {near,far}=visibility(limits,x,y,ultra)
    for(const {obj,g,original,stream,entries,skyline} of batches){
      let write=0
      for(const [key,[offset,count]] of entries){
        if(near.has(key))write=trees.copy(obj,key,original.array,stream.array,write,offset,count)
        else if(skyline&&far.has(key)){
          const faces=skyline.get(key)
          if(faces){stream.array.set(faces,write);write+=faces.length}
        }
      }
      stream.clearUpdateRanges()
      if(write)stream.addUpdateRange(0,write)
      stream.needsUpdate=true
      g.setIndex(stream)
      g.setDrawRange(0,write)
    }
  }
}

// One session per map. Physics, the landing grid and the GLBs can download
// independently. No controls or navigation listeners are bound speculatively.
export function streetSession(options){
  const {objects,buildings,getGround,getBridge,aerial,climate,renderer}=options
  const {stage,pause,promote}=preparation()
  const streetMap={
    bounds:map.bounds,origin:map.origin,step:map.step,zMM:map.zMM,walls:map.walls,
    streets:map.streets,channels:map.channels,paving:map.paving,
    poles:[...map.poles,...aerial.furniture.poles]
  }
  const cam=new T.PerspectiveCamera(67,innerWidth/innerHeight,.095,1650)
  let height,entered=false
  const viewHeight=(x,y)=>height(x,y)
  const terrain=sharedTask(async()=>{
    height=await prepareFootfall(getGround?.()??objects,(x,y)=>terrainHeight(map,x,y)-.031,pause)
    return height
  })
  const physics=sharedTask(()=>simulation(streetMap,viewHeight))
  const rig=sharedTask(async()=>{
    const sim=await physics()
    await pause()
    return await prepareStreetCamera(sim,viewHeight,cam,objects,getBridge,pause)
  })
  const actor=sharedTask(()=>loadActors(viewHeight))
  const trees=sharedTask(()=>prepareStreetTrees(objects,map,terrain(),buildings,climate))
  const landing=sharedTask(()=>createLanding(streetMap,viewHeight))
  const area=sharedTask(()=>neighbourhood(objects,buildings,pause))
  const shade=stage(()=>prepareGroundShade(map,renderer))
  const look=sharedTask(async()=>{
    const texture=await shade()
    await pause()
    return prepareLook(options,map,texture,cam)
  })
  const ready=sharedTask(async()=>{
    const [sim,makeActor,forest,cameraRig,local,applyArea]=await Promise.all([
      physics(),actor(),trees(),rig(),look(),area(),terrain()
    ])
    return {sim,makeActor,trees:forest,rig:cameraRig,look:local,updateArea:applyArea(forest),
      streetMap,viewHeight,cam,landing}
  })
  const preload=sharedTask(async()=>{
    const [prepared]=await Promise.all([ready(),landing()])
    await pause()
    if(!entered)prepared.rig.prepareBridge()
    await pause()
    if(!entered){
      // Optional optimization. Do not gate an actual entry on the driver.
      await prepared.look.warm(prepared.trees)
    }
  })
  const enter=sharedTask(async()=>{
    entered=true
    promote()
    return mount(options,await ready())
  })
  return {preload,enter}
}

function mount({scene,renderer,sun,objects,buildings,leave,getBridge,climate,aerial,mapCamera,returnCamera},
  {sim,makeActor,trees,cam,rig,look,updateArea,streetMap,viewHeight,landing}){
  const {lighting,surroundings,finishes}=look
  trees.attach(scene)
  const {state}=sim
  const renderMini=compass()
  const people=new T.Group()
  const rainGear=umbrellas(scene,1)
  const outfits=outfitPicker(makeActor,people,()=>{if(first)toggle()})
  people.visible=false
  scene.add(people)
  const canvas=renderer.domElement
  const times=streetTimePicker(climate,h=>{
    // Restore the base scopes before capturing the new sky. Never touch
    // the player's body or the current route while changing light.
    surroundings.stop()
    finishes.stop()
    lighting.stop()
    climate.chooseHour(h)
    lighting.start(ultra)
    finishes.start()
    surroundings.start()
    setQuality(ultra)
  })
  const sound=streetAudio($('#streetSound'))
  const lens=new T.PerspectiveCamera(),feet=new T.Vector3()
  let custom,immersive=false,progress=1,leaving=false,layers,arrived=0
  async function locate(x,y,angle){
    return (await landing())(x,y,angle)
  }
  let ultra=true
  function setQuality(on){
    ultra=on
    scene.fog=on ? new T.Fog(0xb4c9de,65,1080) : new T.FogExp2(0xe3edf4,.00292)
    $('#quality').textContent=on?'울트라':'표준'
    $('#quality').setAttribute('aria-pressed',String(on))
    lighting.enable(on)
    trees.show(on)
    const ratio=on?Math.min(2,Math.max(1,devicePixelRatio)):1
    if(renderer.getPixelRatio()!==ratio)renderer.setPixelRatio(ratio)
    xArea=Infinity
  }
  $('#quality').onclick=()=>setQuality(!ultra)
  // Only show new viewpoints after their building has entered the shared export.
  const frontages=Object.keys(buildings).filter(id=>buildings[id].architectureReview?.districtStudy==='2026-12-frontage')
  const sites=[defaultSites[0],...frontages,...defaultSites.slice(1)]
  const keys=new Set()
  const options=$('#walkPlace')
  let active=false,first=false,sprint=false,frame=0,previous=0,elapsed=0,miniAt=0
  let xArea=Infinity,yArea=Infinity,stickX=0,stickY=0
  const commandKeys=new Set(['KeyW','KeyS','KeyA','KeyD','KeyQ','KeyE','KeyI','KeyK','ShiftLeft','ShiftRight','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','KeyV','KeyR','Escape','Space'])
  const lookKeys=new Set(['ArrowLeft','ArrowRight','KeyQ','KeyE','KeyI','KeyK'])
  const taps=new Set()
  function inputReset(){keys.clear();taps.clear();stickX=stickY=0;$('#knob').style.transform='none'}
  const guide=directions({scene,state,map:streetMap,extraPoles:aerial.furniture.poles,buildings,ground:viewHeight,clearKeys:inputReset})
  function toggle(){
    first=!first
    $('#perspective').setAttribute('aria-pressed',String(first))
    $('#viewLabel').textContent=first?'3인칭':'1인칭'
  }
  function validStart(key){
    return Object.hasOwn(places,key)||Object.hasOwn(map.starts,key)?key:sites[0]
  }
  function origin(key,place){
    const id=validStart(key)
    const [x,y]=place||places[id]?.start||map.starts[id]
    return new T.Vector3(x,viewHeight(x,y),-y)
  }
  function put(key,dest=null){
    const id=validStart(key)
    guide.reset()
    sim.place(custom||places[id]?.start||map.starts[id])
    outfits.actor.cloth.reset()
    if(immersive)state.tilt=-.155
    rig.reset()
    inputReset()
    xArea=Infinity
    miniAt=0
    options.value=id
    options.blur()
    if(!immersive){
      const url=new URL(location.href)
      url.search='?walk='+id
      history.replaceState(null,'',url)
    }
    if(dest&&Object.hasOwn(buildings,dest))guide.start(dest)
  }
  function start(key,place,enabled,explore){
    custom=place
    immersive=explore
    layers=new Set(enabled)
    progress=immersive&&!matchMedia('(prefers-reduced-motion: reduce)').matches?0:1
    leaving=false
    arrived=0
    if(immersive)ultra=true
    $('#walking').classList.toggle('flying',immersive)
    $('#walking').classList.remove('settled')
    options.replaceChildren(...[...new Set([key,...Object.keys(places),...sites])].filter(id=>map.starts[id]||places[id]).map(id=>{
      if(places[id])return new Option(places[id].name,id)
      const b=buildings[id]
      return new Option(buildingLabel(b,id),id)
    }))
    active=people.visible=true
    lighting.start(ultra)
    look.start()
    times.start()
    for(const [o,,dark] of aerial.signals.changes)o.material=dark
    setQuality(ultra)
    if(first)toggle()
    sprint=false
    $('#run').setAttribute('aria-pressed','false')
    const dest=new URLSearchParams(location.search).get('to')
    put(key,dest)
    previous=0
    frame=requestAnimationFrame(loop)
  }
  function stop(){
    if(!active||leaving)return
    outfits.close()
    if(!immersive||progress<1)return finish()
    inputReset()
    sound.stop()
    returnCamera(state)
    if(matchMedia('(prefers-reduced-motion: reduce)').matches)return finish()
    leaving=true
    $('#walking').classList.add('flying')
  }
  function finish(){
    if(!active)return
    sound.stop()
    outfits.close()
    touches.clear()
    if($('#radar').classList.contains('expanded'))$('#expandRadar').click()
    active=people.visible=false
    rainGear.mesh.visible=false
    for(const [o,original] of aerial.signals.changes)o.material=original
    times.stop()
    aerial.furniture.group.visible=false
    look.stop()
    lighting.stop()
    trees.show(false)
    const ratio=Math.min(2,Math.max(1,devicePixelRatio))
    if(renderer.getPixelRatio()!==ratio)renderer.setPixelRatio(ratio)
    cancelAnimationFrame(frame)
    guide.reset()
    inputReset()
    updateArea(null,null)
    leave()
  }
  window.addEventListener('keydown',event=>{
    if(!active)return
    if(event.ctrlKey||event.metaKey||event.altKey||event.isComposing)return
    if(immersive&&(progress<1||leaving)){
      if(event.code==='Escape'&&!event.repeat)stop()
      return
    }
    if(guide.searching){
      if(event.code==='Escape'){
        event.preventDefault()
        event.stopImmediatePropagation()
        guide.close()
      }
      return
    }
    if(times.key(event)||outfits.key(event))return
    if(event.code==='KeyM'||(event.code==='Escape'&&$('#radar').classList.contains('expanded'))){
      event.preventDefault()
      event.stopImmediatePropagation()
      if(!event.repeat)$('#expandRadar').click()
      return
    }
    if(immersive&&(['Minus','NumpadSubtract'].includes(event.code)||event.code==='KeyX'&&!guide.target)){
      event.preventDefault()
      if(!event.repeat)stop()
      return
    }
    if(event.code==='KeyX'&&guide.target)return $('#routeStop').click()
    if(event.code==='KeyG'&&!event.repeat){
      event.preventDefault()
      $('#routeOpen').click()
      return
    }
    if(!commandKeys.has(event.code))return
    if(event.target===options && event.code!=='Escape')return
    event.preventDefault()
    event.stopImmediatePropagation()
    if(!event.repeat){
      if(event.code==='Escape')return stop()
      if(lookKeys.has(event.code))taps.add(event.code)
      if(event.code==='Space')sim.jump()
      if(event.code==='KeyV')toggle()
      if(event.code==='KeyR')put(options.value,guide.target)
    }
    keys.add(event.code)
  },true)
  window.addEventListener('keyup',e=>keys.delete(e.code))
  window.addEventListener('blur',inputReset)
  document.addEventListener('visibilitychange',()=>{inputReset();previous=0})
  options.onchange=()=>put(options.value)
  $('#perspective').onclick=toggle
  $('#leaveWalk').onclick=stop
  $('#jump').onpointerdown=e=>{e.preventDefault();sim.jump()}
  $('#jump').onclick=e=>{if(e.detail===0)sim.jump()}
  $('#run').onclick=()=>{
    sprint=!sprint
    $('#run').setAttribute('aria-pressed',String(sprint))
  }
  pointer($('#stick'),e=>{
    const b=$('#stick').getBoundingClientRect()
    const u=e.clientX-b.left-b.width/2,v=e.clientY-b.top-b.height/2
    const limit=b.width*.32,scale=Math.max(limit,Math.hypot(u,v))
    stickX=u/scale;stickY=-v/scale
    $('#knob').style.transform='translate('+stickX*limit+'px,'+(-stickY*limit)+'px)'
  },inputReset)
  let dragX=0,dragY=0,pinch=0,wheelAt=0,wheelAmount=0
  const touches=new Map()
  function span(){
    const [a,b]=touches.values()
    return Math.hypot(a[0]-b[0],a[1]-b[1])
  }
  canvas.addEventListener('wheel',event=>{
    if(!active||!immersive)return
    event.preventDefault()
    const now=performance.now()
    if(!arrived||now-arrived<450||leaving)return
    if(now-wheelAt>240||event.deltaY<0)wheelAmount=0
    wheelAt=now
    wheelAmount+=Math.max(0,event.deltaY)*(event.deltaMode?30:1)
    if(wheelAmount>=(event.ctrlKey?20:70))stop()
  },{passive:false})
  canvas.addEventListener('lostpointercapture',e=>{
    touches.delete(e.pointerId)
    if(touches.size===1)[dragX,dragY]=touches.values().next().value
  })
  canvas.addEventListener('pointerdown',e=>{
    if(!active)return
    if(leaving||progress<1)return
    touches.set(e.pointerId,[e.clientX,e.clientY])
    if(touches.size===2)pinch=span()
    if(guide.searching)guide.close()
    if($('#radar').classList.contains('expanded'))$('#expandRadar').click()
    dragX=e.clientX;dragY=e.clientY
    canvas.setPointerCapture(e.pointerId)
    options.blur()
  })
  canvas.addEventListener('pointermove',e=>{
    if(!active||!canvas.hasPointerCapture(e.pointerId))return
    if(leaving||progress<1||!touches.has(e.pointerId))return
    touches.set(e.pointerId,[e.clientX,e.clientY])
    if(touches.size>=2){
      if(immersive&&span()<pinch*.72)stop()
      return
    }
    rig.drag(e.clientX-dragX,e.clientY-dragY,e.pointerType==='touch')
    dragX=e.clientX;dragY=e.clientY
  })
  const down=code=>Number(keys.has(code))
  function loop(now){
    if(!active)return
    const dt=previous?Math.min((now-previous)/1000,.075):0
    if(immersive){
      const delta=previous?Math.min(170,now-previous):0
      progress=clamp(progress+delta/(leaving?-820:1030),0,1)
      if(leaving&&progress===0)return finish()
      if(progress===1&&!arrived){
        arrived=now
        $('#walking').classList.remove('flying')
      }
      if(!leaving&&arrived&&now-arrived>6300)$('#walking').classList.add('settled')
    }
    previous=now
    elapsed+=dt
    // Do not lose taps that begin and end during one GPU frame.
    const turnTime=code=>keys.has(code)?dt:taps.has(code)?1/30:0
    const right=Math.max(turnTime('ArrowRight'),turnTime('KeyE'))
    const left=Math.max(turnTime('ArrowLeft'),turnTime('KeyQ'))
    state.heading+=(right-left)*1.53
    state.tilt=clamp(state.tilt+(turnTime('KeyI')-turnTime('KeyK'))*1.12,-.86,1.18)
    if(dt>0)taps.clear()
    const forward=Math.max(down('KeyW'),down('ArrowUp'))-Math.max(down('KeyS'),down('ArrowDown'))+stickY
    const bridge=getBridge?.()?.group
    sim.showBridge(bridge?.parent===scene && bridge.visible && bridge.userData.source?.bridgeSHA256===columnSource)
    rig.turn(dt)
    sim.move(dt,forward,down('KeyD')-down('KeyA')+stickX,sprint||down('ShiftLeft')||down('ShiftRight'))
    const {x,y,speed,facing}=state
    const foot=state.z
    if(trees.position(x,y))renderer.shadowMap.needsUpdate=true
    if(Math.hypot(x-xArea,y-yArea)>39){
      xArea=x;yArea=y
      updateArea(x,y,ultra)
      sun.target.position.set(x,foot,-y)
      sun.position.copy(sun.target.position).add(lighting.direction)
      const extent=ultra?105:180
      Object.assign(sun.shadow.camera,{left:-extent,right:extent,bottom:-extent,top:extent})
      sun.shadow.camera.updateProjectionMatrix()
      sun.shadow.normalBias=.036
      sun.shadow.bias=-.000014
      renderer.shadowMap.needsUpdate=true
    }
    const actor=outfits.actor
    actor.cloth.setWeather(climate.uniforms.weather.value,climate.uniforms.seasons.value)
    actor.pose(x,y,foot,facing,speed,dt,elapsed,state.rise,state.recoil)
    $('#jump').classList.toggle('air',!state.grounded)
    // The same street crowd is submitted by aerial.motion in both views.
    const {hide,back}=rig.update(dt,elapsed,first,immersive)
    actor.group.visible=!hide
    rainGear.begin()
    if(!hide&&climate.uniforms.weather.value.x>.3){
      const style=outfits.style
      rainGear.carry(actor.group,style)
      actor.group.updateMatrixWorld(true)
      rainGear.add(actor.group,style,[.15,.29,.46][style])
    }
    rainGear.end()
    if(cam.aspect!==innerWidth/innerHeight){cam.aspect=innerWidth/innerHeight;cam.updateProjectionMatrix()}
    feet.set(x,foot,-y)
    const view=progress<1?flightCamera(mapCamera,cam,feet,progress,lens,rig):cam
    if(immersive&&scene.fog?.isFog){
      const extra=Math.max(0,view.position.distanceTo(feet)-55)
      scene.fog.near=65+extra
      scene.fog.far=1080+extra
    }
    trees.animate(dt)
    surroundings.update(dt,x,y,ultra)
    aerial.furniture.update(view,layers,climate.uniforms.night)
    lighting.update(view,x,y,foot-state.rise,now,dt,progress<1||leaving)
    if(now>=miniAt){
      guide.update()
      if(!immersive||guide.target||$('#radar').classList.contains('expanded'))renderMini(state,guide)
      $('#metres').textContent=Math.floor(state.distance)+' m'
      $('#walking').dataset.position=x.toFixed(2)+','+y.toFixed(2)
      miniAt=now+110
    }
    aerial.weather.begin(scene,view,sun,null,feet,elapsed,lighting.local)
    try{renderer.render(scene,view)}finally{aerial.weather.end()}
    if(bridge?.visible&&bridge.userData.extended)layers.add('ViaductTraffic')
    else layers.delete('ViaductTraffic')
    aerial.motion.street(view,layers,dt,lighting.local.value,hide?0:back)
    if(sound.enabled)sound.update(state,dt,aerial.motion.buses)
    frame=requestAnimationFrame(loop)
  }
  return {start,stop,locate,finish,origin}
}
