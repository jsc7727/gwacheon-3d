// Node-only: audit the actual map's layers, street-mask boundaries and shader
// composition without recompiling the city or requiring a WebGL context.
import assert from 'node:assert/strict'
import {openSync,readSync,closeSync,readFileSync} from 'node:fs'
import {inflateSync} from 'node:zlib'
import * as T from 'three'
import {seasonGround,groundSeasonKey} from './season-ground.js'
import {streetMaterial} from './overview-streets.js'
import {gardenMaterial} from './overview-gardens.js'

const file=path=>new URL(path,import.meta.url)
const read=path=>readFileSync(file(path))
const map=JSON.parse(read('../../packages/assets/map.json'))
const fd=openSync(file('../../packages/assets/dist/city.glb'),'r')
function glb(){
  const header=Buffer.alloc(20)
  readSync(fd,header)
  assert.equal(header.toString('ascii',0,4),'glTF')
  const document=Buffer.alloc(header.readUInt32LE(12))
  assert.equal(readSync(fd,document),document.length)
  return JSON.parse(document)
}
const doc=glb()
closeSync(fd)
const climate={seasons:{value:new T.Vector4(0,1,0,0)},night:{value:0},twilight:{value:0}}
const nodes=new Map(),stats={}
for(const node of doc.nodes){
  if(node.mesh===undefined)continue
  const [part]=doc.meshes[node.mesh].primitives
  const material=new T.MeshStandardMaterial()
  material.name=doc.materials[part.material].name
  const obj={name:node.name,material,userData:node.extras??{}}
  nodes.set(obj.name,obj)
  const key=groundSeasonKey(obj)
  if(key)stats[key]=(stats[key]??0)+1
  if(map.buildings[obj.name]){
    assert.equal(key,map.buildings[obj.name].height?'roof':null,obj.name)
  }
  if(/^(Sign|Signals|Highway|Lamps|Glazing|Facade|Canopy)_/.test(obj.name)
    ||/^(Solar|Leaf\d|Water|Riverbed|Dash|Stripe|Cross|Footprint)$/.test(material.name)
    ||/^(Road|Width)_(Yellow|Frame)$/.test(obj.name))assert.equal(key,null,obj.name)
}
assert.equal(Object.keys(map.buildings).filter(k=>groundSeasonKey(nodes.get(k))==='roof').length,371)
for(const [name,key] of Object.entries({
  Ground:'terrain',Forest:'grass',GardenGround_Park:'grass',GardenParts_Lawn:'grass',
  Roads:'road',RoadWidths:'road',Road_Curb:'kerb',Road_Paving:'sidewalk',
  GardenGround_Paving:'drive',Garden_Walk:'pavement',Roof_Roof2:'roof',
  RoofStudy_Lawn:'grass',RoofStudy_Solar:null,GardenParts_Water:null,GardenGround_Aqua:'play'
}))assert.equal(groundSeasonKey(nodes.get(name)),key,name)

const redraw=()=>{}
const original=T.TextureLoader.prototype.load
const programs=new Map()
try{
  T.TextureLoader.prototype.load=()=>new T.Texture()
  for(const obj of nodes.values()){
    const source=obj.material
    const m=streetMaterial(obj,redraw)||gardenMaterial(obj,redraw)||source.clone()
    const key=groundSeasonKey(obj)
    const previous=m.onBeforeCompile
    const base=m.customProgramCacheKey()
    const before=m.version
    assert.equal(seasonGround(obj,m,climate),m)
    if(!key){
      assert.equal(m.onBeforeCompile,previous)
      assert.equal(m.version,before)
      continue
    }
    const hook=m.onBeforeCompile
    seasonGround(obj,m,climate)
    assert.equal(m.version,before+1)
    assert.equal(hook,m.onBeforeCompile)
    assert.equal(m.customProgramCacheKey(),base+'-season-ground-'+key)
    assert.equal(source.version,0)
    const shader={...T.ShaderLib.standard,uniforms:{}}
    m.onBeforeCompile(shader)
    const f=shader.fragmentShader
    assert.equal(f.match(/uniform vec4 gcGroundSeasons;/g).length,1)
    assert.equal(shader.uniforms.gcGroundSeasons,climate.seasons)
    assert.equal(shader.uniforms.gcGroundNight,climate.night)
    assert.equal(shader.uniforms.gcGroundTwilight,climate.twilight)
    assert.equal(shader.vertexShader,T.ShaderLib.standard.vertexShader)
    assert(f.indexOf('float skyFacing')>f.indexOf('#include <normal_fragment_maps>'))
    assert(f.indexOf('float skyFacing')<f.indexOf('#include <lights_physical_fragment>'))
    assert(f.includes('gcGroundSeasons.y<1.'))
    if(key==='road'||key==='sidewalk'){
      assert(f.includes('textureLod(streetEdges'))
      assert(shader.uniforms.streetEdges.value.isTexture)
    }
    if(obj.name==='GardenGround_Park')assert(shader.uniforms.courtyardContacts.value.isTexture)
    if(programs.has(m.customProgramCacheKey()))assert.equal(f,programs.get(m.customProgramCacheKey()))
    programs.set(m.customProgramCacheKey(),f)
    climate.seasons.value.set(.08,.30,.12,.50)
    assert.equal(shader.uniforms.gcGroundSeasons.value.w,.5)
    assert.equal(m.version,before+1)
    climate.seasons.value.set(0,1,0,0)
  }
}finally{T.TextureLoader.prototype.load=original}

// Full coverage over all possible drift values is limited to the registered
// shoulder. Confirm the mask contains both clear lanes and usable margins.
const png=read('./overview-streets.png')
const raw=inflateSync(png.subarray(41,41+png.readUInt32BE(33)))
let shoulder=0,clear=0,crossing=0
for(let row=0;row<2048;row++){
  const line=row*(2048*3+1)
  assert.equal(raw[line],0)
  for(let col=0;col<2048;col++){
    const i=line+1+3*col,d=raw[i]*8/255
    if(raw[i+2])crossing++
    else if(d>=2)clear++
    else if(d>.32&&d<.42)shoulder++
  }
}
assert(shoulder>0&&clear>0&&crossing>0)
assert([...programs.values()].some(f=>f.includes('1.-smoothstep(.0,.28,edge.b)')))
console.log('Seasonal overview',stats,'street mask pixels',{shoulder,clear,crossing})
