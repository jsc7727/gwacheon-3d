// Check the packed map directly. No original geometry or shader hook changes.
import assert from 'node:assert/strict'
import {openSync,closeSync,readSync,readFileSync} from 'node:fs'
import * as T from 'three'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {isWindow} from '../night-windows.js'
import {streetFacades} from './street-facades.js'
import {cityFinishes} from './city-finishes.js'
import {daylight} from './daylight.js'
import {roofDetail} from '../building-detail/roof-detail.js'
import {roofMaterial} from '../overview-roofs.js'

const asset=name=>new URL('../../../packages/assets/'+name,import.meta.url)
const {buildings}=JSON.parse(readFileSync(asset('map.json')))
const {starts}=JSON.parse(readFileSync(asset('walk.json')))
const manifest=JSON.parse(readFileSync(asset('dist/city.json')))
await MeshoptDecoder.ready

function batches(){
  const fd=openSync(asset('dist/city.glb'),'r')
  try{
    function read(offset,n){
      const bytes=Buffer.alloc(n)
      assert.equal(readSync(fd,bytes,0,n,offset),n)
      return bytes
    }
    const header=read(0,20),size=header.readUInt32LE(12)
    assert.equal(header.toString('ascii',0,4),'glTF')
    assert.equal(header.readUInt32LE(8),manifest.length)
    const doc=JSON.parse(read(20,size)),blocks=new Map()
    function attribute(id){
      const a=doc.accessors[id],ext=doc.bufferViews[a.bufferView].extensions.EXT_meshopt_compression
      if(!blocks.has(a.bufferView)){
        const bytes=new Uint8Array(ext.count*ext.byteStride)
        MeshoptDecoder.decodeGltfBuffer(bytes,ext.count,ext.byteStride,
          read(28+size+ext.byteOffset,ext.byteLength),ext.mode,ext.filter)
        blocks.set(a.bufferView,bytes.buffer)
      }
      const Type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
      const n={SCALAR:1,VEC3:3}[a.type]
      assert.equal(ext.byteStride,n*Type.BYTES_PER_ELEMENT)
      return new T.BufferAttribute(new Type(blocks.get(a.bufferView),a.byteOffset??0,a.count*n),n)
    }
    const scene=new Map()
    const materials=doc.materials.map(m=>{
      const mat=new T.MeshStandardMaterial()
      mat.name=m.name
      mat.normalMap=new T.Texture()
      mat.customProgramCacheKey=()=>'originalPBR'
      mat.onBeforeCompile=shader=>{shader.fragmentShader+='\n// original PBR'}
      return mat
    })
    for(const node of doc.nodes.filter(o=>o.mesh!=null)){
      const [p]=doc.meshes[node.mesh].primitives,m=materials[p.material]
      const g=new T.BufferGeometry()
      if(isWindow({material:m,userData:node.extras})||/^(Roof|Plant|Aerial|RoofStudy)_/.test(node.name)){
        assert(!node.matrix&&!node.translation&&!node.rotation&&!node.scale)
        g.setIndex(attribute(p.indices)).setAttribute('position',attribute(p.attributes.POSITION))
          .setAttribute('normal',attribute(p.attributes.NORMAL))
      }
      const obj=new T.Mesh(g,m)
      obj.name=node.name
      obj.userData=node.extras??{}
      scene.set(node.name,obj)
    }
    return scene
  }finally{closeSync(fd)}
}

