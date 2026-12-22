import * as T from 'three'
import {loadActors} from '../../walk/actor.js'
import {fit} from '../../walk/outfits/casual.js'

const $=s=>document.querySelector(s)
const canvas=$('canvas')
const views={front:0,side:90,back:180}
const motions={idle:0,walk:1.83,run:4.65,jump:1.83}
const fps=60,dt=1/fps
const wrap=a=>(a%360+360)%360
const state={pose:'walk',angle:0,playing:false,clean:false,speed:1}
const scene=new T.Scene()
const camera=new T.OrthographicCamera(-2,2,1,-1,.1,32)
const params=new URLSearchParams(location.search)
const compare=['E','F','G'].find(code=>code===params.get('compare'))
const sizes=[1,.85,.75]
if(compare){
  $('h1 small').textContent='머리 크기 비교'
  $('#names').replaceChildren(...['기존','15% 작게','25% 작게'].map((name,i)=>{
    const span=document.createElement('span'),tag=document.createElement('b')
    tag.textContent='ABC'[i]
    span.append(tag,name)
    return span
  }))
}
const people=['E','F','G'].map((id,index)=>{
  const style=compare||id,scale=compare?sizes[index]:1
  const frame=new T.Group(),track=new T.Group()
  frame.add(track)
  scene.add(frame)
  return {frame,track,style,scale}
})
let renderer,make,step=0,distance=0,pace=0,previous=0,carry=0,raf=0

function studio(){
  renderer=new T.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true})
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  renderer.toneMapping=T.NeutralToneMapping
  renderer.toneMappingExposure=1.05
  const backdrop=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
    depthTest:false,depthWrite:false,
    vertexShader:'varying vec2 st; void main(){st=uv;gl_Position=vec4(position.xy,1.,1.);}',
    fragmentShader:`
      varying vec2 st;
      void main(){
        float floorTone=smoothstep(.0,.14,st.y)*(1.-smoothstep(.14,.41,st.y));
        float glow=sin(3.14159*st.x)*sin(3.14159*st.y);
        vec3 c=vec3(247.,246.,241.)+vec3(7.,7.,9.)*glow-vec3(12.,11.,9.)*floorTone;
        gl_FragColor=vec4(c/255.,1.);
      }
    `
  }))
  backdrop.frustumCulled=false
  backdrop.renderOrder=-100
  scene.add(backdrop)
  const floor=new T.Mesh(new T.PlaneGeometry(50,50),new T.ShadowMaterial({color:0x4a4840,opacity:.16}))
  floor.rotation.x=-Math.PI/2
  floor.receiveShadow=true
  scene.add(floor)
  const light=(x,y,z,colour,intensity)=>{
    const lamp=new T.DirectionalLight(colour,intensity)
    lamp.position.set(x,y,z)
    scene.add(lamp)
    return lamp
  }
  const key=light(-2.5,7,4,0xfff4e8,2.04)
  key.castShadow=true
  key.target.position.y=.9
  scene.add(key.target)
  Object.assign(key.shadow.camera,{near:.1,far:18,left:-3.5,right:3.5,top:3.5,bottom:-3.5})
  key.shadow.camera.updateProjectionMatrix()
  key.shadow.mapSize.set(2048,2048)
  key.shadow.normalBias=.004
  key.shadow.bias=-.00021
  key.shadow.radius=4
  light(2,3,-4,0xffedda,2.18)
  light(3,2,6,0xe1edff,.68)
  scene.add(new T.HemisphereLight(0xfffefd,0xeee7dd,1.93))
}

function resize(){
  const width=Math.max(1,canvas.clientWidth),height=Math.max(1,canvas.clientHeight)
  const jump=state.pose==='jump',aspect=width/height
  // Leave room for the lifted arm and forward shoe in a side-on jump.
  const minWidth=jump?5.05:state.pose==='run'?4.55:3.86
  const h=Math.max(jump?3.22:2.09,minWidth/aspect),w=h*aspect
  const centre=jump?1.50:.952,span=Math.min(w/3,1.85)
  const pixelRatio=Math.min(2,devicePixelRatio,4096/width,4096/height)
  renderer.setSize(Math.round(width*pixelRatio),Math.round(height*pixelRatio),false)
  camera.position.set(0,centre+1,11)
  camera.lookAt(0,centre,0)
  Object.assign(camera,{left:-w/2,right:w/2,bottom:-h/2,top:h/2})
  camera.updateProjectionMatrix()
  people.forEach(({frame},i)=>{frame.position.x=(i-1)*span})
  $('#names').style.setProperty('--span',span/w*100+'%')
}

// The gait integrator lives in the original actor closure. Recreate it for
// reverse seeks, and retain any head, hair and weave resources still in use.
function resources(){
  const set=new Set()
  for(const {track} of people)track.traverse(o=>{
    if(!o.isMesh)return
    set.add(o.geometry)
    for(const m of [o.material].flat()){
      set.add(m)
      if(m.map)set.add(m.map)
    }
  })
  return set
}
function sample({actor,track},delta,rise=0,recoil=0){
  // Solve in the same centred treadmill coordinates for every angle,
  // including multiple ticks between renders. The scene walk restores
  // the display frame's yaw and lateral offset before drawing the mesh.
  track.position.z=distance
  track.matrixWorld.makeTranslation(0,0,distance)
  track.matrixWorldNeedsUpdate=true
  actor.pose(0,distance,rise,0,pace,delta,step/fps,rise,recoil)
}
function restart(){
  const old=resources()
  step=distance=pace=0
  for(const person of people){
    person.track.clear()
    person.actor=fit(make(),person.style,compare?person.scale:undefined)
    person.track.add(person.actor.group)
    person.actor.cloth?.reset()
    sample(person,0)
  }
  for(const item of resources())old.delete(item)
  for(const item of old)item.dispose()
}

