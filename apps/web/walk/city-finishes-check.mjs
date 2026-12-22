// Exercise transitions and shader composition without a display or a GL context.
import assert from 'node:assert/strict'
import * as T from 'three'
import {cutSurface} from '../viaduct.js'
import {lighting,weights} from '../climate.js'
import {daylight} from './daylight.js'
import {cityFinishes} from './city-finishes.js'

const scene=new T.Scene(),objects=new Map()
function mesh(name,finish,layer,geometry=new T.BufferGeometry()){
  const material=typeof finish==='string'?new T.MeshStandardMaterial():finish
  if(typeof finish==='string')material.name=finish
  const o=new T.Mesh(geometry,material)
  o.name=name
  o.userData={layer}
  objects.set(name,o)
  scene.add(o)
  return o
}
function lamp(top,bottom,n){
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute([0,bottom,0,0,top,0],3))
  return g.setIndex(Array.from({length:n},(_,j)=>j%2))
}
const light=mesh('Lamps_Light','Light','Lamps',lamp(8.41,8.01,60))
mesh('Lamps_Lamp','Lamp','Lamps',lamp(8.2,-.1,30))
const ground=mesh('Ground','Ground')
const sidewalk=mesh('Road_Paving','Paving','Road')
const sign=mesh('Sign_Paving',sidewalk.material,'Sign')
const grass=mesh('GardenGround_Lawn','Lawn','GardenGround')
const leaves=mesh('Planting_Leaf2','Leaf2','Planting')
const leaf2=mesh('Canopy_Leaf2',leaves.material,'Canopy')
const normalMap=sidewalk.material.normalMap=new T.Texture()
const ready={value:false}
sidewalk.material.customProgramCacheKey=()=>'pavement'
sidewalk.material.onBeforeCompile=function(shader){
  shader.uniforms.surfaceReady=ready
  shader.fragmentShader='uniform bool surfaceReady;\n'+shader.fragmentShader.replace(
    '#include <normal_fragment_maps>','if(surfaceReady){\n#include <normal_fragment_maps>\n}')
}
const roof=mesh('B_9','Building')
roof.userData.height=12
const pane=mesh('Facade_Pane3','Pane3','Facade',new T.PlaneGeometry(1.9,2.2).translate(0,2,0))
pane.userData.ranges={B_9:[0,6]}
// Index one isolated quad in the same order as the city export.
pane.geometry.setAttribute('position',new T.Float32BufferAttribute([0,1,0,2,1,0,2,3,0,0,3,0],3))
pane.geometry.setIndex([0,1,2,0,2,3])
const trim=mesh('Trim_Pane3',pane.material,'Trim')
const solar=mesh('RoofStudy_Solar','Solar','RoofStudy')
const buildings={B_9:{height:12,floors:3,groundM:55,bdType:'01003'}}
const climate={state:{hour:13},uniforms:{
  seasons:{value:weights(1)},night:{value:0},twilight:{value:0},lamps:{value:1}
}}
function set(season,hour){
  const u=climate.uniforms
  climate.state.hour=hour
  weights(season,u.seasons.value)
  const light=lighting(hour)
  u.night.value=light.night
  u.twilight.value=light.twilight
}
const cut=cutSurface()
cut.apply(ground.material)
const texture=new T.Texture()
cut.install(texture)
cut.set(true)
const previousMedia=globalThis.matchMedia
try{
  globalThis.matchMedia=()=>({matches:false})
  daylight(scene,{extensions:{has:()=>false}},objects,{bounds:[-850,-800,850,750]},null,climate)
}finally{globalThis.matchMedia=previousMedia}
const original=new Map([...objects.values()].map(o=>[o,[o.material,o.material.onBeforeCompile,o.material.customProgramCacheKey(),o.geometry]]))
const children=[...scene.children]
const restore=()=>{
  assert.deepEqual(scene.children,children)
  for(const [obj,[m,hook,key,g]] of original){
    assert.equal(obj.material,m)
    assert.equal(m.onBeforeCompile,hook)
    assert.equal(m.customProgramCacheKey(),key)
    assert.equal(obj.geometry,g)
  }
}
function compile(obj){
  const shader={...T.ShaderLib.standard,uniforms:{}}
  obj.material.onBeforeCompile(shader)
  return shader
}
const {start,stop}=cityFinishes(scene,objects,buildings,climate)
restore()
stop()
start()
restore() // Summer noon adds no material variants or lamps.
stop()
set(3,22)
start()
start()
assert.equal(scene.children.length,children.length+1)
const [glow]=scene.getObjectByName('WalkStreetLights').children
assert.equal(glow.count,1)
assert(glow.material.vertexShader.includes('distanceToLamp'))
assert(glow.material.depthTest&&!glow.material.depthWrite)
const floor=compile(ground),paving=compile(sidewalk),glass=compile(pane)
assert.equal(floor.uniforms.cutMap.value,texture)
assert(floor.uniforms.cutting.value&&floor.fragmentShader.includes('discard;'))
assert(floor.uniforms.ultra&&floor.uniforms.nearWalls)
assert(floor.uniforms.gcGroundSeasons.value.w===1)
assert(paving.uniforms.gcGroundSeasons&&paving.uniforms.nearWalls)
assert.equal(paving.uniforms.surfaceReady,ready)
assert.equal(sidewalk.material.normalMap,normalMap)
assert(paving.fragmentShader.includes('if(surfaceReady){\n#include <normal_fragment_maps>'))
assert(paving.fragmentShader.indexOf('float skyFacing')>paving.fragmentShader.indexOf('#include <normal_fragment_maps>'))
assert.equal(floor.uniforms.ultra,glass.uniforms.ultra)
assert.equal(paving.uniforms.gcStreetLux.value,floor.uniforms.gcStreetLux.value)
assert.equal(compile(light).uniforms.gcLampNight.value,1)
assert.equal(compile(grass).uniforms.gcGroundNight.value,1)
assert.equal(compile(roof).uniforms.gcGroundNight.value,1)
assert.equal(compile(leaves).uniforms.gcLeafNight.value,1)
assert.equal(leaves.material,leaf2.material)
assert(glass.uniforms.localStreet&&glass.uniforms.paneTable.value.isDataTexture)
assert(glass.fragmentShader.indexOf('textureLod(localStreet')<glass.fragmentShader.indexOf('float turnOn='))
for(const obj of [sign,trim,solar])assert.equal(obj.material,original.get(obj)[0])
for(const obj of [pane,ground,sidewalk,leaves]){
  assert(obj.material.customProgramCacheKey().startsWith(original.get(obj)[2]))
}
const winterPane=pane.material
set(1,13)
assert.equal(glass.uniforms.paneNight.value,1)
assert.equal(floor.uniforms.gcGroundSeasons.value.w,1)
cut.set(false)
assert.equal(floor.uniforms.cutting.value,false)
stop()
stop()
restore()

set(2,13)
start()
assert.equal(compile(leaves).uniforms.gcLeafSeasons.value.z,1)
assert.equal(compile(grass).uniforms.gcGroundSeasons.value.z,1)
assert.equal(sidewalk.material,original.get(sidewalk)[0])
assert.equal(pane.material,original.get(pane)[0])
assert.equal(scene.children.length,children.length)
stop()
restore()
set(1,18)
climate.uniforms.lamps.value=0
start()
assert.equal(pane.material,winterPane)
assert(compile(pane).uniforms.paneTwilight.value>.9)
assert.equal(scene.children.length,children.length)
assert.equal(light.material,original.get(light)[0])
stop()
restore()
set(1,13)
start()
restore()
stop()
console.log('Walk finishes: summer bypass, seasonal foliage, winter pavement, bridge cut, ultra reflections, lamps, glazing, repeat entry and restoration passed')
