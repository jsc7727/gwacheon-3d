import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {checkHash} from './bridge-stream.js'
import {loadMeshBytes} from './mesh-loader.js'
import source from '../blender/review-queue/infrastructure/galhyeon-extensions/r1/city/export.json' with {type:'json'}

const cut=new URL('./viaduct-cut.png',import.meta.url)

// Separate material bindings, shared between the original city and its
// overview copies. Never change the height mesh, collision or navigation.
export function cutSurface(){
  const active={value:false},field={value:null}
  function apply(material){
    const prior=material.onBeforeCompile,program=material.customProgramCacheKey()
    material.customProgramCacheKey=()=>program+'-surface-cut'
    material.onBeforeCompile=function(shader,gl){
      prior.call(this,shader,gl)
      shader.uniforms.cutting=active
      shader.uniforms.cutMap=field
      shader.fragmentShader='uniform bool cutting; uniform sampler2D cutMap;\n'+
        shader.fragmentShader.replace('#include <clipping_planes_fragment>',`
          #include <clipping_planes_fragment>
          if(cutting){
            vec3 world=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
            vec2 en=vec2(world.x,-world.z);
            vec2 cell=en-(en.x<0.?vec2(-800.,32.):vec2(128.,-672.));
            if(all(greaterThanEqual(cell,vec2(0.)))&&all(lessThan(cell,vec2(256.)))){
              vec2 uv=(cell+vec2(en.x<0.?0.:256.,0.))/vec2(512.,256.);
              vec3 mark=textureLod(cutMap,uv,0.).rgb;
              float height=(floor(mark.g*255.+.5)*256.+floor(mark.b*255.+.5))*.01-128.;
              if(mark.r>.5 && world.y>=height-.03)discard;
            }
          }
        `)
    }
  }
  return {apply,install(texture){field.value=texture},set(on){active.value=on&&!!field.value},
    dispose(){active.value=false;field.value?.dispose();field.value=null}}
}

// Attach the two approaches only after BOTH the deck and its cut mask are
// loaded. A failed transfer leaves the proven 25 m transitions in service.
export async function loadExtensions(signal){
  const controller=new AbortController()
  const cancel=()=>controller.abort()
  signal.addEventListener('abort',cancel,{once:true})
  const timeout=setTimeout(cancel,30000)
  async function download(url){
    const res=await fetch(url,{signal:controller.signal})
    if(!res.ok)throw Error('Galhyeon extension HTTP '+res.status)
    return res.arrayBuffer()
  }
  async function deck(){
    const {default:model}=await import('../blender/review-queue/infrastructure/galhyeon-extensions/r1/city/Galhyeon-extensions.glb?url')
    if(typeof model==='string')return download(model)
    return (await loadMeshBytes(model,{signal:controller.signal,timeoutMs:14000})).buffer
  }
  try{
    const [bytes,png]=await Promise.all([deck(),download(cut)])
    await checkHash(bytes,source.glbSHA256)
    const group=(await new GLTFLoader().parseAsync(bytes,'')).scene
    let parts=0,triangles=0
    group.traverse(obj=>{
      if(!obj.isMesh)return
      const info=obj.userData,m=obj.material
      if(!info.estimate||info.applied||info.approved||info.navigable||!['A1','A2'].includes(info.end))
        throw Error('Unknown extension part '+obj.name)
      parts++
      triangles+=obj.geometry.index.count/3
      m.flatShading=true
      m.side=T.DoubleSide
      m.forceSinglePass=true
      m.depthWrite=!m.transparent
      obj.raycast=()=>{}
      obj.castShadow=!m.transparent
      obj.receiveShadow=true
    })
    if(parts!==source.parts||triangles!==source.triangles)throw Error('Incomplete extension model')
    const blob=URL.createObjectURL(new Blob([png],{type:'image/png'}))
    let texture
    try{texture=await new T.TextureLoader().loadAsync(blob)}finally{URL.revokeObjectURL(blob)}
    if(texture.image.width!==2560||texture.image.height!==1280)throw Error('Unexpected terrain cut dimensions')
    texture.generateMipmaps=false
    texture.magFilter=texture.minFilter=T.NearestFilter
    texture.colorSpace=T.NoColorSpace
    group.name='Galhyeon-extensions'
    group.userData={estimate:true,applied:false,navigable:false,approved:false,detail:false}
    return {group,texture}
  }finally{
    clearTimeout(timeout)
    signal.removeEventListener('abort',cancel)
    cancel()
  }
}
