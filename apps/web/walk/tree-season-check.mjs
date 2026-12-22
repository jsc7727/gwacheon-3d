// Actual Blender vertex colours and the walker's three LOD batches, no WebGL.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {registerHooks} from 'node:module'
import {mock} from 'node:test'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {foliage} from '../season-foliage.js'
import {weights} from '../climate.js'
import {treeSeason} from './tree-season.js'
import {stemGeometry} from './street-bark.js'

const uniforms={seasons:{value:weights(1)},night:{value:0},twilight:{value:0}}
const climate={uniforms}
const bytes=readFileSync(new URL('../../../packages/assets/Zelkova.glb',import.meta.url))
const library=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
const levels={TreeNear:[18000,4000],TreeFar:[1000,420]}
for(const [name,expected] of Object.entries(levels)){
  const {geometry:g,material}=library.scene.getObjectByName(name)
  assert.equal(material.name,'ZelkovaSummer')
  assert.equal(treeSeason()(material),material)
  const colour=g.attributes.color,totals=[0,0]
  for(let i=0;i<g.index.count;i+=3){
    let leaves=0
    for(let j=0;j<3;j++){
      const k=g.index.getX(i+j)
      if(colour.getY(k)>=colour.getX(k)){
        assert(g.attributes.position.getY(k)>3.18)
        leaves++
      }
    }
    assert(leaves===0||leaves===3,'bark and leaves must not share a triangle')
    totals[Number(leaves===0)]++
  }
  assert.deepEqual(totals,expected)
}
function inspectFrame(g){
  const frame=g.attributes.stemFrame,c=g.attributes.color
  const triangles=new Map()
  assert.equal(frame.count,g.attributes.position.count)
  assert.equal(frame.array.byteLength,frame.count*16)
  for(let i=0;i<g.index.count;i+=3){
    const kind=frame.getW(g.index.getX(i))
    triangles.set(kind,(triangles.get(kind)||0)+1)
    for(let j=0;j<3;j++){
      const a=g.index.getX(i+j)
      assert.equal(frame.getW(a),kind)
      assert.equal(c.getY(a)>c.getX(a),kind===-1)
    if(kind>0)assert(Math.abs(Math.hypot(frame.getX(a),frame.getY(a))-1)<1.e-6)
    if(kind===16){
      const p=g.attributes.position
      assert(p.getY(a)<4&&Math.hypot(p.getX(a),p.getZ(a))<.30,'tree stem outside fixed wind zone')
    }
      assert(Number.isFinite(frame.getZ(a)))
    }
  }
  assert.deepEqual(Object.fromEntries(triangles),{'-1':18000,0:1000,3:1080,5:900,7:700,16:320})
  const unsupported=new T.BufferGeometry().setIndex([0,1,2])
  assert.equal(stemGeometry(unsupported),unsupported)
}
const sign=new T.MeshStandardMaterial({vertexColors:true})
sign.name='Sign'
assert.equal(treeSeason(climate)(sign),sign)

// Replace only Vite's asset URL translations and network loading. All
// transform, selection, visibility and tint code runs from trees.js.
const hooks=registerHooks({resolve(specifier,context,next){
  if(/^@gc\/assets\/Zelkova\.(png|glb)\?url$/.test(specifier)){
    return {url:'data:text/javascript,export default "'+specifier.split('/').at(-1).split('?')[0]+'"',shortCircuit:true}
  }
  return next(specifier,context)
}})
const {streetTrees}=await import('./trees.js')
hooks.deregister()
const texture=new T.Texture()
mock.method(GLTFLoader.prototype,'loadAsync',async url=>{assert.equal(url,'Zelkova.glb');return library})
mock.method(T.TextureLoader.prototype,'loadAsync',async url=>{assert.equal(url,'Zelkova.png');return texture})

async function run(weather){
  const scene=new T.Scene(),proxy={userData:{layer:'Trees'},visible:true}
  const sites={poles:[[10,3,.19],[60,4,.19],[135,5,.19]]}
  const t=await streetTrees(scene,new Map([['Trees_Bark',proxy]]),sites,()=>7,{},weather)
  assert.equal(scene.children.length,3)
  assert(scene.children.every(obj=>!obj.visible))
  assert(!t.position(0,0))
  t.show(true)
  assert(!proxy.visible&&t.position(0,0))
  const state=scene.children.map(obj=>{
    assert(obj.visible&&obj.count===1)
    return [obj.name,...obj.instanceMatrix.array.slice(0,16),...obj.instanceColor.array.slice(0,3)]
  })
  assert(!t.position(1,1))
  t.show(false)
  assert(proxy.visible&&scene.children.every(obj=>!obj.visible))
  assert(!t.position(0,0))
  t.show(true)
  assert(t.position(0,0)&&!proxy.visible)
  return {state,items:scene.children,trees:t}
}

