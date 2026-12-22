import {introduction,inIntro} from './intro/intro.js'
import {streetLoader} from './street-preload.js'
import {smoothZoom} from './smooth-zoom.js'
import {turnPanel} from './turns/panel.js'
import {citizenTracker} from './citizens/tracker.js'
import {streetScale,zoomGuide} from './street-zoom.js'
import { frontageViews, returnViews } from './inspection-views.js'
import {buildingLabel,districtReviews,matchBuilding,permitDetails,reviewScope,unitEvidence} from '@gc/assets/building-label.mjs'
import places from '../../packages/gis/walk-places.json'
import { makeFloor, courtPoints } from './inspection-floor.js'
import { installMapKeys } from './map-keys.js'
import { surfaceLibrary, downloadBuilding, hasBuildingDownload } from './surfaces'
import { bindBuildingDownload } from './blend-download'
import { terrain } from '@gc/assets/map.json'
import reviews from '../../packages/gis/street-review.json'
import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { Sunrise, Sun, Sunset, MoonStar, Info, MapPin, CloudRain, CloudSnow, CloudFog, CornerUpRight, UsersRound, Flower, TreeDeciduous, Leaf, Snowflake, Trees, Building2, Flower2, CarFront, BusFront, Volume2, VolumeX, ChevronLeft, Pause, Play, createIcons, Layers, Layers2, Search, Plus, Minus, X, Scan, Footprints, Map as MapIcon, View, ChevronsUp, ChevronDown, ArrowUp, Route, Keyboard } from 'lucide'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { loadCity } from './city-loader.js'
import {loadExtensions,cutSurface} from './viaduct.js'
import { loadBridge } from './bridge-model.js'
import { bridgeGround } from './bridge-ground.js'
import { busTracker } from './follow-bus.js'
import { busGuide } from './overview-bus.js'
import { climateControls } from './climate.js'
import { overview } from './overview.js'
import { buildings } from '@gc/assets/map.json'

