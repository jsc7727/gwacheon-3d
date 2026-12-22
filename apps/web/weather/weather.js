import * as T from 'three'
import {precipitation} from './precipitation.js'

// An illustrative wet film over the existing PBR surface. Keep the original
// lane markings, curbs, footprints and snow shader. The optional probe is
// the street's existing environment capture and never triggers a second one.
const wetFilm=`
  uniform vec3 gcWeather;
  uniform float gcWetNight;
  uniform float gcWetProbeReady;
  uniform float gcWetSeconds;
  uniform samplerCube gcWetProbe;
  float wetHash(vec2 p){
    vec3 t=fract(p.xyx*vec3(.1031,.1030,.0973));
    t+=dot(t,t.yzx+33.33);
    return fract((t.x+t.y)*t.z);
  }
  float wetNoise(vec2 p){
    vec2 i=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(wetHash(i),wetHash(i+vec2(1,0)),f.x),
               mix(wetHash(i+vec2(0,1)),wetHash(i+1.),f.x),f.y);
  }
`

function wetMaterial(source,uniforms,paved){
  const copy=source.clone(),previous=source.onBeforeCompile,program=source.customProgramCacheKey()
  copy.customProgramCacheKey=()=>program+(paved?'-damp-pavers':'-wet-asphalt')
  copy.onBeforeCompile=function(shader,renderer){
    previous.call(this,shader,renderer)
    Object.assign(shader.uniforms,uniforms)
    const light='#include <lights_physical_fragment>'
    const end='#include <opaque_fragment>'
    shader.fragmentShader=wetFilm+shader.fragmentShader
      .replace(light,`
        vec3 wetPoint=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
        float wetDepth=wetNoise(wetPoint.xz*.59)*.74+wetNoise(wetPoint.xz*2.03)*.26;
        float wet=gcWeather.x*${paved?'.57':'1.'}*smoothstep(.64,.96,dot(nonPerturbedNormal,viewMatrix[1].xyz));
        float pool=smoothstep(.31,.72,wetDepth);
        diffuseColor.rgb*=1.-wet*(.29+.24*pool);
        roughnessFactor=mix(roughnessFactor,.38-.24*pool,wet);
        normal=normalize(mix(normal,nonPerturbedNormal,.67*pool*wet));
        ${light}
      `)
      .replace(end,`
        if(gcWetProbeReady>.5&&wet>.01){
          vec3 eyeDir=normalize(vViewPosition);
          vec3 reflected=inverseTransformDirection(reflect(-eyeDir,normal),viewMatrix);
          // A shallow ring distorts the local reflection on wet patches.
          // Do not change the road's geometry, kerb height or traffic paint.
          if(gcWetSeconds>=0.&&pool>.24&&length(vViewPosition)<24.){
            vec2 square=wetPoint.xz*2.1;
            float seed=wetHash(floor(square));
            vec2 ripple=fract(square)-.5;
            float phase=fract(gcWetSeconds*(.66+.46*seed)+seed);
            float hit=length(ripple)-phase*.39;
            float wave=sin(97.*hit)*(1.-smoothstep(.01,.085,abs(hit)));
            reflected.xz+=ripple*wave*(1.-phase)*.29*pool;
          }
          float fresnel=pow(1.-clamp(dot(eyeDir,normal),0.,1.),3.);
          vec3 mirrored=textureLod(gcWetProbe,reflected,3.7-2.65*pool).rgb;
          // The cube contains the whole neighbourhood, not tracked cars.
          vec3 reflection=mirrored*mix(vec3(.51,.59,.66),vec3(.86,.92,1.),gcWetNight);
          outgoingLight=mix(outgoingLight,reflection,wet*(.10+.32*fresnel)*(.4+.6*pool));
        }
        ${end}
      `)
  }
  return copy
}

const clamp=x=>Math.min(1,Math.max(0,x))
const skies={
  rain:new T.Color(0x8c9ba6),snow:new T.Color(0xc3cdd2),fog:new T.Color(0xc4ced2),
  dusk:new T.Color(0xa99491),night:new T.Color(0x2c3a51),
  horizon:new T.Color(0x879aa8),zenith:new T.Color(0x445368),cloud:new T.Color(0xc0c9cf)
}

