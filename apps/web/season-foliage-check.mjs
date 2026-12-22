// Shader assembly and material isolation only. No browser, renderer or GL context.
import assert from 'node:assert/strict'
import * as T from 'three'
import {crownModel} from './overview-crowns.js'
import {seasonFoliage} from './season-foliage.js'

const climate={
  seasons:{value:new T.Vector4(0,1,0,0)},
  night:{value:0},
  twilight:{value:0}
}
function inspect(material,kind){
  const base=T.ShaderLib[kind],key=material.customProgramCacheKey()
  const colour=material.color.clone(),renderer={}
  const previous=material.onBeforeCompile
  const before={...base,uniforms:{}}
  previous.call(material,before,renderer)
  assert.equal(seasonFoliage(material,climate),material)
  const hooked=material.onBeforeCompile,version=material.version
  const program=material.customProgramCacheKey()
  assert.equal(program,key+'-season-foliage')
  assert.notEqual(hooked,previous)
  // Both the inner crown and the ten sprays share the material.
  seasonFoliage(material,climate)
  assert.equal(material.onBeforeCompile,hooked)
  assert.equal(material.version,version)
  const shader={...base,uniforms:{}}
  material.onBeforeCompile(shader,renderer)
  assert(material.color.equals(colour))
  assert.equal(shader.uniforms.gcLeafSeasons,climate.seasons)
  assert.equal(shader.uniforms.gcLeafNight,climate.night)
  assert.equal(shader.uniforms.gcLeafTwilight,climate.twilight)
  const {vertexShader:v,fragmentShader:f}=shader
  assert.equal(f.match(/uniform vec4 gcLeafSeasons;/g)?.length,1)
  assert.equal(v.match(/varying float gcLeafMask;/g)?.length,1)
  assert(v.includes('gcLeafMask=step(color.r,color.g+.003)'))
  assert(f.includes('if(gcLeafSeasons.y<1.)'))
  assert(f.includes('dot(normal,viewMatrix[1].xyz)'))
  assert(f.indexOf('gcNewLeaf=')>f.indexOf('#include <normal_fragment_begin>'))
  assert(f.indexOf('gcNewLeaf=')<f.indexOf('#include <lights_fragment_begin>'))
  for(const token of ['#include <color_fragment>','#include <normal_fragment_begin>','#include <lights_fragment_begin>']){
    assert.equal(f.split(token).length,2)
  }
  assert.equal(f.match(/discard/g)?.length,before.fragmentShader.match(/discard/g)?.length)
  assert.equal(v.match(/gl_Position/g)?.length,before.vertexShader.match(/gl_Position/g)?.length)
  // Mutations of the three shared values must not trigger recompilation.
  climate.seasons.value.set(.19,.27,.21,.33)
  climate.night.value=.58
  climate.twilight.value=.25
  assert.deepEqual(shader.uniforms.gcLeafSeasons.value.toArray(),[.19,.27,.21,.33])
  assert.equal(shader.uniforms.gcLeafNight.value,.58)
  assert.equal(shader.uniforms.gcLeafTwilight.value,.25)
  assert.equal(material.customProgramCacheKey(),program)
  assert.equal(material.version,version)
  climate.seasons.value.set(0,1,0,0)
  climate.night.value=climate.twilight.value=0
  return shader
}

const {geometry,material}=crownModel()
const colors=geometry.attributes.color
let branches=0
for(let i=0;i<colors.count;i++)if(colors.getX(i)>colors.getY(i)+.003)branches++
assert(branches>0&&branches<colors.count)
const crown=inspect(material,'lambert')
assert(crown.vertexShader.includes('instanceMatrix*treeLocal'))
assert(crown.fragmentShader.includes('leafGrain(pt'))
assert(crown.fragmentShader.indexOf('discard')<crown.fragmentShader.indexOf('gcNewLeaf='))

const source=new T.MeshStandardMaterial(),original=source.onBeforeCompile
for(let i=0;i<5;i++){
  const copy=source.clone()
  copy.name='Leaf'+i
  const retained={value:1}
  copy.customProgramCacheKey=()=>copy.name+'-overview'
  copy.onBeforeCompile=function(shader,renderer){
    assert.equal(this,copy)
    assert.ok(renderer)
    shader.uniforms.overviewAmount=retained
    shader.fragmentShader=shader.fragmentShader.replace('#include <color_fragment>',
      '#include <color_fragment>\nfloat detail=1.; diffuseColor.rgb*=detail;')
  }
  const shader=inspect(copy,'standard')
  assert.equal(shader.uniforms.overviewAmount,retained)
  assert(shader.fragmentShader.indexOf('diffuseColor.rgb*=detail;')<shader.fragmentShader.indexOf('gcNewLeaf='))
}
assert.equal(source.onBeforeCompile,original)
for(const name of ['Ground','Lawn','Forest','Bark','Road','Water','TreeNear','TreeFar']){
  const m=new T.MeshStandardMaterial()
  m.name=name
  const key=m.customProgramCacheKey()
  assert.equal(seasonFoliage(m,climate),m)
  assert.equal(m.customProgramCacheKey(),key)
  assert.equal(m.onBeforeCompile,original)
}
console.log('Seasonal foliage: five leaf materials, crown shader, bark mask, summer bypass and shared uniforms checked')