createIcons({icons:{Sunrise, Sun, Sunset, MoonStar, Info, MapPin, CloudRain, CloudSnow, CloudFog, CornerUpRight, UsersRound, Flower, TreeDeciduous, Leaf, Snowflake, Trees, Building2, Flower2, CarFront, BusFront, Volume2, VolumeX, ChevronLeft, Pause, Play, Layers, Layers2, Search, Plus, Minus, X, Scan, Footprints, Map:MapIcon, View, ChevronsUp, ChevronDown, ArrowUp, Route, Keyboard}})
const $ = selector => document.querySelector(selector)
const selectDownload = bindBuildingDownload($('#blend'), downloadBuilding)
$('#copernicus').textContent=terrain.notice
const entries = Object.entries(buildings)
const districtCount=districtReviews(buildings,reviews).length
$('#reviewTotal').textContent=(Object.keys(reviews).length+districtCount)+'개 · 별도 대조 '+districtCount+'개 포함'
const count = entries.filter(([,b])=>b.height).length
$('#count').textContent = '대장 높이 적용 '+count+' / '+entries.length
const scene = new T.Scene()
scene.background = new T.Color(0xdce6e9)
const camera = new T.OrthographicCamera(-1,1,1,-1,1,9000)
const loading=$('#loading'),statusText=$('#loadStatus'),bar=$('#loadProgress'),retry=$('#retryMap')
let slowLoad,walkNotice
function showLoading(message,percent){
  delete loading.dataset.boot
  clearTimeout(slowLoad)
  clearTimeout(walkNotice)
  loading.hidden=false
  statusText.textContent=message
  retry.hidden=true
  bar.hidden=false
  if(percent===undefined)bar.removeAttribute('value')
  else bar.value=percent
  slowLoad=setTimeout(()=>{retry.hidden=false},30000)
}
function finishLoading(message){
  delete loading.dataset.boot
  clearTimeout(slowLoad)
  if(message)document.documentElement.classList.remove('atEntry')
  loading.hidden=!message
  if(message){
    statusText.textContent=message
    bar.hidden=true
    retry.hidden=false
  }
}
let renderer
try{
  renderer=new T.WebGLRenderer({antialias:true})
}catch(error){
  finishLoading('3D 지도를 시작하지 못했습니다. 브라우저의 그래픽 가속과 WebGL 2 지원 여부를 확인해 주세요.')
  throw error
}
renderer.setPixelRatio(Math.max(1,Math.min(devicePixelRatio,2)))
renderer.shadowMap.enabled = true
renderer.shadowMap.type = T.PCFShadowMap
renderer.shadowMap.autoUpdate = false
const streetGuide=zoomGuide($('#zoomHint'),$('#plus'))
const canvas = renderer.domElement
$('#map').appendChild(canvas)
const controls = new OrbitControls(camera,canvas)
controls.minZoom = 0.45
controls.maxZoom = 190
controls.maxPolarAngle = Math.PI*0.47
controls.screenSpacePanning = false
controls.zoomToCursor = true
const sun = new T.DirectionalLight(0xfff2dc,2.28)
sun.position.set(-970,1420,760)
sun.castShadow = true
sun.shadow.mapSize.set(4096,4096)
Object.assign(sun.shadow.camera,{left:-1260,right:1260,bottom:-1260,top:1260,near:10,far:3600})
sun.shadow.camera.updateProjectionMatrix()
sun.shadow.bias = -0.00023
sun.shadow.normalBias = 0.5
sun.shadow.radius = 2
const sky=new T.HemisphereLight(0xd8eaff,0xe6e1d7,1.06)
scene.add(sun,sky)
let aerial,enabledLayers,tracker,citizens,turns,returnToCitizen
const districtTools=$('#districtTools'),movement=$('#moveToggle')
const buses=busGuide(camera,frameStops,home)
const climate=climateControls(draw,()=>{
  citizens?.stop()
  turns?.stop()
  stopMapKeys()
  showKeys(false)
  $('#menu').hidden=true
  $('#toggle').setAttribute('aria-expanded','false')
  results.hidden=true
})
const picker = new T.Raycaster()
const objects = new Map()
let extensions, extensionPending=false, extensionError=false, isolateBridge=false, roofShown=true
const cut=cutSurface()
let bridge, mask, bridgePending = false, bridgeError = false
const bridgeLifetime = new AbortController()
const bridgeCard = $('#bridgeCard')
const bridgeStatus = $('#bridgeStatus')
const bridgeFocus = $('#bridgeFocus')
const flatFloor=makeFloor()
const openFloors=new Map()
function inspectionFloor(key){
  const rings=buildings[key].architectureReview?.courts
  if(!rings?.length)return flatFloor
  if(!openFloors.has(key))openFloors.set(key,makeFloor(rings))
  return openFloors.get(key)
}
const floor = new T.Mesh(flatFloor,new T.MeshStandardMaterial({color:0xbcc6cf}))
floor.rotation.x=-Math.PI/2
floor.position.y=-.12
floor.receiveShadow=true
floor.visible=false
scene.add(floor)
let walking=false, walker, walkLoading=false, previousView
let selected, solo = false, plan = false, pending = false
function draw(){
  if(pending) return
  pending = true
  requestAnimationFrame(()=>{
    pending = false
    const unit=(camera.right-camera.left)/camera.zoom/innerWidth
    const metres=[1,2,5,10,20,50,100,200,500,1000].find(v=>v/unit>40) || 1000
    $('#scale').textContent=metres+' m'
    $('#scale').style.width=metres/unit+'px'
    streetGuide.sync(canEnterStreet(),camera.zoom)
    if(!walking){
      if(bridge?.group.visible)bridge.update(camera,controls.target)
      climate.show(!!aerial&&!solo&&!plan)
      districtTools.hidden=!aerial||solo||plan||!!selected||!bridgeCard.hidden
      if(aerial&&!solo&&!plan)aerial.render(enabledLayers,bridge?.group,roofShown,isolateBridge)
      else renderer.render(scene,camera)
      buses.update()
    }
  })
}
function resize(){
  renderer.setSize(innerWidth,innerHeight)
  const width=Math.max(plan?1840:2010,(plan?1740:1380)*innerWidth/innerHeight)
  const height=width*innerHeight/innerWidth
  Object.assign(camera,{left:-width/2,right:width/2,top:height/2,bottom:-height/2})
  camera.updateProjectionMatrix()
  draw()
}
// A steeper view keeps the north and south edges readable on portrait screens.
function districtEye(){
  return innerWidth<innerHeight?new T.Vector3(-195,2180,1120):new T.Vector3(-485,1520,1900)
}
function view(top){
  tracker?.stop()
  citizens?.stop()
  turns?.stop()
  if(top&&buses.visible)clearDistrict()
  plan = top
  if(objects.size){syncBridge();updateSun()}
  resize()
  controls.enableRotate=!top
  $('#plan').textContent=top?'3D':'2D'
  $('#plan').title=top?'입체 보기':'평면 보기'
  camera.position.copy(controls.target).add(top?new T.Vector3(0,2400,.01):districtEye())
  camera.updateProjectionMatrix()
  controls.update()
  draw()
}
function resetDistrict(){
  camera.zoom=innerWidth<innerHeight ? .96 : .92
  controls.target.set(0,0,25)
  view(false)
}
function home(){
  tracker?.stop()
  citizens?.stop()
  turns?.stop()
  if(objects.size)closeBridge()
  clearDistrict()
  if(objects.size&&location.search.includes('building=')) history.replaceState(null,'',climate.setQuery(new URL(location.pathname,location.href)))
  select(null)
  resetDistrict()
}
function zoom(factor) {
  camera.zoom=T.MathUtils.clamp(camera.zoom*factor,controls.minZoom,controls.maxZoom)
  camera.updateProjectionMatrix()
  controls.update()
  draw()
}
const checks=[...document.querySelectorAll('#menu input')]
const outline = new T.LineSegments(new T.BufferGeometry(), new T.LineBasicMaterial({
  color:0x413cf0, depthTest:false, transparent:true, opacity:.86
}))
outline.renderOrder=20
scene.add(outline)
const soloButton=$('#solo')
const enabledKind=kind=>checks.find(el=>el.value.split(' ').includes(kind))
function closeBridge(){
  if(isolateBridge||!roofShown)renderer.shadowMap.needsUpdate=true
  isolateBridge=false
  roofShown=true
  bridgeCard.hidden=true
  draw()
  bridgeFocus.setAttribute('aria-expanded','false')
  const url=new URL(location.href)
  if(url.searchParams.has('bridge')){
    for(const tag of ['bridge','section','roof','only'])url.searchParams.delete(tag)
    history.replaceState(null,'',url)
  }
}
function syncBridge(){
  const enabled=enabledKind('Highway').checked&&enabledKind('Viaduct').checked&&enabledKind('Detail').checked
  const active=enabled&&!solo&&(walking||!plan)
  if(bridge&&bridge.group.visible!==active){
    bridge.group.visible=active
    // Hidden layers skip draw updates. Drop the detailed spans and pending queue now.
    if(!active)bridge.update(camera,controls.target)
    mask.set(active)
    renderer.shadowMap.needsUpdate=true
  }
  const extended=!!extensions&&active
  cut.set(extended)
  // Once both arms have arrived the old flat symbol is redundant. Restore
  // its original visibility on 2D, solo, source failure and layer changes.
  for(const id of ['Highway_Alu','Highway_Cover']){
    const mesh=objects.get(id)
    if(mesh)mesh.visible=!solo&&!extended&&enabledKind('Highway').checked&&enabledKind('Detail').checked
  }
  if(!active){isolateBridge=false;roofShown=true}
  $('#bridgeOnly').disabled=!extended
  $('#bridgePlay').disabled=!extended
  $('#bridgeRoof').disabled=!active||!bridge
  $('#bridgeOnly').setAttribute('aria-pressed',String(isolateBridge))
  $('#bridgeOnly').textContent=isolateBridge?'주변 표시':'도로만 보기'
  $('#bridgeRoof').setAttribute('aria-pressed',String(!roofShown))
  $('#bridgeRoof').textContent=roofShown?'지붕 열기':'지붕 닫기'
  $('#bridgeRetry').hidden=!active||!(bridgeError||extensionError)
  bridgeStatus.textContent=!enabled?'레이어에서 입체 표시를 켜세요'
    :plan&&!walking?'2D에서는 평면으로 표시합니다'
    :bridgeError?'입체 모형을 불러오지 못했습니다'
    :extensionError?'연장부를 받지 못해 기존 교량만 표시합니다'
    :extended?'높이·사면·끝단 차로 추정 · 차량은 예시입니다':'입체 모형을 불러오는 중…'
  if(active&&!bridge&&!bridgePending&&!bridgeError)void requestBridge()
  if(active&&bridge&&!extensions&&!extensionPending&&!extensionError)void requestExtension()
}
async function requestExtension(){
  if(!bridge||extensionPending||extensions)return
  extensionPending=true
  extensionError=false
  try{
    const value=await loadExtensions(bridgeLifetime.signal)
    if(bridgeLifetime.signal.aborted)return
    cut.install(value.texture)
    bridge.group.add(value.group)
    bridge.group.userData.extended=true
    extensions=value
    renderer.shadowMap.needsUpdate=true
  }catch(error){
    if(!bridgeLifetime.signal.aborted){
      extensionError=true
      console.warn('갈현고가교 연장부 표시 보류',error)
    }
  }finally{
    extensionPending=false
    if(!bridgeLifetime.signal.aborted){syncBridge();draw()}
  }
}
async function requestBridge(){
  if(bridgeLifetime.signal.aborted||bridge||bridgePending)return
  bridgePending=true
  bridgeError=false
  syncBridge()
  let model
  try{
    model=await loadBridge({invalidate:draw,signal:bridgeLifetime.signal})
    if(bridgeLifetime.signal.aborted){model.dispose();return}
    mask=bridgeGround(objects)
    model.group.visible=false
    scene.add(model.group)
    bridge=model
  }catch(error){
    model?.dispose()
    if(bridgeLifetime.signal.aborted)return
    bridgeError=true
    console.warn('갈현고가교를 평면으로 표시합니다.',error)
  }finally{
    bridgePending=false
    if(!bridgeLifetime.signal.aborted){syncBridge();draw()}
  }
}
const bridgeViews={
  all:[-209,14,159,1490,-1130,1620,1620],
  A1:[-606,18,-74,534,-1350,1360,1590],
  middle:[-187,8,216,715,-1100,1780,1640],
  A2:[206,15,475,459,-1040,1450,1690],
  lanes:[-186,10,223,155,-880,2020,1310]
}
let currentSpan='all'
function bridgeAddress(){
  const url=climate.setQuery(new URL('?bridge=galhyeon',location.href))
  if(currentSpan!=='all')url.searchParams.set('section',currentSpan)
  if(!roofShown||currentSpan==='lanes')url.searchParams.set('roof',roofShown?'on':'off')
  if(isolateBridge)url.searchParams.set('only','1')
  history.replaceState(null,'',url)
}
function bridgeView(id){
  currentSpan=id
  const [x,y,z,width,dx,dy,dz]=bridgeViews[id]
  controls.target.set(x,y,z)
  view(false)
  camera.position.copy(controls.target).add(new T.Vector3(dx,dy,dz))
  const h=Math.max(124,innerHeight-230)
  camera.zoom=Math.min((camera.right-camera.left)/width,(camera.top-camera.bottom)*h/innerHeight/(width*.40))
  camera.updateProjectionMatrix()
  controls.update()
  for(const button of bridgeCard.querySelectorAll('[data-span]'))button.setAttribute('aria-pressed',String(button.dataset.span===id))
  updateLayers()
  bridgeAddress()
}
function showBridge(){
  tracker?.stop()
  citizens?.stop()
  turns?.stop()
  clearDistrict()
  if(!objects.size||walking||walkLoading)return
  stopMapKeys()
  select(null)
  showKeys(false)
  $('#menu').hidden=true
  $('#toggle').setAttribute('aria-expanded','false')
  results.hidden=true
  input.value=''
  input.blur()
  enabledKind('Highway').checked=true
  enabledKind('Viaduct').checked=true
  enabledKind('Detail').checked=true
  bridgeCard.hidden=false
  bridgeFocus.setAttribute('aria-expanded','true')
  const params=new URLSearchParams(location.search)
  const id=params.get('section')
  plan=false
  roofShown=params.has('roof')?params.get('roof')!=='off':id!=='lanes'
  isolateBridge=params.get('only')==='1'
  bridgeView(Object.hasOwn(bridgeViews,id)?id:'all')
}
for(const button of bridgeCard.querySelectorAll('[data-span]'))button.onclick=()=>{
  if(button.dataset.span==='lanes')roofShown=false
  bridgeView(button.dataset.span)
}
$('#bridgeOnly').onclick=()=>{
  isolateBridge=!isolateBridge
  syncBridge()
  renderer.shadowMap.needsUpdate=true
  draw()
  bridgeAddress()
}
$('#bridgeRoof').onclick=()=>{
  roofShown=!roofShown
  renderer.shadowMap.needsUpdate=true
  syncBridge()
  draw()
  bridgeAddress()
}
// Targets in the common local ENU frame. Zoom around the inspected areas,
// keeping the complete model in the scene even at the closest view.
const districtViews={
  forest:[-553,-504,29,425,-990,1320,1660],
  roofs:[-545,559,30,420,-640,2000,1210],
  garden:[290,10,5,150,-370,1710,1400],
  street:[272,-76,4,148,-490,1460,1550],
  crossing:[-173.8,-86.4,-.25,67,375,2170,1170],
  platform:[556.976,-179.082,4.867,60,-180,2100,1300],
  seat:[750.41,254.59,6.4,17,2100,1260,340],
  sign:[-236.898,-426.813,-9,17,-2130,1190,-410]
}
function frameStops(stop,locations){
  const region=new T.Box3()
  for(const s of stop?[stop]:locations)region.expandByPoint(new T.Vector3(s.x,s.z,-s.y))
  const centre=region.getCenter(new T.Vector3())
  const size=region.getSize(new T.Vector3())
  const wide=innerWidth>990||innerHeight<571
  const available=wide?Math.max(145,innerWidth-460):innerWidth*.86
  const height=innerHeight*(wide?.73:.39)
  const unit=Math.max((stop?175:size.x+176)/available,(stop?100:size.z+146)/height)
  // Reserve the left panel on desktop and bottom sheet on portrait screens.
  centre.x-=wide?unit*Math.min(148,innerWidth*.18):0
  centre.z+=wide?0:unit*innerHeight*.142
  controls.target.copy(centre)
  view(false)
  camera.position.copy(centre).add(new T.Vector3(0,2320,780))
  camera.zoom=T.MathUtils.clamp((camera.right-camera.left)/(innerWidth*unit),controls.minZoom,controls.maxZoom)
  camera.updateProjectionMatrix()
  controls.update()
  draw()
}
function clearDistrict(){
  if(!aerial)return
  buses.hide()
  for(const el of districtTools.querySelectorAll('[data-district]'))el.setAttribute('aria-pressed','false')
  if(location.search.includes('overview=')){
    const url=new URL(location.href)
    url.searchParams.delete('overview')
    history.replaceState(null,'',url)
  }
}
function showDistrict(name,params){
  tracker?.stop()
  citizens?.stop()
  turns?.stop()
  if(!aerial||walking||walkLoading)return
  stopMapKeys()
  closeBridge()
  select(null)
  clearDistrict()
  showKeys(false)
  $('#menu').hidden=true
  $('#toggle').setAttribute('aria-expanded','false')
  results.hidden=true
  input.blur()
  if(name==='bus'){
    districtTools.querySelector('[data-district=bus]').setAttribute('aria-pressed','true')
    buses.open(params)
    return
  }
  const [east,north,z,width,x,y,back]=districtViews[name]
  const kind={forest:'Forest',roofs:'Building',garden:'GardenGround',seat:'Building'}[name]??'Road'
  if(['crossing','platform','seat','sign'].includes(name)){
    enabledKind('People').checked=true
    enabledKind('Vehicles').checked=true
    if(name==='crossing')enabledKind('Signals').checked=true
    climate.close()
  }
  enabledKind('Detail').checked=enabledKind(kind).checked=true
  controls.target.set(east,z,-north)
  view(false)
  camera.position.copy(controls.target).add(new T.Vector3(x,y,back))
  camera.zoom=Math.min((camera.right-camera.left)/width,(camera.top-camera.bottom)/(.66*width))
  camera.updateProjectionMatrix()
  controls.update()
  updateLayers()
  districtTools.querySelector('[data-district="'+name+'"]')?.setAttribute('aria-pressed','true')
  history.replaceState(null,'',climate.setQuery(new URL('?overview='+name,location.href)))
}
for(const el of districtTools.querySelectorAll('[data-district]'))el.onclick=()=>showDistrict(el.dataset.district)
for(const el of document.querySelectorAll('[data-activity]'))el.onclick=()=>showDistrict(el.dataset.activity)
function setMotionLabel(){
  if(!aerial)return
  movement.disabled=!enabledLayers.has('Detail')||
    !((enabledLayers.has('Road')||bridge?.group.visible&&extensions)&&enabledLayers.has('Vehicles')||enabledLayers.has('People')&&
      ['Road','Water','GardenGround','Garden'].some(k=>enabledLayers.has(k)))
  $('#bridgePlay').textContent=!enabledLayers.has('Vehicles')?'차량 켜기':aerial.motion.playing?'차량 정지':'차량 재생'
  const on=aerial.motion.playing&&!movement.disabled
  movement.dataset.playing=String(on)
  movement.title=movement.disabled?'지도 레이어에서 이동 예시를 켜세요':on?'교통 예시 일시정지':'교통 예시 재생'
  movement.setAttribute('aria-label',movement.title)
}
movement.onclick=()=>{
  aerial.motion.play(!aerial.motion.playing)
  setMotionLabel()
}
$('#bridgePlay').onclick=()=>{
  const vehicles=enabledKind('Vehicles')
  if(!vehicles.checked){
    vehicles.checked=true
    aerial.motion.play(true)
    updateLayers()
  }else{
    aerial.motion.play(!aerial.motion.playing)
    setMotionLabel()
  }
}
bridgeFocus.onclick=showBridge
$('#bridgeRetry').onclick=()=>bridge?requestExtension():requestBridge()
$('#bridgeWalk').onclick=()=>enterWalk('bridge')
$('#closeBridge').onclick=closeBridge
window.addEventListener('pagehide',event=>{
  if(event.persisted)return
  bridgeLifetime.abort()
  mask?.dispose()
  cut.dispose()
})
let angle='front'
let soloPivot=null
for(const button of document.querySelectorAll('#elevations button')){
  button.onclick=()=>{
    angle=button.dataset.angle
    const url=new URL(location.href)
    if(angle==='front')url.searchParams.delete('view')
    else url.searchParams.set('view',angle)
    history.replaceState(null,'',url)
    focusBuilding(selected,true)
    draw()
  }
}
function focusBuilding(obj,alone){
  const bounds=new T.Box3().setFromObject(obj)
  const size=bounds.getSize(new T.Vector3())
  const court=alone&&angle==='court'&&buildings[obj.name].architectureReview?.courts
  const corners=court?courtPoints(court,obj.position):null
  const center=(corners?new T.Box3().setFromPoints(corners):bounds).getCenter(new T.Vector3())
  controls.target.copy(center)
  soloPivot=alone?center:null
  if(alone){
    const observed=reviews[obj.name]
    const az=(observed?.bearing||0)*Math.PI/180
    const direction=observed?.apply?[-Math.sin(az+.26),-Math.cos(az+.26),.39]:obj.name==='B_12873'?[.68,-1,.42]:[-.54,-1,.5]
    const record=buildings[obj.name].architectureReview
    if(record?.districtStudy==='2026-12-frontage'){
      const sight=frontageViews[obj.name]
      if(sight)direction.splice(0,3,...sight)
    }
    if(obj.name==='B_12811'||obj.name==='B_12832')direction.splice(0,3,-.25,-1,.27)
    if(obj.name==='B_13591')direction.splice(0,3,.84,-.46,.34)
    if(obj.name==='B_14091')direction.splice(0,3,-.89,.42,.38)
    if(obj.name==='B_14092')direction.splice(0,3,-.91,.32,.39)
    if(obj.name==='B_11956'||obj.name==='B_11959'||obj.name==='B_11960')direction.splice(0,3,.22,1,.25)
    if(obj.name==='B_11954'||obj.name==='B_11957'||obj.name==='B_11958'||obj.name==='B_11955')direction.splice(0,3,-.71,-.9,.29)
    if(obj.name==='B_13031')direction.splice(0,3,-.68,-.71,.51)
    if(/^B_1169[1-6]$/.test(obj.name))direction.splice(0,3,-.33,-.93,.24)
    if(obj.name==='B_1952')direction.splice(0,3,.16,-1,.28)
    if(obj.name==='B_494')direction.splice(0,3,.32,1,.29)
    if(obj.name==='B_13831')direction.splice(0,3,.81,-.70,.27)
    if(obj.name==='B_3550')direction.splice(0,3,-.17,1,.32)
    if(obj.name==='B_3171')direction.splice(0,3,-.72,-1,.32)
    if(obj.name==='B_11711')direction.splice(0,3,.09,-1,.27)
    if(obj.name==='B_12412')direction.splice(0,3,-.84,-.72,.64)
    if(obj.name==='B_12292')direction.splice(0,3,-.75,-1,.34)
    if(corners){
      direction.splice(0,3,.02,-.065,1)
    } else if(angle==='recorded'){
      const view=buildings[obj.name].sideEvidence
      const pan=Number(new URL(view.url).searchParams.get('pan'))*Math.PI/180
      direction.splice(0,3,-Math.sin(pan),-Math.cos(pan),.15)
    } else if(angle==='back'&&obj.name==='B_1952'){
      direction.splice(0,3,-.44,1,.21)
    } else if(angle==='back'&&record?.districtStudy==='2026-12-frontage'&&returnViews[obj.name]){
      direction.splice(0,3,...returnViews[obj.name])
    } else if(angle==='back'){
      direction[0]*=-1
      direction[1]*=-1
    } else if(angle==='roof'){
      direction.splice(0,3,.05,-.17,1)
    }
    for(const button of document.querySelectorAll('#elevations button')){
      button.setAttribute('aria-pressed',button.dataset.angle===angle)
    }
    const [x,y,z]=direction
    camera.position.copy(center).add(new T.Vector3(x,z,-y).normalize().multiplyScalar(2350))
    plan=false
    controls.enableRotate=true
    $('#plan').textContent='2D'
    $('#plan').title='평면 보기'
    resize()
  } else {
    camera.position.copy(center).add(plan?new T.Vector3(0,2400,.01):new T.Vector3(-485,1520,1900))
  }
  const width=Math.hypot(size.x,size.z)
  if(alone){
    // Fit the actual projected silhouette, excluding the area occupied by the sheet.
    camera.lookAt(center)
    const inv=camera.quaternion.clone().invert()
    const vertex=new T.Vector3(), projected=new T.Box3()
    if(corners){
      for(const corner of corners)projected.expandByPoint(corner.sub(center).applyQuaternion(inv))
      projected.expandByScalar(4)
    }else{
      const positions=obj.geometry.getAttribute('position')
      for(let i=0;i<positions.count;i++){
        vertex.fromBufferAttribute(positions,i).applyMatrix4(obj.matrixWorld)
        projected.expandByPoint(vertex.sub(center).applyQuaternion(inv))
      }
    }
    const box=projected.getSize(new T.Vector3())
    const vertical=innerWidth<580 || innerHeight>innerWidth
    const left=vertical?18:$('#info').offsetWidth+42
    const right=vertical?18:82
    const top=vertical?122:innerWidth<=850?135:95
    const bottom=vertical?Math.min(innerHeight*.55,$('#info').offsetHeight+82):86
    const spaceX=Math.max(110,innerWidth-left-right)
    const spaceY=Math.max(130,innerHeight-top-bottom)
    const scale=Math.min(spaceX/(box.x+3),spaceY/(box.y+3))*.88
    camera.zoom=Math.min(controls.maxZoom,(camera.right-camera.left)*scale/innerWidth)
    const px=(camera.right-camera.left)/innerWidth/camera.zoom
    const shift=projected.getCenter(new T.Vector3())
    shift.set(shift.x-(left-right)*px/2,shift.y+(top-bottom)*px/2,0).applyQuaternion(camera.quaternion)
    controls.target.add(shift)
    camera.position.add(shift)
  }else{
    const limit=Math.min((camera.right-camera.left)/width,(camera.top-camera.bottom)/(size.y+width*.48))
    camera.zoom=Math.min(limit*.67,innerWidth<720?5:6)
  }
  zoom(1)
}
function isolate(on){
  solo=on
  $('#switch').hidden=!on
  if(selected){
    const path=location.pathname+(on?'?building='+selected.name+(angle==='front'?'':'&view='+angle):'')
    if(location.pathname+location.search!==path)history.replaceState(null,'',climate.setQuery(new URL(path,location.href)))
  }
  soloButton.textContent=on?'주변과 함께 보기':'이 건물만 자세히'
  soloButton.setAttribute('aria-pressed',String(on))
  if(on) enabledKind('Detail').checked=true
  updateLayers()
  if(selected)focusBuilding(selected,on)
}
function select(obj,focus=false){
  tracker?.stop()
  citizens?.stop()
  turns?.stop()
  if(obj){closeBridge();clearDistrict()}
  selected=obj
  $('#info').hidden=!obj
  outline.visible=!!obj&&!solo
  if(!obj){
    selectDownload(null)
    if(solo){
      solo=false
      history.replaceState(null,'',climate.setQuery(new URL(location.pathname,location.href)))
      resetDistrict()
      updateLayers()
    }
    draw()
    return
  }
  enabledKind(obj.userData.kind).checked=true
  const b=buildings[obj.name]
  outline.geometry.dispose()
  outline.geometry=new T.EdgesGeometry(obj.geometry,20)
  outline.position.copy(obj.position)
  $('#switch').hidden=!solo
  const record=b.architectureReview
  $('#info h2').textContent=record?.unitConflict?b.name:buildingLabel(b,obj.name)
  $('#info p').textContent=b.address===b.name&&!record?.displayName?'':b.address
  const conflict=$('#numberEvidence')
  conflict.hidden=!record?.unitConflict
  conflict.textContent=unitEvidence(b)
  soloButton.hidden=!b.height
  const review=reviews[obj.name]
  const scope=reviewScope(b,review)
  $('#scope').textContent=b.height?['대장 '+b.height+' m',scope].join(' · '):'대장 높이 미확인 · 외곽선만 표시'
  $('#proof').open=false
  $('#roads').hidden=!review
  if(review){
    $('#roadnav').href=review.naver
    $('#roadkak').href=review.kakao
    $('#roadnav').textContent='네이버 거리뷰 '+(review.nd||'위치')
    $('#roadkak').textContent='카카오 로드뷰 '+(review.kd||'위치')
  }
  const note=review?.timeConflict?review.timeConflict.note:record?[scope,record.view,record.date].filter(Boolean).join(' · ')+'.':b.documentReview?'공개 도면·사진 반영 · 거리 영상은 수목에 가려 판독 보류.':review?review.status+' · '+review.noteText+(review.apply?' (도로면 참고, 세부 치수 미확인)':' (기존 예시 유지)'):b.reference?'공개 자료 참고 · '+b.reference.note+' (세부 치수 미확인)':'개별 외관 자료 미확인 · 창호와 마감은 유형별 예시입니다.'
  angle='front'
  $('#court').hidden=!b.architectureReview?.courts?.length
  $('#recorded').hidden=!b.sideEvidence
  $('#recorded').textContent=b.sideEvidence?.scope==='complex'?'참고면':'관찰면'
  $('#roofBasis').textContent=''
  $('#roofBasis').hidden=!(b.roofEvidence||b.documentReview||b.roofReview||b.architectureReview)
  if(b.roofReview)$('#roofBasis').textContent='옥상 · '+b.roofReview.note+' '+b.roofReview.limits
  if(b.documentReview){
    $('#roofBasis').textContent='본채 지붕 '+b.documentReview.estimatesM.mainRoof+' m 추정 · 대장 높이 '+b.height+' m. '+b.documentReview.limits
  }
  if(b.roofEvidence){
    const {status,note}=b.roofEvidence
    $('#roofBasis').textContent=(status==='observed'?'옥상 · '+note+' 세부 치수는 추정입니다.':(record?.roofPhoto?'위성사진 판독 보류 · ':'옥상 판독 보류 · ')+note)
  }
  if(record?.roofPhoto)$('#roofBasis').append(' '+record.roofPhoto)
  if(record)$('#roofBasis').append(' '+record.limits)
  if(record?.groundFit?.basis)$('#roofBasis').append(' '+record.groundFit.basis+' '+(record.groundFit.limits||''))
  $('#info').scrollTop=0
  $('#otherViews').replaceChildren()
  const links=[...(b.observed?.otherViews||[])]
  if(review?.alternative?.kakao&&review.alternative.kakao!==review.kakao){
    links.push(['다른 시선의 로드뷰',review.alternative.kd||review.kd,review.alternative.kakao])
  }
  if(review?.recheck?.reason){
    for(const [key,date] of [['naver','nd'],['kakao','kd']]){
      if(review.recheck[key])links.push([key==='naver'?'추가 거리뷰':'추가 로드뷰',review.recheck[date],review.recheck[key]])
    }
  }
  for(const [label,date,url] of links){
    const a=document.createElement('a')
    a.textContent=label+' · '+date
    a.target='_blank'
    a.rel='noopener noreferrer'
    a.href=url
    $('#otherViews').append(a)
  }
  const permitView=b.approvalDate&&record&&review?review.status+' · '+review.noteText:''
  $('#basis').textContent=b.height?[note,permitView,review?.recheck?.reason&&'추가 대조 · '+review.recheck.reason,b.observed?.note].filter(Boolean).join(' '):'높이 자료 미확인 · 외곽선만 표시'
  const downloadName=obj.name+' '+[b.name,b.unit].filter(Boolean).join(' ').replace(/[\\/:*?"<>|]/g,'_')
  selectDownload(hasBuildingDownload(obj.name)?obj.name:null, downloadName)
  $('#naver').href=b.maps.naver
  $('#kakao').href=b.maps.kakao
  $('#ref').hidden=!record&&!b.reference
  if(record||b.reference)$('#ref').href=record?.url||b.reference.url
  const dl=$('#info dl')
  dl.replaceChildren()
  for(const [title,value] of [
    ...(record?.unitConflict?[['지도·대장',b.unit],['LH 배치도',record.planUnit+(record.planFloors?' · '+record.planFloors+'층':'')],
      ['현장 표기',record.fieldUnit||'판독 보류']]:[]),
    ...(record?.displayName&&b.name!==b.address&&b.name!=='.'?[['지도 명칭',b.name]]:[]),
    ['추정 지반 표고',b.groundM.toFixed(1)+' m'],
    ['대장 높이',b.height?b.height+' m':'미확인'],
    [b.mapFloors!=null?'대장 지상 층수':'지상 층수',b.units.length?b.units.map(u=>u.unit+' '+u.floors+'층').join(' · '):b.floors?b.floors+'층':'미확인'],
    ...permitDetails(b),
    ['외곽선 면적',b.area.toLocaleString('ko-KR',{maximumFractionDigits:1})+' m²'],
    ...(b.titles.length ? [['용도',[...new Set(b.titles.map(t=>t.use))].join(' · ')],
       ['대장 지붕',[...new Set(b.titles.map(t=>t.roofDetail||t.roof))].join(' · ')]]:[]),
    ['지도 ID',obj.name.slice(2)]
  ]){
    const dt=document.createElement('dt'),dd=document.createElement('dd')
    dt.textContent=title
    dd.textContent=value
    dl.append(dt,dd)
  }
  if(solo&&!b.height)solo=false
  const params=new URLSearchParams(location.search)
  if(params.get('building')===obj.name){
    const requested=params.get('view')
    if(['front','back','roof'].includes(requested)||(requested==='recorded'&&b.sideEvidence)
       ||(requested==='court'&&b.architectureReview?.courts?.length))angle=requested
  }
  if(focus||solo)isolate(solo)
  else {
    soloButton.textContent='이 건물만 자세히'
    updateLayers()
  }
}
function updateLayers(){
  const enabled = enabledLayers = new Set(checks.filter(el=>el.checked).flatMap(el=>el.value.split(' ')))
  if(!enabled.has('People')||!enabled.has('Detail')||citizens?.example&&(!enabled.has('Vehicles')||!enabled.has('Road')))citizens?.stop()
  if(!enabled.has('Detail')||!enabled.has('Road')||!enabled.has('Vehicles')||!enabled.has('Signals'))turns?.stop()
  if(selected&&!enabled.has(selected.userData.kind)){
    select(null)
    return updateLayers()
  }
  outline.visible=!!selected&&!solo
  for(const obj of objects.values()){
    const {layer,kind,ranges} = obj.userData
    if(ranges){
      const range=solo?ranges[selected.name]:[0,Infinity]
      obj.visible=!!range && enabled.has('Detail') && enabled.has('Building') &&
        (!['Entry','Equipment'].includes(layer)||enabled.has('Fixtures'))
      if(range) obj.geometry.setDrawRange(...range)
      continue
    }
    if(solo){
      obj.visible=obj===selected
    }else{
      const parent=layer==='Canopy'?'Forest':kind
      obj.visible=kind==='Ground'||kind==='River'||((!layer || enabled.has('Detail')) && enabled.has(parent))
    }
  }
  $('#elevations').hidden=!solo
  floor.visible=solo
  syncBridge()
  if(solo){
    floor.geometry=inspectionFloor(selected.name)
    floor.position.copy(selected.position)
    floor.position.y-=.12
  }
  updateSun()
  setMotionLabel()
  draw()
}
function updateSun(){
  const district=!walking&&!solo&&!plan
  if(!district){climate.show(false);aerial?.release()}
  // Tighten the directional shadow camera to resolve fins in a single-building view.
  const target=solo?selected.position:new T.Vector3()
  sun.target.position.copy(target)
  sun.position.copy(target).add(district?new T.Vector3(-1190,1310,300):new T.Vector3(-970,1420,760))
  const extent=solo?145:1260
  Object.assign(sun.shadow.camera,{left:-extent,right:extent,bottom:-extent,top:extent})
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.normalBias=solo?.045:.5
  sun.shadow.bias=solo?-.00004:-.00023
  renderer.shadowMap.needsUpdate=true
}
scene.add(sun.target)
const nearby=entries.filter(([,b])=>b.height).sort(([,a],[,b])=>a.address.localeCompare(b.address,'ko',{numeric:true})||a.unit.localeCompare(b.unit,'ko',{numeric:true}))
function stepBuilding(delta){
  const i=nearby.findIndex(([key])=>key===selected?.name)
  const [key]=nearby[(i+delta+nearby.length)%nearby.length]
  select(objects.get(key),true)
}
$('#previous').onclick=()=>stepBuilding(-1)
$('#next').onclick=()=>stepBuilding(1)
soloButton.onclick=()=>isolate(!solo)
for(const el of checks) el.onchange=updateLayers
const keyCaps=new Map([...document.querySelectorAll('#mapKeyLayout kbd')].map(cap=>['Key'+cap.textContent,cap]))
function showKeys(show){
  if(show)streetGuide.hide()
  $('#keysPanel').hidden=!show
  $('#keysToggle').setAttribute('aria-expanded',String(show))
  if(!show)$('#moreKeys').open=false
  if(show){
    results.hidden=true
    climate.close()
    $('#menu').hidden=true
    $('#toggle').setAttribute('aria-expanded','false')
  }
}
$('#keysToggle').onclick=()=>showKeys($('#keysPanel').hidden)
$('#keysClose').onclick=()=>{showKeys(false);$('#keysToggle').focus({preventScroll:true})}
$('#toggle').onclick=()=>{
  streetGuide.hide()
  climate.close()
  showKeys(false)
  $('#menu').hidden=!$('#menu').hidden
  $('#toggle').setAttribute('aria-expanded',String(!$('#menu').hidden))
}
const input=$('#find'),results=$('#results')
const compact=s=>s.toLowerCase().replaceAll(/\s+/g,'')
function search(){
  const q=compact(input.value)
  results.hidden=!q
  results.replaceChildren()
  if(!q)return
  if(compact('갈현고가교 제2경인고속도로 방음터널 고가도로 다리 J104').includes(q)){
    const button=document.createElement('button')
    button.textContent='갈현고가교'
    button.append(Object.assign(document.createElement('small'),{textContent:'제2경인고속도로 · 교량과 접속부 보기'}))
    button.onclick=showBridge
    results.append(button)
  }
  for(const [id,place] of Object.entries(places)){
    if(!compact([place.name,id,'걷기',id.startsWith('J')?'신호등 교차로':'하천 산책로'].join(' ')).includes(q))continue
    const button=document.createElement('button')
    button.textContent=place.name
    button.append(Object.assign(document.createElement('small'),{textContent:'여기서 걷기'}))
    button.onclick=()=>{input.value='';input.blur();results.hidden=true;enterWalk(id)}
    results.append(button)
  }
  const hits=entries.filter(([key,b])=>matchBuilding(b,key,input.value))
  // Prefer a legible field number when Enter opens the first matching result.
  const fieldMatch=([,b])=>{
    const unit=b.architectureReview?.fieldUnit
    return unit&&q.includes(unit.replace(/동$/,''))?1:0
  }
  for(const [key,b] of hits.sort((a,b)=>fieldMatch(b)-fieldMatch(a))){
    const button=document.createElement('button')
    button.textContent=buildingLabel(b,key)
    const small=document.createElement('small')
    small.textContent=[b.address,b.architectureReview?.scope==='complex'?'단지 내 유사 동 참고':'',
      b.architectureReview?.unitConflict&&!b.architectureReview.fieldUnit?'현장 번호 미확인':'',
      b.architectureReview?.unitConflict?'':b.observed?.sign].filter(Boolean).join(' · ')
    button.append(small)
    button.onclick=()=>{
      results.hidden=true
      input.value=''
      input.blur()
      select(objects.get(key),true)
    }
    results.append(button)
  }
  if(!results.childElementCount) results.append(Object.assign(document.createElement('p'),{textContent:'일치하는 건물이 없습니다.'}))
}
input.onfocus=()=>{showKeys(false);search()}
input.oninput=search
input.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing) results.querySelector('button')?.click()}
const stopMapKeys=installMapKeys({
  camera,controls,enabled:()=>!inIntro()&&!walking&&!walkLoading&&!input.disabled,
  keyState:(code,pressed)=>{
    if(pressed&&!['Equal','NumpadAdd','KeyZ'].includes(code))streetGuide.hide()
    keyCaps.get(code)?.classList.toggle('held',pressed)
    if(pressed&&/^(Key[WASD]|Arrow)/.test(code)){tracker?.stop();citizens?.stop();turns?.stop()}
  },
  zoomed:()=>streetZoom(),
  helpAvailable:()=>!inIntro()&&!walking&&!walkLoading,
  anchor:()=>solo?soloPivot:null,isPlan:()=>plan,
  topDown:()=>view(!plan),restore:home,help:()=>showKeys($('#keysPanel').hidden),
  escape(){
    if(climate.opened)return climate.close()
    if(!$('#keysPanel').hidden)return showKeys(false)
    if(!$('#menu').hidden)return $('#toggle').click()
    if(document.activeElement===input){results.hidden=true;input.blur();return}
    if(turns?.active)return turns.stop()
    if(citizens?.active)return citizens.stop()
    if(tracker?.active)return tracker.stop()
    if(!bridgeCard.hidden)return closeBridge()
    if(buses.visible)return home()
    results.hidden=true
    select(null)
  },redraw:draw
})
$('#plus').onclick=()=>{if(!wheelZoom.zoom(1.35)&&!walkLoading){zoom(1.35);streetZoom()}}
$('#minus').onclick=()=>{
  streetGuide.hide()
  if(walkLoading)return cancelEntry()
  if(!wheelZoom.zoom(1/1.35))zoom(1/1.35)
}
$('#plan').onclick=()=>view(!plan)
$('#home').onclick=home
$('#close').onclick=()=>select(null)
let start
let tipTimer
const tip=$('#streetNotice')
function notify(message,ms=3300){
  streetGuide.hide()
  clearTimeout(tipTimer)
  tip.textContent=message
  tip.hidden=!message
  if(ms&&message)tipTimer=setTimeout(()=>notify(''),ms)
}
function canEnterStreet(){
  return canFollow()&&!tracker?.active&&!citizens?.active&&!turns?.active
}
function canFollow(){
  return !!aerial&&!inIntro()&&!walking&&!walkLoading&&!isolateBridge&&!solo&&!plan
}
function prepare(){
  stopMapKeys()
  select(null)
  clearDistrict()
  closeBridge()
  showKeys(false)
  climate.close()
  input.blur()
  results.hidden=true
  if(!$('#menu').hidden)$('#toggle').click()
}
$('#busFollow').onclick=()=>tracker?.nearest()
canvas.addEventListener('pointerdown',e=>{
  if(walkLoading)return
  if(walking){
    start=e.isPrimary?[e.clientX,e.clientY]:null
    return
  }
  const bus=canFollow()?tracker.pick(e):null
  start=[e.clientX,e.clientY,bus,!bus&&canFollow()?citizens.pick(e)?.id:null]
  stopMapKeys()
  showKeys(false)
  input.blur()
  results.hidden=true
  if(!$('#menu').hidden)$('#toggle').click()
})
canvas.addEventListener('click',e=>{
  if(walkLoading||isolateBridge||!start||Math.hypot(e.clientX-start[0],e.clientY-start[1])>5)return
  if(walking){
    const actor=citizens?.pick(e,true,(view,person)=>{
      const at=new T.Vector3(person.x,person.y+1.25,person.z)
      const direction=at.sub(view.position),range=direction.length()
      const test=new T.Raycaster(view.position,direction.normalize(),.04,Math.max(.04,range-.32))
      return !!test.intersectObjects([...objects.values()].filter(o=>o.visible&&o.userData.kind==='Building'),false).length
    })
    if(actor){
      returnToCitizen=actor.id
      walker.stop()
    }
    return
  }
  if(canFollow()){
    if(turns.active||citizens.active&&citizens.example)return
    const id=start[2]??tracker.pick(e)
    if(id!=null)return tracker.start(id)
    const person=start[3]??citizens.pick(e)?.id
    if(person)return citizens.start(person)
    if(tracker.active||citizens.active)return
  }
  picker.setFromCamera(new T.Vector2(2*e.clientX/innerWidth-1,1-2*e.clientY/innerHeight),camera)
  const hit=picker.intersectObjects([...objects.values()].filter(o=>o.visible&&buildings[o.name]),false)[0]
  if(!solo)select(hit?.object)
})
// Take the point on the ground beneath the cursor. A roof or an upper
// viaduct deck never becomes a new walkable surface.
function streetPoint(x=innerWidth/2,y=innerHeight/2){
  camera.updateMatrixWorld()
  picker.setFromCamera(new T.Vector2(2*x/innerWidth-1,1-2*y/innerHeight),camera)
  const ground=objects.get('Ground')
  const point=(ground&&picker.intersectObject(ground,false)[0]?.point)??
    picker.ray.intersectPlane(new T.Plane(new T.Vector3(0,1,0),-controls.target.y),new T.Vector3())
  if(!point)return null
  const dir=camera.getWorldDirection(new T.Vector3())
  return [point.x,-point.z,Math.atan2(dir.x,-dir.z)]
}
const street=streetLoader(async()=>{
  if(enabledLayers?.has('People'))aerial.motion.prepareCitizens()
  const {streetSession}=await import('./walk')
  return streetSession({scene,renderer,sun,objects,buildings,leave:leaveWalk,
    getBridge:()=>bridge,getGround:()=>mask?.originals??objects,
    climate,aerial,mapCamera:camera,returnCamera})
})
function warmStreet(zoom){
  if(!walker&&canEnterStreet()&&(!navigator.connection?.saveData||
      streetScale(camera.right-camera.left,zoom,innerWidth).preload))street.preload()
}
const wheelZoom=smoothZoom({camera,controls,canvas,draw,onZoom:streetZoom,
  preview:()=>!pending&&aerial.motion.previewZoom(),
  available:()=>controls.enabled&&canEnterStreet()&&!selected&&!buses.visible&&bridgeCard.hidden,
  prepare:(closer,goal)=>closer?warmStreet(goal):streetGuide.hide()})
