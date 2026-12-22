// Node-only. Read the production map's signal batches, then inspect the
// actual per-lens state table and vehicle matrices without a GL context.
import assert from 'node:assert/strict'
import {openSync,readSync,closeSync} from 'node:fs'
import * as T from 'three'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {createSignalLights} from '../signal-lights.js'
import {createActors} from '../overview-actors.js'
import {sampleTurn,turnOptions} from './player.js'
import signals from '../traffic-signals.json' with {type:'json'}

await MeshoptDecoder.ready
function signalMeshes(){
  const fd=openSync(new URL('../../../packages/assets/dist/city.glb',import.meta.url),'r')
  function read(at,length){
    const data=Buffer.alloc(length)
    assert.equal(readSync(fd,data,0,length,at),length)
    return data
  }
  try{
    const n=read(12,4).readUInt32LE(),doc=JSON.parse(read(20,n))
    const views=new Map(),objects=new Map()
    function attribute(index){
      const a=doc.accessors[index],b=doc.bufferViews[a.bufferView].extensions.EXT_meshopt_compression
      if(!views.has(b)){
        const bytes=new Uint8Array(b.count*b.byteStride)
        MeshoptDecoder.decodeGltfBuffer(bytes,b.count,b.byteStride,read(28+n+b.byteOffset,b.byteLength),b.mode,b.filter)
        views.set(b,bytes.buffer)
      }
      const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
      const size=a.type==='SCALAR'?1:3
      assert.equal(size*Type.BYTES_PER_ELEMENT,b.byteStride)
      return new T.BufferAttribute(new Type(views.get(b),a.byteOffset??0,a.count*size),size)
    }
    for(const node of doc.nodes.filter(n=>n.extras?.layer==='Signals')){
      assert(!node.translation&&!node.rotation&&!node.scale&&!node.matrix)
      const [p]=doc.meshes[node.mesh].primitives
      const g=new T.BufferGeometry().setIndex(attribute(p.indices)).setAttribute('position',attribute(p.attributes.POSITION))
      const o=new T.Mesh(g,new T.MeshStandardMaterial())
      o.material.name=doc.materials[p.material].name
      o.name=node.name
      o.userData=node.extras
      objects.set(node.name,o)
    }
    return objects
  }finally{closeSync(fd)}
}

const objects=signalMeshes()
const lights=createSignalLights(objects)
const view=new T.OrthographicCamera(),layers=new Set(['Detail','Signals'])
let scene
const renderer={autoClear:true,domElement:{width:1200},render(o,c){
  assert.equal(renderer.autoClear,false)
  assert.equal(c,view)
  scene=o
}}
lights.render(renderer,view,0,layers)
assert(scene,'Expected live signal overlays from the current GLB')
const [front,halo]=scene.children
const u=front.material.uniforms,slots=u.states.value.image.data
assert.equal(halo.material.uniforms.leftLens,u.leftLens)
assert.equal(halo.material.uniforms.leftOffset,u.leftOffset)
const offsets=new Map()
let index=0
for(const head of signals.heads){
  offsets.set(head.id,index)
  index+=head.type==='pedestrian'?2:3
}
assert.equal(index,slots.length)
assert.equal(halo.count,index)
const arrowHeads=new Set()
function checkArrow(head,slot){
  assert.equal(u.leftLens.value,slot)
  assert.equal(head.lenses,4)
  const m=new T.Matrix4()
  halo.getMatrixAt(slot,m)
  const normal=new T.Vector3().setFromMatrixColumn(m,2)
  const right=new T.Vector3().setFromMatrixColumn(m,0)
  // The halo starts 14 mm above the circular lens. Its shifted centre
  // should be exactly 10 mm above the model's existing arrow plate.
  const centre=new T.Vector3().setFromMatrixPosition(m).add(u.leftOffset.value).addScaledVector(normal,-.01)
  const arrow=[[-.121,0],[-.025,-.091],[-.025,-.036],[.1,-.036],[.1,.036],[-.025,.036],[-.025,.091]]
  const p=objects.get('Signals_Graphite').geometry.attributes.position,v=new T.Vector3()
  for(const [x,y] of arrow){
    const point=centre.clone().addScaledVector(right,x)
    point.y+=y
    let nearest=Infinity
    for(let j=0;j<p.count;j++)nearest=Math.min(nearest,point.distanceToSquared(v.fromBufferAttribute(p,j)))
    assert(nearest<.001**2,head.id+' arrow differs from the original GLB')
  }
  arrowHeads.add(head.id)
}