const objects=batches(),scene=new T.Scene(),active={value:1}
const climate={uniforms:{hour:{value:2},night:{value:1},twilight:{value:0},lamps:{value:0},seasons:{value:new T.Vector4(0,0,0,1)}}}
const previousMedia=globalThis.matchMedia
try{
  globalThis.matchMedia=()=>({matches:false})
  daylight(scene,{extensions:{has:()=>false}},objects,{bounds:[-850,-800,850,750]},null,climate)
}finally{globalThis.matchMedia=previousMedia}
const original=new Map([...objects.values()].map(o=>[o,[o.material,o.material.onBeforeCompile,o.material.customProgramCacheKey(),o.geometry,o.geometry.index]]))
const t=performance.now()
const facades=streetFacades(objects,buildings,climate,active)
const ms=Math.round(performance.now()-t)
const finishes=cityFinishes(scene,objects,buildings,climate)
function shader(m){
  const s={...T.ShaderLib.standard,uniforms:{}}
  m.onBeforeCompile(s)
  assert(s.fragmentShader.includes('// original PBR'))
  return s
}
function checkOriginal(){
  for(const [o,[m,fn,key,g,i]]of original){
    assert.equal(o.material,m)
    assert.equal(m.onBeforeCompile,fn)
    assert.equal(m.customProgramCacheKey(),key)
    assert.equal(o.geometry,g)
    assert.equal(g.index,i)
  }
}
checkOriginal()
const roofOwners=new Set(),roofNames=[],solar=new Set()
for(const obj of objects.values()){
  if(!/^(Roof|Plant|Aerial|RoofStudy)_/.test(obj.name))continue
  const original=obj.material
  const base=roofMaterial(obj,objects),copy=roofDetail(obj,base,climate.uniforms)
  if(!copy)continue
  assert.notEqual(copy,original)
  const s=shader(copy)
  if(!s.uniforms.gcRoofSeasons){
    assert.equal(obj.userData.layer,'Roof')
    assert.equal(base,copy)
    continue
  }
  assert.equal(s.uniforms.gcRoofSeasons,climate.uniforms.seasons)
  assert.equal(s.uniforms.gcRoofNight,climate.uniforms.night)
  assert(s.fragmentShader.includes('float resolved='))
  if(obj.material.name==='Solar'){
    assert(s.fragmentShader.includes('float conductor=')&&s.fragmentShader.includes('float fresnel='))
    for(const id of Object.keys(obj.userData.ranges))solar.add(id)
  }
  for(const id of Object.keys(obj.userData.ranges)){
    assert(buildings[id].roofEvidence?.status==='observed'||buildings[id].observed?.roof==='naver')
    roofOwners.add(id)
  }
  roofNames.push(obj.name)
}
assert.equal(roofOwners.size,99)
assert.equal(solar.size,78)
console.log('Roof detail',roofNames.length,roofOwners.size,solar.size)
checkOriginal()
facades.start()
let bytes=0,count=0
const seen=new Set(),owners=new Set(),programs=new Map()
const classes=[0,0,0,0],signs=new Set(),lobbies=new Map(),profiles=[0,0,0,0,0]
const approaches=new Set()
for(const [obj,[mat,,key]] of original){
  const m=obj.material
  if(/^Sign_(Brass|Alu|Graphite|Obsidian|Steel|Frame|PearlWhite|Navy|Blue|Crimson|Green|Yellow|Ochre|Aqua)$/.test(obj.name)){
    assert.notEqual(m,mat)
    assert(/-street-finish-(sign|lacquer)$/.test(m.customProgramCacheKey()))
    assert(m.emissive.equals(mat.emissive))
    assert.equal(m.map,mat.map)
    signs.add(obj.name)
  }else if(obj.name==='Ground'||/^(Sign|Signals|Plant|Trees|Roof|Garden|Road|Grove|Lamps|Riverside|Highway|Width|Canopy)/.test(obj.name))
    assert.equal(m,mat,obj.name)
  if(m===mat)continue
  assert(m.customProgramCacheKey().startsWith(key+'-street-finish-'))
  assert.equal(m.normalMap,mat.normalMap)
  assert(m.color.equals(mat.color))
  if(seen.has(m))continue
  seen.add(m)
  const s=shader(m)
  assert.equal(s.uniforms.gcFacadeActive,active)
  const fs=s.fragmentShader
  assert(fs.indexOf('float wallAmount=')>fs.indexOf('#include <normal_fragment_maps>'))
  assert(fs.indexOf('float wallAmount=')<fs.indexOf('#include <lights_physical_fragment>'))
  if(programs.has(m.customProgramCacheKey()))assert.equal(programs.get(m.customProgramCacheKey()),fs)
  programs.set(m.customProgramCacheKey(),fs)
  if(!isWindow(obj))continue
  assert(fs.includes('#define GC_WALK_ROOMS')&&fs.includes('vec2 hit=')&&fs.includes('gcRoomLight=roomWeight'))
  // The reflection is still one sample of the same probe. The control
  // variable must survive the PBR hook and precede the final blend.
  assert.equal(fs.match(/textureLod\(localStreet/g)?.length,1)
  assert(fs.indexOf('gcShopClarity=0.')>0)
  assert(fs.indexOf('gcShopClarity=roomWeight')>fs.indexOf('gcShopClarity=0.'))
  assert(fs.indexOf('gcShopClarity=roomWeight')<fs.indexOf('textureLod(localStreet'))
  assert.equal(s.uniforms.gcFacadeNight,climate.uniforms.night)
  const data=s.uniforms.gcPaneFinish.value.image.data
  bytes+=data.length
  assert(fs.indexOf('outgoingLight*=wallTint;')>fs.indexOf('textureLod(localStreet'))
  const idx=obj.geometry.index
  for(const [id,[first,n]] of Object.entries(obj.userData.ranges)){
    for(let i=first;i<first+n;i+=3){
      const a=idx.getX(i),code=data[a]
      if(!code)continue
      const type=Math.floor(((code>>2)-1)/15)
      classes[type]++
      const p=obj.geometry.attributes.position
      const height=p.getY(a+2)-p.getY(a)
      if(type>0){
        assert(Math.abs(height)>=1.12&&Math.abs(height)<=6.3)
        if(type===3){
          assert(Math.abs(height)>2.05)
          assert(Math.min(p.getY(a),p.getY(a+2))-buildings[id].groundM+55<.75)
          lobbies.set(id,(lobbies.get(id)??0)+1)
          const profile=Math.floor(((code>>2)-46)/3)
          profiles[profile]++
          if(profile)assert([[null],['B_13673','B_3114','B_12456'],['B_12873'],['B_11211','B_11711'],['B_12292']][profile].includes(id))
          // Check the short walk links against the actual outward normals
          // and listed headings. A window facing away from the start or
          // entirely off axis would be a poor review location.
          if(profile&&starts[id]){
            const [east,north,heading]=starts[id]
            const x=(p.getX(a)+p.getX(a+2))*.5-east
            const y=-(p.getZ(a)+p.getZ(a+2))*.5-north
            const distance=Math.hypot(x,y)
            const angle=heading*Math.PI/180
            const direction=(x*Math.sin(angle)+y*Math.cos(angle))/distance
            const normal=obj.geometry.attributes.normal
            const facing=(y*normal.getZ(a)-x*normal.getX(a))/distance
            if(distance<11&&direction>Math.cos(Math.PI/40)&&facing>.7)approaches.add(id)
          }
        }else assert.equal(type===2,/^0[12]/.test(buildings[id].bdType))
      }
      assert.equal((code&2)!==0,height<0)
      const normal=obj.geometry.attributes.normal
      const along=(p.getX(a+1)-p.getX(a))*normal.getZ(a)-(p.getZ(a+1)-p.getZ(a))*normal.getX(a)
      assert.equal((code&1)!==0,along<0)
      owners.add(id)
      assert(i+5<first+n)
      assert.deepEqual(new Set(data.slice(a,a+4)).size,4)
      for(let j=0;j<6;j++)assert.equal(data[idx.getX(i+j)]>>2,code>>2)
      count++
      i+=3
    }
  }
}
assert(count>130000&&bytes<1000000&&owners.size>=330)
assert.equal(signs.size,14)
assert.deepEqual(profiles,[3871,13,13,73,188])
for(const id of ['B_3114','B_11711','B_12292'])assert(approaches.has(id),id+' street review sightline')
console.log('Lobby profiles',profiles)
assert(classes.every(x=>x>1000))
console.log('Glass classes (coating, work, home, lobby)',classes,'Largest lobby samples',
  [...lobbies].sort((a,b)=>b[1]-a[1]).slice(0,6).map(([id,n])=>[id,buildings[id].name,n]))
for(const key of ['Facade_Pane1','Facade_Stone','Facade_Concrete','Trim_Alu','Facade_Brick']){
  assert.notEqual(objects.get(key).material,original.get(objects.get(key))[0],key)
}
const pane=objects.get('Facade_Pane1'),copy=pane.material
finishes.start()
const s=shader(pane.material)
assert(s.uniforms.localStreet&&s.uniforms.paneTable&&s.uniforms.gcPaneFinish)
assert(s.fragmentShader.includes('falloff*=gcRoomTransmission;'))
assert(s.uniforms.paneSchedule.value.x<.15)
assert(s.fragmentShader.indexOf('float turnOn=')>s.fragmentShader.indexOf('outgoingLight*=wallTint;'))
assert(shader(objects.get('B_12873').material).uniforms.gcGroundSeasons)
active.value=0
assert.equal(s.uniforms.gcFacadeActive.value,0)
finishes.stop()
assert.equal(pane.material,copy)
facades.stop()
checkOriginal()
facades.start()
climate.uniforms.hour.value=19
finishes.start()
assert(s.uniforms.paneSchedule.value.x>.9)
finishes.stop()
facades.stop()
checkOriginal()
console.log('Walk finishes: original PBR, glass probe, signs, winter/night hooks and restoration passed',
  {materials:seen.size,programs:programs.size,owners:owners.size,glassQuads:count,bytes,ms})
