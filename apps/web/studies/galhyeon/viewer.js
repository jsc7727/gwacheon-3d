import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {gunzipSync} from 'fflate'

const el=id=>document.getElementById(id)
const config=JSON.parse(el('config').textContent)
const vector=(...values)=>new T.Vector3(...values)

async function openSpan(){
  const encoded=atob(el('data').textContent.trim())
  el('data').remove()
  const packed=new Uint8Array(encoded.length)
  for(let i=0;i<encoded.length;i++)packed[i]=encoded.charCodeAt(i)
  const raw=gunzipSync(packed,{out:new Uint8Array(config.length)})
  if(raw.length!==config.length)throw Error('모형 크기 불일치')
  if(globalThis.crypto?.subtle){
    const bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',raw))
    if(Array.from(bytes,x=>x.toString(16).padStart(2,'0')).join('')!==config.sha)
      throw Error('모형 해시 불일치')
  }
  const gltf=await new GLTFLoader().parseAsync(raw.buffer,'')
  const {spanM,widthM,localCentre,axisX,crown}=config
  const scene=new T.Scene()
  // Inverse of the planar survey transform for the display group only.
  // Local +X is the right-hand side toward Seongnam, -Z is P6 to P7.
  const model=gltf.scene
  model.rotation.y=-Math.atan2(axisX[1],axisX[0])
  model.position.copy(vector(-localCentre[0],-crown,localCentre[1]).applyQuaternion(model.quaternion))
  model.traverse(o=>{
    if(!o.isMesh)return
    o.castShadow=!o.material.transparent
    o.receiveShadow=true
  })
  scene.add(model)
  const box=new T.Box3().setFromObject(model,true)
  const half=spanM/2,top=box.max.y,floorY=box.min.y-.04
  if(!isFinite(top)||Math.abs(box.getCenter(vector()).z)>5)throw Error('교량 축 대조 필요')
  const renderer=new T.WebGLRenderer({antialias:true,alpha:true})
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.8))
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  renderer.shadowMap.autoUpdate=false
  renderer.shadowMap.needsUpdate=true
  el('stage').append(renderer.domElement)
  scene.add(new T.HemisphereLight(0xf6faff,0xe8dac7,1.65))
  const key=new T.DirectionalLight(0xfff8e9,2.25)
  key.position.set(28,69,28)
  key.castShadow=true
  key.shadow.mapSize.set(2048,2048)
  Object.assign(key.shadow.camera,{left:-54,right:54,bottom:-54,top:54,near:1,far:165})
  key.shadow.camera.updateProjectionMatrix()
  key.shadow.bias=-.0002
  key.shadow.normalBias=.045
  key.shadow.radius=3
  scene.add(key)
  const rim=new T.DirectionalLight(0xe0f1ff,1.07)
  rim.position.set(-45,13,-50)
  scene.add(rim)
  const floor=new T.Mesh(new T.PlaneGeometry(200,200),new T.ShadowMaterial({color:0x52636a,opacity:.24}))
  floor.rotation.x=-Math.PI/2
  floor.position.y=floorY
  floor.receiveShadow=true
  scene.add(floor)
  const line=new T.Line(new T.BufferGeometry().setFromPoints([vector(0,top+.34,half),vector(0,top+.34,-half)]),
    new T.LineDashedMaterial({color:0x087063,dashSize:1.23,gapSize:.55}))
  line.computeLineDistances()
  scene.add(line)
  const pins=[[el('p6'),vector(0,top+.34,half)],[el('p7'),vector(0,top+.34,-half)]]
  el('dimensions').textContent='P6–P7 한 경간　'+spanM+' m　/　폭 '+widthM+' m'
  let cam,controls,frame=0,view='all',auto=false,parallel=false,axis=true
  const buttons=Array.from(document.querySelectorAll('button[data-view]'))
  const toggle=(id,on)=>el(id).setAttribute('aria-pressed',String(on))
  const size=()=>[innerWidth,innerHeight]
  function draw(){
    frame=0
    controls.update()
    cam.position.y=Math.max(cam.position.y,floorY+.35)
    cam.lookAt(controls.target)
    line.visible=axis && !['under','road'].includes(view)
    el('axisNote').hidden=!line.visible
    renderer.render(scene,cam)
    for(const [pin,point] of pins){
      const p=point.clone().project(cam)
      pin.hidden=!line.visible||((view==='p6'||view==='p7')&&pin.id!==view)||p.z< -1||p.z>1||Math.abs(p.x)>.97||Math.abs(p.y)>.91
      pin.style.transform='translate('+((p.x+1)*innerWidth/2)+'px,'+((1-p.y)*innerHeight/2-17)+'px) translate(-50%,-100%)'
    }
    if(auto)queue()
  }
  function queue(){if(!frame)frame=requestAnimationFrame(draw)}
  function spin(value){
    auto=value
    if(controls)controls.autoRotate=value
    toggle('orbit',value)
    queue()
  }
  function camera(eye,target,fov=38){
    const [w,h]=size(),aspect=w/h
    const halfHeight=eye.distanceTo(target)*Math.tan(T.MathUtils.degToRad(fov/2))
    controls?.dispose()
    cam=parallel?new T.OrthographicCamera(-halfHeight*aspect,halfHeight*aspect,halfHeight,-halfHeight,.04,1200)
      :new T.PerspectiveCamera(fov,aspect,.04,1200)
    cam.position.copy(eye)
    controls=new OrbitControls(cam,renderer.domElement)
    controls.target.copy(target)
    controls.minDistance=.45
    controls.maxDistance=640
    controls.minZoom=.18
    controls.maxZoom=36
    controls.enableDamping=true
    controls.autoRotateSpeed=.82
    controls.autoRotate=auto
    controls.addEventListener('change',queue)
    controls.addEventListener('start',()=>spin(false))
    controls.update()
    toggle('ortho',parallel)
    el('ortho').textContent=parallel?'투시 보기':'평행 투영'
    queue()
  }
  function select(mode){
    spin(false)
    view=mode
    el('axis').disabled=['road','under'].includes(mode)
    toggle('axis',axis&&!el('axis').disabled)
    for(const button of buttons)button.setAttribute('aria-pressed',String(button.dataset.view===mode))
    const aspect=innerWidth/innerHeight
    const scale=Math.max(1,1.32/aspect)
    let eye,target,fov
    if(mode==='road'){
      parallel=false
      eye=vector(6.9,1.65,half-5);target=vector(6.9,2.5,half-15);fov=64
    }else if(mode==='under'){
      parallel=false
      eye=vector(19,-11.9,20);target=vector(0,-5.5,1);fov=57
    }else if(mode==='p6'||mode==='p7'){
      const sign=mode==='p6'?1:-1
      target=vector(0,-3.6,sign*half)
      eye=vector(0,0,sign*55*scale).add(target)
    }else{
      target=vector(0,-3.7,0)
      eye=vector(72,37,43).multiplyScalar(scale).add(target)
    }
    camera(eye,target,fov)
  }
  function zoom(ratio){
    spin(false)
    if(parallel){
      cam.zoom=T.MathUtils.clamp(cam.zoom/ratio,.18,36)
      cam.updateProjectionMatrix()
    }else{
      cam.position.sub(controls.target).multiplyScalar(ratio).clampLength(.45,640).add(controls.target)
    }
    queue()
  }
  for(const b of buttons)b.onclick=()=>select(b.dataset.view)
  el('zoomIn').onclick=()=>zoom(.79)
  el('zoomOut').onclick=()=>zoom(1/.79)
  el('orbit').onclick=()=>spin(!auto)
  el('axis').onclick=()=>{axis=!axis;toggle('axis',axis);queue()}
  el('ortho').onclick=()=>{
    const eye=cam.position.clone(),target=controls.target.clone()
    if(parallel)eye.sub(target).divideScalar(cam.zoom).add(target)
    parallel=!parallel
    camera(eye,target,cam.fov||38)
  }
  addEventListener('keydown',e=>{
    if(e.key==='+'||e.key==='=')zoom(.79)
    if(e.key==='-')zoom(1/.79)
    if(e.key==='Escape')select('all')
    if(/^[1-5]$/.test(e.key))buttons[Number(e.key)-1].click()
  })
  function sizeChanged(){
    renderer.setSize(...size(),false)
    select(view)
  }
  addEventListener('resize',sizeChanged)
  sizeChanged()
  el('status').hidden=true
}

openSpan().catch(error=>{
  console.error(error)
  el('status').textContent='3D 모형을 열 수 없습니다. WebGL 2를 지원하는 브라우저에서 확인해 주세요. '+error.message
})
