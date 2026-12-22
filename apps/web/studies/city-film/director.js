const sheet=document.createElement('style')
sheet.textContent='body>:not(#map){display:none!important}'
document.head.append(sheet)
const shots=[
 [12.5,-10.5,16],[453.5,-298.5,313.42],[343.5,-145.5,11.75],[293.5,32.5,205.91],
 [-.5,-29.5,14.32],[1.5,-30.5,14.32],[343.5,-145.5,45],[453.5,-298.5,295]
]
const frame=()=>new Promise(requestAnimationFrame)
const placeOf=id=>Array.isArray(id)?id:shots[id]
const noMove=()=>aerial.motion.play(false)
let lensPlace,stageTime=0
async function startCamera(id=0){
  showKeys(false)
  noMove()
  await street.enter().then(value=>{walker=value})
  await frame()
  window.filmLocked=true
  lensPlace=placeOf(id)
  return {ready:true,x:lensPlace[0],y:lensPlace[1],located:await walker.locate(lensPlace[0],lensPlace[1],lensPlace[2]*Math.PI/180)}
}
function aerialShot({id=0,width=1600,angle=16,tilt=36,hour=14,season=0,x=0,y=0,weather='clear',dt=1/24}={}){
  const place=placeOf(id),t=walker.origin(null,place)
  climate.state.season=season
  if(climate.weather!==weather)climate.chooseWeather(weather)
  climate.preview(hour)
  const a=T.MathUtils.degToRad(angle),b=T.MathUtils.degToRad(tilt)
  const eye=new T.Vector3(-Math.sin(a)*Math.cos(b),Math.sin(b),Math.cos(a)*Math.cos(b)).setLength(2500)
  controls.target.copy(t)
  camera.position.copy(t).add(eye)
  camera.zoom=(camera.right-camera.left)/width
  camera.updateProjectionMatrix()
  controls.update()
  camera.updateMatrixWorld(true)
  camera.projectionMatrix.elements[12]+=x
  camera.projectionMatrix.elements[13]+=y
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert()
  aerial.motion.setClock(stageTime+=dt)
  if(bridge?.group.visible)bridge.update(camera,controls.target)
  aerial.render(enabledLayers,bridge?.group,roofShown,false)
  return stageTime
}
async function descend(id=0){
  const [e,n,heading]=placeOf(id)
  camera.updateProjectionMatrix()
  await enterWalk(null,[e,n,heading*Math.PI/180],true)
  noMove()
  return [walking,document.getElementById('streetNotice').textContent]
}
function walkShot(options={}){
  stageTime+=options.step??1/24
  aerial.motion.setClock(stageTime)
  return walker.still(options)
}
function setScene(id,season,hour,weather='clear'){
  walker.change(id===null?null:placeOf(id),season,hour,weather)
}
window.film={startCamera,aerialShot,descend,walkShot,setScene,shots}
