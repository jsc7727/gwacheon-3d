// The lens must stay outside nearby buildings, even between two frames.
// Exercise the production city and compare the swept path to the actual
// triangle faces independently of the runtime camera bins.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {streetCamera,prepareStreetCamera} from './camera.js'
import {simulation,terrainHeight} from './simulation.js'
import {footfall} from './surface.js'
import {flightCamera} from '../street-flight.js'

const map=new T.OrthographicCamera(-1060,1060,620,-620,1,9000)
map.zoom=2120/52
map.updateProjectionMatrix()
const walk=new T.PerspectiveCamera(67,1060/620,.095,1650),out=new T.PerspectiveCamera()
const foot=new T.Vector3(),ray=new T.Raycaster()
const high=new T.Vector3(-485,1520,1900)
function focus(){
  map.position.copy(foot).add(high)
  map.lookAt(foot)
  map.updateMatrixWorld()
  walk.updateMatrixWorld()
}

const state={x:0,y:0,z:0,rise:0,heading:0,tilt:0,speed:0,distance:0,grounded:true}
const sim={state,cameraDistance:max=>max}
const box=(x,y,z,dx,dy,dz)=>{
  const o=new T.Mesh(new T.BoxGeometry(dx,dy,dz),new T.MeshBasicMaterial({side:T.DoubleSide}))
  o.userData.kind='Building'
  o.position.set(x,y,z)
  o.updateMatrixWorld()
  return o
}
const canopy=box(0,4,4,8,.4,3)
const scene=new Map([['overhang',canopy]])
const camera=streetCamera(sim,()=>0,walk,scene)
camera.update(0,0,false,true)
focus()
const last=new T.Vector3(),direction=new T.Vector3()
function checkPath(controller,meshes,n=96,reverse=false){
  let hits=0,shifted=0
  for(let i=0;i<=n;i++){
    flightCamera(map,walk,foot,reverse?1-i/n:i/n,out,controller)
    assert(out.position.toArray().every(Number.isFinite))
    if(out.position.y-foot.y<110&&Math.hypot(out.position.x-walk.position.x,out.position.z-walk.position.z)>1e-5)shifted++
    if(i&&last.y<foot.y+145){
      direction.subVectors(out.position,last)
      const distance=direction.length()
      if(distance>1e-9){
        ray.set(last,direction.normalize())
        ray.far=distance
        if(ray.intersectObjects(meshes,false).length)hits++
      }
    }
    last.copy(out.position)
  }
  return {hits,shifted}
}
assert(checkPath(null,[canopy]).hits>0)
const route=checkPath(camera,[canopy])
assert.equal(route.hits,0)
assert(route.shifted>0)
assert.deepEqual(checkPath(camera,[canopy],96,true),route)
const flyover=new T.Group()
const deck=box(0,7,3,8,1,17)
deck.userData.category='Girders'
flyover.add(deck)
const beneath=streetCamera(sim,()=>0,walk,new Map(),()=>({group:flyover}))
beneath.update(0,0,false,true)
focus()
const tunnel=checkPath(beneath,[deck])
assert(tunnel.shifted>0&&tunnel.hits===0)
flyover.visible=false
beneath.update(0,0,false,true)
assert.equal(checkPath(beneath,[]).shifted,0)
flyover.visible=true
beneath.update(0,0,false,true)
assert.deepEqual(checkPath(beneath,[deck],96,true),tunnel)
const lip=box(.135,1.83,2,.05,.35,.22)
const narrow=streetCamera(sim,()=>0,walk,new Map([['lip',lip]]))
assert(narrow.update(0,0,false,true).distance<2.1,'Near plane touches the edge of a pier')

const read=name=>readFileSync(new URL('../../../packages/assets/'+name,import.meta.url))
const b=read('dist/city.glb')
const {scene:real}=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(
  b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),'')
const data=JSON.parse(read('walk.json')),meta=JSON.parse(read('map.json'))
const objects=new Map(),buildings=[]
real.updateMatrixWorld(true)
real.traverse(o=>{
  if(!o.isMesh)return
  objects.set(o.name,o)
  if(meta.buildings[o.name]?.height){
    o.userData.kind='Building'
    buildings.push(o)
    o.material.side=T.DoubleSide
    o.userData.collisionBounds=new T.Box3().setFromObject(o)
  }
})
const ground=footfall(objects,(x,y)=>terrainHeight(data,x,y)-.031)
const world=await simulation(data,ground)
const bounds=new T.Box3(),delay=()=>new Promise(resolve=>setImmediate(resolve))
let at=performance.now(),maxSlice=0,slices=0,shifted=0,hits=0,count=0,maxPlan=0
const detours=[]
const failures=[]
try{
  const rig=await prepareStreetCamera(world,ground,walk,objects,undefined,async()=>{
    maxSlice=Math.max(maxSlice,performance.now()-at)
    slices++
    await delay()
    at=performance.now()
  })
  for(const [id,start] of Object.entries(data.starts)){
    world.place(start)
    const {x,y,z}=world.state
    world.state.tilt=-.155
    foot.set(x,z,-y)
    rig.reset()
    rig.update(0,0,false,true)
    focus()
    bounds.setFromPoints([foot,walk.position]).expandByScalar(30)
    const near=buildings.filter(o=>o.userData.collisionBounds.intersectsBox(bounds))
    const t=performance.now()
    flightCamera(map,walk,foot,.5,out,rig)
    maxPlan=Math.max(maxPlan,performance.now()-t)
    const r=checkPath(rig,near,48)
    if(r.hits){hits+=r.hits;failures.push([id,r.hits])}
    if(r.shifted){
      detours.push(id)
      shifted++
    }
    count++
  }
}finally{world.free()}
console.log('Camera routes',{count,shifted,hits,slices,maxSlice,maxPlan,detours,failures:failures.slice(0,8)})
assert.equal(hits,0)
assert(count>400)
