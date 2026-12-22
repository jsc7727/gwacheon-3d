import {foliage} from '../season-foliage.js'

// The near and middle meshes have one shared material for wood and leaves.
// The source colour is read before per-instance variation turns greens gold.
const geometry=`
  #include <normal_fragment_begin>
  if(gcLeafSeasons.y<1.){
    vec3 at=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
    vec3 leaf=gcSeasonalLeaves(diffuseColor.rgb,at,dot(normal,viewMatrix[1].xyz));
    diffuseColor.rgb=mix(diffuseColor.rgb,leaf,gcLeafMask);
  }
`

// The distant card is an already shaded Blender image. Preserve its trunk,
// branches, alpha and the light/dark structure baked into the summer render.
// Use position in the original 8 m cutout before rotation and instance scale.
const card=`
  #include <alphatest_fragment>
  if(gcLeafSeasons.y<1.){
    vec3 base=diffuseColor.rgb;
    float g=base.g;
    float leaf=smoothstep(2.9,3.5,gcLeafMask)*smoothstep(.008,.12,(g-base.r)/max(g,.01));
    float up=smoothstep(4.05,7.,gcLeafMask)*1.4-.54;
    vec3 tinted=gcSeasonalLeaves(base,gcTreeWorld,up);
    float shade=clamp(sqrt(g*7.),.18,1.12);
    vec3 summer=base*gcLeafSeasons.y;
    diffuseColor.rgb=mix(base,summer+(tinted-summer)*shade,leaf);
  }
  // MeshBasicMaterial receives no scene lighting. At dusk the baked image
  // would otherwise glow against the near and middle trees. A clear summer
  // day still follows the original texture and per-instance tint exactly.
  if(gcLeafNight>0.||gcLeafTwilight>0.){
    vec3 evening=mix(vec3(1.),vec3(.92,.68,.47),gcLeafTwilight);
    diffuseColor.rgb*=mix(evening,vec3(.071,.098,.151),gcLeafNight);
  }
`

export function treeSeason(climate){
  const env=climate?.uniforms
  if(!env?.seasons)return material=>material
  const cache=new WeakMap()
  return (material,cutout=false)=>{
    if(cutout ? !material.isMeshBasicMaterial||!material.map||!material.alphaTest :
      !material.isMeshStandardMaterial||material.name!=='ZelkovaSummer'||!material.vertexColors)return material
    if(cache.has(material))return cache.get(material)
    const copy=material.clone()
    const key=material.customProgramCacheKey(),prior=material.onBeforeCompile
    copy.customProgramCacheKey=()=>key+(cutout?'-walk-season-card':'-walk-season-crown')
    copy.onBeforeCompile=function(shader,renderer){
      prior.call(this,shader,renderer)
      shader.uniforms.gcLeafSeasons=env.seasons
      shader.uniforms.gcLeafNight=env.night
      shader.uniforms.gcLeafTwilight=env.twilight
      const world=cutout?'varying vec3 gcTreeWorld;\n':''
      const vertex=cutout?`
        gcLeafMask=position.y;
        vec4 gcTreePoint=vec4(transformed,1.);
        #ifdef USE_INSTANCING
          gcTreePoint=instanceMatrix*gcTreePoint;
        #endif
        gcTreeWorld=(modelMatrix*gcTreePoint).xyz;
      `:`
        gcLeafMask=0.;
        #if defined(USE_COLOR) || defined(USE_COLOR_ALPHA)
          gcLeafMask=step(color.r,color.g);
        #endif
      `
      const anchor='#include <begin_vertex>'
      shader.vertexShader=world+'varying float gcLeafMask;\n'+
        shader.vertexShader.replace(anchor,anchor+'\n'+vertex)
      const fragment=cutout?'#include <alphatest_fragment>':'#include <normal_fragment_begin>'
      shader.fragmentShader=world+foliage+shader.fragmentShader.replace(fragment,cutout?card:geometry)
    }
    cache.set(material,copy)
    return copy
  }
}
