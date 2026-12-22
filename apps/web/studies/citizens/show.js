import * as T from 'three'
import {loadRig} from '../../walk/rig.js'
import {appearance} from '../../citizens/appearance.js'
import {createCrowd} from '../../citizens/crowd.js'
import {routes} from '../../overview-motion.js'
const scene=new T.Scene(),cam=new T.OrthographicCamera(-3.36,3.36,2.31,-2.31,.1,30)
cam.position.set(0,3,15)
cam.lookAt(0,2,0)
const renderer=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true})
renderer.setSize(1900,1306,false)
renderer.toneMapping=T.NeutralToneMapping
renderer.toneMappingExposure=1.09
const sun=new T.DirectionalLight(0xfff7ec,2.31)
sun.position.set(-4,5,4)
const light=new T.DirectionalLight(0xf0f5ff,1.42)
light.position.set(2,4,-4)
scene.add(sun,light,new T.HemisphereLight(0xfffbf7,0xf2eadd,2.2))
const canvas=renderer.domElement
document.querySelector('main').append(canvas)
const rig=await loadRig(),crowd=createCrowd(scene,rig,12)
const modes=[[0,0],[1,1],[2,2],[3,3],[4,4],[5,5],[3,7],[5,8],[4,6],[0,4],[2,5],[1,3]]
const data=[]
for(const r of routes())if(!r.car)for(let j=0;j<r.count;j++)data.push(appearance(r.index,j))
const first=modes.map(([s,h])=>data.find(o=>o.style===s&&o.hair===h)??data.find(o=>o.style===s))
let selected=first,n=0,rotation=-.18,start=0,phase=0,frame=0
function render(){
 crowd.begin()
 for(let i=0;i<12;i++){
   const look=selected[i]
   crowd.add({look,fade:1,x:(i%6-2.5)*1.09,y:i<6?2.20:.05,z:0,yaw:rotation,phase:phase+(i%2?-.15:.15)},1)
 }
 crowd.end()
 renderer.render(scene,cam)
}
const btn=id=>document.getElementById(id)
btn('turn').onclick=()=>{rotation+=Math.PI;render()}
btn('more').onclick=()=>{n=(n+1)%41;selected=n?Array.from({length:12},(_,j)=>data[((n-1)*12+j)%data.length]):first;render()}
function tick(){phase=performance.now()*.006;render();frame=requestAnimationFrame(tick)}
btn('play').onclick=()=>{if(frame){cancelAnimationFrame(frame);frame=0;btn('play').textContent='걷기'}else{btn('play').textContent='멈추기';tick()}}
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);start=e.clientX-rotation*110}
canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId)){rotation=(e.clientX-start)/110;render()}}
render()
document.body.dataset.ready='yes'
