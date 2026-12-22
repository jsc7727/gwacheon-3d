// Node-only renderer probe. Use real Three cube cameras and inspect the six
// orientations and framebuffer transitions without drawing a single pixel.
import assert from 'node:assert/strict'
import * as T from 'three'
import {prepareGroundShade,daylight} from './daylight.js'

const map={bounds:[-850,-800,850,750],walls:[[2,3,4,5,6,3,2,3],[]],
  poles:[[1,2,.19],[2,3,.1]],streets:[[0,0,0,2,2,2,2,0,0,0]]}
const directions=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]]
let canvases=0
const noop=()=>{}
const context={fillRect:noop,scale:noop,translate:noop,beginPath:noop,moveTo:noop,
  lineTo:noop,closePath:noop,fill:noop,arc:noop,stroke:noop}
const previousDocument=globalThis.document,previousMedia=globalThis.matchMedia
globalThis.document={createElement(tag){
  assert.equal(tag,'canvas')
  canvases++
  return {getContext(kind){assert.equal(kind,'2d');return context}}
}}

function check(mobile){
  globalThis.matchMedia=query=>({matches:mobile&&query.includes('coarse')})
  const scene=new T.Scene(),view=new T.PerspectiveCamera()
  const sun=new T.DirectionalLight(0xffffff,2),fill=new T.HemisphereLight()
  const bridge=new T.Group(),fine=new T.Group(),coarse=new T.Group(),hidden=new T.Group()
  fine.userData.detail=hidden.userData.detail=true
  hidden.visible=false
  bridge.add(fine,coarse,hidden)
  scene.add(sun,fill,bridge)
  const background=new T.Color(0xcddcee),fog=new T.Fog(0x99aacc,65,1080)
  scene.background=background
  scene.fog=fog
  let bridgeUpdates=0
  const getBridge=()=>({group:bridge,update(camera){assert.equal(camera,view);bridgeUpdates++}})
  const original=new T.WebGLRenderTarget(2,2)
  let bound=original,side=3,mip=2,uploaded,fail=false
  const faces=[],positions=[],breezes=[]
  const renderer={
    isWebGLRenderer:true,coordinateSystem:T.WebGLCoordinateSystem,
    extensions:{has:()=>!mobile},autoClear:true,xr:{enabled:true},shadowMap:{needsUpdate:false},
    state:{buffers:{depth:{getReversed:()=>false}}},
    toneMapping:T.NoToneMapping,toneMappingExposure:1,
    getRenderTarget:()=>bound,getActiveCubeFace:()=>side,getActiveMipmapLevel:()=>mip,
    setRenderTarget(target,i,j){bound=target;side=i;mip=j},
    initTexture(texture){assert(!uploaded);uploaded=texture},
    render(s,camera){
      assert.equal(s,scene)
      assert(bound.isWebGLCubeRenderTarget)
      assert.equal(bound.width,mobile?256:512)
      assert.equal(bound.texture.type,mobile?T.UnsignedByteType:T.HalfFloatType)
      assert(bound.texture.generateMipmaps)
      assert.equal(bound.texture.mipmapsAutoUpdate,side===5)
      assert.equal(mip,0)
      assert(!this.xr.enabled&&coarse.visible&&!fine.visible&&!hidden.visible)
      assert.equal(lighting.active.value,0)
      assert.equal(lighting.local.value,null)
      const point=camera.getWorldPosition(new T.Vector3())
      assert(point.equals(sky.position))
      assert(camera.getWorldDirection(new T.Vector3()).distanceTo(new T.Vector3(...directions[side]))<1e-6)
      if(fail)throw Error('Probe interrupted')
      positions.push(point)
      faces.push(side)
      breezes.push(sky.material.uniforms.breeze.value)
    }
  }

  const initial=canvases
  const shade=prepareGroundShade(map,renderer)
  assert.equal(uploaded,shade)
  assert(shade.isCanvasTexture&&!shade.flipY)
  assert.equal(shade.image.width,2048)
  assert.equal(shade.image.height,2048)
  const material=new T.MeshStandardMaterial()
  material.name='Pane1'
  const climate={state:{hour:13},uniforms:{seasons:{value:new T.Vector4(0,1,0,0)}}}
  const lighting=daylight(scene,renderer,new Map([['pane',{material}]]),map,getBridge,climate,shade)
  const sky=scene.children.at(-1)
  const shader={...T.ShaderLib.standard,uniforms:{}}
  material.onBeforeCompile(shader,renderer)
  assert.equal(shader.uniforms.nearWalls.value,shade)
  assert.equal(shader.uniforms.localStreet,lighting.local)
  assert.equal(shader.uniforms.ultra,lighting.active)
  lighting.start(true)
  lighting.enable(true)
  function checkRestored(){
    assert.equal(bound,original)
    assert.equal(side,3)
    assert.equal(mip,2)
    assert(renderer.xr.enabled&&fine.visible&&coarse.visible&&!hidden.visible)
    assert(sky.position.equals(view.position))
  }
  const frame=(now,flying=false,x=25)=>{
    view.position.set(x,6+now/500,-18)
    lighting.update(view,x,20,8,now,.016,flying)
    checkRestored()
  }
  for(let t=0;t<1000;t+=16)frame(t,true)
  assert.equal(faces.length,0)
  assert(bridgeUpdates>55)
  for(let i=0;i<6;i++){
    frame(1000+i*16,false,25+i*.1)
    assert.equal(faces.length,i+1)
    assert.equal(lighting.active.value,i===5?1:0)
    assert.equal(!!lighting.local.value,i===5)
    assert.deepEqual(positions[i].toArray(),[25,11.4,-20])
    assert.equal(breezes[i],breezes[0])
  }
  assert.deepEqual(faces,[0,1,2,3,4,5])
  const first=lighting.local.value
  assert(first.isCubeTexture&&first.mipmapsAutoUpdate)
  frame(1300,false,58.999)
  assert.equal(faces.length,6)
  frame(1316,true,70)
  assert.equal(faces.length,6)
  assert.equal(lighting.local.value,first)
  frame(1332,false,70)
  assert.deepEqual(faces.slice(6),[0,1,2,3,4,5])
  assert.equal(lighting.local.value,first)

  lighting.enable(false)
  frame(1600,false,110)
  assert.equal(lighting.local.value,null)
  assert.equal(faces.length,12)
  lighting.enable(true)
  frame(1700)
  frame(1879)
  assert.equal(faces.length,12)
  frame(1880)
  frame(1896)
  frame(1912,true)
  frame(1928)
  assert.deepEqual(faces.slice(12),[0,1,0])
  // A changed HDR invalidates even a partially written cube.
  scene.environment=new T.Texture()
  frame(2000)
  frame(2180)
  assert.deepEqual(faces.slice(12),[0,1,0,0])
  fail=true
  assert.throws(()=>frame(2196),/Probe interrupted/)
  checkRestored()
  assert.equal(lighting.local.value,null)
  fail=false
  for(let i=1;i<6;i++)frame(2200+i*16)
  assert.deepEqual(faces.slice(-6),[0,1,2,3,4,5])
  assert.equal(lighting.active.value,1)
  lighting.stop()
  assert.equal(scene.background,background)
  assert.equal(scene.fog,fog)
  assert.equal(sun.intensity,2)
  assert(!sky.visible)
  assert.equal(lighting.local.value,null)
  assert.equal(lighting.active.value,0)
  assert.equal(renderer.toneMapping,T.NoToneMapping)
  assert.equal(canvases,initial+1)
}

try{
  check(false)
  check(true)
  assert(prepareGroundShade(map).isCanvasTexture)
}finally{
  if(previousDocument===undefined)delete globalThis.document
  else globalThis.document=previousDocument
  if(previousMedia===undefined)delete globalThis.matchMedia
  else globalThis.matchMedia=previousMedia
}
console.log('Street light preload: one shade upload, no flight captures, six settled frames, full refresh and state restoration passed')
