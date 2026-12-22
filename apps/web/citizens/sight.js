import {Vector4} from 'three'

// Orthographic map only. Open a small view through the tree or overhead
// structure between the camera and the subject. Leave the ground, collision
// model, public material instances and street camera alone.
export function sightWindow(){
  const focus={value:new Vector4(0,0,0,0)}
  const installed=new WeakSet(),copies=new WeakMap(),restore=[]
  function apply(material){
    if(installed.has(material)||!(material.isMeshStandardMaterial||material.isMeshLambertMaterial))return
    installed.add(material)
    const key=material.customProgramCacheKey(),previous=material.onBeforeCompile
    material.customProgramCacheKey=()=>key+'-story-sight'
    material.onBeforeCompile=function(shader,renderer){
      previous.call(this,shader,renderer)
      shader.uniforms.storyEye=focus
      shader.fragmentShader='uniform vec4 storyEye;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
        #include <color_fragment>
        if(storyEye.w>0. && vViewPosition.z < storyEye.z-.42){
          float r=length(vViewPosition.xy-storyEye.xy)/storyEye.w;
          if(r<1.){
            float grain=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
            if(grain>=smoothstep(.77,1.,r))discard;
          }
        }
      `)
    }
  }
  function open(person,camera,bridge){
    const bus=person?.bus
    focus.value.w=0
    if(!bus&&(!person?.look||!person.visible))return
    const p=bus??person
    camera.updateMatrixWorld()
    focus.value.set(p.x,p.y+(bus?1.5:1),p.z,1).applyMatrix4(camera.matrixWorldInverse).multiplyScalar(-1)
    focus.value.w=bus?8.3:2.15
    if(!bridge?.visible||!bus)return
    bridge.traverseVisible(mesh=>{
      if(!mesh.isMesh)return
      const original=mesh.material
      if(!copies.has(original)){
        const mat=original.clone()
        mat.onBeforeCompile=original.onBeforeCompile
        mat.customProgramCacheKey=()=>original.customProgramCacheKey()
        apply(mat)
        copies.set(original,mat)
      }
      restore.push([mesh,original])
      mesh.material=copies.get(original)
    })
  }
  function close(){
    for(const [mesh,mat] of restore)mesh.material=mat
    restore.length=0
  }
  return {open,close,apply}
}