export function createWeather(env,objects){
  const weather=env.weather??{value:new T.Vector3()}
  const reduced=globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches
  const uniforms={gcWeather:weather,gcWetNight:env.night,gcWetSeconds:{value:-1},
    gcWetProbe:{value:null},gcWetProbeReady:{value:0}}
  const focus=new T.Vector3()
  const hiddenSheets=new Set()
  const fog=new T.Fog(0x95a3ab,0,1),background=new T.Color(),tint=new T.Color()
  const roads=[],cache=new WeakMap()
  for(const name of ['Roads','RoadWidths','Road_Paving','Garden_Walk','GardenGround_Walk','GardenGround_Paving']){
    const mesh=objects.get(name)
    if(!mesh?.material?.isMeshStandardMaterial||mesh.userData?.buildingId)continue
    roads.push({mesh,paved:name!=='Roads'&&name!=='RoadWidths'})
  }
  let saved,particles
  function moving(){return weather.value.x>0||weather.value.y>0}
  function begin(scene,camera,sun,sky,at,elapsed,probe){
    const {x:rain,y:snow,z:mist}=weather.value
    if(!rain&&!snow&&!mist)return
    if(saved)end()
    const dark=env.night.value,twilight=env.twilight.value
    focus.copy(at)
    // The map restores layer visibility before its cached motion pass runs.
    // Remember which water surfaces were actually present in that pass.
    hiddenSheets.clear()
    if(rain>0)for(const name of ['Water','GardenParts_Water']){
      const source=objects.get(name)
      for(let node=source;node;node=node.parent)if(node.visible===false){
        hiddenSheets.add(source)
        break
      }
    }
    const aerial=!!camera.isOrthographicCamera
    const fill=sky||scene.children.find(o=>o.isHemisphereLight)
    const dome=!aerial&&scene.children.find(o=>o.visible&&o.material?.uniforms?.vapour)?.material.uniforms
    const coverage=clamp(.87*rain+.72*snow+.91*mist)
    saved={scene,sun,fill,fog:scene.fog,bg:scene.background,direct:sun.intensity,
      ambient:fill?.intensity,environment:scene.environmentIntensity}
    const haze=fog.color
    haze.copy(skies.rain).lerp(skies.snow,snow).lerp(skies.fog,mist)
      .lerp(skies.dusk,twilight*.48).lerp(skies.night,dark)
    const range=camera.position.distanceTo(focus)
    if(aerial){
      // The orthographic eye is kilometres from the same target at every
      // zoom level. Centre the depth interval on the inspected district.
      const span=Math.max(130,(camera.top-camera.bottom)/camera.zoom)
      fog.near=Math.max(0,range-span*(.42+.11*mist))
      fog.far=range+span*(1.43-.83*mist+.47*(1-coverage))
    }else{
      const extra=Math.max(0,range-55)
      fog.near=extra+T.MathUtils.lerp(46,3,clamp(mist+.62*rain+.51*snow))
      fog.far=extra+T.MathUtils.lerp(910,125,clamp(mist+.59*rain+.68*snow))
    }
    scene.fog=fog
    if(scene.background?.isColor)scene.background=background.copy(scene.background).lerp(haze,coverage)
    sun.intensity*=1.-coverage*.66
    if(fill)fill.intensity*=1.+coverage*.15
    scene.environmentIntensity*=1.-.32*coverage
    if(dome){
      const {horizon,zenith,vapour,glow}=dome
      saved.colours=[horizon,zenith,vapour,glow].map(u=>[u.value,u.value.clone()])
      horizon.value.lerp(haze,.91*coverage)
      zenith.value.lerp(tint.copy(skies.zenith).lerp(haze,.40*snow+.63*mist)
        .lerp(skies.night,dark),coverage)
      vapour.value.lerp(tint.copy(skies.cloud).lerp(haze,.49*mist)
        .lerp(skies.night,dark),coverage)
      glow.value.multiplyScalar(1.-coverage)
    }
    if(rain>0){
      uniforms.gcWetSeconds.value=!reduced&&!aerial&&Number.isFinite(elapsed)?elapsed:-1
      uniforms.gcWetProbe.value=probe?.value??null
      uniforms.gcWetProbeReady.value=probe?.value?1:0
      for(const row of roads){
        const m=row.original=row.mesh.material
        if(!cache.has(m))cache.set(m,wetMaterial(m,uniforms,row.paved))
        row.mesh.material=cache.get(m)
      }
    }
  }
  function end(){
    if(!saved)return
    const {scene,sun,fill}=saved
    scene.fog=saved.fog
    scene.background=saved.bg
    scene.environmentIntensity=saved.environment
    sun.intensity=saved.direct
    if(fill)fill.intensity=saved.ambient
    if(saved.colours)for(const [colour,initial] of saved.colours)colour.copy(initial)
    for(const row of roads)if(row.original){
      row.mesh.material=row.original
      row.original=null
    }
    uniforms.gcWetProbe.value=null
    uniforms.gcWetProbeReady.value=0
    saved=null
  }
  function render(renderer,camera,time){
    if(!moving())return
    particles??=precipitation({...env,weather},objects)
    particles.render(renderer,camera,time,focus,hiddenSheets)
  }
  return {moving,begin,end,render}
}
