// Verify all heads against the actual packed GLB and the original GIS mounts.
// No WebGL context or changes to the Blender master.
import assert from 'node:assert/strict'
import {readFileSync,openSync,readSync,closeSync} from 'node:fs'
import * as T from 'three'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {createSignalLights} from './signal-lights.js'
import {signalState} from './traffic-cycle.js'
import signals from './traffic-signals.json' with {type:'json'}

const file=path=>new URL(path,import.meta.url)
await MeshoptDecoder.ready
function sceneObjects(){
  const fd=openSync(file('../../packages/assets/dist/city.glb'),'r')
  const bytes=(pos,n)=>{
    const buffer=Buffer.alloc(n)
    assert.equal(readSync(fd,buffer,0,n,pos),n)
    return buffer
  }
  try{
    const length=bytes(0,20).readUInt32LE(12)
    const doc=JSON.parse(bytes(20,length))
    const views=new Map(),objects=new Map()
    function attr(id){
      const a=doc.accessors[id],ext=doc.bufferViews[a.bufferView].extensions.EXT_meshopt_compression
      if(!views.has(a.bufferView)){
        const out=new Uint8Array(ext.byteStride*ext.count)
        MeshoptDecoder.decodeGltfBuffer(out,ext.count,ext.byteStride,
          bytes(28+length+ext.byteOffset,ext.byteLength),ext.mode,ext.filter)
        views.set(a.bufferView,out.buffer)
      }
      const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
      const width=a.type==='SCALAR'?1:3
      assert.equal(width*Type.BYTES_PER_ELEMENT,ext.byteStride)
      return new T.BufferAttribute(new Type(views.get(a.bufferView),a.byteOffset??0,a.count*width),width)
    }
    for(const n of doc.nodes.filter(node=>node.extras?.layer==='Signals')){
      assert(!n.matrix&&!n.scale&&!n.rotation&&!n.translation)
      const [p]=doc.meshes[n.mesh].primitives,source=doc.materials[p.material]
      const g=new T.BufferGeometry().setIndex(attr(p.indices)).setAttribute('position',attr(p.attributes.POSITION))
      const m=new T.MeshStandardMaterial()
      m.name=source.name
      if(source.emissiveFactor)m.emissive.fromArray(source.emissiveFactor)
      const o=new T.Mesh(g,m)
      o.userData=n.extras
      o.name=n.name
      objects.set(n.name,o)
    }
    return objects
  }finally{closeSync(fd)}
}

const objects=sceneObjects()
const sites=JSON.parse(readFileSync(file('../../packages/gis/generated/terrain.json'))).signals
const mounts=sites.flatMap((pole,site)=>pole.heads.map(h=>{
  const walk=h.type==='pedestrian',arm=walk&&!h.length?h.facing:h.arm
  const length=walk?Math.max(.134,h.length):h.length
  const offset=walk?.205:.213
  const rad=a=>a*Math.PI/180
  return {site,...h,junction:pole.junction,
    x:pole.x+Math.sin(rad(arm))*length+Math.sin(rad(h.facing))*offset,
    y:pole.y+Math.cos(rad(arm))*length+Math.cos(rad(h.facing))*offset,
    z:pole.z+(walk?2.61:5.55)}
}))
assert.equal(sites.length,62)
assert.equal(mounts.length,signals.heads.length)
for(const [i,head] of signals.heads.entries()){
  const expected=mounts[i]
  for(const key of ['site','junction','lenses','facing','type','state'])assert.equal(head[key],expected[key],head.id+' '+key)
  assert(Math.hypot(head.x-expected.x,head.y-expected.y,head.z-expected.z)<.0009,head.id+' centre')
}

const original=new Map([...objects.values()].map(o=>[o,[o.material,o.geometry,o.visible,o.material.emissive.getHex()]]))
const lights=createSignalLights(objects)
assert.deepEqual(lights.changes.map(([o])=>o.name).sort(),
  ['Signals_GoLight','Signals_Light','Signals_Lime','Signals_StopLight'])
for(const [o,source,dark] of lights.changes){
  assert.equal(source,o.material)
  assert.notEqual(source,dark)
  assert.equal(dark.emissiveIntensity,0)
  assert.equal(dark.emissive.getHex(),0)
}