function check(override,time){
  lights.render(renderer,view,time,layers)
  const original=slots.slice()
  assert.equal(u.leftLens.value,-1)
  lights.render(renderer,view,time,layers,.6,override)
  assert.equal(renderer.autoClear,true)
  let arrow=false
  for(const head of signals.heads){
    const i=offsets.get(head.id),ped=head.type==='pedestrian'
    const actual=slots.slice(i,i+(ped?2:3))
    if(head.junction!==override.junction){
      assert.deepEqual(actual,original.slice(i,i+actual.length),'Affected another junction '+head.id)
    }else if(ped){
      const visible=override.flashOn??(time%1<.5)
      const colour=override.walk==='flash'?(visible?'green':null):override.walk
      assert.deepEqual([...actual],colour==='red'?[1,0]:colour==='green'?[0,3]:[0,0])
    }else{
      const light=head.id===override.head&&override.walk==='red'?override.light:'red'
      assert.deepEqual([...actual],light==='green'?[0,0,3]:light==='yellow'?[0,2,0]:[1,0,0],head.id)
      if(light==='green'&&override.turn==='left'){
        arrow=true
        checkArrow(head,i+2)
      }
    }
  }
  if(!arrow)assert.equal(u.leftLens.value,-1)
  lights.render(renderer,view,time,layers)
  assert.deepEqual(slots,original)
  assert.equal(u.leftLens.value,-1)
}

// On an admitted ordinary left turn, keep straight green in place and
// extinguish the simultaneous arrow before a red or a protected replay.
let activeSecond
for(let t=0;t<180;t++){
  lights.render(renderer,view,t,layers,0,null,true)
  const green=slots[offsets.get('J06-v1')+2]===3
  if(green)activeSecond=t
  assert.equal(!!scene.children[2]?.visible,green)
  assert.equal(u.leftLens.value,-1)
}
assert.notEqual(activeSecond,undefined)
lights.render(renderer,view,activeSecond,layers,0,null,false)
assert(!scene.children[2].visible)

const actors=createActors(3,0,{value:1})
const near=(a,b)=>assert(Math.abs(a-b)<.0001,a+' vs '+b)
function gradeCheck(turn){
  // Compare a regular ground vehicle, the demonstration vehicle with
  // pitch alone, and an already banked vehicle. All share one frame.
  for(const [i,bank,optIn] of [[0,0,false],[1,0,true],[2,-.02,true]]){
    actors.car(i,turn.x,turn.y,turn.z,turn.yaw,0,0,1,turn.grade,bank,turn.travel,turn.braking,turn.indicator,optIn)
  }
  actors.finish(3,0)
  const lamp=actors.group.getObjectByName('VehicleLight')
  const mesh=actors.group.children.find(o=>o.visible&&o.geometry.attributes.roll)
  assert.equal(mesh.count,3)
  for(let i=0;i<3;i++){
    const m=new T.Matrix4(),glow=new T.Matrix4()
    mesh.getMatrixAt(i,m)
    lamp.getMatrixAt(i,glow)
    assert(m.equals(glow))
    near(lamp.geometry.attributes.optics.getW(i),i===0?turn.grade:0)
    const expected=new T.Matrix4().makeRotationFromEuler(new T.Euler(
      i===0?0:-Math.atan(turn.grade),turn.yaw,i===2?Math.atan(-.02):0,'YXZ'))
    expected.setPosition(turn.x,turn.y,turn.z)
    expected.elements.forEach((v,j)=>near(m.elements[j],v))
    const {driving}=mesh.geometry.attributes
    near(driving.getX(i),turn.braking)
    near(driving.getY(i),turn.indicator)
  }
}

for(const o of turnOptions){
  for(const time of [o.arrivalAt,o.greenAt+.01,o.turnAt,o.yellowAt+.01,o.redAt+.02]){
    const p=sampleTurn(o.id,time)
    check(p,time)
    gradeCheck(p)
  }
  // A crossing request must suppress even an explicitly green vehicle.
  check({...sampleTurn(o.id,o.turnAt),walk:'green'},.25)
}
assert(arrowHeads.size>0)
for(const junction of ['J06','J07','J09','J27']){
  for(const time of [.1,.55])for(const walk of ['red','green','flash'])check({junction,walk},time)
  check({junction,walk:'flash',flashOn:true},.8)
  check({junction,walk:'flash',flashOn:false},.2)
}
console.log('Turn observation: protected heads, seven-point arrow plates, crossing flashes, pitch and lamp alignment passed',
  {routes:turnOptions.length,arrowHeads:[...arrowHeads]})
