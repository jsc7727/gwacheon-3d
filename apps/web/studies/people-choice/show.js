import * as T from 'three'
import {loadActors} from '../../walk/actor.js'
import {fit} from '../../walk/outfits/casual.js'

const scene=new T.Scene()
const camera=new T.OrthographicCamera(-1.93,1.93,1.099,-1.099,.1,28)
camera.position.set(0,1.84,11)
camera.lookAt(0,.958,0)
const renderer=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true})
renderer.setSize(1640,934,false)
renderer.shadowMap.enabled=true
renderer.shadowMap.type=T.PCFShadowMap
renderer.toneMapping=T.NeutralToneMapping
renderer.toneMappingExposure=1.1
const canvas=renderer.domElement
document.querySelector('section').append(canvas)
function key(x,y,z,tint,power){
 const light=new T.DirectionalLight(tint,power)
 light.position.set(x,y,z)
 scene.add(light)
 return light
}
const sun=key(-3,6,4,0xfff4e6,2)
sun.castShadow=true
sun.shadow.mapSize.set(2048,2048)
Object.assign(sun.shadow.camera,{near:.1,far:16,left:-2.65,right:2.65,top:2.65,bottom:-2.65})
sun.shadow.normalBias=.005
sun.shadow.bias=-.0003
sun.shadow.radius=4
key(3,4,-4,0xffeed5,2.5)
key(4,2,5,0xeaf4ff,.62)
scene.add(new T.HemisphereLight(0xfffcfa,0xf3ebe1,1.99))
const plane=new T.Mesh(new T.PlaneGeometry(50,50),new T.ShadowMaterial({opacity:.16,color:0x7f6458}))
plane.receiveShadow=true
plane.rotation.x=-Math.PI/2
scene.add(plane)
const make=await loadActors(()=>0)
const actors=['E','F','G'].map(style=>fit(make(),style))
for(const actor of actors)scene.add(actor.group)
let start=0,angle=Math.PI-.26,rate=0,prev=0,elapsed=0,frame=0
const button=id=>document.getElementById(id)
function render(dt=0){
 elapsed+=dt
 actors.forEach((actor,i)=>actor.pose((i-1)*1.286,0,0,angle,rate,dt,elapsed))
 renderer.render(scene,camera)
}
function tick(now){
 const dt=prev?Math.min(.066,(now-prev)/1000):.016
 prev=now
 render(dt)
 if(rate)frame=requestAnimationFrame(tick)
}
function play(id,speed){
 for(const key of ['walk','run','still'])button(key).setAttribute('aria-pressed',String(id===key))
 cancelAnimationFrame(frame)
 rate=speed
 prev=0
 if(rate)frame=requestAnimationFrame(tick)
 else render()
}
for(const [id,speed] of [['walk',1.43],['run',4.28],['still',0]])button(id).onclick=()=>play(id,speed)
button('back').onclick=()=>{angle=-.23;render()}
button('front').onclick=()=>{angle=Math.PI-.26;render()}
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);start=e.clientX-angle*canvas.clientWidth/6}
canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId)){angle=(e.clientX-start)*6/canvas.clientWidth;render()}}
document.addEventListener('visibilitychange',()=>{prev=0})
play('still',0)
document.body.dataset.ready='yes'