function advance(){
  // Mirror simulation.js on a level surface. Ballistic rise and landing
  // compression use the same units as the walk controller.
  step++
  const rate=motions[state.pose]
  pace+=(rate-pace)*(1-Math.exp(-18*dt))
  distance+=rate*dt
  let rise=0,recoil=0
  if(state.pose==='jump'){
    const flight=(step%132-24)/fps
    rise=Math.max(0,flight*(4.8-4.905*flight))
    if(flight>=59*dt)recoil=Math.max(0,1-6*(flight-59*dt))
  }
  for(const person of people)sample(person,dt,rise,recoil)
}

function draw(){
  for(const {frame} of people)frame.rotation.y=Math.PI-state.angle*Math.PI/180
  renderer.render(scene,camera)
}
function tick(now){
  if(previous)carry+=Math.min(.10,Math.max(0,(now-previous)*.001))*state.speed
  previous=now
  if(carry>=dt){
    while(carry>=dt){advance();carry-=dt}
    draw()
  }
  raf=requestAnimationFrame(tick)
}
function ui(){
  for(const el of document.querySelectorAll('[data-pose]'))el.setAttribute('aria-pressed',el.dataset.pose===state.pose)
  for(const el of document.querySelectorAll('[data-view]'))el.setAttribute('aria-pressed',views[el.dataset.view]===state.angle)
  $('#play').toggleAttribute('data-paused',!state.playing)
  $('#play').setAttribute('aria-label',state.playing?'일시 정지':'재생')
  $('#speed').textContent=state.speed+'×'
  $('output').value=(Math.round(state.angle)%360)+'°'
}
function get(){
  return {...state,time:step/fps,frame:step,physical:people.every(p=>!!p.actor.cloth)}
}
// Deterministic capture. Supplying time freezes playback unless explicitly
// requested. Increasing times advance only the intervening 60 Hz steps.
function set(options={}){
  const pose=options.pose??state.pose
  const angle=typeof options.view==='string'?views[options.view]:options.view??state.angle
  if(!Object.hasOwn(motions,pose)||!Number.isFinite(angle))throw RangeError('동작 또는 시점 오류')
  const changed=pose!==state.pose,first=!people[0].actor
  const target=options.time===undefined?(changed?0:step):Math.round(options.time*fps)
  if(!Number.isSafeInteger(target)||target<0)throw RangeError('시각 오류')
  const layout=first||changed||state.clean!==(options.clean??state.clean)
  Object.assign(state,{pose,angle:wrap(angle),clean:options.clean??state.clean,
    playing:options.playing??(options.time===undefined&&state.playing)})
  if([.25,.5,1].includes(options.speed))state.speed=options.speed
  document.body.toggleAttribute('data-clean',state.clean)
  if(first||changed||target<step)restart()
  if(layout)resize()
  while(step<target)advance()
  cancelAnimationFrame(raf)
  previous=carry=0
  ui()
  draw()
  if(state.playing)raf=requestAnimationFrame(tick)
  return get()
}

function controls(){
  for(const el of document.querySelectorAll('[data-pose]'))el.onclick=()=>set({pose:el.dataset.pose,playing:true})
  for(const el of document.querySelectorAll('[data-view]'))el.onclick=()=>set({view:el.dataset.view})
  $('#play').onclick=()=>set({playing:!state.playing})
  $('#speed').onclick=()=>set({speed:state.speed===1?.5:state.speed===.5?.25:1})
  $('#clean').onclick=()=>set({clean:true})
  let drag
  canvas.onpointerdown=e=>{
    if(!e.isPrimary||e.button!==0)return
    drag={x:e.clientX,angle:state.angle}
    canvas.setPointerCapture(e.pointerId)
  }
  canvas.onpointermove=e=>{
    if(!drag||!canvas.hasPointerCapture(e.pointerId))return
    state.angle=wrap(drag.angle-(e.clientX-drag.x)*360/Math.min(canvas.clientWidth,950))
    ui()
    draw()
  }
  canvas.onpointerup=e=>{
    if(state.clean&&drag&&Math.abs(e.clientX-drag.x)<4)set({clean:false})
    drag=null
  }
  canvas.onpointercancel=()=>{drag=null}
  canvas.ondblclick=()=>set({view:'front'})
  addEventListener('keydown',e=>{
    if(e.metaKey||e.ctrlKey||e.altKey)return
    if(e.code==='KeyH'||e.code==='Escape'&&state.clean)set({clean:!state.clean})
    else if(e.code==='Space'&&e.target.tagName!=='BUTTON')set({playing:!state.playing})
    else if(e.code==='ArrowLeft'||e.code==='ArrowRight')set({view:state.angle+(e.code==='ArrowLeft'?5:-5)})
    else return
    e.preventDefault()
  })
  addEventListener('resize',()=>{resize();draw()})
  document.addEventListener('visibilitychange',()=>{previous=0})
}

try{
  studio()
  make=await loadActors(()=>0)
  const q=new URLSearchParams(location.search),view=q.get('view')||'front'
  set({pose:q.get('pose')||'walk',view:Object.hasOwn(views,view)?view:Number(view),
    time:Number(q.get('time')||0),clean:q.get('clean')==='1',speed:Number(q.get('speed')||1),
    playing:!q.has('time')&&q.get('paused')!=='1'&&!matchMedia('(prefers-reduced-motion: reduce)').matches})
  controls()
  $('#loading').hidden=true
  window.clothStudy=Object.freeze({get,set})
  document.body.dataset.ready='yes'
}catch(error){
  $('#loading').textContent='의상을 불러오지 못했습니다. 새로고침해 주세요.'
  document.body.dataset.ready='error'
  console.error(error)
}