const view=new T.OrthographicCamera(),street=new T.PerspectiveCamera()
let scene,frames=0
const renderer={
  domElement:{width:1600},autoClear:true,
  render(next,camera){
    assert.equal(this.autoClear,false)
    assert(camera===view||camera===street)
    if(scene)assert.equal(next,scene)
    scene=next
    frames++
  }
}
const layers=new Set(['Detail','Signals'])
for(const hidden of [[],['Detail'],['Signals'],['Detail','Signals','ViaductOnly']]){
  assert.equal(lights.render(renderer,view,0,new Set(hidden)),0)
}
assert.equal(frames,0)
lights.render(renderer,view,0,layers)
assert.equal(scene.children.length,2)
const [front,halo]=scene.children
const u=front.material.uniforms
assert.equal(halo.material.uniforms.states,u.states)
assert(front.material.depthTest&&halo.material.depthTest&&!halo.material.depthWrite)
assert.equal(halo.count,signals.heads.filter(h=>h.type==='vehicle').length*3+
                          signals.heads.filter(h=>h.type==='pedestrian').length*2)
const slots=u.states.value.image.data
const revision=u.states.value.version
lights.render(renderer,street,0,layers,1)
assert.equal(u.states.value.version,revision,'Changing the camera must not switch the lights')
const p=front.geometry.attributes.position,ids=front.geometry.attributes.lens
const tally=new Uint16Array(slots.length)
const centre=new T.Vector3(),normal=new T.Vector3(),pose=new T.Matrix4()
for(let i=0;i<p.count;i+=3){
  const id=ids.getX(i)
  assert.equal(id,ids.getX(i+1))
  assert.equal(id,ids.getX(i+2))
  tally[id]++
  halo.getMatrixAt(id,pose)
  const a=new T.Vector3().fromBufferAttribute(p,i)
  const b=new T.Vector3().fromBufferAttribute(p,i+1)
  const c=new T.Vector3().fromBufferAttribute(p,i+2)
  centre.setFromMatrixPosition(pose)
  normal.setFromMatrixColumn(pose,2)
  assert(a.distanceTo(centre)<.16)
  assert(b.sub(a).cross(c.sub(a)).dot(normal)>0,'lens points backwards')
}
const seen=new Map(signals.heads.map(h=>[h.id,new Set()]))
for(let step=0;step<1200;step++){
  const time=step*.25
  const count=lights.render(renderer,step%2?view:street,time,layers,step%2)
  assert.equal(renderer.autoClear,true)
  assert.equal(u.night.value,step%2)
  let i=0,lit=0
  for(const head of signals.heads){
    const walk=head.type==='pedestrian'
    const s=head.phase===-2?null:signalState(time,head.junction,head.phase)
    const expected=!s?head.state:!walk?s.light:s.walk==='flash'?(s.flashOn?'green':'off'):s.walk
    const labels=walk?['red','green']:['red','yellow','green']
    for(const name of labels){
      if(!step)assert.equal(tally[i],walk?(name==='red'?25:33):18)
      assert.equal(slots[i++],expected===name?{red:1,yellow:2,green:3}[name]:0)
    }
    if(expected!=='off')lit++
    seen.get(head.id).add(expected)
  }
  assert.equal(lit,count)
}
for(const h of signals.heads){
  const states=seen.get(h.id)
  if(h.phase===-2)assert.deepEqual([...states],[h.state])
  else if(h.type==='pedestrian')assert.deepEqual(states,new Set(['green','red','off']))
  else assert.deepEqual(states,new Set(['green','yellow','red']))
}
for(const [o,before] of original){
  assert.deepEqual([o.material,o.geometry,o.visible,o.material.emissive.getHex()],before)
}
const lost={...renderer,render(){throw Error('lost')}}
assert.throws(()=>lights.render(lost,view,1,layers),/lost/)
assert.equal(lost.autoClear,true)
console.log('Packed signals:',sites.length,'sites,',mounts.length,'heads,',halo.count,
  'lenses,',p.count/3,'triangles,',frames,'frames, phase/flash/visibility and source isolation verified')
