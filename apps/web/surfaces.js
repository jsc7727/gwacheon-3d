import * as T from 'three'
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js'
import style from '@gc/assets/daylight.json'
import dependencies from '@gc/assets/dist/textures.json'
import blendAssets from './blend-assets.js'
import { buildingZip } from './blend-download.js'

const files=import.meta.glob('../../packages/assets/pbr/*',{eager:true,query:'?url',import:'default'})
const url=name=>files['../../packages/assets/pbr/'+name]

export function surfaceLibrary(scene,renderer,draw){
  const loader=new T.TextureLoader()
  const loaded=new Map()
  const configured=new Set()
  function map(asset,channel){
    const name=asset+'_'+channel+'_1k.jpg'
    if(!loaded.has(name)){
      const texture=loader.load(url(name),draw)
      texture.wrapS=texture.wrapT=T.RepeatWrapping
      texture.flipY=false
      texture.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy())
      if(channel==='diff')texture.colorSpace=T.SRGBColorSpace
      loaded.set(name,texture)
    }
    return loaded.get(name)
  }
  new HDRLoader().load(url(style.environment),hdr=>{
    hdr.mapping=T.EquirectangularReflectionMapping
    scene.environment=hdr
    scene.environmentIntensity=.58
    draw()
  })
  return mat=>{
    const profile=style.surfaces[mat.name]
    if(!profile || configured.has(mat))return
    configured.add(mat)
    if(profile.emission){
      mat.emissive.copy(mat.color)
      mat.emissiveIntensity=profile.emission
    }
    if(!profile.asset)return
    mat.map=map(profile.asset,'diff')
    mat.normalMap=map(profile.asset,'nor_gl')
    mat.normalScale.setScalar(profile.normal)
    mat.roughnessMap=map(profile.asset,'rough')
    // The HDR sky often arrives before the ground textures. An empty
    // roughness sample reads as zero (a mirror). Keep the GLB finish until
    // the whole set is usable, including on the overview material clones.
    const fallback=mat.roughness
    const ready={get value(){
      return !!(mat.map.image&&mat.normalMap.image&&mat.roughnessMap.image)
    }}
    mat.roughness=1
    // Match Blender's linear interpolation between the survey tint and photo.
    mat.customProgramCacheKey=()=> 'cladding-'+profile.weight
    mat.onBeforeCompile=shader=>{
      shader.uniforms.surfaceReady=ready
      shader.uniforms.baseRoughness={value:fallback}
      shader.fragmentShader='uniform bool surfaceReady; uniform float baseRoughness;\n'+shader.fragmentShader
        .replace('#include <map_fragment>',
          'if(surfaceReady) diffuseColor.rgb = mix(diffuseColor.rgb,texture2D(map,vMapUv).rgb,'+profile.weight+');')
        .replace('#include <normal_fragment_maps>', 'if(surfaceReady){\n#include <normal_fragment_maps>\n}')
        .replace('#include <roughnessmap_fragment>',
          '#include <roughnessmap_fragment>\nif(!surfaceReady) roughnessFactor=baseRoughness;')
    }
    mat.needsUpdate=true
  }
}

// Include only the maps referenced by the selected .blend. The relative
// pbr/ directory is identical in the single-building and district archives.
export function hasBuildingDownload(key){
  return Array.isArray(dependencies[key]) && Boolean(blendAssets.index || blendAssets.raw[key])
}

export async function downloadBuilding(key,label){
  const bytes=await buildingZip(key,label,blendAssets,dependencies[key],url)
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([bytes],{type:'application/zip'}))
  link.download=label+'.zip'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),60000)
}