let zoomCooldown=0
function streetZoom(x,y){
  if(!canEnterStreet()||performance.now()<zoomCooldown)return
  if(!$('#keysPanel').hidden)showKeys(false)
  const scale=streetScale(camera.right-camera.left,camera.zoom,innerWidth)
  warmStreet(camera.zoom)
  if(!scale.enter){
    if(tip.hidden)streetGuide.show(scale)
    return
  }
  enterWalk(null,streetPoint(x,y))
}
// OrbitControls handles the event first, including its zoom-to-cursor shift.
canvas.addEventListener('wheel',e=>{
  if(walkLoading&&e.deltaY>0)return cancelEntry()
  if(e.deltaY<0)streetZoom(e.clientX,e.clientY)
  else if(e.deltaY>0)streetGuide.hide()
})
const fingers=new Map()
function pinch(){
  const [[x,y],[u,v]]=fingers.values()
  return [Math.hypot(x-u,y-v),(x+u)/2,(y+v)/2]
}
canvas.addEventListener('pointerdown',e=>{
  if(e.pointerType==='touch'&&!walking)fingers.set(e.pointerId,[e.clientX,e.clientY])
})
// OrbitControls updates the zoom on document.pointermove. Read the final
// camera at window so even the last move of a pinch can enter street view.
window.addEventListener('pointermove',e=>{
  if(!fingers.has(e.pointerId))return
  const before=fingers.size===2?pinch()[0]:Infinity
  fingers.set(e.pointerId,[e.clientX,e.clientY])
  if(fingers.size===2){
    const [after,x,y]=pinch()
    if(after>before)streetZoom(x,y)
    else if(after<before)streetGuide.hide()
  }
})
for(const type of ['pointerup','pointercancel','lostpointercapture']){
  canvas.addEventListener(type,e=>fingers.delete(e.pointerId))
}
// Keep the full aerial renderer until the field of view fits a neighbourhood.
// Interpolate at the map scale first so close geometry never clips a wide map.
async function approach(destination){
  const width=(camera.right-camera.left)/camera.zoom
  const goal=Math.min(width,innerWidth<600?57:102)
  const from=controls.target.clone(),offset=camera.position.clone().sub(from)
  const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
  const travel=from.distanceTo(destination)
  if(width<=goal&&travel<width*.38&&!reduced)return
  const duration=width>280||travel>100?680:420
  let then,elapsed=0
  while(!cancelled){
    const now=await new Promise(requestAnimationFrame)
    if(cancelled)return
    elapsed+=then?Math.min(160,now-then):0
    then=now
    const t=reduced?1:T.MathUtils.smoothstep(elapsed,0,duration)
    const span=width*(goal/width)**t+Math.max(0,travel-width*.5)*3*t*(1-t)
    camera.zoom=T.MathUtils.clamp((camera.right-camera.left)/span,controls.minZoom,controls.maxZoom)
    controls.target.lerpVectors(from,destination,t)
    camera.position.copy(controls.target).add(offset)
    camera.updateProjectionMatrix()
    controls.update()
    draw()
    if(t===1)break
  }
}
function returnCamera({x,y,z,rise,heading}){
  controls.target.set(x,z-rise,-y)
  camera.position.copy(controls.target).add(new T.Vector3(-Math.sin(heading)*1420,1930,Math.cos(heading)*1420))
  camera.zoom=T.MathUtils.clamp((camera.right-camera.left)/(innerWidth<650?64:102),controls.minZoom,controls.maxZoom)
  camera.updateProjectionMatrix()
  controls.update()
  camera.updateMatrixWorld()
}
function leaveWalk(){
  walking=false
  controls.enabled=true
  $('#walking').hidden=true
  document.body.classList.remove('walking','exploring')
  history.replaceState(null,'',climate.setQuery(new URL(previousView.url,location.href)))
  checks.forEach((el,i)=>{el.checked=previousView.layers[i]})
  selected=previousView.selected
  solo=previousView.solo
  if(returnToCitizen){
    const next=returnToCitizen
    returnToCitizen=null
    requestAnimationFrame(()=>citizens.start(next))
  }
  zoomCooldown=performance.now()+700
  updateLayers()
  resize()
  draw()
}
let cancelled=false,cancelWait
function cancelEntry(){
  if(!walkLoading)return
  cancelled=true
  cancelWait?.()
  notify('')
  finishLoading()
}
window.addEventListener('keydown',e=>{
  if(walkLoading&&e.code==='Escape')cancelEntry()
})
async function enterWalk(id,point,legacy=false){
  if(walking||walkLoading||input.disabled)return
  streetGuide.hide()
  tracker?.stop()
  citizens?.stop()
  turns?.stop()
  stopMapKeys()
  showKeys(false)
  climate.close()
  if(buses.visible)clearDistrict()
  if(!id&&!point)point=streetPoint()
  wheelZoom.cancel()
  walkLoading=true
  if(enabledLayers.has('People'))aerial.motion.prepareCitizens()
  cancelled=false
  controls.enabled=false
  let delayed
  if(legacy)showLoading('거리 준비 중…')
  else delayed=setTimeout(()=>{if(!cancelled)notify('거리뷰 준비 중…',0)},290)
  // Cancelling a cold start returns control immediately. The shared work
  // may still finish in the background and serve the next entry.
  const aborted=new Promise(resolve=>{cancelWait=()=>resolve(null)})
  try{
    if(!walker)walker=await Promise.race([street.enter(),aborted])
    if(cancelled)return
    const place=point?await Promise.race([walker.locate(...point),aborted]):null
    clearTimeout(delayed)
    if(cancelled)return
    if(!place&&!id){
      zoomCooldown=performance.now()+1200
      return notify('가까운 보도를 찾지 못했습니다. 길이나 광장으로 옮겨 다시 확대해 주세요.')
    }
    if(!legacy){
      if(plan)view(false)
      if(solo)isolate(false)
      if(selected)select(null)
      clearDistrict()
      closeBridge()
      notify('')
      await approach(walker.origin(id,place))
      if(cancelled)return
    }
    previousView={selected,solo,layers:checks.map(el=>el.checked),url:legacy?climate.setQuery(new URL(location.pathname,location.href)).href:location.href}
    selected=null
    solo=false
    const traffic=['Vehicles','People','Signals']
    checks.forEach(el=>{if(!traffic.includes(el.value))el.checked=el.value!=='Fixtures'})
    results.hidden=true
    $('#menu').hidden=true
    $('#toggle').setAttribute('aria-expanded','false')
    document.activeElement?.blur()
    walking=true
    updateLayers()
    document.body.classList.add('walking')
    document.body.classList.toggle('exploring',!legacy)
    $('#walking').hidden=false
    camera.updateMatrixWorld()
    walker.start(id||'B_13192',place,enabledLayers,!legacy)
    finishLoading()
    notify('')
    start=null
  }catch(err){
    if(walking){walker?.finish();if(walking)leaveWalk()}
    console.error(err)
    finishLoading()
    notify('거리를 준비하지 못했어요. 다시 시도해 주세요.')
  }finally{
    clearTimeout(delayed)
    cancelWait=null
    walkLoading=false
    if(!walking)controls.enabled=true
  }
}
for(const button of document.querySelectorAll('#walkSpots button')){
  button.onclick=()=>enterWalk(button.dataset.place)
}
$('#walkHere').onclick=()=>enterWalk(selected?.name)
controls.addEventListener('change',()=>{if(!wheelZoom.adjusting)draw()})
window.addEventListener('resize',()=>{
  if(!walking&&solo&&selected&&!plan)focusBuilding(selected,true)
  else resize()
})
resize()
home()
// Show the compact keyboard while the city loads. Never reopen it over a
// search, a focused destination or a panel the visitor has already closed.
let destination=new URLSearchParams(location.search)
let readyForEntry=false
const welcome=introduction((key,url,hour)=>{
  if(key==='bus')hour=8
  if(hour!==null){
    climate.preview(hour)
    climate.setQuery(url)
  }
  history.replaceState(null,'',url)
  destination=url.searchParams
  if(key==='map')showKeys(true)
  if(readyForEntry){
    if(key==='map')home()
    else if(key==='bus'){enableTransit();aerial.motion.play(true);setMotionLabel()}
    draw()
    requestAnimationFrame(resolveDestination)
    street.schedule(()=>canEnterStreet()&&!walker&&!selected&&!buses.visible&&bridgeCard.hidden)
  }
})
function enableTransit(){
  for(const key of ['People','Detail','Vehicles','Road','Signals'])enabledKind(key).checked=true
  updateLayers()
}
$('#entryBack').onclick=()=>{
  if(walking||walkLoading)return
  stopMapKeys()
  climate.close()
  if(!$('#menu').hidden)$('#toggle').click()
  results.hidden=true
  input.value=''
  showKeys(false)
  home()
  welcome.show()
  if(readyForEntry)welcome.ready()
}
function resolveDestination(){
  if(inIntro())return
  if(turns.has(destination.get('turn')))return turns.show(destination.get('turn'))
  if(destination.has('citizen')){
    const url=new URL(location.href)
    url.searchParams.delete('citizen')
    history.replaceState(null,'',url)
    return citizens.show(destination.get('citizen'),destination.has('time')?climate.state.hour:undefined)
  }
  const followId=destination.get('follow')
  if(followId){
    const url=new URL(location.href)
    url.searchParams.delete('follow')
    history.replaceState(null,'',url)
    return tracker.start(followId)
  }
  const spot=destination.get('overview')
  if(spot&&(spot==='bus'||Object.hasOwn(districtViews,spot)))return showDistrict(spot,destination)
  const walkId=destination.get('walk')
  if(walkId&&(walkId==='bridge'||Object.hasOwn(buildings,walkId)||Object.hasOwn(places,walkId)))return void enterWalk(walkId,null,true)
  if(destination.get('bridge')==='galhyeon')return showBridge()
  const deepLink=destination.get('building')
  if(deepLink&&buildings[deepLink]){
    solo=!!buildings[deepLink].height
    select(objects.get(deepLink),true)
  }
  draw()
}
if(!inIntro()&&!['walk','building','overview','bridge','follow','citizen','turn'].some(key=>destination.has(key)))showKeys(true)
input.disabled=true
const applyMaterial=surfaceLibrary(scene,renderer,draw)
loadCity(new GLTFLoader().setMeshoptDecoder(MeshoptDecoder),(percent,retrying)=>{
  welcome.update(percent,retrying)
  if(percent===100)showLoading('건물과 도로 준비 중…')
  else showLoading((retrying?'끊긴 부분 다시 받는 중 ':'도시 불러오는 중 ')+percent+'%',percent)
},welcome.parallelReady).then(({scene:city})=>{
  city.traverse(obj=>{
    if(!obj.isMesh)return
    applyMaterial(obj.material)
    if(obj.name==='Ground'||obj.name==='Forest')cut.apply(obj.material)
    const b=buildings[obj.name]
    obj.userData.kind=b?(b.height?'Building':'Footprint'):(obj.userData.layer||obj.material.name)
    obj.castShadow=!!b?.height || ['Trim','Equipment','Entry','Plant','Planting','Elevation','RoofStudy','Detail','Sign','Aerial','Foundation'].includes(obj.userData.layer) || ['Canopy','Trees','Lamps','Signals','Riverside','Grove','GardenParts'].includes(obj.userData.layer)
    // Some façade batches share a material with the foundation skirt.
    // Changing its side here would cull the skirt on alternating edges.
    obj.receiveShadow=true
    objects.set(obj.name,obj)
  })
  scene.add(city)
  aerial=overview({renderer,scene,camera,sun,sky,objects,controls,buildings,climate,city,redraw:draw})
  tracker=busTracker({camera,canvas,controls,objects,motion:aerial.motion,draw,canFollow,prepare,notify})
  const observation={camera,controls,motion:aerial.motion,draw,canFollow,prepare,enableLayers:enableTransit}
  citizens=citizenTracker({...observation,canvas,climate,objects})
  turns=turnPanel(observation)
  $('#rideHome').onclick=()=>citizens.show('minji',18+12/60)
  $('#rideExample').onclick=()=>citizens.show('minji',8+12/60)
  renderer.shadowMap.needsUpdate=true
  updateLayers()
  finishLoading()
  input.disabled=false
  bridgeFocus.disabled=false
  street.schedule(()=>canEnterStreet()&&!walker&&!selected&&!buses.visible&&bridgeCard.hidden)
  readyForEntry=true
  welcome.ready()
  if(!inIntro())requestAnimationFrame(resolveDestination)
 }).catch(error=>{
   console.error(error)
   finishLoading('지도 파일을 열 수 없습니다. 연결을 확인한 뒤 다시 시도해 주세요.')
 })