try{
  const base=await run(),result=await run(climate)
  assert.deepEqual(result.state,base.state)
  for(const [i,mesh] of result.items.entries()){
    const material=mesh.material,original=base.items[i].material
    const card=material.isMeshBasicMaterial
    assert.notEqual(material,original)
    if(card){
      assert.equal(material.map,texture)
      assert.equal(material.alphaTest,.24)
      assert.equal(material.toneMapped,false)
    }else{
      const source=library.scene.getObjectByName(mesh.name).geometry
      assert.equal(mesh.geometry.index,source.index)
      for(const [name,attr] of Object.entries(source.attributes))assert.equal(mesh.geometry.attributes[name],attr)
      assert(!source.attributes.stemFrame)
      assert.equal(!!mesh.geometry.attributes.stemFrame,mesh.name==='TreeNear')
      if(mesh.name==='TreeNear')inspectFrame(mesh.geometry)
      assert.equal(original,library.scene.getObjectByName(mesh.name).material)
    }
    const shader={...T.ShaderLib[card?'basic':'standard'],uniforms:{}}
    const key=material.customProgramCacheKey(),version=material.version
    material.onBeforeCompile(shader,{})
    assert.equal(shader.uniforms.gcLeafSeasons,uniforms.seasons)
    assert.equal(shader.uniforms.gcLeafNight,uniforms.night)
    assert.equal(shader.uniforms.gcLeafTwilight,uniforms.twilight)
    assert(shader.fragmentShader.includes(foliage))
    assert(shader.fragmentShader.includes('if(gcLeafSeasons.y<1.)'))
    assert.equal(shader.fragmentShader.includes('if(gcLeafNight>0.||gcLeafTwilight>0.)'),!!card)
    const detailed=mesh.name==='TreeNear'
    assert.equal(shader.vertexShader.includes('attribute vec4 stemFrame;'),detailed)
    assert.equal(shader.fragmentShader.includes('dFdx(gcBarkHeight)'),detailed)
    assert.equal(shader.fragmentShader.includes('directionalLights[0].color'),detailed)
    assert.equal(key.endsWith('-ring-bark'),detailed)
    if(detailed){
      const src=shader.fragmentShader
      assert(shader.vertexShader.includes('if(gcBreezeTime>=0. && stemFrame.w<15.)'))
      assert(shader.vertexShader.includes('stemFrame.y'))
      const clock=shader.uniforms.gcBreezeTime
      const matrix=mesh.instanceMatrix.array.slice()
      assert.equal(clock.value,0)
      result.trees.animate(.06)
      result.trees.animate(NaN)
      assert.equal(clock.value,.06)
      assert.deepEqual(mesh.instanceMatrix.array,matrix)
      result.trees.show(false)
      result.trees.animate(.07)
      assert.equal(clock.value,.06)
      result.trees.show(true)
      assert(src.indexOf('gcBarkHeight')>src.indexOf('#include <normal_fragment_maps>'))
      assert(src.indexOf('gcBarkHeight')<src.indexOf('#include <lights_physical_fragment>'))
      assert(src.indexOf('directionalLights[0].color')>src.indexOf('#include <lights_fragment_end>'))
      assert(!src.includes('discard'))
      assert(mesh.castShadow&&mesh.receiveShadow)
    }
    assert(shader.vertexShader.includes(card?'gcLeafMask=position.y':'step(color.r,color.g)'))
    assert.equal(shader.fragmentShader.split('#include <alphatest_fragment>').length,2)
    assert(!shader.fragmentShader.includes('diffuseColor.a='))
    for(const step of [0,1,1.86,2,3,0.85,1]){
      weights(step,uniforms.seasons.value)
      assert.deepEqual(shader.uniforms.gcLeafSeasons.value.toArray(),weights(step).toArray())
    }
    assert.equal(material.customProgramCacheKey(),key)
    assert.equal(material.version,version)
  }
}finally{mock.restoreAll()}
console.log('Walk tree seasons: 19,000 leaf and 4,420 wood triangles, cutout opacity, LOD transforms, summer and visibility passed')
